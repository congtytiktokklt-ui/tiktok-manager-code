"""22/10/2026: thêm 2 kênh ít Shorts nhưng nhiều video dài (@LetsDoThis123, @zmyh3350; lô link 21/10 dòng 75, 70)
với chức năng CHIA PHẦN của app, cài giống 6 acc lô 1 đang chia (88, 90, 106, 132, 133, 47): contentType both,
video > 10 phút cắt phần 5 phút, đăng mọi phần liền nhau trong cùng slot.

Chọn acc: 7 lô đã hết acc trống (00:50 22/10 một phiên khác gán kênh cho 544 acc còn lại) → người dùng chọn 2 acc
folder 1 (ngoài 7 lô) đã đăng nhập, chưa có link; acc Nord ít nhất trong lô link, id tăng.
Giờ: 2 slot cách ~12 giờ, luật 16/10 với slot coi như kéo dài 25 phút (tối đa ~11 phần × 2 phút).
Ghi thêm vào data/phan_bo_21-10.json + data/ap_dung_21-10.json để `ap_dung_2110.py ghi` gộp vào kenh_youtube.json.

    python -X utf8 them_kenh_dai_2210.py thu     # chỉ in acc + giờ
    python -X utf8 them_kenh_dai_2210.py chay    # lưu tắt → nạp → kiểm → thử tải → bật
    python -X utf8 them_kenh_dai_2210.py nap-lai # nạp lại acc đã lưu mà chưa có video dài → bật nếu có

Lần chạy đầu (22/10 00:59) bị bộ dừng tab /videos của phiên khác (ap_dung_2210.py nap, dừng MỌI yt-dlp đọc /videos
trên máy) giết → chỉ nạp được Shorts. nap-lai từ chối chạy khi còn tiến trình python nào có "nap" trong dòng lệnh.
"""
import json, os, sqlite3, subprocess, sys, time
from collections import Counter
from datetime import datetime
S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
from chia_2110 import thanh_pho, xep_gio, ten_lo, DB
STT = {75: 'folder 1', 70: 'folder 1'}   # dòng link → nơi nhận
CHIA = {'contentType': 'both', 'splitEnabled': True, 'splitMode': 'minutes', 'splitOverMinutes': 10,
        'splitPartMinutes': 5, 'splitPartCount': 3, 'splitRandomOne': False, 'forceMinDuration': False}
PB = os.path.join(DA, 'data', 'phan_bo_21-10.json')
TT = os.path.join(DA, 'data', 'ap_dung_21-10.json')
YT = os.path.join(os.environ['APPDATA'], 'tiktokmanager', 'bin', 'yt-dlp.exe')


def chon(c, pb):
    d12 = json.load(open(os.path.join(S, 'dong_lo12.json'), encoding='utf-8'))
    l1, l2 = {int(k) for k in d12['lo1']}, {int(k) for k in d12['lo2']}
    co_link = {pid for pid, url in c.execute('select profile_id, youtube_url from profile_schedules') if (url or '').strip()}
    acc = dict(c.execute('select username, label from nord_accounts'))
    dem = Counter(x['nord'] for x in pb['phan_bo'])
    ds = []
    for stt, lo in STT.items():
        trong = [(acc.get(u, '?'), pid) for pid, ta, u, f in c.execute(
                 'select id, tiktok_account, proxy_username, folder_id from profiles where deleted_at is null order by id')
                 if f == 1 and ten_lo(pid, l1, l2) is None and pid not in co_link and pid not in {p for _, p in ds}
                 and ((json.loads(ta or '{}').get('user') or {}).get('uniqueId'))]
        a, pid = min(trong, key=lambda t: (dem[t[0]], t[1]))
        dem[a] += 1
        ds.append((stt, pid))
    return ds


def nap_lai():
    import psutil
    from mcp import may
    from ap_dung_2110 import KHOA
    import nap68
    khac = [p.pid for p in psutil.process_iter(['name', 'cmdline']) if (p.info['name'] or '').lower().startswith('python')
            and any('nap' in x for x in (p.info['cmdline'] or [])[1:]) and p.pid != os.getpid()]
    if khac:
        sys.exit(f'còn tiến trình nạp khác {khac} (có bộ dừng /videos) → chờ nó xong')
    pb = json.load(open(PB, encoding='utf-8'))
    tt = json.load(open(TT, encoding='utf-8'))
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    for x in [x for x in pb['phan_bo'] if x['stt_link'] in STT]:
        pid = x['profile_id']; t = tt[str(pid)]
        if t.get('bat') == 'ok': continue
        kq, n, by = nap68.nap(may, pid)
        loai = dict(Counter(r[0] for r in c.execute("select video_type from channel_videos where profile_id = ? and auto = 0 "
                                                     "and status = 'pending'", (pid,))))
        t['nap'] = {'videoCount': n, 'byStatus': by, 'ket_qua': str(kq)[:150], 'lan': 2}
        t['kiem'].update(cho=sum(loai.values()), loai=loai)
        print(pid, x['handle'], 'nạp lại:', n, 'video', loai)
        if not loai.get('video'):
            print(pid, 'VẪN KHÔNG CÓ VIDEO DÀI → chưa bật'); continue
        g = may.json_tool('schedule_get', {'profile': pid})['config']
        may.json_tool('schedule_save', {'profile': pid, 'enabled': True, **{k: g[k] for k in KHOA}})
        g2 = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [k for k in KHOA if g2.get(k) != g.get(k)] + ([] if g2['enabled'] else ['enabled'])
        t['bat'] = 'ok' if not sai else f'lệch {sai}'
        t['bat_luc'] = datetime.now().isoformat(timespec='seconds')
        print(pid, 'bật', t['bat'], g2['timeSlots'], 'chia', g2['splitEnabled'], g2['splitOverMinutes'], g2['splitPartMinutes'])
        time.sleep(10)
    json.dump(tt, open(TT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    if sys.argv[1:] == ['nap-lai']:
        nap_lai(); sys.exit()
    if sys.argv[1:] not in (['thu'], ['chay']):
        sys.exit(__doc__)
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    pb = json.load(open(PB, encoding='utf-8'))
    tt = json.load(open(TT, encoding='utf-8'))
    tp = thanh_pho()
    ds = chon(c, pb)
    gio = xep_gio([pid for _, pid in ds], c, tp, keo_dai=25)
    host = dict(c.execute('select id, proxy_host from profiles'))
    acc = dict(c.execute('select username, label from nord_accounts'))
    user = dict(c.execute('select id, proxy_username from profiles'))
    ten = dict(c.execute('select id, name from profiles'))
    viec = []
    for stt, pid in ds:
        y = json.load(open(os.path.join(S, 'yt2110', f'{stt:03d}.json'), encoding='utf-8'))
        x = {'profile_id': pid, 'ten_profile': ten[pid], 'lo': STT[stt], 'nord': acc.get(user[pid]), 'server': host[pid],
             'thanh_pho': tp.get(host[pid]), 'gio': gio[pid], 'stt_link': stt, 'link_goc': y['link'],
             'kenh': f"https://www.youtube.com/{y['handle']}", 'handle': y['handle'], 'channel_id': y['channel_id'],
             'ten_kenh': y['ten_kenh'], 'sub': y['sub'], 'so_shorts': y['so_shorts'], 'view_trung_vi': y['trung_vi'],
             'quoc_gia': y.get('quoc_gia'),
             'canh_bao': [f"chỉ {y['so_shorts']} Shorts → đăng video dài, CHIA PHẦN (>10 phút cắt 5 phút, đăng mọi phần liền nhau)"]
                         + ([] if y.get('quoc_gia') else ['không ghi quốc gia'])}
        viec.append(x)
        print(pid, x['lo'], x['nord'], x['thanh_pho'], x['gio'], x['kenh'])
    if sys.argv[1] == 'thu':
        sys.exit()

    from mcp import may
    from luu_lich68 import cau_hinh
    import nap68
    for x in viec:
        pid = x['profile_id']; t = tt.setdefault(str(pid), {})
        cfg = {**cau_hinh(pid, x['kenh'], x['gio'], bat=False), **CHIA}
        may.json_tool('schedule_save', cfg)
        g = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [k for k in ('enabled', 'youtubeUrl', 'timeSlots', *CHIA) if g.get(k) != cfg[k]]
        t['luu'] = 'ok' if not sai else f'lệch {sai}'
        print(pid, 'lưu', t['luu'])
        if sai: continue
        t0 = time.time()
        kq, n, by = nap68.nap(may, pid)          # KHÔNG chạy bộ dừng /videos: cần video dài
        t['nap'] = {'videoCount': n, 'byStatus': by, 'giay': round(time.time() - t0), 'ket_qua': str(kq)[:150]}
        rows = c.execute("select video_type, video_url from channel_videos where profile_id = ? and auto = 0 and status = 'pending' "
                         "order by sort_seq, published_at, id", (pid,)).fetchall()
        t['kiem'] = {'cho': len(rows), 'loai': dict(Counter(r[0] for r in rows)), 'canh_bao': [], 'dau': [r[1] for r in rows[:2]]}
        print(pid, 'nạp', n, 'video', t['kiem']['loai'])
        p = subprocess.run([YT, '--ignore-config', '--js-runtimes', 'node', '--simulate', '--no-warnings', '-q', rows[0][1]],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
        t['thu'] = {'url': rows[0][1], 'ok': p.returncode == 0, 'loi': (p.stderr.strip().splitlines() or [''])[-1][:150]}
        print(pid, 'thử tải video đầu', t['thu'])
        if len(rows) < 10 or not t['thu']['ok']:
            print(pid, 'CHƯA BẬT'); continue
        from ap_dung_2110 import KHOA
        g = may.json_tool('schedule_get', {'profile': pid})['config']
        may.json_tool('schedule_save', {'profile': pid, 'enabled': True, **{k: g[k] for k in KHOA}})
        g2 = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [k for k in KHOA if g2.get(k) != g.get(k)] + ([] if g2['enabled'] else ['enabled'])
        t['bat'] = 'ok' if not sai else f'lệch {sai}'
        t['bat_luc'] = datetime.now().isoformat(timespec='seconds')
        print(pid, 'bật', t['bat'], g2['timeSlots'], 'chia', g2['splitEnabled'], g2['splitOverMinutes'], g2['splitPartMinutes'])
    pb['phan_bo'] += viec
    pb['bo'] = [b for b in pb['bo'] if b['stt'] not in STT]
    json.dump(pb, open(PB, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(tt, open(TT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('đã ghi', PB, TT)
