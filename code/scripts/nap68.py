"""Nạp video (Shorts-only) cho lịch lô 68, lần lượt, nghỉ 10 giây/profile. Dựa trên nap.py lô 26.

Đang giờ đăng dày (ban đêm) → sau mỗi profile xem post_history: có bài lỗi tải/proxy mới kể từ lúc bắt đầu
thì DỪNG (đừng để việc đọc kênh làm YouTube chặn proxy tải của app).

    python nap68.py chay 240,243,...
"""
import sys, json, time, threading, os, glob, shutil, sqlite3, re
from datetime import datetime, timezone
import psutil
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.join(os.environ['APPDATA'], 'tiktokmanager')
da_dung = []
dung = threading.Event()


def diet_videos():
    # Chỉ đọc tên tiến trình (6 ms/vòng); chỉ đọc cmdline của yt-dlp.exe. Dừng yt-dlp đọc tab /videos.
    # Đợi tiến trình sống ≥0,25 s: giết ngay lúc app (Node) còn đang spawn thì app báo "spawn EPERM"
    # và huỷ cả lần nạp (profile 249, 15/10). yt-dlp đọc xong tab /videos kênh nhỏ mất ~2 s nên vẫn kịp.
    da_xem = set()
    while not dung.is_set():
        for p in psutil.process_iter(['name']):
            if (p.info['name'] or '').lower() != 'yt-dlp.exe' or p.pid in da_xem:
                continue
            try:
                cmd = p.cmdline()
                if cmd and cmd[-1].rstrip('/').endswith('/videos'):
                    if time.time() - p.create_time() < 0.25:
                        continue
                    p.kill(); da_dung.append(cmd[-1])
                else:
                    da_xem.add(p.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        time.sleep(0.01)


def bai_loi(moc):
    d = os.path.join(S, 'db_nap')
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(APP, 'profiles.db*')):
        if f.endswith(('.db', '-wal', '-shm')):
            shutil.copy2(f, os.path.join(d, os.path.basename(f)))
    c = sqlite3.connect(os.path.join(d, 'profiles.db'))
    r = c.execute("select profile_id, posted_at, substr(error,1,150) from post_history where result!='success' and posted_at>?", (moc,)).fetchall()
    ok = c.execute("select count(*) from post_history where result='success' and posted_at>?", (moc,)).fetchone()[0]
    c.close()
    return r, ok


def nap(may, pid):
    from tool_profile.mcp_client import LoiMayChu
    try:
        r = may.json_tool('schedule_import_channel', {'profile': pid, 'contentType': 'both'}, timeout=120)
    except LoiMayChu as e:
        print(f'  ⚠ {pid}: {e} → thử lại sau 8 giây', flush=True)
        time.sleep(8)
        r = may.json_tool('schedule_import_channel', {'profile': pid, 'contentType': 'both'}, timeout=120)
    job = ((r or {}).get('jobId') or (r or {}).get('id')) if isinstance(r, dict) else None
    kq = r
    if job:
        for _ in range(40):
            kq = may.json_tool('get_job', {'jobId': job, 'wait_seconds': 55}, timeout=90)
            if isinstance(kq, dict) and kq.get('status') not in ('running', 'queued', 'pending'): break
    rows = may.json_tool('schedule_get', {'profile': pid})
    return kq, rows.get('videoCount'), rows.get('byStatus')


if __name__ == '__main__':
    assert len(sys.argv) == 3 and sys.argv[1] == 'chay', 'gọi: python nap68.py chay 240,243'
    from mcp import may
    moc = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    t = threading.Thread(target=diet_videos, daemon=True); t.start()
    pids = [int(x) for x in sys.argv[2].split(',')]
    for i, pid in enumerate(pids, 1):
        t0 = time.time()
        kq, n, by = nap(may, pid)
        print(json.dumps({'profile': pid, 'giay': round(time.time() - t0), 'videoCount': n, 'byStatus': by,
                          'ket_qua': str(kq)[:200]}, ensure_ascii=False), flush=True)
        loi, ok = bai_loi(moc)
        print(f'  [{time.strftime("%H:%M:%S")}] {i}/{len(pids)} · bài đăng từ lúc bắt đầu: OK {ok}, lỗi {len(loi)}', flush=True)
        if loi:
            for x in loi: print('  ⚠ BÀI LỖI', x, flush=True)
            if len(loi) >= 2:
                print('DỪNG: ≥2 bài đăng lỗi trong lúc nạp', flush=True)
                break
        time.sleep(10)
    dung.set()
    print('da dung /videos:', len(da_dung), da_dung[:5])
