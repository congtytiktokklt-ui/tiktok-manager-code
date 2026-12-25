"""Chuoi tu dong 99 kenh -> profile (27/11/2026): loc -> tich xanh TikTok -> chot -> xep gio -> gan kenh -> BAT lich.

Nguoi dung 27/11: "tu bat luon" (cho phep BAT lich o cuoi, tung nick khi du dieu kien). Nick nao canh bao (it video, thu tai loi...)
thi de TAT va ghi ly do. Chay lai duoc (trang thai o data/chuoi_99/).

    py -X utf8 scripts/chuoi_99.py chuan-bi            # loc + tich xanh + chot 99 + xep gio + kiem gian cach -> ke_hoach.json (KHONG dung vao app)
    py -X utf8 scripts/chuoi_99.py chuan-bi --khong-tich-xanh   # (thu) bo qua buoc tich xanh, kenh >= 100k sub bi loai
    py -X utf8 scripts/chuoi_99.py ap-dung [pid,pid]   # luu lich TAT -> nap video -> kiem -> BAT, tung profile
    py -X utf8 scripts/chuoi_99.py ghi                 # ghi so kenh_youtube.json + link_DA_DUNG.txt
Kenh thua (khong co profile) -> du_phong; 4 profile chua login (id 9,11,22,82) gan sau.
"""
import json, os, re, shutil, sqlite3, sys, time, threading
from datetime import datetime
from urllib.parse import unquote
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
import tim_99_link as m   # dat t.DANH_GIA... sang thu muc tim_link_99
t = m.t
OUT = os.path.join(DA, 'data', 'chuoi_89')
os.makedirs(OUT, exist_ok=True)
KE_HOACH = os.path.join(OUT, 'ke_hoach.json')
TRANG_THAI = os.path.join(OUT, 'trang_thai.json')
DB = __import__("db_app").DB.replace(chr(92), "/")
SO_KENH = 99
SUB_TICH_XANH = 100_000
# 01/12: tran 3 phut (nguoi dung chot) — video <=3p dang nguyen, >3p cat 1 khuc 3p ngau nhien
CHIA = {'splitEnabled': True, 'splitMode': 'minutes', 'splitOverMinutes': 3, 'splitPartMinutes': 3, 'splitPartCount': 3,
        'splitRandomOne': True, 'forceMinDuration': False}
RE_TRE_EM = re.compile(r'(kids|baby|babies|nursery|toddler|cocomelon|moonbug|babybus|rhymes|preschool|cartoon|children|toy(?!ota)|hero ?cars|\bkid\b)', re.I)
# giai dau / su kien co ban quyen: dung luat 02_setup_acc.md ("tranh chu de de bi TikTok go")
RE_BAN_QUYEN = re.compile(r'(monster ?jam|motogp|formula ?1|\bf1\b|\bnba\b|\bnfl\b|\bufc\b|\bwwe\b|premier ?league|world ?cup|fifa)', re.I)
RE_CHU_LA = re.compile(r'[Ѐ-ӿ؀-ۿऀ-ॿ฀-๿぀-ヿ一-鿿가-힯]')
TU_AN = ('singh', 'sahoo', 'kumar', 'patel', 'sharma', 'shilpa', 'ranjith', 'dinesh', 'chandrashekar', 'pinki', 'desi',
         'bharat', 'hindi', 'india', 'telugu', 'tamil', 'bhai', 'thaitrick', 'nava fitness', 'navafitness')
CAC_NUOC_LOAI = tuple(t.NUOC_LOAI) + ('Indonesia', 'Malaysia')
# 27/11 nguoi dung thay kenh An Do lot vao: kiem them tieu de (chu Kannada/Tamil/Bengali..., tu dac thu An / Indonesia)
TU_KHU_VUC = ('rakhi', 'diwali', 'holi ', 'saree', 'blouse', 'lehenga', 'mehndi', 'mehendi', 'kurti', 'party wear', 'puja', 'bollywood',
              'kucing', 'mainan', 'membuat', 'resep', 'anjing', 'ayam ', 'desi ', 'hindi', 'tamil', 'telugu', 'bhai ', 'sadhu')
TEN_KHU_VUC = ('khan', 'kamala', 'siti', 'javeed', 'bd_', 'norhasanah', 'rit')


def tieu_de_la(k):
    """Ly do loai neu tieu de mau co chu khong phai Latin / tu dac thu An-Indonesia; None neu on."""
    mau = k.get('mau') or k.get('mau_ai') or []
    for s in mau:
        if sum(1 for ch in s if ch.isalpha() and ord(ch) > 0x24F) >= 3: return f'tieu de chu la: {s[:30]}'
    gop = ' ' + ' | '.join(mau).lower() + ' '
    for w in TU_KHU_VUC:
        if w in gop: return f'tieu de co tu khu vuc "{w.strip()}"'
    ten = ((k.get('ten') or '') + ' ' + (k.get('handle') or '')).lower()
    for w in TEN_KHU_VUC:
        if re.search(r'(^|[^a-z])' + re.escape(w), ten) and w != 'rit': return f'ten co "{w}"'
    if re.search(r'(^|[^a-z])rits?(creative|[^a-z]|$)', ten): return 'ten kieu An (rit)'
    return None


def doc_tt():
    return json.load(open(TRANG_THAI, encoding='utf-8')) if os.path.exists(TRANG_THAI) else {}


def luu_tt(x):
    json.dump(x, open(TRANG_THAI, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def ten_gon(k):
    x = re.sub(r'\b(shorts?|official|tv|channel|sa)\b', '', (k.get('ten') or '').lower())
    return re.sub(r'[^a-z0-9]', '', x)


def loc_so_bo(noi=False):
    """noi=True (kho_kenh, 25/12): kenh tre em / giai dau khong loai ngay ma danh dau can_xem → Gemini xem luat moi roi moi cho vao kho.
    Kenh dat -> loai kenh thieu nhi, chu la, kieu An, trung chu. Tra ve (con_lai, bi_loai {cid: ly_do})."""
    dd, bo = t.da_giao(), t.doc_bo()
    dat = None
    try:
        import kho_du_lieu
        if os.path.abspath(t.DANH_GIA) == os.path.abspath(kho_du_lieu.TEP_KENH):
            dat = [k for k in kho_du_lieu.doc_kenh_dat() if k['cid'] not in dd and k['cid'] not in bo]
    except Exception:
        dat = None
    if dat is None:
        cuoi = {k['cid']: k for k in t.doc_jsonl(t.DANH_GIA)}
        dat = [k for k in cuoi.values() if k.get('dat') and k['cid'] not in dd and k['cid'] not in bo]
    loai, con = {}, []
    thay_ten, thay_link = {}, {}
    for k in sorted(dat, key=lambda k: -(k.get('trung_vi_chung') or 0)):
        ten, h = k.get('ten') or '', (k.get('handle') or '')
        ly = None
        can_xem = not k.get('nguoi_chon') and any(r.search(ten) or r.search(h) for r in (RE_TRE_EM, RE_BAN_QUYEN))
        if any(h.lower().startswith(x) for x in MANUAL_LOAI): ly = 'Claude doc tay: loai'
        # 25/12: kenh nguoi dung tu bam Dung tren web (nguoi_chon) → khong chan vi tre em / giai dau
        elif can_xem and not noi and (RE_TRE_EM.search(ten) or RE_TRE_EM.search(h)): ly = 'kenh thieu nhi / hoat hinh tre em'
        elif can_xem and not noi and (RE_BAN_QUYEN.search(ten) or RE_BAN_QUYEN.search(h)): ly = 'chu de co ban quyen (giai dau / su kien)'
        elif RE_CHU_LA.search(ten): ly = 'ten chu la (Nga/Thai/Han...)'
        elif k.get('quoc_gia') in CAC_NUOC_LOAI: ly = 'kenh Nam A'
        elif any(w in (ten + ' ' + h).lower() for w in TU_AN): ly = 'ten kieu An / Nam A'
        elif tieu_de_la(k): ly = tieu_de_la(k)
        elif k.get('khong_loi') == 'cho_ai': ly = 'kenh khong loi chua ai cham'
        else:
            gon = ten_gon(k)
            links = {re.sub(r'^https?://(www\.)?', '', l).lower().rstrip('/') for l in (k.get('links') or []) if re.search(r'instagram|twitter|x\.com|twitch|facebook', l)}
            if gon in thay_ten: ly = f'trung chu voi {thay_ten[gon]}'
            elif links & set(thay_link): ly = f"trung chu (chung link MXH) voi {thay_link[next(iter(links & set(thay_link)))]}"
            elif not can_xem:   # kenh chua chac duoc dung thi khong chiem cho cua kenh cung chu
                thay_ten[gon] = k.get('handle')
                for l in links: thay_link[l] = k.get('handle')
        if ly: loai[k['cid']] = ly
        else: con.append({**k, 'can_xem': True} if can_xem else k)
    return con, loai


def tich_xanh(ds):
    """Chay kiem_tich_xanh (Chromium khong dang nhap) cho kenh >= 100k sub trong ds. Tra ve {cid: ket_luan}."""
    import kiem_tich_xanh as kx
    can = sorted((k for k in ds if (k.get('sub') or 0) >= SUB_TICH_XANH), key=lambda k: -(k.get('sub') or 0))
    kx.kenh_can_kiem = lambda: can
    print(f'Tich xanh: {len(can)} kenh >= {SUB_TICH_XANH:,} sub', flush=True)
    kx.chay()
    kq = kx.ket_qua()
    return {k['cid']: kq[k['cid']]['ket_luan'] for k in can if k['cid'] in kq}


def chot(ds, kq_tx, tich_xanh_bat=True):
    """Chon toi da SO_KENH kenh, chia deu chu de (vong tron); kenh Shorts uu tien truoc kenh chia phan."""
    nhom, loai = {}, {}
    for k in ds:
        if (k.get('sub') or 0) >= SUB_TICH_XANH:
            kl = kq_tx.get(k['cid']) if tich_xanh_bat else None
            if kl != 'giu': loai[k['cid']] = f'tich xanh: {kl or "chua kiem"}'; continue
        nhom.setdefault(m.chu_de_cua(k), []).append(k)
    for cd in nhom:
        nhom[cd].sort(key=lambda k: (bool(k.get('chia_phan')), -(k.get('trung_vi_chung') or 0)))
    chon = []
    while len(chon) < SO_KENH and any(nhom.values()):
        for cd in sorted(nhom, key=lambda c: -len(nhom[c])):
            if nhom[cd] and len(chon) < SO_KENH: chon.append(nhom[cd].pop(0))
    thua = [k for v in nhom.values() for k in v]
    return chon, thua, loai


def profile_co_acc():
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    ds = [r[0] for r in c.execute("select id from profiles where id between 104 and 203 and deleted_at is null and folder_id=2 "
                                  "and tiktok_account is not null and tiktok_account != '' "
                                  "and id not in (select profile_id from profile_schedules where youtube_url is not null and youtube_url != '') order by id")]
    host = {r[0]: (r[1] or '').split('.')[0] for r in c.execute('select id, proxy_host from profiles')}
    cu = []
    for pid, ts in c.execute('select s.profile_id, s.time_slots from profile_schedules s join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null'):
        cu.append((pid, [int(x[:2]) * 60 + int(x[3:]) for x in json.loads(ts)]))
    c.close()
    return ds, host, cu


def xep_gio(pids, chia, host, cu):
    """Moi profile 2 slot cach 12 gio (m, m+720). Rang buoc nhu kiem_gian_cach_0311: cung server >=20', cung thanh pho >=5',
    khung 3 phut <=6 slot, profile chia phan chiem 25 phut. Tham lam, rai deu theo 720/N phut."""
    city = {}
    for ct, lst in json.load(open(os.path.join(DA, 'data', 'nord_thanh_pho_us.json'), encoding='utf-8')).items():
        for s in lst: city[s['hostname'].split('.')[0]] = ct
    city.update(json.load(open(os.path.join(DA, 'data', 'sheet_tt_us', 'nord_host_city.json'), encoding='utf-8')))
    cho = {}   # pid -> (sv, ct, dai)
    def thong_tin(pid): return (host.get(pid), city.get(host.get(pid)), 25 if chia.get(pid) else 0)
    dat = []   # (phut, pid)
    for pid, ss in cu:
        cho[pid] = thong_tin(pid)
        dat += [(x, pid) for x in ss]
    dem = [0] * 1440
    for x, _ in dat:
        dem[x] += 1
    def can(a, b):
        sv = a[0] == b[0] and a[0]
        ct = a[1] and a[1] == b[1]
        return max(20 if sv else 0, 5 if ct else 0, a[2] if (sv or ct) else 0)
    def hop_le(x, pid):
        me = cho.get(pid) or thong_tin(pid)
        for y, q in dat:
            if q == pid: continue
            o = cho[q]
            d = (y - x) % 1440          # me bat dau truoc o d phut
            if d < can(me, o) or (1440 - d) % 1440 and (1440 - d) < can(o, me): return False
            if d == 0: return False
        for w in range(x - 2, x + 1):   # khung 3 phut bat dau tai w
            if sum(dem[(w + i) % 1440] for i in range(3)) + 1 > 6: return False
        return True
    ra, buoc = {}, 720 / max(1, len(pids))
    for i, pid in enumerate(pids):
        cho[pid] = thong_tin(pid)
        goc = int(i * buoc)
        for lech in range(720):
            x = (goc + lech) % 720
            if hop_le(x, pid) and hop_le((x + 720) % 1440, pid):
                break
        else:
            raise RuntimeError(f'khong xep duoc gio cho profile {pid}')
        for y in (x, x + 720):
            dat.append((y, pid)); dem[y] += 1
        ra[pid] = [f'{x // 60:02d}:{x % 60:02d}', f'{(x + 720) // 60:02d}:{(x + 720) % 60:02d}']
    return ra


RE_QUAN_SU = re.compile(r'\b(army|navy|marines?|military|soldiers?|war|wars|warships?|battle|battalion|tanks?|jets?|fighters?|bombers?|snipers?|special forces|seals?|air ?force|missiles?|aircraft|carrier|submarines?|weapons?|rifles?|combat|troops|paratroopers?|veterans?|drill sergeant|boot camp|infantry|howitzers?|artillery|ww2|wwii|world war|nato|pentagon|delta force|cadets?|medal of honor|f-?(15|16|22|35)|b-?(2|52)|a-?10|gunship|warfare|platoon|regiment|commandos?|ranger|rangers)\b', re.I)
RE_NAU_AN = re.compile(r'(recipe|cook|bbq|barbecue|grill|smok(e|ed|er|ing)|bak(e|ed|ing)|cake|pizza|burger|steak|chicken|beef|pork|ribs|brisket|food|meal|dinner|lunch|breakfast|dessert|pasta|sandwich|taco|soup|salad|air ?fryer|kitchen|chef|dough|bread|eggs?\b|cheese|potato|noodle|ramen|sauce|crispy|homemade|seasoning|roast|butter|pie\b|cookie|chocolate|milkshake)', re.I)
RE_LOAI_TIEU_DE = re.compile(r'(star wars|marvel|avengers|john wick|football|soccer|ufc|wwe|prank|bluey|lego)', re.I)
TU_AN_NHIEU = ('masala', 'paneer', 'jaldi', 'banao', 'sabzi', 'roti', 'chutney', 'bajji', 'amla', 'dosa', 'idli', 'biryani', 'tikka',
               'samosa', 'pakora', 'lassi', 'halwa', 'ladoo', 'datshi', 'schezwan', 'frankie', 'shami', 'udayipp', 'tadka', 'dal ', 'kitchenvlogs',
               'krathong', 'recipes vlog', 'vlogs')
# 27/11 Claude doc tay ke hoach: kenh sai chu de / game / phim / kenh An-Tho Nhi Ky / dan xe — loai han
MANUAL_LOAI = {'@steakshorts', '@bobsburgerssideorders', '@tanko_edits', '@recipebites24', '@akashbadger', '@murgiv', '@hellsangelsbikerbootc',
               '@warshipsworldgg', '@ajcookvideos8666', '@bluesapphire-u6o', '@hot--bread', '@jessieliu-j6k'}
BAT_LICH = '--bat' in sys.argv   # mac dinh KHONG bat lich (luat: hoi nguoi dung truoc khi bat)
QUOTA = {'quan su - chien tranh': 16, 'nau an - cong thuc': 15}   # 29/11: 58 kenh chu de moi (ok_5cd.json) + 31 quan su/nau an


def dung_chu_de(k):
    """Chu de THAT theo noi dung tieu de mau (khong theo tu khoa tim): quan su / nau an / None."""
    mau = k.get('mau') or []
    if not mau: return None
    n = len(mau)
    if sum(1 for s in mau if RE_LOAI_TIEU_DE.search(s)) >= max(2, n // 4): return None
    gop = ' ' + ' | '.join(mau).lower() + ' '
    if any(w in gop for w in TU_AN_NHIEU): return None
    qs = sum(1 for s in mau if RE_QUAN_SU.search(s))
    na = sum(1 for s in mau if RE_NAU_AN.search(s))
    if qs >= max(3, n // 2) and qs >= na: return 'quan su - chien tranh'
    if na >= max(3, n // 2): return 'nau an - cong thuc'
    return None   # 27/11 nguoi dung: 50 kenh quan su/army + nau an, khan gia My


def chot_quota(con, kq_tx, da_kiem):
    """Moi chu de lay du QUOTA kenh, kenh nho (< 100k sub, khong can soat tich xanh) lay truoc de do phai soat nhieu.
    Kenh >= 100k chi lay khi kq_tx[cid] == 'giu'; chua kiem (cid khong co trong da_kiem) thi cho vao danh sach can soat."""
    nhom = {cd: [] for cd in QUOTA}
    for k in con:
        cd = dung_chu_de(k)
        if cd in nhom: nhom[cd].append(k)
    chon, can_soat, loai = {}, [], {}
    for cd, ds in nhom.items():
        ds.sort(key=lambda k: ((k.get('sub') or 0) >= SUB_TICH_XANH, bool(k.get('chia_phan')), -(k.get('trung_vi_chung') or 0)))
        ok = []
        for k in ds:
            if len(ok) >= QUOTA[cd]: break
            if (k.get('sub') or 0) >= SUB_TICH_XANH:
                if k['cid'] not in da_kiem: can_soat.append(k); ok.append(k); continue
                if kq_tx.get(k['cid']) != 'giu': loai[k['cid']] = f'tich xanh: {kq_tx.get(k["cid"])}'; continue
            ok.append(k)
        chon[cd] = ok
    return chon, can_soat, loai


def chuan_bi(khong_tich_xanh=False):
    con, loai1 = loc_so_bo()
    print(f'Dat {len(con) + len(loai1)} kenh -> loai so bo {len(loai1)}, con {len(con)}', flush=True)
    kq_tx, loai2 = {}, {}
    for vong in range(6):
        import kiem_tich_xanh as kx
        kq_tx = {x['cid']: x['ket_luan'] for x in kx.ket_qua().values()}
        chon, can_soat, loai2 = chot_quota(con, kq_tx, set(kq_tx))
        thieu = {cd: QUOTA[cd] - len(v) for cd, v in chon.items()}
        print(f'Vong {vong + 1}: chon { {cd: len(v) for cd, v in chon.items()} }, can soat tich xanh {len(can_soat)}', flush=True)
        if khong_tich_xanh or not can_soat: break
        tich_xanh(can_soat)
    ds_chon = [k for v in chon.values() for k in v]
    tx_chua = [k for k in ds_chon if (k.get('sub') or 0) >= SUB_TICH_XANH and kq_tx.get(k['cid']) != 'giu']
    if tx_chua: print('!!! con kenh lon chua soat/khong giu:', [k.get('handle') for k in tx_chua], flush=True)
    chon = {cd: [k for k in v if k not in tx_chua] for cd, v in chon.items()}
    # xen ke quan su / nau an de profile ke nhau khac chu de
    hang = [list(v) for v in chon.values()]
    import collections
    cuoi = {k['cid']: k for k in t.doc_jsonl(t.DANH_GIA)}; dd = t.da_giao()
    moi = collections.OrderedDict()
    import kiem_tich_xanh as kx2
    kq2 = {x['cid']: x['ket_luan'] for x in kx2.ket_qua().values()}
    for cid in json.load(open(os.path.join(DA, 'data', 'chuoi_99', 'ok_5cd.json'), encoding='utf-8')):
        k = cuoi.get(cid)
        if not k or cid in dd: continue
        if (k.get('sub') or 0) >= SUB_TICH_XANH and kq2.get(cid) != 'giu': print('bo (tich xanh):', k.get('handle')); continue
        moi.setdefault(m.chu_de_cua(k), []).append(k)
    for v in moi.values(): v.sort(key=lambda k: (bool(k.get('chia_phan')), -(k.get('trung_vi_chung') or 0)))
    hang += [v for v in moi.values()]
    print('Chu de moi:', {cd: len(v) for cd, v in moi.items()}, flush=True)
    xen = []
    for i in range(max(len(h) for h in hang)):
        for h in hang:
            if i < len(h): xen.append(h[i])
    pids, host, cu = profile_co_acc()
    n = min(len(pids), len(xen))
    gan = list(zip(pids[:n], xen[:n]))
    chia = {pid: bool(k.get('chia_phan')) for pid, k in gan}
    gio = xep_gio([p for p, _ in gan], chia, host, cu)
    dem_goi = {}
    kh = {'tao_luc': datetime.now().isoformat(timespec='seconds'), 'so_profile_co_acc': len(pids), 'so_gan': n, 'quota': QUOTA,
          'gan': [dict(pid=pid, handle=k.get('handle'), kenh=t.link(k), cid=k['cid'], ten=k.get('ten'), sub=k.get('sub'),
                       quoc_gia=k.get('quoc_gia'), chu_de=(dung_chu_de(k) or m.chu_de_cua(k)), chia=bool(k.get('chia_phan')), gio=gio[pid],
                       trung_vi=k.get('trung_vi_chung')) for pid, k in gan],
          'du_phong': [dict(handle=k.get('handle'), kenh=t.link(k), cid=k['cid'], ten=k.get('ten'), chu_de=(dung_chu_de(k) or m.chu_de_cua(k)), chia=bool(k.get('chia_phan'))) for k in xen[n:]],
          'loai': {**loai1, **loai2}}
    json.dump(kh, open(KE_HOACH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for x in kh['gan']: dem_goi[x['chu_de']] = dem_goi.get(x['chu_de'], 0) + 1
    print('Ke hoach:', len(kh['gan']), 'profile | theo chu de:', dem_goi, '| chia phan:', sum(1 for x in kh['gan'] if x['chia']),
          '| du phong:', len(kh['du_phong']), flush=True)
    print('Da ghi', KE_HOACH, flush=True)


def ap_dung(chi=None):
    import ap_dung_2411 as ad
    import nap68
    from mcp import may
    kh = json.load(open(KE_HOACH, encoding='utf-8'))
    tt = doc_tt()
    viec = [x for x in kh['gan'] if (not chi or x['pid'] in chi) and not tt.get(str(x['pid']), {}).get('xong')]
    print(f'AP DUNG {len(viec)} profile', flush=True)
    if any(not x['chia'] for x in viec):   # diet_videos giet yt-dlp doc tab /videos: kenh chia phan can video dai nen KHONG chay
        diet = threading.Thread(target=nap68.diet_videos, daemon=True); diet.start()
    try:
        for i, x in enumerate(viec, 1):
            pid = x['pid']; r = tt.setdefault(str(pid), {})
            print(f'--- {i}/{len(viec)} #{pid} -> {x["handle"]} {x["gio"]}', flush=True)
            try:
                mot(x, r, may, ad, nap68)
            except Exception as e:
                r['loi'] = repr(e)[:200]; print(f'  {pid}: LOI {e!r}', flush=True)
            luu_tt(tt)
            if ad.loi_tai_gan_day() >= 20:
                print('  >=20 bai loi tai trong 20 phut -> nghi 15 phut', flush=True); time.sleep(900)
            time.sleep(10)
    finally:
        nap68.dung.set()


def mot(x, r, may, ad, nap68):
    pid = x['pid']
    # 22/12: nick chua bat lich thi khong co bai nao sap dang → khong phai cho (dem 22/12 #1328, #1336 lam dung ca lo ~45 phut)
    dang_bat = (ad.db().execute('select enabled from profile_schedules where profile_id=?', (pid,)).fetchone() or [0])[0]
    while dang_bat and ad.gan_gio(x['gio']):   # luat vang 4: khong sua lich trong +-15 phut quanh gio dang
        print(f'  {pid}: trong +-15 phut quanh gio dang {ad.gan_gio(x["gio"])} -> cho 60 s', flush=True); time.sleep(60)
    c = ad.db()
    p = c.execute('select folder_id, is_running, tiktok_account from profiles where id=? and deleted_at is null', (pid,)).fetchone()
    c.close()
    if not p or p[0] != 2 or p[1] or not p[2]: r['loi'] = f'bo qua: profile khong hop le {p and p[:2]}'; print(' ', r['loi']); return
    cau = {'profile': pid, 'enabled': False, 'youtubeUrl': x['kenh'], 'timeSlots': x['gio'], 'caption': '', 'hashtags': '',
           'contentType': 'both' if x['chia'] else 'short', 'videoSource': 'youtube', 'useAiContent': True, 'aiTargetLang': 'en',
           'postOrder': 'popular', 'minViews': 0, 'maxViews': 0, 'splitEnabled': True, 'splitMode': 'minutes',
           'splitOverMinutes': 3, 'splitPartMinutes': 3, 'forceMinDuration': False, 'splitRandomOne': True}
    if x['chia']: cau.update(CHIA)
    may.json_tool('schedule_save', cau)
    g = may.json_tool('schedule_get', {'profile': pid})['config']
    sai = [k for k in ('enabled', 'youtubeUrl', 'timeSlots', 'postOrder', 'aiTargetLang', 'useAiContent', 'splitEnabled', 'contentType') if g.get(k) != cau[k]]
    if sai: r['loi'] = f'luu lech {sai}'; print(' ', r['loi']); return
    r['luu'] = 'ok'
    if r.get('nap'):   # chay lai / doi kenh: xoa hang cho cu roi nap lai
        may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'})
    for lan in (1, 2):
        t0 = time.time()
        kq, n, by = nap68.nap(may, pid)
        c = ad.db(); rows, loai = ad.hang_doi(c, pid); c.close()
        r['nap'] = {'videoCount': n, 'byStatus': by, 'giay': round(time.time() - t0), 'cho': len(rows), 'loai': loai}
        if (not x['chia']) and loai.get('video') and lan == 1:
            print(f'  {pid}: {loai["video"]} video dai lot vao Shorts -> xoa hang cho, nap lai')
            may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'}); continue
        break
    canh = []
    if len(rows) < ad.IT_NHAT: canh.append(f'chi {len(rows)} video cho')
    if x['chia'] and not loai.get('video'): canh.append('chia phan nhung KHONG co video dai')
    if (not x['chia']) and loai.get('video'): canh.append(f'{loai["video"]} video dai lot')
    if rows:
        ok, loi = ad.thu_tai(rows[0][2]); r['thu'] = {'url': rows[0][2], 'ok': ok, 'loi': '' if ok else loi}
        if not ok: canh.append('thu tai LOI: ' + loi)
    r['canh'] = canh
    print(f'  [{time.strftime("%H:%M:%S")}] {pid} {x["handle"]}: {len(rows)} video cho {loai} {"CANH BAO " + "; ".join(canh) if canh else "OK"}', flush=True)
    if canh: print(f'  {pid}: CHUA BAT (de TAT)', flush=True); return
    if not BAT_LICH:
        r['xong'] = True; r['bat'] = 'de_tat'; print(f'  {pid} LUU TAT OK, cho nguoi dung duyet roi moi bat', flush=True); return
    cf2 = may.json_tool('schedule_get', {'profile': pid})['config']
    may.json_tool('schedule_save', {'profile': pid, 'enabled': True, **{k: cf2[k] for k in ad.KHOA}})
    g2 = may.json_tool('schedule_get', {'profile': pid})['config']
    sai = [k for k in ad.KHOA if g2.get(k) != cf2.get(k)] + ([] if g2['enabled'] else ['enabled'])
    r['bat'] = 'ok' if not sai else f'lech {sai}'; r['bat_luc'] = datetime.now().isoformat(timespec='seconds'); r['xong'] = (r['bat'] == 'ok')
    print(f'  {pid} BAT {r["bat"]} gio {g2["timeSlots"]}', flush=True)


def ghi():
    kh = json.load(open(KE_HOACH, encoding='utf-8')); tt = doc_tt()
    tep = os.path.join(DA, 'data', 'kenh_youtube.json'); sao = tep.replace('.json', '_truoc_chuoi89_2911.json')
    if not os.path.exists(sao): shutil.copy2(tep, sao)
    k = json.load(open(tep, encoding='utf-8'))
    f = open(os.path.join(DA, 'data', 'tim_link_2110', 'link_DA_DUNG.txt'), 'a', encoding='utf-8'); n = 0
    for x in kh['gan']:
        r = tt.get(str(x['pid']), {})
        if not r.get('luu') or r.get('ghi'): continue
        cu = next((e for e in k['phan_cong'] if e.get('profile_id') == x['pid']), None)
        if cu:   # doi kenh: cat muc cu sang kenh_da_dung
            k.setdefault('kenh_da_dung', []).append({'kenh': cu.get('kenh'), 'channel_id': cu.get('channel_id'), 'ten_kenh': cu.get('ten_kenh'),
                'profile_id': x['pid'], 'ngay_doi': '2026-11-29', 'ly_do': 'Nghi noi dung AI / khong dung chu de - nguoi dung yeu cau go 27/11', 'sub': cu.get('sub')})
            k['phan_cong'].remove(cu)
        k['phan_cong'].append({'profile_id': x['pid'], 'kenh': x['handle'], 'channel_id': x['cid'], 'ten_kenh': x['ten'], 'sub': x['sub'],
                               'quoc_gia': x['quoc_gia'], 'loai': 'chia_phan' if x['chia'] else 'shorts', 'link': x['kenh'], 'slots': x['gio'],
                               'ngay_gan': '2026-11-29', 'chu_de': x['chu_de'], 'bat': r.get('bat')})
        f.write(f"{x['kenh']}\tprofile {x['pid']}\tlay 2026-11-29 (chuoi_89)\n"); r['ghi'] = True; n += 1
    f.close()
    json.dump(k, open(tep, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); luu_tt(tt)
    print('da ghi so', n, 'profile | sao luu', sao)


def bat():
    """BAT lich cho profile da luu TAT OK, khong canh bao, kenh khong trung profile khac (nguoi dung 29/11: 'lam xong thi bat lich luon')."""
    import ap_dung_2411 as ad
    from mcp import may
    kh = json.load(open(KE_HOACH, encoding='utf-8')); tt = doc_tt()
    c0 = ad.db(); dung = {}
    for pid, u in c0.execute("select profile_id, youtube_url from profile_schedules where youtube_url is not null and youtube_url != ''"):
        mm = re.search(r'youtube\.com/(@[^/?]+|channel/[^/?]+)', u or '')
        if mm: dung.setdefault(unquote(mm.group(1)).lower(), set()).add(pid)   # 09/12: kenh ten Han/Nhat app luu %xx
    c0.close(); n = 0
    hoan = []   # profile dang trong +-15 phut gio dang: lam sau, khong chan ca luot
    for x in kh['gan']:
        pid = x['pid']; r = tt.setdefault(str(pid), {})
        if r.get('luu') != 'ok' or r.get('canh') or r.get('bat') == 'ok' or r.get('loi'): print(f'  {pid}: bo qua (luu={r.get("luu")}, canh={r.get("canh")}, bat={r.get("bat")}, loi={r.get("loi")})'); continue
        h = unquote(x['handle']).lower()
        if dung.get(h, set()) - {pid}: print(f'  {pid}: TRUNG kenh {h} voi profile {dung[h] - {pid}} -> KHONG bat'); continue
        if ad.gan_gio(x['gio']): print(f'  {pid}: gan gio dang -> hoan lai', flush=True); hoan.append(x); continue
        cf = may.json_tool('schedule_get', {'profile': pid})['config']
        if unquote(cf.get('youtubeUrl') or '').lower().find(h) < 0: print(f'  {pid}: kenh trong app khac ke hoach ({cf.get("youtubeUrl")}) -> KHONG bat'); continue
        may.json_tool('schedule_save', {'profile': pid, 'enabled': True, **{k: cf[k] for k in ad.KHOA}})
        g2 = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [k for k in ad.KHOA if g2.get(k) != cf.get(k)] + ([] if g2['enabled'] else ['enabled'])
        r['bat'] = 'ok' if not sai else f'lech {sai}'; r['xong'] = r['bat'] == 'ok'; r['bat_luc'] = datetime.now().isoformat(timespec='seconds'); luu_tt(tt)
        print(f'  {pid} BAT {r["bat"]} {g2["timeSlots"]}', flush=True); n += 1; time.sleep(3)
    print('da bat', n, 'profile; hoan lai', len(hoan))
    if hoan and not getattr(bat, 'lan2', False):   # cho het cua so +-15 phut roi chay lai cac profile da hoan
        bat.lan2 = True
        for _ in range(40):
            if not any(ad.gan_gio(x['gio']) for x in hoan): break
            time.sleep(60)
        bat()


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == 'chuan-bi': chuan_bi('--khong-tich-xanh' in a)
    elif a[0] == 'ap-dung': ap_dung({int(v) for v in a[1].split(',')} if len(a) > 1 else None)
    elif a[0] == 'bat': bat()
    elif a[0] == 'ghi': ghi()
    else: sys.exit(__doc__)
