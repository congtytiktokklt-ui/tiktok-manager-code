"""HOI SINH PROXY YOUTUBE (05/12, nguoi dung: "proxy ytb rat phien, bao die du khong die, co cach nao xu ly khong").

App danh dau proxy YouTube 'chet' (thuc ra song) roi KHONG tu thu lai → tai video bang IP may → YouTube chan
→ hang loat loi "Khong the tai video" (dem 04→05/12: 2 dot, ~124 bai). Tu app v3.4.20: mo trang 'Proxy YouTube'
+ bam 'Kiem tra' la hoi sinh het (khong can cat/dan nua — da thu 05/12 07:5x: 29 chet → 0).

Script nay lam DUNG thao tac do bang UI Automation cua Windows (khong dung chuot/ban phim, khong dung clipboard,
khong sua danh sach proxy): bam menu 'Proxy YouTube' → bam 'Kiem tra' → doi DB het 'chet' → quay lai trang cu.

    py -X utf8 scripts/hoi_sinh_proxy_yt.py            # THU: chi in so proxy bi ghi chet
    py -X utf8 scripts/hoi_sinh_proxy_yt.py --that     # lam that neu >= 30% bi ghi chet (toi da 8 lan/ngay)
    py -X utf8 scripts/hoi_sinh_proxy_yt.py --that --ep   # lam that bat ke so chet (thu tay)

canh_app.py (moi gio) tu goi --that khi thay proxy bi ghi chet. Log: data/canh_app/log.txt.
"""
import json, os, subprocess, sys, tempfile, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "canh_app"); os.makedirs(OUT, exist_ok=True)
DEM = os.path.join(OUT, f"hoi_sinh_yt_{dt.datetime.now():%d%m}.json")
TOI_DA = 8
NGUONG_PT = 30

# Bam bang UIA. Ten nut tieng Viet ghep bang ma ky tu de khoi loi bang ma PowerShell 5.1.
PS = r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A=[System.Windows.Automation.AutomationElement]; $T=[System.Windows.Automation.TreeScope]
$IP=[System.Windows.Automation.InvokePattern]::Pattern
$p = Get-Process TiktokManager2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { "LOI: khong thay cua so app"; exit 2 }
$w = $A::FromHandle($p.MainWindowHandle)
function Tim($ten) { $w.FindFirst($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, $ten))) }
# trang dang mo (de quay lai)
$cu = $null
foreach ($e in $w.FindAll($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::ClassNameProperty, "sb-item active")))) { $cu = $e.Current.Name }
$m = Tim "Proxy YouTube"
if (-not $m) { "LOI: khong thay menu Proxy YouTube"; exit 3 }
$m.GetCurrentPattern($IP).Invoke(); Start-Sleep -Seconds 3
$kt = "Ki" + [char]0x1EC3 + "m tra"
$nut = $null
foreach ($e in $w.FindAll($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, $kt)))) {
  if ($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button) { $nut = $e } }
if ($nut) { $nut.GetCurrentPattern($IP).Invoke(); "OK: da bam Kiem tra" } else { "CANH BAO: khong thay nut Kiem tra (chi mo trang)" }
Start-Sleep -Seconds 25
if ($cu -and $cu -ne "Proxy YouTube") { $b = Tim $cu; if ($b) { $b.GetCurrentPattern($IP).Invoke(); "OK: quay lai trang cu" } }
"""


def dem_chet():
    c = db_app.ket_noi()
    cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
    ds = [x.strip() for x in (cf.get("ytextract_proxy_list") or "").splitlines() if x.strip()]
    try: chet = set(json.loads(cf.get("ytextract_proxy_dead") or "[]"))
    except ValueError: chet = set()
    return len(ds), len([x for x in ds if x.split("@")[-1] in chet]), cf.get("ytextract_proxy_enabled") == "1"


def ghi_log(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"
    print(d)
    with open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8") as f: f.write(d + "\n")


def bam_kiem_tra() -> str:
    f = os.path.join(tempfile.gettempdir(), "hoi_sinh_proxy_yt.ps1")
    open(f, "w", encoding="utf-8-sig").write(PS)
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                       creationflags=0x08000000)
    return (r.stdout + r.stderr).strip().replace("\n", " · ")


def chay(that: bool, ep: bool = False) -> bool:
    tong, chet, bat = dem_chet()
    if not bat or not tong: print("Proxy YouTube đang tắt/trống — bỏ qua"); return False
    print(f"Proxy YouTube: {chet}/{tong} bị app ghi 'chết'")
    if not ep and chet * 100 < tong * NGUONG_PT: return False
    if not that: print("THỬ — thêm --that để tự bấm 'Kiểm tra' trong app"); return False
    dem = json.load(open(DEM, encoding="utf-8")) if os.path.exists(DEM) else {"lan": 0}
    if dem["lan"] >= TOI_DA:
        ghi_log(f"🔴 Proxy YouTube {chet}/{tong} 'chết' nhưng đã tự hồi sinh {TOI_DA} lần hôm nay — cần xem tay"); return False
    dem["lan"] += 1; json.dump(dem, open(DEM, "w", encoding="utf-8"))
    kq = bam_kiem_tra()
    time.sleep(3)
    _, chet_sau, _ = dem_chet()
    ghi_log(f"{'🟢' if chet_sau * 100 < tong * NGUONG_PT else '🔴'} Tự hồi sinh proxy YouTube (lần {dem['lan']} hôm nay): "
            f"chết {chet} → {chet_sau}/{tong} [{kq}]")
    return chet_sau < chet


if __name__ == "__main__":
    chay("--that" in sys.argv, "--ep" in sys.argv)
