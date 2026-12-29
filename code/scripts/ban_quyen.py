"""APP HET BAN QUYEN (24/12, nguoi dung "sua di"): M1 het han 24/12 → sau mat dien app dung o man "License đã hết hạn",
khong mo API, lich dung im 2 gio, ma tin dien thoai lai bao "app bi treo". 0 luot AI.

canh_dang.py goi canh() 5 phut/lan: API khong mo + nhat ky lan chay nay ghi license expired → bam "Kiểm tra lại" trong app
(KHONG tat app, KHONG bam "Dùng thử") → nhan han moi thi lich tu chay tiep; chua duoc thi bao dien thoai dung ly do.
29/12: app 3.6.1 mat ban quyen GIUA CHUNG thi cong API VAN MO, moi lenh tra "LICENSE_REQUIRED" → M2 dung 18:43–22:07 ma bao nham "treo".
Nay hoi thang app (app_info) thay vi chi xem cong co mo.

    py -X utf8 scripts/ban_quyen.py           # THU: chi xem
    py -X utf8 scripts/ban_quyen.py --that    # dang het han thi bam "Kiểm tra lại"
"""
import base64, json, os, re, socket, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
GOC = os.path.expandvars(r"%APPDATA%\tiktokmanager")
NHAT_KY, ENDPOINT = os.path.join(GOC, "logs", "app.log"), os.path.join(GOC, "mcp-endpoint.json")
DAU_CHAY = "=== App khởi động"
HET = re.compile(r"\[License\].*(expired|hết hạn)", re.I)

# Chi bam khi dang o man ban quyen (co chu "License đã hết hạn"), vi trang khac cua app cung co the co nut cung ten.
BAM = """
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Add-Type 'using System;using System.Runtime.InteropServices;public class CuaSoBQ{[DllImport("user32.dll")]public static extern bool ShowWindow(IntPtr h,int n);[DllImport("user32.dll")]public static extern bool IsIconic(IntPtr h);}'
$p = Get-Process TiktokManager2 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $p) { 'KHONG_CUA_SO'; exit }
$h = $p.MainWindowHandle
if ([CuaSoBQ]::IsIconic($h)) { [void][CuaSoBQ]::ShowWindow($h, 4); Start-Sleep 2 }
$g = [System.Windows.Automation.AutomationElement]::FromHandle($h)
$loai = [System.Windows.Automation.ControlType]::Button
for ($i = 0; $i -lt 4; $i++) {
  $ds = @($g.FindAll('Descendants', [System.Windows.Automation.Condition]::TrueCondition))
  $man = @($ds | Where-Object { $_.Current.Name -like '*License đã hết hạn*' }).Count
  $nut = $ds | Where-Object { $_.Current.Name -eq 'Kiểm tra lại' -and $_.Current.ControlType -eq $loai } | Select-Object -First 1
  if ($man -and $nut) { $nut.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); 'DA_BAM'; exit }
  Start-Sleep 2
}
'KHONG_THAY'
"""


def xet(chu):
    """Nhat ky app → (lan chay nay co bao het ban quyen khong, ma thiet bi)."""
    phien = chu.rsplit(DAU_CHAY, 1)[-1]
    ma = re.findall(r"\[License\] HWID[^:]*:\s*([0-9A-Fa-f]{8,})", phien)
    return bool(HET.search(phien)), ma[-1] if ma else ""


def cong_song():
    """API cua app co mo cong khong (app het ban quyen thi khong mo)."""
    try:
        with open(ENDPOINT, encoding="utf-8") as f: cong = int(json.load(f)["port"])
        with socket.create_connection(("127.0.0.1", cong), timeout=5): return True
    except (OSError, ValueError, KeyError, TypeError): return False


def hoi_app():
    """29/12 → 'ok' (app chay lenh binh thuong) | 'het' (tu choi vi ban quyen) | 'khong_ro' (khong tra loi / loi khac)."""
    try:
        from mcp import rpc
        r = rpc("tools/call", {"name": "app_info", "arguments": {}}, 30)
    except Exception: return "khong_ro"
    chu = json.dumps(r, ensure_ascii=False)
    if "LICENSE_REQUIRED" in chu: return "het"
    if "result" in r and not (r.get("result") or {}).get("isError"): return "ok"
    return "khong_ro"


def doc_nhat_ky():
    try:
        with open(NHAT_KY, "rb") as f:
            f.seek(max(0, os.path.getsize(NHAT_KY) - 200_000)); return f.read().decode("utf-8", "replace")
    except OSError: return ""


def het_han():
    """→ (dang dung vi het ban quyen, ma thiet bi). Cong mo → tin loi app tra loi; cong dong → doc nhat ky lan chay nay.
    Cong mo ma KHONG duoc suy tu nhat ky: app 3.6.1 van ghi 'expired — rejecting' ca luc dang bai binh thuong."""
    if cong_song():
        return (True, xet(doc_nhat_ky())[1]) if hoi_app() == "het" else (False, "")
    return xet(doc_nhat_ky())


def bam_lai():
    """Bam "Kiểm tra lại", cho toi 40 giay → True neu app da nhan han moi (API mo lai)."""
    ma = base64.b64encode(BAM.encode("utf-16-le")).decode()
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", ma], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=90, creationflags=0x08000000)
    except (OSError, subprocess.TimeoutExpired) as loi: print("bản quyền: không bấm được", type(loi).__name__); return False
    if "DA_BAM" not in r.stdout: print("bản quyền: không thấy nút Kiểm tra lại —", r.stdout.strip()[-60:] or r.stderr.strip()[:120]); return False
    for _ in range(8):
        time.sleep(5)
        if cong_song() and hoi_app() == "ok": return True
    return False


def canh(d, may, tb, luc):
    """→ True khi app dang dung vi het ban quyen (canh_dang khong bao them tin 'ngung dang' sai ly do)."""
    import loi_bao
    ma = "het_ban_quyen_" + may
    het, tb_ma = het_han()
    if het and not bam_lai():
        print("🔴 app hết bản quyền, đã bấm Kiểm tra lại nhưng chưa được gia hạn")
        d["cho_ban_quyen"] = True
        tb.bao(ma, *loi_bao.het_ban_quyen(may, tb_ma), nghi_gio=6, nhan="may_" + may)
        return True
    if het or (d.get("cho_ban_quyen") and cong_song() and hoi_app() == "ok"):   # vua nhan han moi (may bam hoac nguoi dung tu bam)
        print("🟢 app đã nhận hạn bản quyền mới")
        d.pop("cho_ban_quyen", None); d["im_den"] = luc + 30 * 60   # cho app dang lai truoc khi xet 'ngung dang'
        tb.quen(ma); tb.tin(*loi_bao.ban_quyen_lai(may), nhan="may_" + may)
    return False


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    het, ma = het_han()
    print("API app:", "mở" if cong_song() else "KHÔNG mở", "· trả lời:", hoi_app(), "· hết bản quyền:", "CÓ, mã " + ma if het else "không")
    if het and "--that" in sys.argv: print("Đã nhận hạn mới" if bam_lai() else "Chưa được gia hạn")
