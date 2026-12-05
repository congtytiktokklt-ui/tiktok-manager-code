"""Lô link 21/10/2026: áp dụng data/phan_bo_21-10.json vào app qua MCP. Từng bước, chạy lại được (bỏ qua acc đã xong):

    python -X utf8 ap_dung_2110.py luu      # schedule_save TẮT (kênh + 2 giờ), đọc lại so
    python -X utf8 ap_dung_2110.py nap      # nạp Shorts (dừng tab /videos như nap68), nghỉ 10 s/acc;
                                            # ≥3 bài lỗi tải trong 20 phút gần nhất thì nghỉ 15 phút rồi nạp tiếp
    python -X utf8 ap_dung_2110.py kiem     # hàng đợi (DB chỉ đọc): số video chờ, video dài lọt
    python -X utf8 ap_dung_2110.py thu      # thử tải (--simulate, IP máy) video đầu hàng, 2 luồng
    python -X utf8 ap_dung_2110.py bat      # BẬT lịch acc có ≥10 video chờ và không lọt video dài
    python -X utf8 ap_dung_2110.py ghi      # gộp acc đã bật vào kenh_youtube.json (phan_cong), sao lưu trước
Trạng thái từng acc: data/ap_dung_21-10.json.
"""
import json, os, shutil, sqlite3, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
DB = __import__("db_app").DB.replace(chr(92), "/")
YT = os.path.join(os.environ['APPDATA'], 'tiktokmanager', 'bin', 'yt-dlp.exe')
PB = os.path.join(DA, 'data', 'phan_bo_21-10.json')
TT = os.path.join(DA, 'data', 'ap_dung_21-10.json')
KHOA = ['youtubeUrl', 'caption', 'hashtags', 'contentType', 'videoSource', 'folderPath', 'useAiContent', 'aiTargetLang',
        'postOrder', 'minViews', 'maxViews', 'splitEnabled', 'splitMode', 'splitPartCount', 'splitOverMinutes',
        'splitPartMinutes', 'forceMinDuration', 'splitRandomOne', 'timeSlots']
IT_NHAT = 10


def doc():
    pb = json.load(open(PB, encoding='utf-8'))['phan_bo']
    tt = json.load(open(TT, encoding='utf-8')) if os.path.exists(TT) else {}
    return [x for x in pb if x['gio']], tt


def luu_tt(tt):
    json.dump(tt, open(TT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def db():
    return sqlite3.connect(f'file:{DB}?mode=ro', uri=True)


def b_luu(ds, tt):
    from mcp import may
    from luu_lich68 import cau_hinh
    for x in ds:
        pid = x['profile_id']; t = tt.setdefault(str(pid), {})
        if t.get('luu') == 'ok': continue
        c = cau_hinh(pid, x['kenh'], x['gio'], bat=False)
        may.json_tool('schedule_save', c)
        g = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [k for k in ('enabled', 'youtubeUrl', 'timeSlots', 'contentType', 'postOrder', 'aiTargetLang', 'useAiContent')
               if g.get(k) != c[k]]
        t['luu'] = 'ok' if not sai else f'lệch {sai}'
        print(pid, t['luu'], g['youtubeUrl'], g['timeSlots'])
        luu_tt(tt)


def loi_tai_gan_day(phut=20):
    moc = (datetime.now(timezone.utc) - timedelta(minutes=phut)).strftime('%Y-%m-%dT%H:%M:%S')
    c = db()
    n = c.execute("select count(*) from post_history where posted_at > ? and error like '%Không thể tải video%'", (moc,)).fetchone()[0]
    c.close()
    return n


def b_nap(ds, tt):
    import nap68
    from mcp import may
    th = threading.Thread(target=nap68.diet_videos, daemon=True); th.start()
    try:
        viec = [x for x in ds if tt.get(str(x['profile_id']), {}).get('luu') == 'ok'
                and not tt[str(x['profile_id'])].get('nap', {}).get('videoCount')]
        for i, x in enumerate(viec, 1):
            pid = x['profile_id']; t0 = time.time()
            try:
                kq, n, by = nap68.nap(may, pid)
            except Exception as e:
                print(f'{pid}: LỖI nạp {e!r}'); continue
            tt[str(pid)]['nap'] = {'videoCount': n, 'byStatus': by, 'giay': round(time.time() - t0), 'ket_qua': str(kq)[:150]}
            luu_tt(tt)
            print(f'[{time.strftime("%H:%M:%S")}] {i}/{len(viec)} {pid} {x["handle"]}: {n} video, {round(time.time() - t0)} s')
            if loi_tai_gan_day() >= 3:
                print('  ≥3 bài lỗi tải trong 20 phút → nghỉ 15 phút'); time.sleep(900)
            time.sleep(10)
    finally:
        nap68.dung.set()
        print('đã dừng tab /videos:', len(nap68.da_dung))


def b_kiem(ds, tt):
    c = db()
    for x in ds:
        pid = x['profile_id']
        rows = c.execute("select video_type, duration_sec, video_url from channel_videos where profile_id = ? and auto = 0 "
                         "and status = 'pending' order by sort_seq, published_at, id", (pid,)).fetchall()
        loai = {}
        for r in rows: loai[r[0]] = loai.get(r[0], 0) + 1
        dai = sum(1 for r in rows if (r[1] or 0) > 180)
        canh = ([f"{loai['video']} video dài lọt"] if loai.get('video') else []) + ([f'{dai} video >3 phút'] if dai else []) + \
               ([f'chỉ {len(rows)} video'] if len(rows) < IT_NHAT else [])
        tt.setdefault(str(pid), {})['kiem'] = {'cho': len(rows), 'loai': loai, 'canh_bao': canh, 'dau': [r[2] for r in rows[:2]]}
        if canh: print(pid, x['handle'], len(rows), loai, '⚠️', '; '.join(canh))
    c.close()
    luu_tt(tt)
    print('kiểm xong', len(ds), '| có cảnh báo:', sum(1 for x in ds if tt[str(x['profile_id'])]['kiem']['canh_bao']))


def b_thu(ds, tt):
    def thu(x):
        url = (tt[str(x['profile_id'])].get('kiem', {}).get('dau') or [None])[0]
        if not url: return x['profile_id'], None, False, 'không có video'
        p = subprocess.run([YT, '--ignore-config', '--js-runtimes', 'node', '--simulate', '--no-warnings', '-q', url],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
        return x['profile_id'], url, p.returncode == 0, (p.stderr.strip().splitlines() or [''])[-1][:150]
    viec = [x for x in ds if 'thu' not in tt.get(str(x['profile_id']), {})]
    with ThreadPoolExecutor(2) as ex:
        for pid, url, ok, loi in ex.map(thu, viec):
            tt[str(pid)]['thu'] = {'url': url, 'ok': ok, 'loi': '' if ok else loi}
            if not ok: print('LỖI', pid, url, loi)
    luu_tt(tt)
    print('thử tải OK', sum(1 for x in ds if tt[str(x['profile_id'])].get('thu', {}).get('ok')), '/', len(ds))


def b_bat(ds, tt):
    from mcp import may
    for x in ds:
        pid = x['profile_id']; t = tt.get(str(pid), {})
        k = t.get('kiem', {})
        if t.get('bat') == 'ok': continue
        if k.get('cho', 0) < IT_NHAT or k.get('loai', {}).get('video'):
            print(pid, 'CHƯA BẬT:', k.get('canh_bao')); continue
        cfg = may.json_tool('schedule_get', {'profile': pid})['config']
        may.json_tool('schedule_save', {'profile': pid, 'enabled': True, **{kk: cfg[kk] for kk in KHOA}})
        g = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [kk for kk in KHOA if g.get(kk) != cfg.get(kk)] + ([] if g['enabled'] else ['enabled'])
        t['bat'] = 'ok' if not sai else f'lệch {sai}'
        t['bat_luc'] = datetime.now().isoformat(timespec='seconds')
        print(pid, t['bat'], g['timeSlots'])
        luu_tt(tt)


def b_ghi(ds, tt):
    tep = os.path.join(DA, 'data', 'kenh_youtube.json')
    sao = tep.replace('.json', '_truoc_lo_21-10.json')
    if not os.path.exists(sao): shutil.copy2(tep, sao)
    assert os.path.exists(sao)
    k = json.load(open(tep, encoding='utf-8'))
    co = {m['profile_id'] for m in k['phan_cong']}
    c = db()
    at = {pid: ((json.loads(ta or '{}').get('user') or {}).get('uniqueId')) for pid, ta in c.execute('select id, tiktok_account from profiles')}
    them = []
    for x in ds:
        pid = x['profile_id']; t = tt.get(str(pid), {})
        if t.get('bat') != 'ok' or pid in co: continue
        m = {'profile_id': pid, 'ten_profile': x['ten_profile'], 'tiktok': f'@{at.get(pid)}', 'key': 'link người dùng gửi 21/10/2026 (7 lô)',
             'kenh': x['kenh'], 'channel_id': x['channel_id'], 'ten_kenh': x['ten_kenh'], 'quoc_gia': x['quoc_gia'], 'sub': x['sub'],
             'view_trung_vi_30_shorts_moi': x['view_trung_vi'],
             'lich': {'khung_gio': x['gio'], 'postOrder': 'popular', 'aiTargetLang': 'en', 'bat_ngay': t['bat_luc'][:10],
                      'hang_doi_luc_bat': t['kiem']['cho'], 'mui_gio': 'Giờ máy (UTC+7). 2 slot/acc cách ~12 giờ, luật 16/10.'}}
        if x['canh_bao']:
            m['ngoai_le'] = f"Người dùng chọn ngày 21/10/2026; {'; '.join(x['canh_bao'])}. Link dòng {x['stt_link']}/145."
        them.append(m)
    k['phan_cong'] += them
    json.dump(k, open(tep, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('phan_cong mới:', len(them), '→ tổng', len(k['phan_cong']), '| sao lưu:', sao)


if __name__ == '__main__':
    buoc = {'luu': b_luu, 'nap': b_nap, 'kiem': b_kiem, 'thu': b_thu, 'bat': b_bat, 'ghi': b_ghi}
    if len(sys.argv) != 2 or sys.argv[1] not in buoc:
        sys.exit(__doc__)
    ds, tt = doc()
    buoc[sys.argv[1]](ds, tt)
