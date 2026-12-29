"""23/12 (nguoi dung duyet): BO cac dai proxy YouTube hong khoi danh sach trong app, hoac tra lai ban truoc.
    py -X utf8 scripts/bo_dai_proxy_yt.py 163.61.70 [14.251.82 ...]          # THU: dem se bo bao nhieu
    py -X utf8 scripts/bo_dai_proxy_yt.py 163.61.70 [14.251.82 ...] --that   # lam that
    py -X utf8 scripts/bo_dai_proxy_yt.py --tra-lai --that                   # dan lai dung danh sach truoc khi bo
Chon dai bang so that: scripts/ti_le_proxy_yt.py. Chay trong phien man hinh, KHONG qua SSH. CHI chay tay khi nguoi dung gat.
Ghi xong doi chieu DB tung dong; sai → tu dan lai ban cu. Khong in tai khoan/mat khau."""
import datetime as dt, os, re, subprocess, sys, tempfile, time
import proxy_yt as h
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAO_LUU_NGOAI = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "tiktokmanager", "proxy_yt_backup")
GOC = os.path.join(SAO_LUU_NGOAI, "truoc_khi_bo_dai.txt")

PS_DAT = r"""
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
  $o = $null
  for ($i = 0; $i -lt 20 -and -not $o; $i++) { Start-Sleep -Milliseconds 500; $o = $w.FindFirst($CD, (Loc $A::ClassNameProperty "ui-textarea ytp-ta")) }
  if (-not $o) { "LOI: khong thay o danh sach"; exit 4 }
  $v = [IO.File]::ReadAllText($tep, [Text.Encoding]::UTF8)
  $o.SetFocus(); $o.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($v); Start-Sleep -Seconds 1
  $w.FindFirst($CD, (Loc $A::NameProperty "Proxy YouTube")).SetFocus(); Start-Sleep -Seconds 4
  "DA DAT"
} finally {
  if ($cu -and $cu -ne "Proxy YouTube") { $b = $w.FindFirst($CD, (Loc $A::NameProperty $cu)); if ($b) { Bam $b } }
  if ($nho) { [void][P.W]::ShowWindowAsync($h, 7) }
}
"""


def ghi_log(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"
    print(d)
    with open(os.path.join(DA, "data", "canh_app", "log.txt"), "a", encoding="utf-8") as f: f.write(d + "\n")


def dat(ds):
    """Dat danh sach trong app = ds; True khi DB khop tung dong."""
    with tempfile.TemporaryDirectory(prefix="bo_dai_yt_") as tam:
        tep, ps1 = os.path.join(tam, "ds.txt"), os.path.join(tam, "dat.ps1")
        with open(tep, "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(ds))
        with open(ps1, "w", encoding="utf-8-sig") as f: f.write("$tep = '" + tep.replace("'", "''") + "'\n" + PS_DAT)
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120, creationflags=0x08000000)
    for _ in range(10):
        if [x.strip() for x in h._dong(h.doc_cau_hinh()[0])] == [x.strip() for x in ds]: return True, ""
        time.sleep(1)
    chu = " ".join(l for l in (r.stdout or "").splitlines() if l.startswith(("LOI", "DA DAT")))
    return False, chu or "app khong phan hoi"


def main():
    a = sys.argv[1:]; that = "--that" in a; dai = [x for x in a if re.fullmatch(r"\d+\.\d+\.\d+", x)]
    nay = h._dong(h.doc_cau_hinh()[0])
    if "--tra-lai" in a: moi = h._dong(open(GOC, encoding="utf-8").read())
    elif dai: moi = [x for x in nay if not any(re.search(r"(?<![\d.])" + re.escape(d) + r"\.\d+", x) for d in dai)]
    else: sys.exit(__doc__)
    print(f"đang có {len(nay)} proxy → còn {len(moi)}")
    if not that: print("THỬ — thêm --that"); return
    if len(moi) == len(nay): print("Không có gì để đổi"); return
    if len(moi) < 20: sys.exit("DỪNG: còn dưới 20 proxy, không an toàn")
    if "--tra-lai" not in a:
        os.makedirs(SAO_LUU_NGOAI, exist_ok=True)
        with open(GOC, "w", encoding="utf-8") as f: f.write("\n".join(nay))
    ok, loi = dat(moi)
    if not ok:
        ve, _ = dat(nay)
        ghi_log(f"🔴 Bỏ dải proxy YouTube KHÔNG xong ({loi}); " + ("đã trả lại danh sách cũ" if ve else "CHƯA trả lại được, bản cũ ở " + GOC)); sys.exit(1)
    ghi_log(f"🟢 Danh sách proxy YouTube {len(nay)} → {len(moi)}" + (f" (bỏ dải {', '.join(dai)})" if dai else " (trả lại bản cũ)"))


if __name__ == "__main__": main()
