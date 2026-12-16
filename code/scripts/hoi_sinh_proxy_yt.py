"""HOI SINH PROXY YOUTUBE (05/12, nguoi dung: "proxy ytb rat phien, bao die du khong die, co cach nao xu ly khong").

App danh dau proxy YouTube 'chet' (thuc ra song) roi KHONG tu thu lai → tai video bang IP may → YouTube chan
→ hang loat loi "Khong the tai video" (dem 04→05/12: 2 dot, ~124 bai).

09/12 (nguoi dung chi cach): app NHO VINH VIEN proxy chet, bam 'Kiem tra' KHONG thu lai cai da chet (dong huong dan
tren trang app noi vay) → chi bam 'Kiem tra' thi het tac dung (07–09/12 het 8 luot/ngay, co luc 60/60 chet).
Cach dung: CHEP danh sach cu → BO cac dong chet → DAN LAI du danh sach → bam 'Kiem tra'. Da thu 09/12 14:29: 1 chet → 0,
danh sach van du 60.

Script lam dung thao tac do bang UI Automation cua Windows (khong chuot/ban phim, khong clipboard):
  1. sao luu danh sach (DB config ytextract_proxy_list) ra data/canh_app/proxy_yt_sao_luu_<ngay_gio>.txt
  2. mo trang 'Proxy YouTube', dat o danh sach = danh sach BO dong chet → doi app luu (DB con N - so chet dong)
  3. dat lai o danh sach = DU danh sach cu → doi app luu (DB du N dong; khong du → dat lai lan nua, van hong → 🔴)
  4. bam 'Kiem tra', doi 40 giay, dem lai so chet, quay lai trang cu

    py -X utf8 scripts/hoi_sinh_proxy_yt.py            # THU: chi in so proxy bi ghi chet
    py -X utf8 scripts/hoi_sinh_proxy_yt.py --that     # lam that neu >= 30% bi ghi chet (toi da 24 lan/ngay)
    py -X utf8 scripts/hoi_sinh_proxy_yt.py --that --ep   # lam that bat ke so chet (thu tay)

canh_app.py (moi gio) tu goi --that --ep khi thay proxy bi ghi chet. Log: data/canh_app/log.txt.
Ban cu (chi bam Kiem tra): data/sao_luu_code/hoi_sinh_proxy_yt_0912.py
"""
import json, os, subprocess, sys, tempfile, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "canh_app"); os.makedirs(OUT, exist_ok=True)
SAO_LUU_NGOAI = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "tiktokmanager", "proxy_yt_backup")
os.makedirs(SAO_LUU_NGOAI, exist_ok=True)
DEM = os.path.join(OUT, f"hoi_sinh_yt_{dt.datetime.now():%d%m}.json")
TOI_DA = 24   # 09/12: cach moi khong hai gi, canh_app goi toi da 1 lan/gio
NGUONG_PT = 30

# Ten nut tieng Viet ghep bang ma ky tu de khoi loi bang ma PowerShell 5.1.
PS_DAU = r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -MemberDefinition '[DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr hWnd, int nCmdShow);' -Name Win32SW -Namespace P
$A=[System.Windows.Automation.AutomationElement]; $T=[System.Windows.Automation.TreeScope]
$IP=[System.Windows.Automation.InvokePattern]::Pattern; $VP=[System.Windows.Automation.ValuePattern]::Pattern
$p = Get-Process TiktokManager2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { "LOI: khong thay cua so app"; exit 2 }
[void][P.Win32SW]::ShowWindowAsync($p.MainWindowHandle, 9)
Start-Sleep -Milliseconds 300
$w = $A::FromHandle($p.MainWindowHandle)
function Tim($ten) { $w.FindFirst($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, $ten))) }
function TrangCu { $c=$null; foreach ($e in $w.FindAll($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::ClassNameProperty, "sb-item active")))) { $c = $e.Current.Name }; $c }
function MoTrang { $m = Tim "Proxy YouTube"; if (-not $m) { "LOI: khong thay menu Proxy YouTube"; exit 3 }; $m.GetCurrentPattern($IP).Invoke(); Start-Sleep -Seconds 3 }
"""
# mo trang + dat o danh sach theo tep (UTF-8), roi chuyen focus ra ngoai cho app luu.
# Chu y: bien PowerShell KHONG phan biet hoa thuong ($o, khong dung $t vi trung $T = TreeScope — loi 09/12)
PS_DAT = PS_DAU + r"""
param_tep_placeholder
$cu = TrangCu
if ($cu -ne "Proxy YouTube") { MoTrang }
$o = $w.FindFirst($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::ClassNameProperty, "ui-textarea ytp-ta")))
if (-not $o) { "LOI: khong thay o danh sach proxy"; exit 4 }
$v = [IO.File]::ReadAllText($tep, [Text.Encoding]::UTF8)
$o.SetFocus(); $o.GetCurrentPattern($VP).SetValue($v); Start-Sleep -Seconds 1
(Tim "Proxy YouTube").SetFocus(); Start-Sleep -Seconds 3
"OK: o danh sach dai " + $o.GetCurrentPattern($VP).Current.Value.Length + " ky tu"
"""
PS_KIEM = PS_DAU + r"""
param_cu_placeholder
if ((TrangCu) -ne "Proxy YouTube") { MoTrang }
$kt = "Ki" + [char]0x1EC3 + "m tra"
$nut = $null
foreach ($e in $w.FindAll($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, $kt)))) {
  if ($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button) { $nut = $e } }
if ($nut) { $nut.GetCurrentPattern($IP).Invoke(); "OK: da bam Kiem tra" } else { "CANH BAO: khong thay nut Kiem tra" }
Start-Sleep -Seconds 40
if ($cu -and $cu -ne "Proxy YouTube") { $b = Tim $cu; if ($b) { $b.GetCurrentPattern($IP).Invoke(); "OK: quay lai trang $cu" } }
"""


def doc_cau_hinh():
    c = db_app.ket_noi()
    cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
    ds_chu = cf.get("ytextract_proxy_list") or ""
    try: chet = set(json.loads(cf.get("ytextract_proxy_dead") or "[]"))
    except ValueError: chet = set()
    return ds_chu, chet, cf.get("ytextract_proxy_enabled") == "1"


def _dong(ds_chu): return [x for x in ds_chu.splitlines() if x.strip()]
def _la_chet(dong, chet): return dong.split("@")[-1].strip() in chet


def dem_chet():
    ds_chu, chet, bat = doc_cau_hinh()
    ds = _dong(ds_chu)
    return len(ds), len([x for x in ds if _la_chet(x, chet)]), bat


def ghi_log(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"
    print(d)
    with open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8") as f: f.write(d + "\n")


def _ps(chu: str) -> str:
    f = os.path.join(tempfile.gettempdir(), "hoi_sinh_proxy_yt.ps1")
    open(f, "w", encoding="utf-8-sig").write(chu)
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                       creationflags=0x08000000)
    return (r.stdout + r.stderr).strip().replace("\n", " · ")


def _ps_str(s: str) -> str: return "'" + s.replace("'", "''") + "'"


def dat_danh_sach(chu: str) -> str:
    """Dat o danh sach proxy trong app = chu (qua tep tam), app tu luu vao DB."""
    tep = os.path.join(tempfile.gettempdir(), "hoi_sinh_proxy_yt_ds.txt")
    open(tep, "w", encoding="utf-8").write(chu)
    try:
        return _ps(PS_DAT.replace("param_tep_placeholder", f"$tep = {_ps_str(tep)}"))
    finally:
        try: os.remove(tep)   # tep co mat khau proxy: xoa ngay
        except OSError: pass


def lam_moi(cu_trang: str = "") -> str:
    """Chep → bo dong chet → dan lai du → Kiem tra. Tra ve chuoi ket qua de ghi log."""
    ds_chu, chet, _ = doc_cau_hinh()
    ds = _dong(ds_chu)
    song = [x for x in ds if not _la_chet(x, chet)]
    sl = os.path.join(SAO_LUU_NGOAI, f"proxy_yt_sao_luu_{dt.datetime.now():%d%m_%H%M}.txt")
    with open(sl, "w", encoding="utf-8") as fp: fp.write(ds_chu)
    for cu in sorted(f for f in os.listdir(SAO_LUU_NGOAI) if f.startswith("proxy_yt_sao_luu_"))[:-2]:   # giu toi da 2 ban ngoai repo
        try: os.remove(os.path.join(SAO_LUU_NGOAI, cu))
        except OSError: pass
    # don ban cu trong repo (neu con) de khong chua mat khau proxy trong thu muc du an
    for cu in [f for f in os.listdir(OUT) if f.startswith("proxy_yt_sao_luu_")]:
        try: os.remove(os.path.join(OUT, cu))
        except OSError: pass
    kq = []
    if len(song) < len(ds):
        kq.append("bo die: " + dat_danh_sach("\n".join(song)))
        time.sleep(2)
        if len(_dong(doc_cau_hinh()[0])) != len(song): kq.append("CANH BAO: app chua luu ban bo die")
    for lan in (1, 2):   # dan lai du; app chua luu du thi dat lai 1 lan nua
        kq.append("dan lai: " + dat_danh_sach(ds_chu))
        time.sleep(2)
        if len(_dong(doc_cau_hinh()[0])) == len(ds): break
    else:
        return "🔴 DAN LAI KHONG DU — sao luu o " + sl + " · " + " · ".join(kq)
    kq.append(_ps(PS_KIEM.replace("param_cu_placeholder", f"$cu = {_ps_str(cu_trang)}")))
    return " · ".join(kq)


def chay(that: bool, ep: bool = False) -> bool:
    tong, chet, bat = dem_chet()
    if not bat or not tong: print("Proxy YouTube đang tắt/trống — bỏ qua"); return False
    print(f"Proxy YouTube: {chet}/{tong} bị app ghi 'chết'")
    if not ep and chet * 100 < tong * NGUONG_PT: return False
    if not that: print("THỬ — thêm --that để tự làm: bỏ dòng chết → dán lại → 'Kiểm tra'"); return False
    dem = json.load(open(DEM, encoding="utf-8")) if os.path.exists(DEM) else {"lan": 0}
    if dem["lan"] >= TOI_DA:
        ghi_log(f"🔴 Proxy YouTube {chet}/{tong} 'chết' nhưng đã tự hồi sinh {TOI_DA} lần hôm nay — cần xem tay"); return False
    dem["lan"] += 1; json.dump(dem, open(DEM, "w", encoding="utf-8"))
    cu = _ps(PS_DAU + "\nTrangCu").strip()
    kq = lam_moi(cu if cu and not cu.startswith("LOI") else "")
    # 16/12: toi da 12x15s (3 phut), thoat som khi so chet < nguong hoac dung yen 2 lan lien
    tong_sau, chet_sau, _ = dem_chet(); yen = 0
    for _ in range(12):
        time.sleep(15)
        t2, c2, _ = dem_chet()
        if t2 == tong and c2 * 100 < t2 * NGUONG_PT:
            tong_sau, chet_sau = t2, c2; break
        yen = yen + 1 if (t2, c2) == (tong_sau, chet_sau) else 0
        tong_sau, chet_sau = t2, c2
        if yen >= 2: break
    ghi_log(f"{'🟢' if chet_sau * 100 < tong_sau * NGUONG_PT and tong_sau == tong else '🔴'} Tự hồi sinh proxy YouTube "
            f"(bỏ chết → dán lại → Kiểm tra, lần {dem['lan']} hôm nay): chết {chet} → {chet_sau}/{tong_sau} [{kq}]")
    return chet_sau < chet and tong_sau == tong


if __name__ == "__main__":
    chay("--that" in sys.argv, "--ep" in sys.argv)
