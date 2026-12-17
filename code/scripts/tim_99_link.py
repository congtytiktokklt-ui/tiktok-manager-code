"""Tim 99 link kenh YouTube cho 99 nick US (27/11/2026), nhom thu cung + dong vat.

Dung lai toan bo bo loc cua tim_link_yt.py, them luat nguoi dung: video thuong duoi 5.000 view thi bo kenh
(trung vi view cua Shorts/video doc duoc >= 5000 va >= 10 video >= 5000 view). Ket qua rieng, khong tron voi
lo cu: data/tim_link_99/danh_gia.jsonl, key_xong.jsonl. Chay lai duoc, tu bo kenh/key da lam.

    py -X utf8 scripts/tim_99_link.py --muc-tieu 99          # tim toi khi du 99 kenh dat (chay nen, lau)
    py -X utf8 scripts/tim_99_link.py --bao-cao              # chi in danh sach dat + ghi link_99.txt
Buoc tich xanh (kenh >= 100k sub) khong chay o day: chay sau bang kiem_tich_xanh neu can.
"""
import argparse, json, os, sys

S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
import tim_link_yt as t

OUT = os.path.join(os.path.dirname(S), 'data', 'tim_link_99')
os.makedirs(OUT, exist_ok=True)
t.OUT = OUT
t.DANH_GIA = os.path.join(OUT, 'danh_gia.jsonl')
t.KEY_XONG = os.path.join(OUT, 'key_xong.jsonl')
t.VIEW_TOI_THIEU = 5000
t.TRUNG_VI_TOI_THIEU = 5000
# 27/11: nguoi dung muon >= 10 chu de nhieu nguoi My quan tam, de len xu huong. Chon chu de an toan (khong ban quyen giai dau,
# streamer, ruou, chinh tri), nhieu view tren YouTube Shorts/TikTok My. Moi chu de vai key; key xen ke giua cac chu de.
CHU_DE = {
    'thu cung - dong vat': ['funny animals', 'funny cats', 'funny dogs', 'cute puppies', 'animal rescue', 'wild animals', 'farm animals', 'horses', 'parrot', 'capybara'],
    'nau an - cong thuc': ['cooking', 'recipes', 'street food', 'baking', 'cake decorating', 'bbq', 'food challenge', 'easy recipes',
                           'quick recipes', 'air fryer recipes', 'meal prep', 'pasta recipes', 'chicken recipes', 'desserts', 'pizza',
                           'burgers', 'steak', 'breakfast ideas', 'cooking hacks', 'kitchen tips', 'homemade food', 'comfort food',
                           'american food', 'southern cooking', 'smoked bbq', 'sandwich', 'tacos', 'soup recipes', 'grilling', 'smoker', 'brisket', 'ribs', 'burger recipe', 'pizza recipe', 'cake recipe', 'cookies', 'bread baking', 'chicken wings', 'crockpot recipes', 'one pot meals', 'budget meals', 'copycat recipes', 'breakfast recipes', 'dinner ideas', 'thanksgiving recipes', 'holiday cooking'],
    'quan su - chien tranh': ['military', 'us army', 'army', 'us navy', 'air force', 'fighter jets', 'military vehicles', 'tanks',
                              'special forces', 'marines', 'war', 'military history', 'world war 2', 'warships', 'aircraft carrier',
                              'military training', 'soldiers', 'war documentary', 'weapons', 'military helicopter', 'war drones',
                              'navy seals', 'bomber', 'submarine', 'army basic training', 'military aviation', 'military life', 'boot camp', 'drill sergeant', 'us marines', 'navy ships', 'military humor', 'military facts', 'army vehicles', 'fighter pilot', 'ww2 history', 'vietnam war', 'military technology', 'battleship', 'military parade', 'veterans', 'sniper'],
    'satisfying - phuc hoi': ['satisfying', 'oddly satisfying', 'restoration', 'pressure washing', 'cleaning', 'slime', 'kinetic sand', 'asmr'],
    'game vui': ['minecraft funny moments', 'roblox funny moments', 'gta funny moments', 'beamng', 'fortnite funny', 'video game ranking', 'gaming shorts', 'minecraft shorts', 'roblox shorts', 'gaming memes', 'game clips'],
    'meo vat - DIY': ['life hacks', 'diy', 'crafts', 'woodworking', 'gadgets', 'home organizing', 'tiny house', 'home decor'],
    'khoa hoc - su that': ['science experiments', 'fun facts', 'facts', 'space', 'history', 'chemistry', 'physics', "how it's made", 'science', 'amazing facts', 'did you know', 'human body facts', 'physics experiments', 'ocean facts'],
    'hai - fail': ['fails', 'epic fails', 'funny fails', 'dad jokes', 'comedy skits', 'pov', 'memes', 'reaction', 'funny clips', 'funny moments', 'try not to laugh', 'funny videos'],
    'xe - may moc': ['cars', 'monster truck', 'car detailing', 'rc car', 'car restoration', 'motorcycle', 'trucks', 'construction machines'],
    'the hinh - suc khoe': ['fitness', 'gym', 'workout', 'yoga', 'home workout', 'calisthenics', 'motivation', 'running'],
    'xep hang - quiz': ['tier list', 'ranking', 'quiz', 'riddles', 'brain teasers', 'trivia', 'would you rather', 'guess the'],
    'ao thuat - mo hinh': ['magic tricks', 'illusions', 'lego', 'stop motion', 'marble run', 'domino', 'miniature', 'paper craft',
                           'balloon twisting tutorial', 'card trick reveal', 'closeup magic', 'miniature diorama build', 'coin trick magic', 'wood model kit'],
    'thien nhien - sinh ton': ['survival', 'bushcraft', 'camping', 'fishing', 'nature', 'ocean', 'travel', 'weather',
                               'solo bushcraft shelter', 'primitive survival build', 'campfire cooking wilderness', 'off grid cabin solo', 'car camping rain', 'deep sea creatures', 'ice fishing camping', 'wilderness catch and cook'],
    've - nghe thuat': ['drawing', 'painting', 'art', 'sculpture', '3d printing', 'calligraphy', 'clay', 'origami',
                        'pottery wheel satisfying', 'polymer clay miniature', 'woodturning bowl', 'spray paint art', 'metal sculpture diy', 'palette knife painting'],
    'nha cua - xay dung': ['house framing', 'concrete finishing satisfying', 'tile work diy', 'carpentry tricks', 'roofing timelapse', 'bricklaying master', 'tiny home build', 'excavator skill'],
    'xe nho - cam trai': ['cozy car camping', 'stealth van build', 'micro camper tour', 'suv camping solo', 'truck camper build', 'minivan camper conversion', 'winter vanlife rain', 'camper trailer diy'],
}
# 16/12 bo sung tu khoa ngach hep tuoi cho nhom manh
_TUOI_1612 = {
    'quan su - chien tranh': ['marine corps reality', 'military survival training', 'navy diver training', 'combat medic training', 'aircraft carrier flight deck', 'military field rations', 'stealth bomber', 'military engineering'],
    'nau an - cong thuc': ['easy breakfast rolls', 'cast iron skillet recipes', 'sheet pan dinner', 'street tacos recipe', 'crispy potato recipe', '5 minute snack ideas', 'garlic butter steak', 'baked pasta recipe'],
    'meo vat - DIY': ['clever woodworking jig', 'bamboo diy project', 'tool hack workshop', 'small space storage hack', 'glue gun crafts diy', '3d printed gadgets', 'home repair hacks', 'metalworking tricks'],
    'hai - fail': ['wholesome pranks shorts', 'dad fail moments', 'instant karma fails', 'gym fails funny', 'cat vs cucumber funny', 'unexpected twist comedy', 'golf fails funny', 'workplace comedy skits'],
}
for _cd16, _ks16 in _TUOI_1612.items():
    CHU_DE.setdefault(_cd16, [])
    CHU_DE[_cd16] += [k for k in _ks16 if k not in CHU_DE[_cd16]]
# 29/11: tu khoa AI de xuat (Claude ghi moi toi theo chu de hieu qua) + trong so chu de → chu de tot tim truoc, chu de cam bo
def _doc(tep, md):
    try: return json.load(open(os.path.join(os.path.dirname(S), 'data', tep), encoding='utf-8'))
    except (OSError, ValueError): return md
for _cd, _ks in _doc('tu_khoa_tim_kenh.json', {}).items():
    CHU_DE.setdefault(_cd, [])
    CHU_DE[_cd] += [k for k in _ks if k not in CHU_DE[_cd]]
_dg = _doc('danh_gia_chu_de.json', {})
_cam = set(_dg.get('cam', ['khac'])); _w = _dg.get('trong_so', {})
_thu_tu = sorted((cd for cd in CHU_DE if cd not in _cam), key=lambda cd: -float(_w.get(cd, 1.0)))
_n = max(len(v) for v in CHU_DE.values())
# chu de trong so >= 1.5 duoc 2 key moi vong, < 0.6 thi 1 key moi 2 vong
t.KEY_GOC = []
for i in range(_n * 4):
    for cd in _thu_tu:
        w = float(_w.get(cd, 1.0)); j = i if w >= 1.5 else (i // 2 if w >= 0.6 else i // 4)
        if (w >= 1.5 or i % 2 == 0 or w >= 0.6) and j < len(CHU_DE[cd]) and CHU_DE[cd][j] not in t.KEY_GOC:
            t.KEY_GOC.append(CHU_DE[cd][j])
# 01/12: kho_kenh.tim truyen CHI_CHU_DE="a|b" khi chu de tot/dang thu thieu kenh → chi tim key cua chu de do
if os.environ.get('CHI_CHU_DE'):
    _chi = set(os.environ['CHI_CHU_DE'].split('|'))
    t.KEY_GOC = [k for k in t.KEY_GOC if any(k in CHU_DE.get(cd, []) for cd in _chi)]
t.thu_tu_key = lambda key: 0   # giu thu tu xen ke, khong uu tien theo CHU_DE_MANH
TEN_CHU_DE = {k: cd for cd, v in CHU_DE.items() for k in v}
t.DUOI = ['shorts', 'compilation', 'funny shorts']


DUOI_MO_RONG = ('viral shorts', 'shorts 2026', 'best shorts')
DUOI_GOC = tuple(t.DUOI)


def chon_duoi(goc, duoi, xong):
    if any(f'{g} {d}' not in xong for d in duoi for g in goc):
        return duoi
    for d in DUOI_MO_RONG:
        if any(f'{g} {d}' not in xong for g in goc):
            return [d]
    return []


def chu_de_cua(k):
    g = (k.get('key') or '')
    # 04/12: --chi-chu-de tim them duoi 'videos' → them vao day, neu khong kenh tim bang 'xxx videos' bi xep nham 'khac'
    for d in sorted(set(t.DUOI) | set(DUOI_GOC) | set(DUOI_MO_RONG) | {'videos'}, key=len, reverse=True):
        if g.endswith(' ' + d): g = g[:-len(d) - 1]; break
    return TEN_CHU_DE.get(g, 'khac')


def bao_cao(toi_da=99):
    """Chon toi_da kenh dat, chia deu giua cac chu de (vong tron, kenh trung vi view cao truoc)."""
    cuoi = {k['cid']: k for k in t.tung_dong(t.DANH_GIA)}
    dat = [k for k in cuoi.values() if k.get('dat')]
    nhom = {}
    for k in sorted(dat, key=lambda k: -(k.get('trung_vi_chung') or 0)):
        nhom.setdefault(chu_de_cua(k), []).append(k)
    chon = []
    while len(chon) < toi_da and any(nhom.values()):
        for cd in list(nhom):
            if nhom[cd] and len(chon) < toi_da: chon.append(nhom[cd].pop(0))
    with open(os.path.join(OUT, 'link_99.txt'), 'w', encoding='utf-8') as f:
        for k in chon: f.write(t.link(k) + '\n')
    for i, k in enumerate(chon, 1):
        print(i, t.link(k), '|', k.get('ten'), '| sub', k.get('sub'), '| trung vi', k.get('trung_vi_chung'),
              '| >=5k', k.get('shorts_1k'), '+', k.get('dai_1k'), '|', chu_de_cua(k), '| chia phan' if k.get('chia_phan') else '')
    dem = {}
    for k in dat: dem[chu_de_cua(k)] = dem.get(chu_de_cua(k), 0) + 1
    print('Dat theo chu de:', dem)
    print('Tong dat:', len(dat), '| da chon:', len(chon), '| da danh gia:', len(cuoi))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--muc-tieu', type=int, default=130)  # tim du 130 roi chon 99 can bang chu de
    ap.add_argument('--luong', type=int, default=4)
    ap.add_argument('--bao-cao', action='store_true')
    ap.add_argument('--chi-chu-de', nargs='+', default=[], help='chi tim cac chu de nay (cach nhau dau phay), vd "quan su,nau an"')
    a = ap.parse_args()
    if a.chi_chu_de:
        raw_cd = ' '.join(a.chi_chu_de)
        chon_cd = [x.strip() for x in raw_cd.split(',') if x.strip()]
        ds = [v for cd, v in CHU_DE.items() if any(x in cd for x in chon_cd)]
        if not ds:
            ap.error('Khong khop chu de da chon')
        if ds:
            n2 = max(len(v) for v in ds)
            t.KEY_GOC = [v[i] for i in range(n2) for v in ds if i < len(v)]
            t.DUOI = ['shorts']   # 06/12: chi Short
            print('Chi tim', chon_cd, '->', len(t.KEY_GOC), 'tu khoa', flush=True)
    # 16/12: neu toan bo key trong KEY_GOC x DUOI da chay het trong key_xong.jsonl -> mo rong them hau to moi
    _kx = {k.get('key') for k in t.doc_jsonl(t.KEY_XONG)}
    if not a.bao_cao:
        if not t.KEY_GOC:
            sys.exit("Khong co tu khoa dung pham vi yeu cau")
        t.DUOI = chon_duoi(t.KEY_GOC, t.DUOI, _kx)
        if not t.DUOI:
            print("Da het tu khoa trong pham vi nay. Chi xet lai kenh cu.")
        t.chay(a.muc_tieu, a.luong, tich_xanh=False)
    bao_cao()
