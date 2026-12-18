"""SOAT LOI NHANH 1 MAY (18/12, chi doc): dang bai 2h + loi, nick da/chua dang nhap, profile trong ngoai kho,
nick_moi, hop thu, server hong (socks/DIP/trung/cung acc), pool Nord, nghi 407.
    py -X utf8 scripts/soat_loi.py          (may kia: may_kia.py M2 "py -X utf8 scripts/soat_loi.py")"""
import json, sys, os, re, glob, collections, datetime as dt
sys.path.insert(0, 'scripts')
import warnings; warnings.filterwarnings('ignore')
import db_app, nord_chung
c = db_app.ket_noi(); q = lambda s, *a: c.execute(s, a).fetchall()
C = collections.Counter
now = dt.datetime.now(dt.timezone.utc)
iso = lambda h: (now - dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M')
print('== MAY', json.load(open('data/may.json', encoding='utf-8'))['ma_may'], dt.datetime.now().strftime('%H:%M'))
# 1) dang bai
print('[DANG] 2h:', dict(q("select result,count(*) from post_history where posted_at>=? group by 1", iso(2))),
      '| OK cuoi:', q("select max(posted_at) from post_history where result='success'")[0][0])
for e, n in q("select substr(coalesce(error,''),1,70),count(*) from post_history where posted_at>=? and result<>'success' group by 1 order by 2 desc limit 5", iso(2)): print('   ', n, e)
print('[LICH] bat:', q("select count(*) from profile_schedules where enabled=1")[0][0],
      '| video pending:', q("select count(*) from schedule_videos where status='pending'")[0][0] if q("select name from sqlite_master where name='schedule_videos'") else '?')
# 2) profile / nick
P = q("""select p.id, coalesce(p.tiktok_account,''), coalesce(p.cookie,''), coalesce(f.name,''), p.proxy_host, p.proxy_username
         from profiles p left join folders f on f.id=p.folder_id where p.deleted_at is null""")
co = [r for r in P if 'uniqueId' in r[1]]; chua = [r for r in P if 'uniqueId' not in r[1]]
gan = set()
for t in glob.glob('data/lo_*.json'):
    try:
        d = json.load(open(t, encoding='utf-8')); d = d.values() if isinstance(d, dict) else d
        gan |= {int(x['profile_id']) for x in d if isinstance(x, dict) and str(x.get('profile_id', '')).isdigit()}
    except Exception: pass
dk = set(json.load(open('data/buoi_sang/kho_dang_ky.json', encoding='utf-8')))
trong = [r for r in chua if r[0] not in gan]
print('[NICK] tong', len(P), '| co @', len(co), '| chua', len(chua), '(co nick gan', len(chua) - len(trong), ', trong', len(trong), ')')
print('   trong KHONG trong kho:', [r[0] for r in trong if r[0] not in dk and 'Acc' in r[3]][:60])
tt = json.load(open('data/nick_moi/trang_thai.json', encoding='utf-8'))
print('   nick_moi:', C(v.get('trang_thai') for v in tt.values()).most_common())
print('   loi:', C(str(v.get('loi') or '')[:55] for v in tt.values() if v.get('trang_thai') in ('cho_thu_lai', 'can_nguoi_xem')).most_common(6))
hop = os.path.join(os.path.expanduser('~'), 'Downloads', 'Acc tik tok')
print('   hop thu:', [(os.path.basename(f), sum(1 for d in open(f, encoding='utf-8-sig', errors='replace') if d.count('|') >= 3)) for f in glob.glob(os.path.join(hop, '*.txt'))])
# 3) server
dem = C(r[4] for r in P); dem2 = C((r[4], r[5]) for r in P)
khac = nord_chung.host_may_khac()
print('[SERVER] socks:', [r[0] for r in P if (r[4] or '').startswith('socks')][:40],
      '| DIP:', [r[0] for r in P if r[4] and nord_chung.la_dip(r[4])][:40])
print('   >2/server:', [(h, n) for h, n in dem.items() if h and n > 2][:10], '| cung server+acc:', [k for k, n in dem2.items() if k[0] and n > 1][:10])
print('   trung may khac (danh sach):', len([r for r in P if r[4] and set.__contains__(khac, r[4].lower())]))
print('   nord:', q("select n.label,count(p.id) from nord_accounts n left join profiles p on p.proxy_username=n.username and p.deleted_at is null group by n.id"))
for f in glob.glob('data/dieu_phoi/nghi_den*.txt'):
    try:
        m = float(open(f).read().strip())
        if m > now.timestamp(): print('   NGHI 407:', os.path.basename(f), dt.datetime.fromtimestamp(m).strftime('%H:%M'))
    except Exception: pass
