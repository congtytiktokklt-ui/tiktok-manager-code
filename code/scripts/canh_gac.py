"""CANH GAC — Windows task moi 30 phut (29/11). Tu cuu nhung su co lam DUNG ca he thong, con lai ghi canh bao cho Claude bao.

    py -X utf8 -u scripts/canh_gac.py           # THU: chi kiem, in ket qua
    py -X utf8 -u scripts/canh_gac.py --that    # kiem + tu xu ly

Kiem:
  1. App Tiktok Manager CHET (khong co tien trinh / API khong tra loi 2 lan cach 30 giay) → TU MO LAI app (an toan: app da tat
     thi khong co bai nao dang dang). Bai roi vao luc chet app tu dang bu khi mo lai.
  2. LICH KET: >= 4 gio dang da qua trong 60 phut gan nhat ma post_history khong co luot nao (OK hay loi) → goi lam_moi_app.py
     --that (tu cho khe trong, dong nhe, khong giet). Moi ngay toi da 2 lan.
  3. Bao 407 / Proxy die: >= 5 bai loi proxy trong 30 phut qua → ghi canh bao (theo acc Nord). KHONG tu doi proxy (luat vang 2).
  4. Windows task TiktokManager* co ma loi (khac 0, 267009 dang chay, 267011 chua chay) → ghi canh bao.
  5. O dia chua profile < 5 GB → canh bao.
Log: data/canh_gac/log.txt; canh bao trong ngay: data/canh_gac/canh_bao_<ddmm>.md (bao cao 7:40 + 21:30 doc).
"""
import json, os, shutil, subprocess, sys, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "canh_gac"); os.makedirs(OUT, exist_ok=True)
DDMM = dt.datetime.now().strftime("%d%m")
LOG, CB = os.path.join(OUT, "log.txt"), os.path.join(OUT, f"canh_bao_{DDMM}.md")
DEM = os.path.join(OUT, f"dem_{DDMM}.json")   # so lan tu xu ly trong ngay
EXE = os.path.expandvars(r"%LOCALAPPDATA%\Tiktok Manager\TiktokManager2.exe")
THU_MUC_PROFILE = os.path.expandvars(r"%APPDATA%\tiktokmanager\profiles")


def ghi(msg, canh_bao=False):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")
    if canh_bao:
        with open(CB, "a", encoding="utf-8") as f: f.write(f"- {d}\n")


def ps(l): return subprocess.run(["powershell", "-NoProfile", "-Command", l], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()


def app_song():
    if not ps("(Get-Process TiktokManager2 -ErrorAction SilentlyContinue).Id"): return False
    from mcp import call
    for _ in range(2):
        try:
            if json.loads(call("app_info", {}, timeout=20)["result"]["content"][0]["text"]).get("profiles"): return True
        except Exception: time.sleep(30)
    return False


def lich_ket():
    """→ (so gio dang da qua trong 60', so luot post_history trong 60')."""
    c = db_app.ket_noi(); bay_gio = dt.datetime.now(); m = bay_gio.hour * 60 + bay_gio.minute
    qua = sum(1 for (s,) in c.execute("select time_slots from profile_schedules where enabled=1")
              for x in json.loads(s or "[]") if 5 <= (m - (int(x[:2]) * 60 + int(x[3:]))) % 1440 <= 60)
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M:%S")
    co = c.execute("select count(*) from post_history where posted_at >= ?", (moc,)).fetchone()[0]
    return qua, co


def loi_proxy():
    c = db_app.ket_noi()
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%S")
    return c.execute("""select coalesce(n.label, p.proxy_username), count(*) from post_history h join profiles p on p.id=h.profile_id
                        left join nord_accounts n on n.username=p.proxy_username
                        where h.posted_at >= ? and (h.error like '%407%' or h.error like '%Proxy die%' or h.error like '%aborted%')
                        group by 1""", (moc,)).fetchall()


def main():
    that = "--that" in sys.argv
    dem = json.load(open(DEM)) if os.path.exists(DEM) else {"mo_app": 0, "lam_moi": 0}
    # 1. app chet
    if not app_song():
        ghi("App Tiktok Manager KHÔNG chạy / API không trả lời", canh_bao=True)
        if that and dem["mo_app"] < 4 and not ps("(Get-Process TiktokManager2 -ErrorAction SilentlyContinue).Id"):
            try: subprocess.Popen([EXE], cwd=os.path.dirname(EXE), creationflags=0x00000008 | 0x01000000)   # tach khoi job cua chay_an.py
            except OSError: subprocess.Popen([EXE], cwd=os.path.dirname(EXE), creationflags=0x00000008)
            dem["mo_app"] += 1
            time.sleep(60)
            ghi("→ đã TỰ MỞ LẠI app: " + ("OK" if app_song() else "API vẫn chưa trả lời — cần xem tay"), canh_bao=True)
        elif that: ghi("→ tiến trình app còn nhưng API treo (hoặc đã tự mở 4 lần hôm nay) — KHÔNG giết, cần xem tay", canh_bao=True)
        json.dump(dem, open(DEM, "w")); return
    # 2. lich ket
    qua, co = lich_ket()
    if qua >= 4 and co == 0:
        ghi(f"LỊCH KẸT: {qua} giờ đăng đã qua trong 60 phút mà không có lượt đăng nào", canh_bao=True)
        if that and dem["lam_moi"] < 2:
            dem["lam_moi"] += 1; json.dump(dem, open(DEM, "w"))
            r = subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "lam_moi_app.py"), "--that"], cwd=DA, capture_output=True, text=True, encoding="utf-8", errors="replace")
            ghi("→ làm mới app: " + (r.stdout.strip().splitlines() or ["?"])[-1], canh_bao=True)
    # 3. proxy
    for acc, n in loi_proxy():
        if n >= 5: ghi(f"407/Proxy die: {acc} có {n} bài lỗi proxy trong 30 phút (luật: chờ 15 phút, không dò proxy hàng loạt)", canh_bao=True)
    # 4. task Windows loi
    for d in ps("Get-ScheduledTask -TaskName 'TiktokManager*' | % { $i = $_ | Get-ScheduledTaskInfo; \"$($_.TaskName)|$($i.LastTaskResult)\" }").splitlines():
        ten, _, ma = d.rpartition("|")
        # 9 = cum.MA_NHUONG (may khac phu trach) — khong phai loi
        if ma.strip() not in ("0", "267009", "267011", "9", ""): ghi(f"Task Windows '{ten}' lần chạy trước mã lỗi {ma}", canh_bao=True)
    # 5. o dia
    con = shutil.disk_usage(THU_MUC_PROFILE).free / 2**30
    if con < 5: ghi(f"Ổ chứa profile còn {con:.1f} GB (< 5 GB) — tạo profile sẽ dừng ở 3 GB", canh_bao=True)
    json.dump(dem, open(DEM, "w"))
    print(f"OK: app sống, giờ đăng qua 60' {qua}, lượt đăng 60' {co}, ổ còn {con:.0f} GB")


if __name__ == "__main__":
    main()
