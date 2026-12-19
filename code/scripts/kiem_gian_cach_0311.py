"""Kiểm giãn cách giờ đăng (CHỈ ĐỌC): chung server >=20 phút, chung thành phố >=5 phút, khung 3 phút <=6 slot.
Profile bật chia phần chiếm 25 phút kể từ giờ hẹn → profile cùng thành phố/server không được bắt đầu trong 25 phút đó.
19/12: chỉ lịch chia phần KHÔNG phải 'short' mới chiếm 25' (lịch short đăng xong p95 4–5 phút; xem xep_gio.chiem_25).
    python -X utf8 scripts/kiem_gian_cach_0311.py [id,id,...]   # liệt kê chi tiết vi phạm có dính các id này"""
import json, os, sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUNG_SV, CUNG_CITY, KHUNG, TOI_DA, DAI = 20, 5, 3, 6, 25
city = {}
for ct, lst in json.load(open(os.path.join(DA, 'data', 'nord_thanh_pho_us.json'), encoding='utf-8')).items():
    for s in lst: city[s['hostname'].split('.')[0]] = ct
city.update(json.load(open(os.path.join(DA, 'data', 'sheet_tt_us', 'nord_host_city.json'), encoding='utf-8')))
c = sqlite3.connect(f"file:{__import__('db_app').DB.replace(chr(92), '/')}?mode=ro", uri=True)
P = {}
for pid, name, host, ts, chia, loai in c.execute("select p.id,p.name,p.proxy_host,s.time_slots,s.split_enabled,s.content_type from profile_schedules s "
                                                 "join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null"):
    h = (host or '').split('.')[0]
    # 19/12: chiem 25' chi lich chia phan khong phai 'short' (xep_gio.chiem_25: Shorts dang xong p95 4-5')
    dai = DAI if (chia and (loai or 'both') != 'short') else 0
    P[pid] = dict(ten=name, sv=h, ct=city.get(h), dai=dai, ss=[int(t[:2]) * 60 + int(t[3:]) for t in json.loads(ts)])
print('profile bật lịch:', len(P), '| slot:', sum(len(v['ss']) for v in P.values()), '| không rõ thành phố:', sum(1 for v in P.values() if not v['ct']))
f = lambda m: f'{m // 60:02d}:{m % 60:02d}'
def khoang(a, b):   # khoảng cách vòng 24h từ slot a (bắt đầu) đến b: b - a trong [0,1440)
    return (b - a) % 1440
vp = []
ds = [(m, pid) for pid, v in P.items() for m in v['ss']]
ds.sort()
for i, (m, a) in enumerate(ds):
    for m2, b in ds[i + 1:] + [(x + 1440, y) for x, y in ds[:i]]:
        if m2 - m > 60: break
        if a == b: continue
        d = m2 - m
        # a bắt đầu trước b d phút; a chiếm P[a]['dai'] phút → b phải bắt đầu sau >= max(ngưỡng, dai)
        for dk, mo_ta in ((CUNG_SV, 'cùng server'), (CUNG_CITY, 'cùng thành phố')):
            chung = P[a]['sv'] == P[b]['sv'] if dk == CUNG_SV else (P[a]['ct'] and P[a]['ct'] == P[b]['ct'])
            if not chung: continue
            can = max(dk, P[a]['dai'])
            if d < can:
                vp.append((a, b, f(m), f(m2 % 1440), d, can, mo_ta, P[a]['ct'])); break
# khung 3 phút
tren = [(m, sum(1 for x, _ in ds if (x - m) % 1440 < KHUNG)) for m in range(1440)]
qua = [(f(m), n) for m, n in tren if n > TOI_DA]
print('vi phạm giãn cách:', len(vp), '| khung 3 phút >6 slot:', len(qua), qua[:5])
chon = {int(x) for x in sys.argv[1].split(',')} if len(sys.argv) > 1 else set()
for a, b, ma, mb, d, can, mt, ct in vp:
    if not chon or a in chon or b in chon:
        print(f'  #{a} {ma} → #{b} {mb}: cách {d} phút (cần ≥{can}) {mt} {ct or ""}')
