"""HOI SINH PROXY YOUTUBE — viet lai 22/12 (nguoi dung: "kiem tra ki va viet lai script day di").

App gap 1 lan HTTP 407/400 la ghi proxy 'chet' va nho mai (thuc te 22/12: thu 400 luot qua 100 proxy, 0 loi) → can dan
proxy → tai bang IP may → YouTube chan → loi tai hang loat (22/12 14:00-14:40 M1 ~75 luot loi).

Do tung buoc 22/12 15:00 tren M1: 'bo dong chet → dan lai' KHONG doi gi (20 → 20 chet), chi nut 'Kiem tra' go duoc
(20 → 0 sau ~6 giay). Nen ban nay CHI bam 'Kiem tra', KHONG sua o danh sach (het nguy co mat proxy giua chung).
27/12 cach cua nguoi dung (da duyet, 94/94 song): chep danh sach → bam 'Bo N proxy chet' → dan lai → 'Kiem tra'. Nut do CHI hien khi Kiem tra
xong van con cai chet. Tu sua o chu (khong bam nut do) thi dau chet VAN con. → bam Kiem tra truoc, con sot >= 5% thi xoa_dan().
Khong mat proxy: ghi truoc danh sach vao TEP_DO_DANG, dan xong doi chieu DB tung dong, thieu thi tra lai; dut giua chung thi luot sau tra lai.
Khong go duoc nhom 'dang nghi 30 phut' (YouTube chan that) — nhom do phai cho hoac them proxy.

    py -X utf8 scripts/hoi_sinh_proxy_yt.py               # THU: chi in so
    py -X utf8 scripts/hoi_sinh_proxy_yt.py --that        # bam neu >= 10% bi ghi chet (23/12: task goi qua canh_dang.py — chuoi loi thi bam ngay, tran 12 lan/ngay)
    py -X utf8 scripts/hoi_sinh_proxy_yt.py --that --ep   # bam bat ke so chet (nut tren web)

Phai chay trong phien man hinh cua may (task Windows / web), KHONG chay qua SSH (khong thay cua so app).
Log: data/canh_app/log.txt. Ban cu: data/sao_luu/sua_2212/hoi_sinh_proxy_yt_truoc_1510.py
"""
import json, os, subprocess, sys, tempfile, time
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "canh_app"); os.makedirs(OUT, exist_ok=True)
SAO_LUU_NGOAI = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "tiktokmanager", "proxy_yt_backup")
KHOA = os.path.join(OUT, "hoi_sinh_yt.lock")
TEP_BAM = os.path.join(OUT, "bam_proxy_yt.luc")   # moc lan bam gan nhat (canh_dang.py doc)
NGUONG_PT = 10      # >= 10% bi ghi chet thi bam
NGUONG_XOA = 5      # bam Kiem tra xong con >= 5% chet thi xoa cai chet + dan lai
SO_LAN = 3          # con >= nguong thi bam lai
NGHI_GIAY = 45      # nghi giua 2 lan bam
CHO_GIAY = 45       # cho app ghi ket qua toi da moi lan
HONG = False        # 22/12: bam roi van con nhieu proxy chet → ma thoat 1, web bao do (truoc hong van xanh)
HUT = False         # 27/12: ca luot KHONG bam duoc lan nao (khong thay cua so app...) → canh_dang tra lai luot, khong tru vao tran 12
KHOA_CU_GIAY = 1200  # khoa cu hon 20 phut = phien truoc chet giua chung (1 luot co xoa + dan lai toi da ~12 phut)

# Mo trang → bam nut → doi tep co hieu (python thay ket qua trong DB thi tao) → tra lai trang cu + thu nho nhu cu.
# Lam tron trong 1 tien trinh: ten trang tieng Viet khong di qua stdout nen khong hong dau (loi ban cu).
PS_BAM = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -Name W -Namespace P -MemberDefinition '[DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h, int n); [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);'
$A=[System.Windows.Automation.AutomationElement]; $CD=[System.Windows.Automation.TreeScope]::Descendants
$IP=[System.Windows.Automation.InvokePattern]::Pattern
$p = Get-Process TiktokManager2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { "LOI: khong thay cua so app"; exit 2 }
$h = $p.MainWindowHandle; $nho = [P.W]::IsIconic($h)
if ($nho) { [void][P.W]::ShowWindowAsync($h, 4); Start-Sleep -Milliseconds 800 }
$w = $A::FromHandle($h)
# Trang dang mo (ten muc menu dang sang)
function TrangNay() { foreach ($e in $w.FindAll($CD, (Loc $A::ClassNameProperty "sb-item active"))) { return $e.Current.Name } }
function Loc($thuoc, $gia) { New-Object System.Windows.Automation.PropertyCondition($thuoc, $gia) }
function Bam($e) { $e.GetCurrentPattern($IP).Invoke() }
$cu = TrangNay
try {
  if ($cu -ne "Proxy YouTube") {
    # 22/12 21:46-22:01: tim 1 lan khong thay la bo → 4 luot lien khong bam duoc. Gio thu lai toi 20 giay.
    $m = $null
    for ($i = 0; $i -lt 20 -and -not $m; $i++) {
      if ($i) { Start-Sleep -Seconds 1; $w = $A::FromHandle($h) }
      $m = $w.FindFirst($CD, (Loc $A::NameProperty "Proxy YouTube"))
    }
    if (-not $m) { "LOI: khong thay menu Proxy YouTube (cua so co $($w.FindAll($CD, [System.Windows.Automation.Condition]::TrueCondition).Count) phan tu, thu nho=$nho)"; exit 3 }
    if (-not $cu) { $cu = TrangNay }
    Bam $m
    # Trang Profiles cung co nut 'Kiem tra': phai doi chuyen trang xong moi tim nut, khong thi bam nham.
    for ($i = 0; $i -lt 40 -and (TrangNay) -ne "Proxy YouTube"; $i++) { Start-Sleep -Milliseconds 250 }
    if ((TrangNay) -ne "Proxy YouTube") { "LOI: khong chuyen duoc sang trang Proxy YouTube"; exit 5 }
  }
  $ten = "Ki" + [char]0x1EC3 + "m tra"; $nut = $null
  for ($i = 0; $i -lt 20 -and -not $nut; $i++) {
    Start-Sleep -Milliseconds 500
    foreach ($e in $w.FindAll($CD, (Loc $A::NameProperty $ten))) {
      if ($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button -and $e.Current.IsEnabled -and $e.Current.ClassName -like "*ui-btn-primary*") { $nut = $e } }
  }
  if (-not $nut) { "LOI: khong thay nut Kiem tra"; exit 4 }
  Bam $nut; "DA BAM"
  $het = (Get-Date).AddSeconds(__CHO__)
  while ((Get-Date) -lt $het -and -not (Test-Path -LiteralPath $co)) { Start-Sleep -Milliseconds 500 }
} finally {
  if ($cu -and $cu -ne "Proxy YouTube") { $b = $w.FindFirst($CD, (Loc $A::NameProperty $cu)); if ($b) { Bam $b } }
  if ($nho) { [void][P.W]::ShowWindowAsync($h, 7) }
}
"""


TEP_TAM_DUNG = os.path.join(OUT, "tam_dung_bam.txt")   # ngay cuoi con tam dung TU bam (rieng tung may; nut tren web van bam duoc)


def tam_dung(nay=None) -> bool:
    try:
        with open(TEP_TAM_DUNG, encoding="utf-8") as f: den = dt.date.fromisoformat(f.read().strip())
    except (OSError, ValueError): return False
    return (nay or dt.date.today()) <= den


def doc_cau_hinh():
    c = db_app.ket_noi()
    try: cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
    finally: c.close()
    try: chet = {str(x) for x in json.loads(cf.get("ytextract_proxy_dead") or "[]")}
    except ValueError: chet = set()
    return cf.get("ytextract_proxy_list") or "", chet, cf.get("ytextract_proxy_enabled") == "1"


def _dong(ds_chu): return [x for x in ds_chu.splitlines() if x.strip()]
def _la_chet(dong, chet): return dong.split("@")[-1].strip() in chet


def dem_chet():
    ds_chu, chet, bat = doc_cau_hinh()
    ds = _dong(ds_chu)
    return len(ds), sum(_la_chet(x, chet) for x in ds), bat


def ghi_log(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"
    print(d)
    with open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8") as f: f.write(d + "\n")


def _url(dong):
    dong = dong.strip()
    if "://" in dong: return dong
    if "@" in dong: return "http://" + dong
    p = dong.split(":", 3)
    return f"http://{p[2]}:{p[3]}@{p[0]}:{p[1]}" if len(p) == 4 else "http://" + dong


def thu_song(dong) -> bool:
    """Ket noi that qua proxy toi YouTube (nhe). Song = ket noi duoc, KHONG noi YouTube co chan hay khong."""
    import urllib.request
    try:
        o = urllib.request.build_opener(urllib.request.ProxyHandler({"http": _url(dong), "https": _url(dong)}))
        return o.open("https://www.youtube.com/generate_204", timeout=12).status == 204
    except Exception: return False


def sao_luu(ds_chu):
    """Giu 2 ban danh sach moi nhat ngoai repo, chi ghi khi danh sach doi."""
    os.makedirs(SAO_LUU_NGOAI, exist_ok=True)
    cu = sorted((os.path.join(SAO_LUU_NGOAI, f) for f in os.listdir(SAO_LUU_NGOAI) if f.startswith("proxy_yt_sao_luu_")), key=os.path.getmtime)
    if cu and _dong(open(cu[-1], encoding="utf-8").read()) == _dong(ds_chu): return
    with open(os.path.join(SAO_LUU_NGOAI, f"proxy_yt_sao_luu_{dt.datetime.now():%d%m_%H%M}.txt"), "w", encoding="utf-8") as f: f.write(ds_chu)
    for x in cu[:-1]:
        try: os.remove(x)
        except OSError: pass


def bam_kiem_tra() -> str:
    """Bam 'Kiem tra', cho app ghi ket qua vao DB. Tra ve '' neu bam duoc, khong thi cau loi."""
    truoc = doc_cau_hinh()[1]
    with tempfile.TemporaryDirectory(prefix="hoi_sinh_yt_") as tam:
        co, ps1, ra = (os.path.join(tam, x) for x in ("xong.co", "bam.ps1", "ra.txt"))
        with open(ps1, "w", encoding="utf-8-sig") as f:
            f.write("$co = '" + co.replace("'", "''") + "'\n" + PS_BAM.replace("__CHO__", str(CHO_GIAY)))
        with open(ra, "wb") as fr:
            tt = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1],
                                  stdout=fr, stderr=subprocess.STDOUT, creationflags=0x08000000)
            het, yen, cuoi = time.time() + CHO_GIAY + 40, 0, truoc
            while tt.poll() is None and time.time() < het:
                time.sleep(2)
                nay = doc_cau_hinh()[1]
                yen = yen + 1 if nay == cuoi and nay != truoc else 0
                cuoi = nay
                if yen >= 2: open(co, "w").close()   # DB da doi va dung yen → cho quay lai trang cu
            try: tt.wait(15)
            except subprocess.TimeoutExpired: tt.kill(); tt.wait()
        chu = open(ra, encoding="utf-8", errors="replace").read().strip()
    return "" if "DA BAM" in chu else (chu.replace("\n", " · ")[:200] or "cửa sổ app không phản hồi")


TEP_DO_DANG = os.path.join(SAO_LUU_NGOAI, "dang_xoa_dan.txt")   # co tep nay = lan xoa + dan truoc bi dut giua chung

PS_XOA_DAN = PS_BAM.split('  $ten = "Ki"')[0] + r"""
  $BT=[System.Windows.Automation.ControlType]::Button; $VP=[System.Windows.Automation.ValuePattern]::Pattern
  $ten = "Ki" + [char]0x1EC3 + "m tra"; $chet = "ch" + [char]0x1EBF + "t"; $xoa = " proxy "
  function Cac($loc) { foreach ($e in $w.FindAll($CD, (Loc $A::ControlTypeProperty $BT))) { if (& $loc $e.Current) { return $e } } }
  function NutKiem() { Cac { param($x) $x.Name -eq $ten -and $x.IsEnabled -and $x.ClassName -like "*ui-btn-primary*" } }
  function NutXoa() { Cac { param($x) $x.Name -like "*$xoa*$chet" -and $x.IsEnabled -and $x.ClassName -like "*ui-btn-danger-outline*" } }
  function O() { $w.FindFirst($CD, (Loc $A::ClassNameProperty "ui-textarea ytp-ta")) }
  function Dem() { @((O).GetCurrentPattern($VP).Current.Value -split "`r?`n" | Where-Object { $_.Trim() }).Count }
  function Kiem() {
    $n = $null; for ($i = 0; $i -lt 20 -and -not $n; $i++) { $n = NutKiem; if (-not $n) { Start-Sleep -Milliseconds 500 } }
    if (-not $n) { return $false }
    Bam $n; Start-Sleep -Milliseconds 1200
    for ($i = 0; $i -lt 90; $i++) { if (NutKiem) { return $true }; Start-Sleep -Milliseconds 500 }
    return $false
  }
  for ($i = 0; $i -lt 20 -and -not (O); $i++) { Start-Sleep -Milliseconds 500 }
  if (-not (O)) { "LOI: khong thay o danh sach"; exit 4 }
  $v = [IO.File]::ReadAllText($tep, [Text.Encoding]::UTF8); $tong = @($v -split "`n" | Where-Object { $_.Trim() }).Count
  if ((Dem) -ne $tong) { "LOI: o danh sach co $(Dem) dong, khac DB $tong"; exit 5 }
  $x = NutXoa
  if (-not $x) { if (-not (Kiem)) { "LOI: Kiem tra khong xong"; exit 6 }; Start-Sleep -Seconds 1; $x = NutXoa }
  if (-not $x) { "KHONG THAY NUT XOA"; exit 0 }
  Bam $x
  for ($i = 0; $i -lt 20 -and (Dem) -ge $tong; $i++) { Start-Sleep -Milliseconds 500 }
  $con = Dem
  if ($con -ge $tong) { "LOI: bam xoa ma danh sach khong doi"; exit 7 }
  Start-Sleep -Seconds 2
  $o = O; $o.SetFocus(); $o.GetCurrentPattern($VP).SetValue($v); Start-Sleep -Seconds 1
  $w.FindFirst($CD, (Loc $A::NameProperty "Proxy YouTube")).SetFocus(); Start-Sleep -Seconds 3
  "DA DAN $tong → xoa con $con → dan lai $(Dem)"
  if (-not (Kiem)) { "KIEM TRA LAI KHONG XONG" }
  Start-Sleep -Seconds 2
} finally {
  if ($cu -and $cu -ne "Proxy YouTube") { $b = $w.FindFirst($CD, (Loc $A::NameProperty $cu)); if ($b) { Bam $b } }
  if ($nho) { [void][P.W]::ShowWindowAsync($h, 7) }
}
"""


def tra_du(ds) -> bool:
    """Danh sach trong app phai co DU cac dong cua ds; thieu thi dat lai (toi 3 lan)."""
    import bo_dai_proxy_yt as bd
    can = [x.strip() for x in ds]
    for lan in range(4):
        for _ in range(5):
            nay = [x.strip() for x in _dong(doc_cau_hinh()[0])]
            if set(can) <= set(nay): return True
            time.sleep(1)
        if lan < 3: bd.dat(can + [x for x in nay if x not in set(can)])
    return False


def tra_do_dang() -> bool:
    """Lan xoa + dan truoc bi dut (mat dien, tat may) → tra lai cho du. True = khong con do dang."""
    if not os.path.exists(TEP_DO_DANG): return True
    with open(TEP_DO_DANG, encoding="utf-8") as f: ds = _dong(f.read())
    if not tra_du(ds): ghi_log(f"🔴 Danh sách proxy YouTube đang THIẾU so với {len(ds)} cái trước khi xoá + dán, chưa trả lại được. Bản đủ: {TEP_DO_DANG}"); return False
    os.remove(TEP_DO_DANG); return True


def xoa_dan() -> str:
    """Chep → 'Xoa proxy chet' → dan lai → 'Kiem tra'. Tra ve '' neu xong va du proxy, khong thi cau loi."""
    ds = _dong(doc_cau_hinh()[0])
    if not ds: return "danh sách trống"
    os.makedirs(SAO_LUU_NGOAI, exist_ok=True)
    with open(TEP_DO_DANG, "w", encoding="utf-8") as f: f.write("\n".join(ds))
    chu = ""
    try:
        with tempfile.TemporaryDirectory(prefix="xoa_dan_yt_") as tam:
            tep, ps1 = os.path.join(tam, "ds.txt"), os.path.join(tam, "xd.ps1")
            with open(tep, "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(x.strip() for x in ds))
            with open(ps1, "w", encoding="utf-8-sig") as f: f.write("$tep = '" + tep.replace("'", "''") + "'\n" + PS_XOA_DAN)
            r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=240, creationflags=0x08000000)
        chu = " · ".join(l.strip() for l in (r.stdout or "").splitlines() if l.startswith(("LOI", "DA DAN", "KHONG THAY", "KIEM TRA")))
    except (subprocess.TimeoutExpired, OSError) as e: chu = "LOI: " + type(e).__name__
    finally: du = tra_do_dang()
    print("xoá + dán lại:", chu or "app không phản hồi")
    if not du: return "thiếu proxy sau khi dán lại"
    if "KIEM TRA LAI" in chu: return "dán lại xong nhưng Kiểm tra lần 2 chưa xong"   # co loi → chay() bam Kiem tra lai
    return "" if "DA DAN" in chu or "KHONG THAY" in chu else (chu[:200] or "cửa sổ app không phản hồi")


def _giu_khoa() -> bool:
    try:
        if time.time() - os.path.getmtime(KHOA) > KHOA_CU_GIAY: os.remove(KHOA)
    except OSError: pass
    try: os.close(os.open(KHOA, os.O_CREAT | os.O_EXCL)); return True
    except FileExistsError: return False


def chay(that: bool, ep: bool = False) -> bool:
    """True = sau khi lam, so proxy bi ghi chet duoi nguong."""
    global HONG, HUT
    tong, chet, bat = dem_chet()
    if not bat or not tong: print("Proxy YouTube đang tắt/trống — bỏ qua"); return False
    print(f"Proxy YouTube: {chet}/{tong} bị app ghi 'chết'")
    if not ep and chet * 100 < tong * NGUONG_PT: return True
    if not ep and tam_dung(): print("Bỏ qua: đang tạm dừng tự bấm"); return False
    if not that: print("THỬ — thêm --that để bấm 'Kiểm tra' trong app"); return False
    import canh_app
    if canh_app.lam_moi_dang_chay(): print("Bỏ qua: đang trong giờ làm mới app"); return False
    if not _giu_khoa(): print("Bỏ qua: lượt khác đang bấm"); return False
    try:
        sao_luu(doc_cau_hinh()[0])
        open(TEP_BAM, "w").close()
        so = [chet]; loi = ""; bam = 0
        xd = 0
        if not tra_do_dang(): HONG = True; return False
        for lan in range(SO_LAN):
            if loi or xd: time.sleep(NGHI_GIAY)
            if not lan or loi: loi = bam_kiem_tra()
            else: loi = xoa_dan(); xd += not loi
            bam += not loi
            so.append(dem_chet()[1])
            if not loi and so[-1] * 100 < tong * NGUONG_XOA: break
        ds_chu, tap, _ = doc_cau_hinh()
        con = [x for x in _dong(ds_chu) if _la_chet(x, tap)]
        dat = not loi and len(con) * 100 < tong * NGUONG_PT
        HONG = not dat; HUT = not bam
        them = f" · xoá cái chết + dán lại {xd} lần" if xd else ""
        if con and not dat:
            with ThreadPoolExecutor(5) as ex: song = sum(ex.map(thu_song, con))
            them += f" · thử thật {len(con)} cái còn lại: {song} kết nối được, {len(con) - song} hỏng thật"
        ghi_log(f"{'🟢' if dat else '🔴'} Hồi sinh proxy YouTube: chết {' → '.join(map(str, so))}/{tong}{them}" + (f" · LỖI: {loi}" if loi else ""))
        return dat
    finally:
        try: os.remove(KHOA)
        except OSError: pass


if __name__ == "__main__":
    chay("--that" in sys.argv, "--ep" in sys.argv); sys.exit(int(HONG))
