"""Duong ham Cloudflare (12/12): web 8686 cua MOI may ra Internet qua 1 ten mien chung.

Cung 1 duong ham "cong-ty-tiktok" chay tren nhieu may (ban sao) → may nao tat thi Cloudflare
tu dua nguoi xem sang may con song. Web tu chan Internet: bat buoc dang nhap Cloudflare Access,
chan /api/* (xem web_bang.py "WEB QUA INTERNET").

Lenh (dung o thu muc du an):
  py -X utf8 scripts/duong_ham.py              # xem trang thai (dang chay? may nao dang noi?)
  py -X utf8 scripts/duong_ham.py cai          # ghi cau hinh + tao task Windows tu chay khi dang nhap (THU)
  py -X utf8 scripts/duong_ham.py cai --that   # lam that
  py -X utf8 scripts/duong_ham.py chay         # (task goi) chay cloudflared, chet thi bat lai

Bi mat: ~/.cloudflared/<id>.json (KHONG de trong du an — kho_chung day len GitHub).
Them may moi: chep tep <id>.json sang ~/.cloudflared/ cua may moi roi chay `cai --that`.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CF = r"C:\Program Files (x86)\cloudflared\cloudflared.exe"
TEN = "cong-ty-tiktok"
ID = "5b6ac288-1ef4-410b-a219-6c7f3f5c293c"
TEN_MIEN = "congty.kienhieu.id.vn"
THU = os.path.join(os.path.expanduser("~"), ".cloudflared")
CAU_HINH = os.path.join(THU, "config.yml")
LOG = os.path.join(DA, "data", "duong_ham", "log.txt")
TASK = "TiktokManager - duong ham web"


def noi_dung_cau_hinh() -> str:
    return (f"tunnel: {ID}\n"
            f"credentials-file: {os.path.join(THU, ID + '.json')}\n"
            "no-autoupdate: true\n"
            "ingress:\n"
            f"  - hostname: {TEN_MIEN}\n"
            "    service: http://localhost:8686\n"
            "  - service: http_status:404\n")


def cai(that: bool) -> None:
    if not os.path.exists(CF): sys.exit("Chưa cài cloudflared (winget install --id Cloudflare.cloudflared -e).")
    if not os.path.exists(os.path.join(THU, ID + ".json")): sys.exit(f"Thiếu tệp bí mật {ID}.json trong {THU} — chép từ máy đã có.")
    print("Sẽ ghi", CAU_HINH, "và tạo task Windows:", TASK)
    if not that: print("(THỬ — thêm --that để làm thật)"); return
    open(CAU_HINH, "w", encoding="utf-8").write(noi_dung_cau_hinh())
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    hd = f"New-ScheduledTaskAction -Execute '{pyw}' -Argument '-X utf8 \"{os.path.abspath(__file__)}\" chay' -WorkingDirectory '{DA}'"
    lenh = (f"$a = {hd}; $tr = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME; "
            "$s = New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew; "
            "$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive; "
            f"Register-ScheduledTask -TaskName '{TASK}' -Action $a -Trigger $tr -Settings $s -Principal $p -Force | Out-Null; "
            f"Start-ScheduledTask -TaskName '{TASK}'; 'ok'")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", lenh], capture_output=True, text=True, errors="replace")
    print((r.stdout + r.stderr).strip())


def chay() -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    while True:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("\n== %d/%m %H:%M:%S bật đường hầm\n")); f.flush()
            p = subprocess.run([CF, "--config", CAU_HINH, "tunnel", "run", TEN], stdout=f, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            f.write(time.strftime(f"== %d/%m %H:%M:%S thoát mã {p.returncode}, 30 giây nữa bật lại\n"))
        if os.path.getsize(LOG) > 5_000_000: os.replace(LOG, LOG + ".cu")
        time.sleep(30)


def trang_thai() -> None:
    r = subprocess.run([CF, "tunnel", "info", TEN], capture_output=True, text=True, errors="replace")
    print((r.stdout or r.stderr).strip() or "(không đọc được — máy này chưa có cert.pem; xem log)")
    if os.path.exists(LOG): print("Log cuối:", open(LOG, encoding="utf-8", errors="replace").read()[-600:])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["cai"]: cai("--that" in a)
    elif a[:1] == ["chay"]: chay()
    else: trang_thai()
