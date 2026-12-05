"""Lô link 21/10/2026: chia kênh (yt2110/*.json) cho acc chưa có link của 7 lô + xếp 2 giờ đăng/acc. Chỉ đọc DB.

Chia: 1 kênh → 1 acc. Chia đều theo lô (vòng tròn qua các lô còn acc trống: lô nào hết chỗ thì phần dư sang lô khác);
trong 1 lô lấy xen kẽ theo acc Nord, id tăng dần. Kênh lỗi / không có Shorts / trùng thì bỏ.
Giờ: 2 slot/acc cách 11–13 giờ (ưu tiên 12), luật 16/10 so với MỌI lịch đang bật + acc vừa xếp: chung server ≥20 phút,
chung thành phố ≥5 phút, ≤5 slot khác trong ±2 phút (chặt hơn ≤6/3 phút). Chọn chỗ thưa nhất (đếm slot ±30 phút) vì luật
15/10 của người dùng: rải cả ngày, không dồn đêm. Ghi data/phan_bo_21-10.json.

    python -X utf8 chia_2110.py          # in kế hoạch + kiểm luật, ghi file
"""
import json, os, random, sqlite3, sys, glob, urllib.parse
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding='utf-8')
S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
DB = __import__("db_app").DB.replace(chr(92), "/")
OUT = os.path.join(DA, 'data', 'phan_bo_21-10.json')
IT_SHORTS = 10        # kênh ít hơn bấy nhiêu Shorts thì bỏ
LO = [('Lô 3', 238, 337), ('Lô 4', 338, 437), ('Lô 5', 438, 587), ('Lô 6', 588, 887), ('Lô 7', 888, 987)]


def phut(t): return int(t[:2]) * 60 + int(t[3:5])
def hhmm(m): m %= 1440; return f'{m // 60:02d}:{m % 60:02d}'
def kc(a, b): d = abs(a - b) % 1440; return min(d, 1440 - d)


def ten_lo(pid, l1, l2):
    if pid in l1: return 'Lô 1'
    if pid in l2: return 'Lô 2'
    for t, a, b in LO:
        if a <= pid <= b: return t
    return None


def thanh_pho():
    ban = json.load(open(os.path.join(DA, 'data', 'nord_thanh_pho_us.json'), encoding='utf-8'))
    tp = {s['hostname']: c for c, ds in ban.items() for s in ds}
    for ngan, c in json.load(open(os.path.join(DA, 'data', 'sheet_tt_us', 'nord_host_city.json'), encoding='utf-8')).items():
        tp.setdefault(f'{ngan}.proxy.nordvpn.com', c)
    return tp


def kenh_dung_duoc():
    dung, bo = [], []
    for f in sorted(glob.glob(os.path.join(S, 'yt2110', '*.json'))):
        y = json.load(open(f, encoding='utf-8'))
        ly_do = y.get('bo') or y.get('loi') or (None if (y.get('so_shorts') or 0) >= IT_SHORTS else f"chỉ {y.get('so_shorts')} Shorts")
        if ly_do:
            bo.append({'stt': y['stt'], 'link': y['link'], 'ly_do': ly_do})
            continue
        canh = []
        sub = y.get('sub') or 0
        if sub > 100_000: canh.append(f'sub {sub:,} > 100k')
        elif sub < 10_000: canh.append(f'sub {sub:,} < 10k')
        if y.get('quoc_gia') and y['quoc_gia'] != 'United States': canh.append(f"quốc gia {y['quoc_gia']}")
        if not y.get('quoc_gia'): canh.append('không ghi quốc gia')
        tt = [x for x in y.get('links', []) if 'tiktok' in x.lower()] + y.get('tiktok_trong_html', [])
        if tt: canh.append(f'có TikTok riêng: {tt[0]}')
        if (y.get('so_shorts') or 0) < 40: canh.append(f"ít Shorts ({y['so_shorts']})")
        y['canh_bao'] = canh
        dung.append(y)
    return dung, bo


def chon_acc(n, c):
    """n acc chưa có link, chia đều theo lô (vòng tròn), trong lô xen kẽ acc Nord. Trả [(pid, lô)] theo thứ tự chọn."""
    d12 = json.load(open(os.path.join(S, 'dong_lo12.json'), encoding='utf-8'))
    l1, l2 = {int(k) for k in d12['lo1']}, {int(k) for k in d12['lo2']}
    co_link = {pid for pid, url in c.execute('select profile_id, youtube_url from profile_schedules') if (url or '').strip()}
    acc = dict(c.execute('select username, label from nord_accounts'))
    trong = defaultdict(lambda: defaultdict(list))   # lô → acc Nord → [pid]
    for pid, ta, user in c.execute('select id, tiktok_account, proxy_username from profiles where deleted_at is null order by id'):
        lo = ten_lo(pid, l1, l2)
        u = ((json.loads(ta or '{}').get('user') or {}).get('uniqueId')) if ta else None
        if lo and u and pid not in co_link:
            trong[lo][acc.get(user, '?')].append(pid)
    hang = {}
    for lo, theo_acc in trong.items():   # xen kẽ acc Nord trong lô
        ds, nhom = [], [list(v) for _, v in sorted(theo_acc.items())]
        while any(nhom):
            for g in nhom:
                if g: ds.append(g.pop(0))
        hang[lo] = ds
    thu_tu = sorted(hang)
    print('Acc chưa có link theo lô:', {lo: len(hang[lo]) for lo in thu_tu})
    chon = []
    while len(chon) < n and any(hang.values()):
        for lo in thu_tu:
            if hang[lo] and len(chon) < n:
                chon.append((hang[lo].pop(0), lo))
    return chon


def xep_gio(moi, c, tp, keo_dai=0):
    """moi: [pid] → {pid: [slot1, slot2]} theo luật; in thống kê.

    keo_dai (phút): acc chia phần video dài đăng nhiều phần liền nhau sau slot → coi slot chiếm [m, m + keo_dai]
    khi xét luật chung server/thành phố với slot khác.
    """
    host = dict(c.execute('select id, proxy_host from profiles where deleted_at is null'))
    dem = [0] * 1440
    theo_host, theo_tp = defaultdict(list), defaultdict(list)
    for pid, ts in c.execute('select profile_id, time_slots from profile_schedules where enabled = 1'):
        for t in json.loads(ts or '[]'):
            m = phut(t)
            dem[m] += 1
            theo_host[host.get(pid)].append(m)
            if tp.get(host.get(pid)): theo_tp[tp[host.get(pid)]].append(m)
    truoc = Counter(m // 60 for m in range(1440) for _ in range(dem[m]))

    def duoc_cua(pid):
        """[phút → được đặt slot không] cho 1 acc, tính 1 lần."""
        chan = [False] * 1440
        for x in theo_host[host.get(pid)]:
            for d in range(-19 - keo_dai, 20): chan[(x + d) % 1440] = True
        for x in theo_tp[tp.get(host.get(pid))] if tp.get(host.get(pid)) else []:
            for d in range(-4 - keo_dai, 5): chan[(x + d) % 1440] = True
        return [not chan[m] and sum(dem[(m + d) % 1440] for d in range(-2, 3)) <= 5 for m in range(1440)]

    kq = {}
    rng = random.Random(2110)
    thu_tu = list(moi)
    rng.shuffle(thu_tu)
    for pid in thu_tu:
        tot = None
        duoc = duoc_cua(pid)
        tai = [sum(dem[(m + d) % 1440] for d in range(-30, 31)) for m in range(1440)]
        for m1 in range(1440):
            if not duoc[m1]: continue
            for lech in (0, -20, 20, -40, 40, -60, 60):
                m2 = (m1 + 720 + lech) % 1440
                if not duoc[m2]: continue
                diem = tai[m1] + tai[m2] + abs(lech) / 20 + rng.random() * 0.5
                if tot is None or diem < tot[0]: tot = (diem, m1, m2)
        if tot is None:
            print('KHÔNG XẾP ĐƯỢC', pid); continue
        for m in tot[1:]:
            dem[m] += 1
            theo_host[host.get(pid)].append(m)
            if tp.get(host.get(pid)): theo_tp[tp[host.get(pid)]].append(m)
        kq[pid] = sorted(hhmm(m) for m in tot[1:])
    sau = Counter(m // 60 for m in range(1440) for _ in range(dem[m]))
    print('Slot đang bật theo giờ VN (trước → sau):', ' '.join(f'{h:02d}h:{truoc[h]}→{sau[h]}' for h in range(24)))
    print(f'Tổng {sum(truoc.values())} → {sum(sau.values())} bài/ngày')
    return kq


def kiem_luat(c, tp, them):
    """Kiểm toàn bộ lịch bật + lịch mới theo luật 16/10. Trả danh sách vi phạm."""
    host = dict(c.execute('select id, proxy_host from profiles where deleted_at is null'))
    ds = [(pid, phut(t)) for pid, ts in c.execute('select profile_id, time_slots from profile_schedules where enabled = 1')
          for t in json.loads(ts or '[]')]
    ds += [(pid, phut(t)) for pid, ss in them.items() for t in ss]
    sai = []
    for i, (p, a) in enumerate(ds):
        for q, b in ds[i + 1:]:
            if p == q: continue
            d = kc(a, b)
            if host.get(p) == host.get(q) and d < 20 and (p in them or q in them): sai.append(('server', p, q, hhmm(a), hhmm(b)))
            elif tp.get(host.get(p)) and tp.get(host.get(p)) == tp.get(host.get(q)) and d < 5 and (p in them or q in them):
                sai.append(('thành phố', p, q, hhmm(a), hhmm(b)))
    for m in range(1440):
        n = sum(1 for _, x in ds if (x - m) % 1440 < 3)
        if n > 6 and any((x - m) % 1440 < 3 for p, x in ds if p in them): sai.append(('>6 bài/3 phút', hhmm(m), n))
    return sai


if __name__ == '__main__':
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    tp = thanh_pho()
    dung, bo = kenh_dung_duoc()
    print(f'Kênh dùng được: {len(dung)} | bỏ: {len(bo)}')
    for b in bo: print('  BỎ', b['stt'], b['link'].split('youtube.com/')[1], '→', b['ly_do'])
    chon = chon_acc(len(dung), c)
    print('Chia theo lô:', dict(Counter(lo for _, lo in chon)))
    gio = xep_gio([p for p, _ in chon], c, tp)
    host = dict(c.execute('select id, proxy_host from profiles where deleted_at is null'))
    acc = dict(c.execute('select username, label from nord_accounts'))
    user = dict(c.execute('select id, proxy_username from profiles'))
    ten = dict(c.execute('select id, name from profiles'))
    ket = []
    for y, (pid, lo) in zip(dung, chon):
        h = y['handle']
        url = (f'https://www.youtube.com/{h}/shorts' if h.isascii() else f"https://www.youtube.com/channel/{y['channel_id']}/shorts")
        ket.append({'profile_id': pid, 'ten_profile': ten.get(pid), 'lo': lo, 'nord': acc.get(user.get(pid)), 'server': host.get(pid),
                    'thanh_pho': tp.get(host.get(pid)), 'gio': gio.get(pid), 'stt_link': y['stt'], 'link_goc': y['link'], 'kenh': url,
                    'handle': h, 'channel_id': y.get('channel_id'), 'ten_kenh': y.get('ten_kenh'), 'sub': y.get('sub'),
                    'so_shorts': y.get('so_shorts'), 'view_trung_vi': y.get('trung_vi'), 'quoc_gia': y.get('quoc_gia'),
                    'canh_bao': y['canh_bao']})
    sai = kiem_luat(c, tp, {k['profile_id']: k['gio'] for k in ket if k['gio']})
    print('Vi phạm luật:', sai[:10] or 'không có')
    print('Acc Nord:', dict(Counter(k['nord'] for k in ket)), '| không rõ thành phố:', sum(1 for k in ket if not k['thanh_pho']))
    print('Kênh có cảnh báo:', sum(1 for k in ket if k['canh_bao']))
    json.dump({'ngay': '2026-10-21', 'nguon': 'data/link_21-10.txt', 'phan_bo': ket, 'bo': bo},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Ghi', OUT, len(ket), 'acc')
