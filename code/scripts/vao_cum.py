"""VAO CUM — thiet lap 1 may vua cai xong de chay trong cum (02/12/2026). Chay tren MAY MOI, sau cai_dat_may_moi.ps1.
06/12: cac may NGANG HANG — may moi noi vao BAT KY may nao dang chay (--noi), khong co may chinh/phu.

    py -X utf8 scripts/vao_cum.py --ma M3 --ten "May 3" --noi <IP-mot-may-trong-cum>:8686          # THU: in ra se lam gi
    py -X utf8 scripts/vao_cum.py --ma M3 --ten "May 3" --noi <IP-mot-may-trong-cum>:8686 --that   # lam that
    py -X utf8 scripts/vao_cum.py --tac-vu --that      # chi tao/cap nhat task Windows theo scripts/tac_vu_cum.json
    (--chinh <IP> la ten cu cua --noi, van dung duoc. Khong co --noi = may dau tien cua cum.)

Lam gi (--that):
 1. data/may.json (ma may, ten).
 2. data/cum.json: lay danh sach tu may --noi (/api/cum), them dong cua may nay (IP + cong 8686).
    IP: co Tailscale thi IP 100.x (2 may KHAC MANG van noi duoc), khong thi IP mang nha. Ep tay: --ip 100.x.y.z
 3. .mcp.json cho Claude: cong + ma khoa doc tu %APPDATA%\\tiktokmanager\\mcp-endpoint.json cua app may nay.
 4. Task Windows theo scripts/tac_vu_cum.json — MOI may cung 1 bo task; gio lech theo so may (lech_may x (so-1)).
    Task 'mot' (viec chung) chay qua `cum.py phu-trach <viec> && ...` → chi may phu trach lam.
 5. Mo cong 8686 trong tuong lua cho mang nha + Tailscale (can quyen admin; khong co thi in lenh cho nguoi dung).
 6. Bao danh voi MOI may trong danh sach (may nao cung ghi may nay vao cum.json cua no).
Khong dung vao app, khong dung vao profile/nick. Chay lai nhieu lan duoc.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import socket
import subprocess
import sys
import urllib.request

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8")
import cum

TIEN_TO = "TiktokManager - "
CHAY_AN = os.path.join(S, "chay_an.py")   # 29/12: cmd.exe goi thang thi bat cua so den


def tim_py() -> tuple[str, str]:
    """(py.exe hoac python.exe that, pythonw.exe) — tranh stub Windows Store (bai hoc 27/11)."""
    py = shutil.which("py") or ""
    if "WindowsApps" in py: py = ""
    goc = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python")
    if not py:
        for d in sorted(os.listdir(goc) if os.path.isdir(goc) else [], reverse=True):
            if os.path.exists(os.path.join(goc, d, "python.exe")): py = os.path.join(goc, d, "python.exe"); break
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return py or sys.executable, pyw if os.path.exists(pyw) else sys.executable


def ps(lenh: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", lenh], capture_output=True, text=True, errors="replace")


def cong_gio(hhmm: str, phut: int) -> str:
    t = dt.datetime.strptime(hhmm, "%H:%M") + dt.timedelta(minutes=phut)
    return t.strftime("%H:%M")


def lenh_tao_task(t: dict, so: int, py: str, pyw: str) -> str:
    """so = so cua may nay (M2 → 2): gio lech lech_may x (so - 1)."""
    ten = TIEN_TO + t["ten"]
    if t.get("web"):
        hd = f"New-ScheduledTaskAction -Execute '{pyw}' -Argument '-X utf8 \"{os.path.join(S, 'web_bang.py')}\" --lan'"
        kich = "New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME"
        cai = "New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries"
    else:
        chuyen = ">" if t.get("ghi_de_log") else ">>"
        chay = f'"{py}" -X utf8 -u {t["lenh"]} {chuyen} {t["log"]} 2>&1'
        if t.get("may") in ("mot", "chinh"):   # viec chung: chi may phu trach chay (may do tat → may sau lam thay)
            chay = f'"{py}" -X utf8 -u scripts\\cum.py phu-trach {t.get("viec") or t["ten"].replace(" ", "_")} >> {t["log"]} 2>&1 && ' + chay
        arg = f'/c "{chay}"'
        hd = f"New-ScheduledTaskAction -Execute '{pyw}' -Argument '-X utf8 \"{CHAY_AN}\" {arg}' -WorkingDirectory '{DA}'"
        lech = t.get("lech_may", t.get("lech_phu", 0)) * max(so - 1, 0)
        if t["kieu"] == "lap" and t.get("moi_phut"): lech %= t["moi_phut"]
        gio = t["gio"] if isinstance(t["gio"], list) else [t["gio"]]
        gio = [cong_gio(g, lech) for g in gio]
        if t["kieu"] == "ngay": kich = "@(" + ",".join(f"(New-ScheduledTaskTrigger -Daily -At '{g}')" for g in gio) + ")"
        elif t["kieu"] == "tuan": kich = f"New-ScheduledTaskTrigger -Weekly -DaysOfWeek {t['thu']} -At '{gio[0]}'"
        else:   # lap: moi N phut, trong X gio (khong co → ca ngay)
            dai = f"(New-TimeSpan -Hours {t['trong_gio']})" if t.get("trong_gio") else "(New-TimeSpan -Days 1)"
            kich = (f"$k = New-ScheduledTaskTrigger -Daily -At '{gio[0]}'; $k.Repetition = (New-ScheduledTaskTrigger -Once -At '{gio[0]}' "
                    f"-RepetitionInterval (New-TimeSpan -Minutes {t['moi_phut']}) -RepetitionDuration {dai}).Repetition; $k")
        cai = (f"New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes {t.get('gioi_han_phut', 60)}) "
               f"-AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew"
               + (" -WakeToRun" if t.get("danh_thuc") else ""))
    return (f"$a = {hd}; $tr = & {{ {kich} }}; $s = {cai}; "
            f"$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive; "
            f"Register-ScheduledTask -TaskName '{ten}' -Action $a -Trigger $tr -Settings $s -Principal $p -Force | Out-Null; 'ok'")


def tao_tac_vu(that: bool, ma: str | None = None) -> None:
    if cum.la_ban_nhap(): print("Bản nháp không được tạo task Windows."); return   # 25/12
    so = cum.so_may(ma or cum.may_nay()["ma_may"])
    py, pyw = tim_py()
    ds = json.load(open(os.path.join(S, "tac_vu_cum.json"), encoding="utf-8"))["ds"]
    print(f"Task Windows (máy số {so}, các máy ngang hàng), python: {py}")
    for t in ds:
        if t.get("may") == "phu": continue   # kieu cu (truoc 06/12)
        lech = t.get("lech_may", t.get("lech_phu", 0)) * max(so - 1, 0)
        ghi = (f" (lệch +{lech}')" if lech else "") + (f" [việc chung {t.get('viec', '')}: chỉ máy phụ trách chạy]" if t.get("may") in ("mot", "chinh") else "")
        if not that: print(f"  (THỬ) {TIEN_TO}{t['ten']}{ghi}"); continue
        if t.get("log"): os.makedirs(os.path.join(DA, os.path.dirname(t["log"])), exist_ok=True)
        r = ps(lenh_tao_task(t, so, py, pyw))
        print(f"  {'OK ' if 'ok' in r.stdout else 'LỖI'} {TIEN_TO}{t['ten']}{ghi}" + ("" if "ok" in r.stdout else f" → {r.stderr.strip()[:300]}"))


LENH_CONG = ('netsh advfirewall firewall add rule name="TiktokManager web 8686" dir=in action=allow protocol=TCP '
             'localport=8686 remoteip=localsubnet,100.64.0.0/10')


def mo_cong() -> None:
    """Mo cong 8686 cho mang nha + Tailscale. Da co luat cu (chi mang nha) thi sua lai, khong tao trung."""
    co = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", "name=TiktokManager web 8686"], capture_output=True, text=True, errors="replace").returncode == 0
    lenh = (["netsh", "advfirewall", "firewall", "set", "rule", "name=TiktokManager web 8686", "new", "remoteip=localsubnet,100.64.0.0/10"] if co else
            ["netsh", "advfirewall", "firewall", "add", "rule", "name=TiktokManager web 8686", "dir=in", "action=allow",
             "protocol=TCP", "localport=8686", "remoteip=localsubnet,100.64.0.0/10"])
    r = subprocess.run(lenh, capture_output=True, text=True, errors="replace")
    if r.returncode:
        goi_y = ('netsh advfirewall firewall set rule name="TiktokManager web 8686" new remoteip=localsubnet,100.64.0.0/10' if co else LENH_CONG)
        print(f"[!] Chưa mở được cổng 8686 (cần quyền admin). Nhờ người dùng chạy PowerShell 'Run as administrator':\n    {goi_y}")
    else: print("Đã mở cổng 8686 cho mạng nhà + Tailscale.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ma"); ap.add_argument("--ten")
    ap.add_argument("--noi", "--chinh", dest="noi", help="IP:cong cua BAT KY may nao dang chay trong cum (bo trong = may dau tien)")
    ap.add_argument("--ip", help="ep IP may nay trong cum (mac dinh: IP Tailscale 100.x neu co, khong thi IP mang nha)")
    ap.add_argument("--tac-vu", action="store_true", help="chi tao lai task Windows")
    ap.add_argument("--mo-cong", action="store_true", help="chi mo/sua cong 8686 trong tuong lua (can admin)")
    ap.add_argument("--that", action="store_true")
    a = ap.parse_args()
    if a.tac_vu: tao_tac_vu(a.that); return 0
    if a.mo_cong: mo_cong(); return 0
    if not a.ma: ap.error("can --ma (vd M2)")
    ip = a.ip or cum.ip_cum()
    may = {"ma_may": a.ma, "ten": a.ten or f"Máy {a.ma[1:]}"}
    ds = []
    if a.noi:
        try:
            ds = json.loads(urllib.request.urlopen(f"http://{a.noi}/api/cum", timeout=6).read()).get("may", [])
            mm = json.loads(urllib.request.urlopen(f"http://{a.noi}/api/may", timeout=6).read())
            ds = [x for x in ds if x.get("ma") != mm.get("ma_may")] + [{"ma": mm.get("ma_may"), "dia_chi": a.noi}]   # may minh noi toi: dung dia chi minh goi duoc
        except Exception as loi: print(f"[!] Không hỏi được máy {a.noi} ({loi}) → tự ghi danh sách tối thiểu"); ds = [{"ma": "M1", "dia_chi": a.noi}]
    if any(x.get("ma") == a.ma for x in ds if x.get("dia_chi") != f"{ip}:{cum.CONG}"):
        print(f"[!] Mã {a.ma} ĐÃ CÓ máy khác dùng trong cụm ({[x for x in ds if x.get('ma') == a.ma]}). Chọn mã khác nếu đây là máy mới.")
    ds = [{k: v for k, v in x.items() if k != "chinh"} for x in ds if x.get("ma") != a.ma] + [{"ma": a.ma, "dia_chi": f"{ip}:{cum.CONG}"}]
    ds.sort(key=lambda x: cum.so_may(x.get("ma")))
    cum_moi = {"ghi_chu": "Danh sach moi may trong cum (tu lan truyen giua cac may, cac may ngang hang).", "may": ds}
    ep = os.path.join(os.environ.get("APPDATA", ""), "tiktokmanager", "mcp-endpoint.json")
    mcp = None
    if os.path.exists(ep):
        e = json.load(open(ep, encoding="utf-8"))
        mcp = {"mcpServers": {"tiktok-manager": {"type": "http", "url": f"http://127.0.0.1:{e['port']}/mcp", "headers": {"Authorization": f"Bearer {e['token']}"}}}}
    print(f"Máy này: {may} | IP trong cụm {ip} ({'Tailscale' if cum.ip_tailscale() == ip else 'mạng nhà — chỉ nối được máy cùng wifi'})")
    print(f"Cụm: {[x['ma'] + '@' + x['dia_chi'] for x in ds]}")
    print(f".mcp.json: {'tạo từ mcp-endpoint.json' if mcp else 'KHÔNG thấy mcp-endpoint.json → mở Tiktok Manager rồi chạy lại'}")
    if not a.that:
        tao_tac_vu(False, a.ma); print("(THỬ) thêm --that để làm thật."); return 0
    json.dump(may, open(cum.TEP_MAY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(cum_moi, open(cum.TEP_CUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if mcp: json.dump(mcp, open(os.path.join(DA, ".mcp.json"), "w", encoding="utf-8"), indent=2)
    tao_tac_vu(True, a.ma)
    mo_cong()
    print("Báo danh với mọi máy trong cụm:")   # may nao cung ghi may nay vao cum.json cua no; may chua bao duoc se nghe qua lan truyen
    cum.bao_danh([x["dia_chi"] for x in ds if x.get("ma") != a.ma])
    print("XONG.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
