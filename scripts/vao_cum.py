"""VAO CUM — thiet lap 1 may vua cai xong de chay trong cum (02/12/2026). Chay tren MAY MOI, sau cai_dat_may_moi.ps1.

    py -X utf8 scripts/vao_cum.py --ma M2 --ten "May 2" --chinh <IP-may-chinh>:8686          # THU: in ra se lam gi
    py -X utf8 scripts/vao_cum.py --ma M2 --ten "May 2" --chinh <IP-may-chinh>:8686 --that   # lam that
    py -X utf8 scripts/vao_cum.py --tac-vu --that      # chi tao lai task Windows theo scripts/tac_vu_cum.json

Lam gi (--that):
 1. data/may.json (ma may, ten, vai tro phu|chinh). Khong co --chinh → may nay la MAY CHINH.
 2. data/cum.json: lay danh sach tu may chinh (/api/cum) neu duoc, them dong cua may nay (IP + cong 8686).
    IP: co Tailscale thi IP 100.x (2 may KHAC MANG van noi duoc), khong thi IP mang nha. Ep tay: --ip 100.x.y.z
 3. .mcp.json cho Claude: cong + ma khoa doc tu %APPDATA%\\tiktokmanager\\mcp-endpoint.json cua app may nay.
 4. Task Windows theo scripts/tac_vu_cum.json (dung py.exe tim thay tren may nay, lech gio cho may phu).
 5. Mo cong 8686 trong tuong lua cho mang nha + Tailscale (can quyen admin; khong co thi in lenh cho nguoi dung).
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
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", lenh], capture_output=True, text=True)


def cong_gio(hhmm: str, phut: int) -> str:
    t = dt.datetime.strptime(hhmm, "%H:%M") + dt.timedelta(minutes=phut)
    return t.strftime("%H:%M")


def lenh_tao_task(t: dict, la_phu: bool, py: str, pyw: str) -> str:
    ten = TIEN_TO + t["ten"]
    if t.get("web"):
        hd = f"New-ScheduledTaskAction -Execute '{pyw}' -Argument '-X utf8 \"{os.path.join(S, 'web_bang.py')}\" --lan'"
        kich = "New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME"
        cai = "New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries"
    else:
        chuyen = ">" if t.get("ghi_de_log") else ">>"
        arg = f'/c ""{py}" -X utf8 -u {t["lenh"]} {chuyen} {t["log"]} 2>&1"'
        hd = f"New-ScheduledTaskAction -Execute 'cmd.exe' -Argument '{arg}' -WorkingDirectory '{DA}'"
        lech = t.get("lech_phu", 0) if la_phu else 0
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


def tao_tac_vu(that: bool, la_phu: bool | None = None) -> None:
    if la_phu is None: la_phu = not cum.la_may_chinh()
    py, pyw = tim_py()
    ds = json.load(open(os.path.join(S, "tac_vu_cum.json"), encoding="utf-8"))["ds"]
    print(f"Task Windows ({'máy phụ' if la_phu else 'máy chính'}), python: {py}")
    for t in ds:
        if t["may"] == ("chinh" if la_phu else "phu"): continue
        lech = f" (lệch +{t['lech_phu']}')" if la_phu and t.get("lech_phu") else ""
        if not that: print(f"  (THỬ) {TIEN_TO}{t['ten']}{lech}"); continue
        if t.get("log"): os.makedirs(os.path.join(DA, os.path.dirname(t["log"])), exist_ok=True)
        r = ps(lenh_tao_task(t, la_phu, py, pyw))
        print(f"  {'OK ' if 'ok' in r.stdout else 'LỖI'} {TIEN_TO}{t['ten']}{lech}" + ("" if "ok" in r.stdout else f" → {r.stderr.strip()[:300]}"))


LENH_CONG = ('netsh advfirewall firewall add rule name="TiktokManager web 8686" dir=in action=allow protocol=TCP '
             'localport=8686 remoteip=localsubnet,100.64.0.0/10')


def mo_cong() -> None:
    """Mo cong 8686 cho mang nha + Tailscale. Da co luat cu (chi mang nha) thi sua lai, khong tao trung."""
    co = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", "name=TiktokManager web 8686"], capture_output=True, text=True).returncode == 0
    lenh = (["netsh", "advfirewall", "firewall", "set", "rule", "name=TiktokManager web 8686", "new", "remoteip=localsubnet,100.64.0.0/10"] if co else
            ["netsh", "advfirewall", "firewall", "add", "rule", "name=TiktokManager web 8686", "dir=in", "action=allow",
             "protocol=TCP", "localport=8686", "remoteip=localsubnet,100.64.0.0/10"])
    r = subprocess.run(lenh, capture_output=True, text=True)
    if r.returncode:
        goi_y = ('netsh advfirewall firewall set rule name="TiktokManager web 8686" new remoteip=localsubnet,100.64.0.0/10' if co else LENH_CONG)
        print(f"[!] Chưa mở được cổng 8686 (cần quyền admin). Nhờ người dùng chạy PowerShell 'Run as administrator':\n    {goi_y}")
    else: print("Đã mở cổng 8686 cho mạng nhà + Tailscale.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ma"); ap.add_argument("--ten")
    ap.add_argument("--chinh", help="IP:cong cua MAY CHINH (bo trong = may nay la may chinh)")
    ap.add_argument("--ip", help="ep IP may nay trong cum (mac dinh: IP Tailscale 100.x neu co, khong thi IP mang nha)")
    ap.add_argument("--tac-vu", action="store_true", help="chi tao lai task Windows")
    ap.add_argument("--mo-cong", action="store_true", help="chi mo/sua cong 8686 trong tuong lua (can admin)")
    ap.add_argument("--that", action="store_true")
    a = ap.parse_args()
    if a.tac_vu: tao_tac_vu(a.that); return 0
    if a.mo_cong: mo_cong(); return 0
    if not a.ma: ap.error("can --ma (vd M2)")
    ip = a.ip or cum.ip_cum()
    may = {"ma_may": a.ma, "ten": a.ten or f"Máy {a.ma}", "vai_tro": "phu" if a.chinh else "chinh"}
    ds = []
    if a.chinh:
        try: ds = json.loads(urllib.request.urlopen(f"http://{a.chinh}/api/cum", timeout=6).read()).get("may", [])
        except Exception as loi: print(f"[!] Không hỏi được máy chính {a.chinh} ({loi}) → tự ghi danh sách tối thiểu"); ds = [{"ma": "M1", "dia_chi": a.chinh, "chinh": True}]
    ds = [x for x in ds if x.get("ma") != a.ma] + [{"ma": a.ma, "dia_chi": f"{ip}:{cum.CONG}", **({} if a.chinh else {"chinh": True})}]
    cum_moi = {"ghi_chu": "Danh sach moi may trong cum (giong nhau o moi may).", "may": ds}
    ep = os.path.join(os.environ.get("APPDATA", ""), "tiktokmanager", "mcp-endpoint.json")
    mcp = None
    if os.path.exists(ep):
        e = json.load(open(ep, encoding="utf-8"))
        mcp = {"mcpServers": {"tiktok-manager": {"type": "http", "url": f"http://127.0.0.1:{e['port']}/mcp", "headers": {"Authorization": f"Bearer {e['token']}"}}}}
    print(f"Máy này: {may} | IP trong cụm {ip} ({'Tailscale' if cum.ip_tailscale() == ip else 'mạng nhà — chỉ nối được máy cùng wifi'})")
    print(f"Cụm: {[x['ma'] + '@' + x['dia_chi'] for x in ds]}")
    print(f".mcp.json: {'tạo từ mcp-endpoint.json' if mcp else 'KHÔNG thấy mcp-endpoint.json → mở Tiktok Manager rồi chạy lại'}")
    if not a.that:
        tao_tac_vu(False, bool(a.chinh)); print("(THỬ) thêm --that để làm thật."); return 0
    json.dump(may, open(cum.TEP_MAY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(cum_moi, open(cum.TEP_CUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if mcp: json.dump(mcp, open(os.path.join(DA, ".mcp.json"), "w", encoding="utf-8"), indent=2)
    tao_tac_vu(True, bool(a.chinh))
    mo_cong()
    if a.chinh:   # bao danh voi may chinh → may chinh ghi may nay vao cum.json, cac may khac nhan qua dong bo sang hom sau
        try:
            kq = urllib.request.urlopen(f"http://{a.chinh}/api/dang-ky?ma={a.ma}&cong={cum.CONG}", timeout=6).read().decode()
            print(f"Đã báo danh với máy chính: {kq}")
        except Exception as loi: print(f"[!] Chưa báo danh được với máy chính ({loi}) → thêm tay dòng {a.ma} vào data/cum.json máy chính")
    print("XONG.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
