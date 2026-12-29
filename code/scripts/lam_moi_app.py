"""TAT + MO LAI Tiktok Manager 1 lan/ngay cho lam moi (Windows task 06:15 goi). Nguoi dung yeu cau 29/11.

01/12: 3/3 lan dau deu BO QUA vi 646 gio dang/ngay, khe dai nhat chi 7 phut → dieu kien cu (khong gio dang
trong -1..+3 phut) gan nhu khong bao gio dat. Sua: CHO_KHE_DEP phut dau doi khe dep nhu cu; sau do chi can
KHONG bai dang render/dang + khong profile mo (bai roi vao 1-2 phut app tat thi app tu dang bu khi mo lai).

    py -X utf8 -u scripts/lam_moi_app.py          # THU: chi in trang thai + co tat duoc bay gio khong
    py -X utf8 -u scripts/lam_moi_app.py --that   # lam that

An toan:
  - Bo qua neu dang co viec mo profile hang loat (chay.py, nuoi, soi Studio, buoi_sang...) hoac profile dang mo.
  - Cho KHE TRONG (toi da CHO_TOI_DA phut): khong bai nao dang render/dang (post_status waiting/running),
    khong gio dang nao trong 1 phut truoc / 3 phut toi. Het gio cho ma khong co khe → bo qua, khong tat.
  - Dong NHE (dong cua so, nhu bam X). Khong thoat trong 90 giay → KHONG giet tien trinh (tranh hong DB), ghi lai, dung.
  - Mo lai, cho API song (toi da 3 phut), doi chieu so lich dang BAT truoc/sau.
  - Bai roi vao luc app tat: app tu dang bu khi mo lai (da thay 29/11 14:23: #26, #121, #123 dang bu).
Log: data/lam_moi_app/log.txt
"""
import json, os, subprocess, sys, time
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app
from mcp import call

EXE = os.path.expandvars(r"%LOCALAPPDATA%\Tiktok Manager\TiktokManager2.exe")
TEN_TIEN_TRINH = "TiktokManager2"
ENDPOINT = os.path.expandvars(r"%APPDATA%\tiktokmanager\mcp-endpoint.json")
CHO_TOI_DA = 25   # phut — 20/12: phai < gioi han task 30 phut (38 → task bi giet 267014, M1 20/12); 06:15 + 25 = 06:40
CHO_KHE_DEP = 10  # phut dau: doi khe khong co gio dang sat; sau do chi doi khong co bai dang chay
THU_MUC = os.path.join(DA, "data", "lam_moi_app"); os.makedirs(THU_MUC, exist_ok=True)
LOG = os.path.join(THU_MUC, "log.txt")
VIEC_MO_PROFILE = ("chay.py", "nuoi_profile.py", "soi_studio", "quet_vi_pham", "xoa_sau_soi", "doi_hang_loat",
                   "tao_lo_3acc", "buoi_sang.py", "quet_hang_ngay", "doc_bio", "nick_moi.py", "gan_kenh_moi", "chuoi_89", "an_video_cu")


def ghi(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M:%S} {msg}"
    print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def ps(lenh):
    return subprocess.run(["powershell", "-NoProfile", "-Command", lenh], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout.strip()


def tool(ten, args=None):
    return json.loads(call(ten, args or {}, timeout=60)["result"]["content"][0]["text"])


def pid_app():
    r = ps(f"(Get-Process {TEN_TIEN_TRINH} -ErrorAction SilentlyContinue).Id")
    return [int(x) for x in r.split() if x.isdigit()]


def viec_khac():
    r = ps("Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    ra = []
    for d in r.splitlines():
        pid, _, cmd = d.partition("\t")
        if pid.strip() == str(os.getpid()) or "lam_moi_app" in cmd: continue
        if any(v in cmd for v in VIEC_MO_PROFILE): ra.append(cmd.strip()[:100])
    return ra


def gio_dang():
    c = db_app.ket_noi()
    return [h * 60 + m for (s,) in c.execute("select time_slots from profile_schedules where enabled=1")
            for x in json.loads(s or "[]") for h, m in [map(int, x.split(":"))]]


def so_lich_bat():
    return db_app.ket_noi().execute("select count(*) from profile_schedules where enabled=1").fetchone()[0]


def khe_trong(xet_gio=True):
    """→ (True, '') neu tat duoc ngay; (False, ly do) neu chua. xet_gio=False: bo dieu kien gio dang sat."""
    dang = [t for t in tool("post_status").get("tasks", []) if t.get("state") in ("waiting", "running")]
    if dang: return False, f"{len(dang)} bài đang render/đăng"
    mo = tool("browser_running").get("running") or []
    if mo: return False, f"profile đang mở: {mo}"
    if not xet_gio: return True, ""
    bay_gio = dt.datetime.now().hour * 60 + dt.datetime.now().minute
    sat = [g for g in gio_dang() if -1 <= (g - bay_gio + 720) % 1440 - 720 <= 3]
    if sat: return False, f"{len(sat)} giờ đăng trong khoảng -1..+3 phút"
    return True, ""


def main():
    that = "--that" in sys.argv
    if not pid_app(): ghi("App KHÔNG mở — không làm gì (cần người dùng mở app)"); sys.exit(1)
    khac = viec_khac()
    if khac: ghi(f"BỎ QUA: đang có việc mở profile chạy: {khac}"); return
    ok, ly_do = khe_trong()
    if not that: print("THỬ —", "tắt được ngay" if ok else f"chưa tắt được: {ly_do}"); return

    bat_dau = time.time(); het = bat_dau + CHO_TOI_DA * 60
    while not ok and time.time() < het:
        time.sleep(10)
        ok, ly_do = khe_trong(xet_gio=time.time() - bat_dau < CHO_KHE_DEP * 60)
    if not ok: ghi(f"BỎ QUA: {CHO_TOI_DA} phút không có khe trống ({ly_do})"); return

    truoc = so_lich_bat(); ban_cu = tool("app_info").get("version")
    pids = pid_app()
    ghi(f"Đóng app (pid {pids}, bản {ban_cu}, lịch bật {truoc})")
    ps(f"Get-Process {TEN_TIEN_TRINH} | % {{ [void]$_.CloseMainWindow() }}")
    for _ in range(90):
        if not pid_app(): break
        time.sleep(1)
    if pid_app():
        ghi("DỪNG: app không thoát sau 90 giây đóng cửa sổ (có thể thu xuống khay) — KHÔNG giết tiến trình. Cần xem tay.")
        sys.exit(2)
    time.sleep(5)
    moc = time.time()
    try: subprocess.Popen([EXE], cwd=os.path.dirname(EXE), creationflags=0x00000008 | 0x01000000)   # tach khoi job cua chay_an.py
    except OSError: subprocess.Popen([EXE], cwd=os.path.dirname(EXE), creationflags=0x00000008)
    ghi("Đã mở lại app, chờ API")
    song = False
    for _ in range(36):
        time.sleep(5)
        try:
            if os.path.getmtime(ENDPOINT) >= moc and tool("app_info").get("profiles"): song = True; break
        except Exception: pass
    if not song: ghi("LỖI: mở lại 3 phút mà API chưa trả lời — cần xem tay"); sys.exit(3)
    sau = so_lich_bat(); ban_moi = tool("app_info").get("version")
    ghi(f"XONG: app chạy lại (bản {ban_moi}), lịch bật {truoc} → {sau}" + ("" if sau == truoc else " ⚠ LỆCH"))


if __name__ == "__main__":
    main()
