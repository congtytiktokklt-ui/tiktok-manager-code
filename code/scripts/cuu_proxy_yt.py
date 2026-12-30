"""TU CUU PROXY YOUTUBE (30/12, nguoi dung: "lan sau tu giac nhe, dung de phai nhac" — thay lenh bo han ngay 29/12). 0 luot AI.
CHI may co "tu_cuu_proxy_yt" trong data/may.json (30/12: M1 = true, M2 = "khi_loi").

App gap 1 lan HTTP 407/400 la ghi proxy 'chet' va nho mai, nut 'Kiem tra' khong thu lai cai da chet. Cach cua nguoi dung (27/12):
chep danh sach → 'Bo N proxy chet' → dan lai DU → 'Kiem tra'. Khong go duoc cai bi YouTube chan (app tu cho nghi 30 phut).
canh_dang.py goi canh() 5 phut/lan, khong tran so lan (30/12 nguoi dung: "lam sao hieu qua la duoc"). Cuu khi:
  - "tu_cuu_proxy_yt": true (M1) → >= 50% chet, cach lan truoc >= 60 phut. Do 23–30/12 M1: duoi 80% chet loi tai 9–14%, tu 80% len 21–27%.
  - "khi_loi" (M2) → KHONG xet so chet. Do 23–30/12 M2: >= 60% chet loi tai chi 2–4% (app tai bang mang may), nhieu proxy song lai 17–23%.
  - ca hai → loi tai don (20 phut: >= 5 loi, >= 40% luot) + >= 10% chet, cach >= 30 phut.
Cuu hong: 10 phut sau tu thu lai (hong >= 3 lan lien: 60 phut); hong 2 lan lien → bao dien thoai 1 tin/6 gio, dem khuya thi thoi. Khong dung chuot, ban phim, clipboard. Bam nut lam app nhay len truoc (WebView2) → tra cua so cu ngay (Tra).
Chi lam khi may ranh tay >= 2 phut; doi toi da 10 phut thi lam luc ngung tay 5 giay.
Khong mat proxy: ghi DO_DANG truoc khi bo; con tep do = lan truoc dut giua chung (mat dien) → luot sau tra lai du.

    py -X utf8 scripts/cuu_proxy_yt.py           # THU: chi in so
    py -X utf8 scripts/cuu_proxy_yt.py --that    # cuu ngay 1 lan (phai chay trong phien man hinh, KHONG qua SSH)
    py -X utf8 scripts/cuu_proxy_yt.py --hen     # dung duoc qua SSH: luot canh_dang ke tiep (<= 5 phut) cuu ngay
Log: data/canh_app/log.txt"""
import ctypes, datetime as dt, json, os, subprocess, sys, tempfile, time
from contextlib import closing
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import proxy_yt as p
NGOAI = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "tiktokmanager", "proxy_yt_backup")   # co mat khau: de ngoai kho chung
DO_DANG = os.path.join(NGOAI, "dang_cuu.txt")
NHIEU, IT, CACH, CACH_GAP, DOI_TOI_DA = 50, 10, 60, 30, 10
HEN = os.path.join(DA, "data", "canh_app", "cuu_proxy_ngay.co")   # co tep nay → luot canh_dang ke tiep cuu ngay

PS = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -Name W -Namespace P -MemberDefinition '[DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h, int n); [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr p); [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId(); [DllImport("user32.dll")] static extern bool AttachThreadInput(uint a, uint b, bool c); [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
public static void Tra(IntPtr cu, IntPtr app) { if (cu == IntPtr.Zero || cu == app || GetForegroundWindow() != app) return; uint a = GetCurrentThreadId(), b = GetWindowThreadProcessId(app, IntPtr.Zero); AttachThreadInput(a, b, true); SetForegroundWindow(cu); AttachThreadInput(a, b, false); }'
$A=[System.Windows.Automation.AutomationElement]; $CD=[System.Windows.Automation.TreeScope]::Descendants
$IP=[System.Windows.Automation.InvokePattern]::Pattern; $VP=[System.Windows.Automation.ValuePattern]::Pattern
$BT=[System.Windows.Automation.ControlType]::Button
$ps = Get-Process TiktokManager2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $ps) { "LOI: khong thay cua so app"; exit 2 }
$h = $ps.MainWindowHandle; $nho = [P.W]::IsIconic($h); $truoc = [P.W]::GetForegroundWindow()
if ($nho) { [void][P.W]::ShowWindowAsync($h, 4); Start-Sleep -Milliseconds 800 }
$w = $A::FromHandle($h)
function Loc($thuoc, $gia) { New-Object System.Windows.Automation.PropertyCondition($thuoc, $gia) }
function Tra() { for ($i = 0; $i -lt 12; $i++) { [P.W]::Tra($truoc, $h); Start-Sleep -Milliseconds 25 } }
function Bam($e) { $e.GetCurrentPattern($IP).Invoke(); Tra }   # bam lam app nhay len truoc → tra cua so dang dung len ngay
function Doi($giay, $viec) { $het = (Get-Date).AddSeconds($giay); do { $r = & $viec; if ($r) { return $r }; Start-Sleep -Milliseconds 400 } while ((Get-Date) -lt $het) }
function TrangNay() { foreach ($e in $w.FindAll($CD, (Loc $A::ClassNameProperty "sb-item active"))) { return $e.Current.Name } }
function Menu($ten) { $w.FindFirst($CD, (Loc $A::NameProperty $ten)) }
function Nut($mau, $lop) { foreach ($e in $w.FindAll($CD, (Loc $A::ControlTypeProperty $BT))) { $c = $e.Current; if ($c.Name -like $mau -and $c.IsEnabled -and $c.ClassName -like "*$lop*") { return $e } } }
function O() { $w.FindFirst($CD, (Loc $A::ClassNameProperty "ui-textarea ytp-ta")) }
function Dem() { $o = O; if ($o) { @($o.GetCurrentPattern($VP).Current.Value -split "`r?`n" | Where-Object { $_.Trim() }).Count } else { -1 } }
$kt = "Ki" + [char]0x1EC3 + "m tra"; $chet = "* proxy ch" + [char]0x1EBF + "t"
function KiemTra() {   # '' = xong
  $n = Doi 10 { Nut $kt "ui-btn-primary" }
  if (-not $n) { return "KHONG THAY NUT KIEM TRA" }
  Bam $n; Start-Sleep -Milliseconds 1200
  if (-not (Doi 45 { Nut $kt "ui-btn-primary" })) { return "KIEM TRA CHUA XONG" }
  Start-Sleep -Seconds 2
}
$cu = TrangNay
try {
  if ($cu -ne "Proxy YouTube") {
    $m = Doi 20 { Menu "Proxy YouTube" }
    if (-not $m) { "LOI: khong thay menu Proxy YouTube"; exit 3 }
    if (-not $cu) { $cu = TrangNay }
    Bam $m
    if (-not (Doi 10 { (TrangNay) -eq "Proxy YouTube" })) { "LOI: khong chuyen duoc trang"; exit 5 }
  }
  if (-not (Doi 10 { (Dem) -gt 0 })) { "LOI: khong thay o danh sach"; exit 4 }
  $v = [IO.File]::ReadAllText($tep, [Text.Encoding]::UTF8); $tong = @($v -split "`n" | Where-Object { $_.Trim() }).Count
  if ($bo) {
    if ((Dem) -ne $tong) { "LOI: o danh sach co $(Dem) dong, khac DB $tong"; exit 5 }
    $k = KiemTra   # app chi hien nut 'Bo N proxy chet' sau khi Kiem tra; N tren man hinh cu hon DB neu trang mo san
    $x = Doi 3 { Nut $chet "ui-btn-danger-outline" }
    if (-not $x) { if ($k) { $k } else { "KIEM TRA LA DU" }; exit 0 }
    Bam $x
    if (-not (Doi 10 { (Dem) -lt $tong })) { "LOI: bam bo ma danh sach khong doi"; exit 7 }
    Start-Sleep -Seconds 2
  }
  $con = Dem
  (O).GetCurrentPattern($VP).SetValue($v); Tra; Start-Sleep -Seconds 2
  "DA DAN: $con → $(Dem)/$tong"
  $k = KiemTra; if ($k) { $k }
} finally {
  if ($cu -and $cu -ne "Proxy YouTube") { $b = Menu $cu; if ($b) { Bam $b } }
  if ($nho) { [void][P.W]::ShowWindowAsync($h, 7) }
  Tra
  if ([P.W]::GetForegroundWindow() -eq $h -and $truoc -ne $h) { "CHIEM MAN HINH" }
}
"""


def _may():
    try:
        with open(os.path.join(DA, "data", "may.json"), encoding="utf-8-sig") as f: return json.load(f)
    except (OSError, ValueError): return {}


def ghi(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"; print(d)
    with open(os.path.join(DA, "data", "canh_app", "log.txt"), "a", encoding="utf-8") as f: f.write(d + "\n")


def ds_nay(): return [x.strip() for x in p._dong(p.doc_cau_hinh()[0])]


def du(can, giay=10):
    """DB cua app co DU cac dong trong can?"""
    for _ in range(giay):
        if set(can) <= set(ds_nay()): return True
        time.sleep(1)
    return False


def _chay_ps(ds, bo):
    with tempfile.TemporaryDirectory(prefix="cuu_yt_") as tam:
        tep, ps1 = os.path.join(tam, "ds.txt"), os.path.join(tam, "c.ps1")
        with open(tep, "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(ds))
        with open(ps1, "w", encoding="utf-8-sig") as f: f.write(f"$tep = '{tep.replace(chr(39), chr(39) * 2)}'; $bo = ${'true' if bo else 'false'}\n" + PS)
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=170, creationflags=0x08000000)
        except subprocess.TimeoutExpired: return "LOI: qua gio"
    return " · ".join(x.strip() for x in (r.stdout or "").splitlines() if x.strip()) or "LOI: " + (r.stderr or "app khong phan hoi").strip()[:150]


def tra_do_dang():
    """Lan truoc dut giua chung → tra lai du. True = khong con do dang."""
    try:
        with open(DO_DANG, encoding="utf-8") as f: can = [x.strip() for x in p._dong(f.read())]
    except FileNotFoundError: return True
    for _ in range(3):
        nay = ds_nay()
        if set(can) <= set(nay): os.remove(DO_DANG); return True
        _chay_ps(can + [x for x in nay if x not in set(can)], False); du(can)
    if set(can) <= set(ds_nay()): os.remove(DO_DANG); return True
    ghi(f"🔴 Proxy YouTube đang THIẾU, chưa trả lại đủ {len(can)} cái. Bản đủ: {DO_DANG}"); return False


def cuu(ly_do=""):
    """→ True neu cuu xong va du proxy."""
    if not tra_do_dang(): return False
    tong, truoc, bat = p.dem_chet(); ds = ds_nay()
    if not bat or not ds or not truoc: return False
    os.makedirs(NGOAI, exist_ok=True)
    tam = DO_DANG + ".tam"
    with open(tam, "w", encoding="utf-8") as f: f.write("\n".join(ds))
    os.replace(tam, DO_DANG)
    kq = _chay_ps(ds, True); ok = tra_do_dang(); t2, sau, _ = p.dem_chet()
    dat = ok and ("DA DAN" in kq or "LA DU" in kq) and sau < truoc and sau * 100 < tong * IT
    ghi(f"{'🟢' if dat else '🔴'} Tự cứu proxy YouTube{' (' + ly_do + ')' if ly_do else ''}: chết {truoc} → {sau}, danh sách {tong} → {t2}" + ("" if dat and kq.count("·") == 0 else f" · {kq}"))
    return dat


def nen_cuu(pt, loi_day, phut, hong=0, khi_loi=False):
    """→ ly do ('' = chua). hong: so lan cuu hong lien tiep."""
    if hong: return "thử lại" if pt >= IT and phut >= (10 if hong < 3 else 60) - 1 else ""
    if pt >= NHIEU and phut >= CACH and not khi_loi: return f"{pt:.0f}% bị ghi chết"
    if pt >= IT and loi_day and phut >= CACH_GAP: return "lỗi tải dồn"
    return ""


def loi_day(c, nay=None):
    """20 phut qua: >= 5 loi tai va loi tai >= 40% luot."""
    import su_co_dang as sc
    tu = ((nay or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%S")
    ds = [sc.ma_loi(k, e) for k, e in c.execute("select result, error from post_history where source='scheduler' and result in ('success','failed') and posted_at>=?", (tu,))]
    n = ds.count("tai"); return n >= 5 and n >= .4 * len(ds)


def man_hinh():
    """→ (app dang o truoc mat?, giay tu lan cham chuot / phim gan nhat)."""
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    class L(ctypes.Structure): _fields_ = [("n", ctypes.c_uint), ("t", ctypes.c_uint)]
    x = L(ctypes.sizeof(L), 0); u.GetLastInputInfo(ctypes.byref(x)); nghi = ((k.GetTickCount() - x.t) & 0xFFFFFFFF) / 1000
    h = _chay_nhanh("(Get-Process TiktokManager2 -ErrorAction SilentlyContinue | ? { $_.MainWindowHandle -ne 0 } | Select -First 1).MainWindowHandle")
    h = int(h) if h.isdigit() else 0
    u.GetForegroundWindow.restype = ctypes.c_void_p
    return bool(h) and u.GetForegroundWindow() == h, nghi


def _chay_nhanh(lenh):
    return subprocess.run(["powershell", "-NoProfile", "-Command", lenh], capture_output=True, text=True, timeout=30, creationflags=0x08000000).stdout.strip()


def vuong(dang_dung, nghi, cho_phut):
    """True = dang co nguoi dung may, doi luot sau. Doi qua 10 phut (30/12 nguoi dung: tool chay on dinh la uu tien): chi can khong go phim / chuot 5 giay va khong mo app truoc mat."""
    if nghi >= 120: return False
    return dang_dung or cho_phut < DOI_TOI_DA or nghi < 5


def canh(d, luc, ghi_nho=lambda d: None):
    """canh_dang.py goi 5 phut/lan. d: so nho cua canh_dang."""
    che_do = _may().get("tu_cuu_proxy_yt")
    if not che_do: return
    nay = dt.datetime.fromtimestamp(luc)
    if 240 <= nay.hour * 60 + nay.minute <= 288: return   # gio lam moi app
    if d.get("yt_ngay") != nay.date().isoformat(): d.update(yt_ngay=nay.date().isoformat(), yt_so=0)
    tong, chet, bat = p.dem_chet()
    if os.path.exists(DO_DANG): tra_do_dang()
    if not bat or not tong: return
    import db_app
    with closing(db_app.ket_noi()) as c: day = loi_day(c)
    ly = "theo lệnh" if os.path.exists(HEN) and chet else nen_cuu(100 * chet / tong, day, (luc - d.get("yt_luc", 0)) / 60, d.get("yt_hong", 0), che_do == "khi_loi")
    if not ly: d.pop("yt_cho", None); print(f"proxy YouTube chết {chet}/{tong}, chưa cần cứu (hôm nay đã cứu {d['yt_so']} lần)"); return
    d.setdefault("yt_cho", luc)
    if vuong(*man_hinh(), (luc - d["yt_cho"]) / 60): print("proxy YouTube cần cứu nhưng đang có người dùng app, đợi lượt sau"); return
    d.pop("yt_cho"); d["yt_so"] += 1; d["yt_luc"] = luc; ghi_nho(d)
    if os.path.exists(HEN): os.remove(HEN)
    import cum, loi_bao, thong_bao as tb
    may = cum.may_nay()["ma_may"]
    if cuu(ly): d["yt_hong"] = 0; tb.quen("cuu_proxy_" + may); return
    d["yt_so"] -= 1; d["yt_hong"] = d.get("yt_hong", 0) + 1
    if d["yt_hong"] >= 2 and not tb.dem_khuya(): tb.bao("cuu_proxy_" + may, *loi_bao.cuu_proxy_hong(may, *p.dem_chet()[1::-1]), nghi_gio=6, nhan="may_" + may)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    t, c, b = p.dem_chet(); print(f"Proxy YouTube: {c}/{t} bị app ghi chết, {'bật' if b else 'tắt'}; màn hình (app ở trước, giây nghỉ): {man_hinh()}")
    if "--hen" in sys.argv: open(HEN, "w").close(); print("đã hẹn, lượt canh kế tiếp cứu ngay")
    if "--that" in sys.argv: sys.exit(0 if cuu("chạy tay") else 1)
