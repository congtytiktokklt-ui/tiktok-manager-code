# -*- coding: utf-8 -*-
"""Don ~5000 video DAI con nam trong hang cho cua 243 nick 'short' (sau khi doi contentType=short 30/11).
Moi nick: clear hang cho -> nap lai contentType='short' (shorts only) -> kiem chi con shorts.
RAO AN TOAN:
  - Ne +-15 phut quanh gio dang cua tung nick (cho).
  - Lo tai gan day >=6 trong 20 phut -> nghi 15 phut.
  - 3 nick NAP THAT BAI lien tiep -> DUNG (co the proxy bi chan loat) -> bao de sau.
  - Tuan tu 1 nick/lan (khong qua 10 profile mo cung luc).
  - Chay lai duoc: nick da OK (ghi trong TT) thi bo qua.
Chi dong 243 nick 'short'. KHONG dong 78 nick ko_short (split tu cat 1 phut luc dang).

Chay THU:  py -3 -X utf8 scripts/don_video_dai_3011.py
Lam THAT:  py -3 -X utf8 scripts/don_video_dai_3011.py --that
1-2 nick:  py -3 -X utf8 scripts/don_video_dai_3011.py --that --chi 7,8
"""
import sys, os, json, time, sqlite3, threading
from datetime import datetime, timedelta
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
from mcp import may
import nap68
from ap_dung_2110 import loi_tai_gan_day

DB = __import__("db_app").DB.replace(chr(92), "/")
TT = os.path.join(DA, "data", "don_video_dai_3011.json")
IT_NHAT = 9  # sau nap phai co >= 9 short

def db(): return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

def ds_short():
    """Chi lay nick 'short' CON video dai trong hang cho (nick da sach thi khoi dung)."""
    c = db()
    r = [pid for (pid, n) in c.execute(
        "select cv.profile_id, count(*) from channel_videos cv "
        "join profile_schedules ps on ps.profile_id=cv.profile_id "
        "where ps.enabled=1 and ps.content_type='short' and cv.status='pending' and cv.video_type='video' "
        "group by cv.profile_id having count(*)>0")]
    c.close()
    return sorted(r)

def hang_cho(pid):
    c = db()
    loai = {}
    for t, n in c.execute("select video_type, count(*) from channel_videos where profile_id=? and status='pending' group by video_type", (pid,)):
        loai[t] = n
    c.close()
    return loai

def slots(pid):
    c = db()
    r = c.execute("select time_slots from profile_schedules where profile_id=?", (pid,)).fetchone()
    c.close()
    try: return json.loads(r[0]) if r and r[0] else []
    except: return []

def gan_gio(sl, phut=15):
    now = datetime.now()
    for s in sl:
        try: hh, mm = map(int, s.split(":")[:2])
        except: continue
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if abs((now - t).total_seconds()) <= phut*60: return s
    return None

def nap_short(pid):
    """clear + nap68.nap (contentType='both' + diet yt-dlp doc /videos -> CHI con shorts).
    Day la cach DUNG: nap 'short' thang bi app gan nham nhan 'video'. Tra (so_short, so_video, err)."""
    for lan in (1, 2):
        may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'})
        try:
            kq, n, by = nap68.nap(may, pid)   # 'both' + diet_videos (thread da chay o main)
        except Exception as e:
            return None, None, f'import loi: {e}'
        loai = hang_cho(pid)
        sh, vi = loai.get('shorts', 0), loai.get('video', 0)
        if vi > 0 and lan == 1:
            print(f'    {pid}: con {vi} video dai lot -> clear + nap lai')
            continue
        return sh, vi, None
    return sh, vi, None

def main():
    that = "--that" in sys.argv
    chi = None
    if "--chi" in sys.argv:
        chi = set(int(x) for x in sys.argv[sys.argv.index("--chi")+1].split(","))
    pids = ds_short()
    if chi: pids = [p for p in pids if p in chi]
    tt = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}

    # thong ke video dai dang nam cho
    tong_dai = sum(hang_cho(p).get('video', 0) for p in pids)
    print(f"{'LAM THAT' if that else 'CHAY THU (chua ghi)'} | {len(pids)} nick short | video DAI dang cho: {tong_dai}\n")
    if not that:
        xem = [(p, hang_cho(p)) for p in pids[:15]]
        for p, l in xem:
            print(f"  {p:>4} cho: shorts={l.get('shorts',0)} video={l.get('video',0)}")
        print(f"  ... (tong {len(pids)} nick)")
        da = sum(1 for p in pids if tt.get(str(p),{}).get('ok'))
        print(f"\nda xong truoc do: {da} | con lai: {len(pids)-da}")
        return

    if that:
        th = threading.Thread(target=nap68.diet_videos, daemon=True); th.start()  # backup: diet yt-dlp doc /videos
    lien_loi = 0; xong = 0; bo = 0
    for pid in pids:
        if tt.get(str(pid), {}).get('ok'):
            bo += 1; continue
        # rao: lo tai gan day
        while loi_tai_gan_day(20) >= 6:
            print(f"[{time.strftime('%H:%M:%S')}] loi tai >=6/20phut -> nghi 15 phut", flush=True); time.sleep(900)
        # rao: ne +-15 phut gio dang
        sl = slots(pid); dem = 0
        while gan_gio(sl) and dem < 20:
            print(f"  {pid}: trong ±15 phut gio dang {gan_gio(sl)} -> cho 60s", flush=True); time.sleep(60); dem += 1
        truoc = hang_cho(pid)
        sh, vi, err = nap_short(pid)
        # SACH = khong loi + het video dai. (sh thap nhung sach van OK -> kenh it short that su)
        sach = (err is None) and (sh is not None) and (not vi)
        it_short = sach and sh < IT_NHAT
        rec = {"truoc": truoc, "sau_short": sh, "sau_video": vi, "err": err,
               "ok": sach, "it_short": it_short, "luc": time.strftime("%H:%M:%S")}
        tt[str(pid)] = rec
        json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if sach:
            lien_loi = 0; xong += 1
            tag = f" (CHU Y it short: {sh})" if it_short else ""
            print(f"[{time.strftime('%H:%M:%S')}] {pid} OK: shorts={sh} (xoa {truoc.get('video',0)} video dai){tag}", flush=True)
        else:
            lien_loi += 1
            print(f"[{time.strftime('%H:%M:%S')}] {pid} !! LOI: shorts={sh} video={vi} err={err} (lien_loi={lien_loi})", flush=True)
            if lien_loi >= 3:
                print(f"\n!! DUNG: 3 nick nap that bai lien tiep (co the proxy bi chan loat). Da xong {xong}, con lai se chay sau.", flush=True)
                break
        time.sleep(1)
    print(f"\nxong: {xong} | bo qua (da lam): {bo} | ket qua: {TT}")

if __name__ == "__main__":
    main()
