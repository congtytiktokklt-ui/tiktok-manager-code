"""Tìm link kênh YouTube theo quy trình search_link_youtube.docx (21/10/2026).

Mỗi kênh phải qua đủ 4 bước của quy trình:
  a. Dành cho khán giả nước ngoài (chủ yếu Mỹ): tiêu đề + mô tả là tiếng Anh (langdetect >= 0.9), không phải chữ
     Hindi/Ả Rập/Hàn...; loại kênh ghi quốc gia Nam Á và kênh có >= 15% tiêu đề là tiếng Hindi viết chữ Latin
     (chạy thử 21/10: kênh Ấn Độ tiêu đề tiếng Anh nhưng nội dung cho khán giả Ấn chiếm gần nửa số đạt).
  b. Kho video > 40 (trang About) và "có nhiều video trên 1000 view": trong 60 Shorts mới nhất có >= MIN_1K video
     từ 1000 view trở lên. Mức 10 lấy theo kênh ví dụ trong quy trình (@FomoFeed1: 10/60, view TB 917 vẫn hợp lệ),
     nên không loại theo view TB (chỉ ghi lại để xem).
     Bổ sung 23/10: máy chỉ đăng được video đang có trong kênh (app không tự nạp video mới, 2 bài/ngày), lô 22/10 có
     kênh chỉ 18 Shorts. Kho đếm theo video thật đọc được: Shorts + video dài (tab /videos, đọc khi Shorts < 60 hoặc
     thiếu video >= 1000 view) >= 41, video >= 1000 view tính cả hai tab. Kênh có đọc video dài → 'chia_phan'
     (nạp cả video dài, bật chia phần; người dùng 21/10: "ít short nhưng có rất nhiều video dài, tool có chức năng chia").
     Bỏ kênh tiêu đề lặp / chỉ có hashtag (tieu_de_nghi).
  c. Chưa có trên TikTok: trang About/mô tả không có link TikTok, và @ của kênh (cùng vài biến thể) trên TikTok
     không phải tài khoản đang đăng bài: loại khi có tích xanh, >= 10 video hoặc >= 1000 follower, hoặc 3–9 video mà
     tên gần giống kênh / bio nhắc YouTube hay tên kênh (xem tiktok_trung). Dưới 3 video thì giữ (tài khoản bỏ trống).
     Kênh >= 100k sub còn tìm theo tên trong ô tìm kiếm TikTok (kiem_tich_xanh.py, chạy cuối `chay`): có TikTok tích
     xanh hoặc chính chủ >= 100k follower dưới @ khác → bỏ (người dùng 22–23/10).
  d. Không trùng: data/kenh_youtube.json, lịch trong app, các file link đã dùng.

Kênh lấy từ tìm kiếm kênh YouTube (bộ lọc Kênh, gl=US) theo danh sách key trong KEY_GOC x DUOI.
Kết quả từng kênh ghi nối vào data/tim_link_2110/danh_gia.jsonl, chạy lại thì bỏ qua kênh và key đã làm, trừ kênh
chấm theo luật cũ (pb < PHIEN_BAN): kênh đạt chưa giao + kênh bị loại "ít Shorts" được xét lại. Kênh đã đạt (đã xuất
file) mà nay trượt thì ghi vào link_BO.json, không sửa danh_gia. Kênh đã giao cho profile không bao giờ xét lại.

    python -X utf8 scripts/tim_link_yt.py --muc-tieu 1000      # tìm tới khi đủ 1000 kênh đạt
    python -X utf8 scripts/tim_link_yt.py --kiem-lai           # kiểm lại mọi link chưa dùng ngay trước khi giao
    python -X utf8 scripts/tim_link_yt.py --bao-cao            # chỉ xuất lại txt + xlsx từ kết quả đã có
"""
import argparse, glob, json, os, re, sqlite3, sys, threading, time, urllib.parse
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor, wait, as_completed, FIRST_COMPLETED

if sys.stdout and hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
sys.path.insert(0, S)
from about68 import tim, chu   # duyệt ytInitialData (đã dùng cho lô 68, 21/10)

import yt_dlp
from yt_dlp.extractor.youtube import _base
from curl_cffi import requests as cr
from langdetect import DetectorFactory, detect_langs

DetectorFactory.seed = 0
_base.INNERTUBE_CLIENTS['web']['INNERTUBE_CONTEXT']['client']['gl'] = 'US'   # kết quả tìm kiếm theo khu vực Mỹ

OUT = os.path.join(DA, 'data', 'tim_link_2110')
DANH_GIA = os.path.join(OUT, 'danh_gia.jsonl')
KEY_XONG = os.path.join(OUT, 'key_xong.jsonl')
LINK_BO = os.path.join(OUT, 'link_BO.json')   # {cid: {link, ly_do, ngay}}: kênh đạt nhưng bỏ sau khi xuất (vd TikTok tích xanh)
GUI_MAY_KHAC = os.path.join(OUT, 'link_GUI_MAY_KHAC.json')   # {cid: {link, may, ngay, ...}}: đã giao máy khác (gui_link_may_khac.py)
DESKTOP = next((p for p in (os.path.join(os.path.expanduser('~'), 'OneDrive', 'Desktop'), os.path.join(os.path.expanduser('~'), 'Desktop')) if os.path.isdir(p)), os.path.join(os.path.expanduser('~'), 'Desktop'))   # 26/11: Desktop may nay nam trong OneDrive
DB = __import__("db_app").DB.replace(chr(92), "/")
NGUON_TRANH = [
               os.path.join(DA, 'data', 'link_may_2_21-10.txt'),
               os.path.join(DA, 'data', 'link_21-10.txt'),
               os.path.join(DA, 'data', 'kenh_youtube.json'),
               os.path.join(DA, 'data', 'kenh_youtube_truoc_lo_21-10.json'),
               os.path.join(DA, 'data', 'trao_doi_may_1.json')]

MIN_VIDEO, MIN_1K, MAX_KQ_TIM = 41, 10, 100
VIEW_TOI_THIEU = 1000   # 27/11: mức view tính là "video có view" (script tim_99_link.py nâng lên 5000); mặc định giữ 1000
TRUNG_VI_TOI_THIEU = 0  # 27/11: >0 thì view trung vị của video đọc được phải >= mức này (người dùng: video dưới 5k view thì bỏ kênh)
SHORTS_DU = 60     # 60 Shorts ≈ 30 ngày với 2 bài/ngày; ít hơn thì đọc thêm tab video dài
SHORTS_TOI_THIEU = 30   # 06/12 nguoi dung: chi lam Short (video thuong duoi 15p khong tinh) → kenh phai co >= 30 trong 60 Shorts moi nhat
PHIEN_BAN = 2      # 23/10: luật b tính cả video dài + tiêu đề lặp + TikTok cùng @ tích xanh
NUOC_NOI_TIENG_ANH = ('United States', 'United Kingdom', 'Canada', 'Australia', 'New Zealand', 'Ireland')
NUOC_LOAI = ('India', 'Pakistan', 'Bangladesh', 'Nepal', 'Sri Lanka')
TEN_NUOC_LOAI = dict(zip(('IN', 'PK', 'BD', 'NP', 'LK'), NUOC_LOAI))   # mã nước của YouTube API
TU_HINDI = set('''ka ki ke kya hai hain nahi nhi ye yeh aaj wala wali bhai bhaiya didi yaar masti desi bhabhi ghar kar karo
mera meri tera teri apna apni hum tum aur bhi mein ko gaya gayi kaise kyun kuch sab bahut accha acha pyaar dost mummy
bharat hindi marathi tamil telugu bhojpuri punjabi bengali gujarati bollywood swami bhagwan mahadev jai shri ji diwali
holi india indian pakistan pakistani bangla urdu wale jio duniya rajput yadav kumar sharma'''.split())
TU_HINDI_DINH = ('marathi', 'bhojpuri', 'punjabi', 'bollywood', 'mahadev', 'bhagwan', 'telugu', 'bengali', 'gujarati',
                 'pakistan', 'hindi', 'bhabhi', 'bhaiya')   # dính trong hashtag/từ ghép; không có 'indian', 'desi' (dính trong 'indiana', 'design')

KEY_GOC = [
    'funny', 'memes', 'funny memes', 'ranking', 'tier list', 'funny animals', 'funny cats', 'funny dogs', 'cute puppies',
    'cute kittens', 'pets', 'parrot', 'hamster', 'bunny', 'wild animals', 'animal rescue', 'farm animals', 'horses',
    'lego', 'lego build', 'stop motion', 'satisfying', 'oddly satisfying', 'asmr', 'slime', 'kinetic sand', 'cleaning',
    'pressure washing', 'restoration', 'woodworking', 'diy', 'crafts', 'life hacks', 'gadgets', 'tech review',
    'unboxing', 'toys', 'hot wheels', 'rc car', 'monster truck', 'cars', 'car detailing', 'motorcycle', 'trucks',
    'cooking', 'food', 'street food', 'baking', 'cake decorating', 'recipes', 'bbq', 'food challenge', 'mukbang',
    'pranks', 'fails', 'epic fails', 'reaction', 'comedy skits', 'pov', 'storytime', 'dad jokes', 'magic tricks',
    'science experiments', 'facts', 'fun facts', 'history', 'space', 'geography', 'math', 'physics', 'chemistry',
    'riddles', 'brain teasers', 'quiz', 'drawing', 'painting', 'art', 'calligraphy', 'sculpture', '3d printing',
    'minecraft', 'roblox', 'fortnite', 'gta', 'gaming clips', 'beamng', 'video game ranking', 'pokemon', 'anime',
    'nba', 'basketball', 'football', 'soccer', 'baseball', 'golf', 'boxing', 'mma', 'wrestling', 'skateboarding',
    'fishing', 'hunting', 'camping', 'survival', 'bushcraft', 'gardening', 'plants', 'nature', 'ocean', 'aquarium',
    'knots', 'tools', 'construction', 'machines', 'engineering', 'factory', 'how it\'s made', 'trains', 'planes',
    'military', 'weather', 'travel', 'dance', 'music covers', 'piano', 'guitar', 'drums', 'singing', 'movie clips',
    'movie facts', 'tv shows', 'celebrities', 'podcast clips', 'motivation', 'fitness', 'gym', 'workout', 'yoga',
    'makeup', 'nails', 'hair', 'fashion', 'sneakers', 'tiny house', 'home decor', 'organizing', 'kids', 'baby',
    'family vlog', 'parenting', 'dinosaurs', 'sharks', 'snakes', 'reptiles', 'insects', 'birds', 'frogs',
    'magic the gathering', 'pokemon cards', 'collectibles', 'coins', 'treasure hunting', 'metal detecting', 'gold',
    'jewelry', 'watches', 'knife', 'lockpicking', 'puzzles', 'rubik\'s cube', 'domino', 'marble run', 'paper craft',
    'origami', 'clay', 'miniature', 'tiny food', 'candy', 'ice cream', 'chocolate', 'coffee', 'drinks', 'cocktails',
]
DUOI = ['shorts', 'funny shorts', 'ranking', 'compilation']
# Thứ tự tìm key theo view TikTok đo 24/10 (scripts/bao_cao_view.py, hệ số so cùng lô; số liệu sớm, chỉ đổi thứ tự,
# không bỏ chủ đề nào): chủ đề mạnh tìm trước, chủ đề yếu dồn cuối.
CHU_DE_MANH = {'tier list', 'ranking', 'video game ranking', 'anime', 'horses', 'memes', 'basketball', 'animal rescue',
               'mma', 'pets', 'monster truck', 'cars', 'farm animals', 'recipes', 'wild animals', 'cute puppies'}
CHU_DE_YEU = {'cooking', 'food', 'restoration', 'comedy skits', 'mukbang', 'pranks', 'gadgets', 'lego', 'dad jokes',
              'funny memes'}


def thu_tu_key(key):
    g = next((key[:-len(d) - 1] for d in sorted(DUOI, key=len, reverse=True) if key.endswith(' ' + d)), key)
    return 0 if g in CHU_DE_MANH or key.endswith(' ranking') else 2 if g in CHU_DE_YEU else 1


def khoa(url):
    m = re.search(r'youtube\.com/(@[^/?\s"\'\\]+|channel/UC[\w-]{22})', url or '')
    if not m: return None
    k = urllib.parse.unquote(m.group(1))
    return k.lower() if k.startswith('@') else k.split('/')[1]   # channel_id giữ hoa/thường


def bo_tranh():
    """{handle chữ thường hoặc channel_id: nguồn} từ các file link + lịch trong app."""
    biet = {}
    for f in NGUON_TRANH:
        if not os.path.exists(f):
            continue
        txt = open(f, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'youtube\.com/[^\s"\'<>]+', txt):
            if khoa(m.group(0)): biet.setdefault(khoa(m.group(0)), os.path.basename(f))
        for cid in re.findall(r'"channel_id":\s*"(UC[\w-]{22})"', txt):
            biet.setdefault(cid, os.path.basename(f))
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    for pid, url in c.execute('select profile_id, youtube_url from profile_schedules'):
        if khoa(url): biet.setdefault(khoa(url), f'lịch profile {pid}')
    c.close()
    return biet


# ---------- gọi mạng ----------
_tl = threading.local()
_nghi_den = [0.0]          # YouTube báo 429 / "not a bot" → mọi luồng nghỉ tới mốc này
_khoa_nghi = threading.Lock()


def ss():
    if not hasattr(_tl, 's'):
        _tl.s = cr.Session(impersonate='chrome')
        _tl.s.cookies.set('PREF', 'hl=en&gl=US', domain='.youtube.com')
        _tl.s.cookies.set('CONSENT', 'YES+1', domain='.youtube.com')
    return _tl.s


def ss_tt(moi=False):
    """Phiên riêng cho TikTok. TikTok chặn theo phiên (cookie), phiên mới gọi lại được ngay."""
    if moi or not hasattr(_tl, 'tt'):
        _tl.tt = cr.Session(impersonate='chrome')
    return _tl.tt


def cho_yt():
    while time.time() < _nghi_den[0]:
        time.sleep(5)


def bi_chan(ly_do):
    with _khoa_nghi:
        if time.time() > _nghi_den[0]:
            _nghi_den[0] = time.time() + 600
            print(f'!!! YouTube chặn ({ly_do}) → nghỉ 10 phút', flush=True)


def so(x):
    m = re.search(r'([\d,.]+)\s*([KMB]?)', x or '')
    if not m: return 0 if re.search(r'\bno\b', x or '', re.I) else None
    n = float(m.group(1).replace(',', ''))
    return int(n * {'': 1, 'K': 1e3, 'M': 1e6, 'B': 1e9}[m.group(2)])


def sub_tu_trang(html):
    """So sub trong trang kenh: '287K subscribers' hoac '287 thousand subscribers' (YouTube doi cach ghi 12/2026)."""
    m = re.search(r'([\d.,]+)\s*([KMB]|thousand|million|billion)?\s+subscribers?\b', html, re.I)
    return so(m.group(1) + (m.group(2) or '')[:1].upper().replace('T', 'K')) if m else None


def doc_about(cid):
    cho_yt()
    r = ss().get(f'https://www.youtube.com/channel/{cid}/about?hl=en&gl=US', timeout=30)
    if r.status_code == 429: bi_chan('429 trang About'); raise RuntimeError('429')
    if r.status_code == 404: return {'khong_ton_tai': True}
    goc = re.search(r'var ytInitialData = (\{.*?\});</script>', r.text, re.S)
    a = next(tim(json.loads(goc.group(1)), 'aboutChannelViewModel'), None) if goc else None
    if a is None and goc and r.status_code == 200: return {'khong_about': True}   # kênh "- Topic" tự tạo, không có About
    if a is None: raise RuntimeError(f'không thấy aboutChannelViewModel (HTTP {r.status_code})')
    links = [chu(l.get('channelExternalLinkViewModel', {}).get('link')) for l in a.get('links', [])]
    return dict(quoc_gia=a.get('country'), so_video=so(a.get('videoCountText')), tong_view=so(a.get('viewCountText')),
                mo_ta=(a.get('description') or '')[:1500], links=links,
                tiktok_html=sorted(set(re.findall(r'tiktok\.com(?:%2F|/)(?:%40|@)[A-Za-z0-9._]+', r.text))))


class _Im:   # yt-dlp: không in lỗi ra màn hình, lỗi vẫn raise về chỗ gọi
    def debug(self, m): pass
    warning = info = error = debug


# 11/12: YouTube bo o luot xem cu cua Shorts → yt-dlp tra view_count=None, moi kenh moi bi loai oan.
# Lay lai tu accessibilityText ("..., 2.6 thousand views - play Short") roi de yt-dlp doc nhu cu.
_rich_goc = yt_dlp.extractor.youtube._tab.YoutubeTabIE._rich_entries


def _rich_co_view(self, muc):
    r = ((muc or {}).get('content') or {}).get('shortsLockupViewModel')
    if r and not (r.get('overlayMetadata') or {}).get('secondaryText'):
        m = re.search(r', (No|[\d,.]+)(?: (thousand|million|billion))? views? - play Short$', r.get('accessibilityText') or '')
        if m:
            so = '0' if m[1] == 'No' else m[1] + {'thousand': 'K', 'million': 'M', 'billion': 'B', None: ''}[m[2]]
            r.setdefault('overlayMetadata', {})['secondaryText'] = {'content': so + ' views'}
    yield from _rich_goc(self, muc)


yt_dlp.extractor.youtube._tab.YoutubeTabIE._rich_entries = _rich_co_view


def doc_tab(cid, tab):
    """60 video mới nhất của tab 'shorts' / 'videos' → [(view, tiêu đề)]; kênh không có tab đó → []."""
    cho_yt()
    opt = {'extract_flat': True, 'playlistend': 60, 'quiet': True, 'no_warnings': True, 'skip_download': True,
           'ignoreconfig': True, 'logger': _Im()}
    try:
        with yt_dlp.YoutubeDL(opt) as y:
            d = y.extract_info(f'https://www.youtube.com/channel/{cid}/{tab}', download=False)
    except yt_dlp.utils.DownloadError as e:
        s = str(e)
        if f'does not have a {tab} tab' in s: return []
        # 21/12: '429' trong ma kenh (UCahH3l5sz429...) bi hieu nham la YouTube chan → nghi oan 10 phut moi lan, task dem bi cat
        if 'not a bot' in s or re.search(r'HTTP Error 429|Too Many Requests', s): bi_chan(s[:80]); raise
        raise
    kq = [(e.get('view_count'), e.get('title') or '') for e in (d.get('entries') or [])]
    if tab == 'shorts' and kq and all(v is None for v, _ in kq):   # 11/12: thay vi loai oan → bao loi, lan sau doc lai
        raise RuntimeError(f'khong doc duoc luot xem Shorts cua {cid} (YouTube doi giao dien?)')
    return kq


def tim_kenh(key):
    cho_yt()
    q = urllib.parse.quote_plus(key)
    opt = {'extract_flat': True, 'playlistend': MAX_KQ_TIM, 'quiet': True, 'no_warnings': True, 'ignoreconfig': True}
    with yt_dlp.YoutubeDL(opt) as y:
        d = y.extract_info(f'https://www.youtube.com/results?search_query={q}&sp=EgIQAg%253D%253D&hl=en&gl=US', download=False)
    return [dict(cid=e['channel_id'], handle=e.get('uploader_id'), ten=e.get('channel') or e.get('title'),
                 sub=e.get('channel_follower_count'), key=key) for e in (d.get('entries') or []) if e.get('channel_id')]


_khoa_tt = threading.Lock()
_tt_cuoi = [0.0]


def luot_tt(nghi=0):
    """Mọi lượt gọi TikTok qua đây: tối đa 1 lượt/giây cho cả máy; nghi > 0 thì cả máy nghỉ chừng ấy giây."""
    with _khoa_tt:
        if nghi:
            _tt_cuoi[0] = max(_tt_cuoi[0], time.time() + nghi)
            print(f'!!! TikTok chặn cả phiên mới → nghỉ gọi TikTok {nghi // 60} phút', flush=True)
            return
        t = _tt_cuoi[0] + 1.0 - time.time()
        if t > 0: time.sleep(t)   # giữ khoá khi ngủ: các luồng khác xếp hàng sau
        _tt_cuoi[0] = time.time()


def tiktok(u):
    """→ (ton_tai, thong_tin). Lỗi/captcha thì raise để lần sau kiểm lại."""
    for lan in range(2):   # trang không có dữ liệu: lần đầu do phiên bị đánh dấu → đổi phiên mới
        luot_tt()
        r = ss_tt(moi=lan > 0).get(f'https://www.tiktok.com/@{u}?lang=en', timeout=30)
        m = re.search(r'<script[^>]*id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', r.text, re.S)
        if m: break
    else:
        return tiktok_nhung(u)   # phiên mới vẫn bị: TikTok chặn trang hồ sơ theo IP (21/10 sau ~3000 lượt)
    d = json.loads(m.group(1))['__DEFAULT_SCOPE__'].get('webapp.user-detail', {})
    st = d.get('statusCode')
    if st in (10221, 209002): return False, None   # 209002: có tên nhưng không xem được (khoá/ẩn), không phải đối thủ
    if st not in (0, 10222):
        # 29/12: mã lạ (10202 @explains101) → hỏi thêm oembed: 400 = không có video công khai nào, không phải đối thủ
        luot_tt()
        o = ss_tt().get(f'https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{u}', timeout=30)
        if o.status_code == 400 and '"code":400' in o.text: return False, None
        raise RuntimeError(f'TikTok statusCode {st}')
    ui = d.get('userInfo', {})
    us, tk = ui.get('user', {}), ui.get('stats', {})
    return True, dict(u=us.get('uniqueId') or u, ten=us.get('nickname'), follower=tk.get('followerCount'),
                      video=tk.get('videoCount'), bio=(us.get('signature') or '')[:150], xanh=bool(us.get('verified')))


def tiktok_nhung(u):
    """Dự phòng khi trang hồ sơ bị chặn: oembed (400 = không có tài khoản hoặc không có video công khai) rồi trang
    nhúng /embed/@u (follower, tên, bio, tối đa ~13 video mới nhất → video là số tối thiểu, đủ cho ngưỡng 3/10).
    oembed có mà trang nhúng không đọc được thì video=None: tiktok_trung coi như đang đăng bài."""
    for lan in range(6):
        if lan: luot_tt(nghi=60 * lan)   # cả 2 cổng đều bị chặn → cả máy nghỉ 1, 2, 3... phút
        luot_tt()
        o = ss_tt(moi=lan > 0).get(f'https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{u}', timeout=30)
        if o.status_code == 400 and '"code":400' in o.text: return False, None
        if o.status_code != 200 or not o.text.startswith('{'): continue
        ten = o.json().get('author_name')
        luot_tt()
        e = ss_tt().get(f'https://www.tiktok.com/embed/@{u}', timeout=30)
        m = re.search(r'<script[^>]*id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', e.text, re.S)
        du = next((v for k, v in json.loads(m.group(1)).get('source', {}).get('data', {}).items()
                   if k.startswith('/embed/@') and isinstance(v, dict) and v.get('userInfo')), None) if m else None
        if du:
            ui = du['userInfo']
            return True, dict(u=ui.get('uniqueId') or u, ten=ui.get('nickname') or ten, follower=ui.get('followerCount'),
                              video=len(du.get('videoList') or []), bio=(ui.get('signature') or '')[:150],
                              xanh=bool(ui.get('verified')), nguon='embed')
        return True, dict(u=u, ten=ten, follower=None, video=None, bio='', nguon='oembed')
    raise RuntimeError('TikTok chặn cả trang hồ sơ lẫn oembed')


# ---------- đánh giá ----------
_khoa_lang = threading.Lock()


def gon(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def ngon_ngu(tieu_de, mo_ta):
    txt = ' '.join(tieu_de) + ' ' + mo_ta
    txt = re.sub(r'https?://\S+|[#@]\S+', ' ', txt)
    chu_cai = [c for c in txt if c.isalpha()]
    if len(chu_cai) < 40: return 'ít chữ', 0.0
    ngoai_latin = sum(1 for c in chu_cai if ord(c) > 0x24F)
    if ngoai_latin / len(chu_cai) > 0.15: return 'chữ không phải Latin', 0.0
    with _khoa_lang:
        try:
            ls = detect_langs(txt)
        except Exception:
            return 'không đoán được', 0.0
    en = next((l.prob for l in ls if l.lang == 'en'), 0.0)
    return ls[0].lang, en


def chu_an_do(ds):
    """Có chữ Ấn Độ (Devanagari, Bengali, Gurmukhi, Gujarati, Tamil, Telugu, Kannada, Malayalam, Sinhala) → kênh Nam Á."""
    return any('ऀ' <= ch <= '෿' for x in ds for ch in (x or ''))


def ty_le_hindi(tieu_de, mo_ta):
    """Tỉ lệ tiêu đề có từ tiếng Hindi viết chữ Latin / từ chỉ Ấn Độ–Pakistan (tính cả mô tả như 1 tiêu đề)."""
    ds = list(tieu_de) + ([mo_ta] if mo_ta else [])
    if not ds: return 0.0
    def co(t):
        tu = re.findall(r'[a-z]+', t.lower())
        return bool(TU_HINDI & set(tu)) or any(m in w for w in tu for m in TU_HINDI_DINH)
    return sum(1 for t in ds if co(t)) / len(ds)


def ten_hindi(handle, ten):
    """@ hoặc tên kênh có từ Hindi (vd @Saksham_ki_Art_ki_duniya). Tách cả chữ hoa giữa từ: KiDuniya → ki duniya."""
    tu = set()
    for x in (handle or '', ten or ''):
        tu |= set(w.lower() for w in re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])', x))
    return bool(tu & TU_HINDI) or any(m in w for w in tu for m in TU_HINDI_DINH)


def tieu_de_nghi(mau):
    """Tiêu đề mẫu: >= 5 tiêu đề không có chữ (chỉ hashtag/emoji) hoặc chỉ 1–2 tiêu đề khác nhau (bỏ số) → kênh làm
    hàng loạt / đăng lại. Lô 22/10 bỏ 87/1000 kênh như @MEMESNAMHUB ("Meme Of The Day" x8), @AdiletsFarmLife ("#goat")."""
    def tu(x):
        x = re.sub(r'#\S+|@\S+|https?://\S+', '', x)
        if any(ord(ch) > 0x24F and ch.isalpha() for ch in x):   # chữ không Latin (Nhật, Hàn...): không cách từ, 2 chữ ≈ 1 từ
            return [None] * (sum(ch.isalpha() for ch in x) // 2)
        return re.findall(r'[A-Za-z]{2,}', x)
    return sum(len(tu(x)) < 2 for x in mau) >= 5 or len({re.sub(r'\d+', '', x.lower()).strip() for x in mau}) <= 2


def doc_bo():
    return json.load(open(LINK_BO, encoding='utf-8')) if os.path.exists(LINK_BO) else {}


def ghi_bo(moi):
    """Thêm / ghi đè {cid: {link, ly_do, ngay, nguon}} vào link_BO.json."""
    bo = doc_bo()
    bo.update(moi)
    json.dump(bo, open(LINK_BO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def bo_sau_xuat(k, ly_do, nguon):
    return {k['cid']: dict(link=link(k), ly_do=ly_do, ngay=time.strftime('%Y-%m-%d'), nguon=nguon)}


def loc_lai():
    """Áp lại các luật chỉ dựa trên dữ liệu đã lưu (tên/@, tiêu đề mẫu, TikTok cùng @) cho kênh đạt chưa giao;
    kênh trượt ghi vào link_BO.json (danh_gia giữ nguyên nên file 1000 link không đổi)."""
    dd, bo, moi = da_giao(), doc_bo(), {}
    for k in {k['cid']: k for k in doc_jsonl(DANH_GIA)}.values():
        if not k.get('dat') or k['cid'] in dd or k['cid'] in bo: continue
        if ten_hindi(k.get('handle'), k.get('ten')): ly_do = 'tên/@ kênh tiếng Hindi'
        elif k.get('mau') and ty_le_hindi(k['mau'], '') >= 0.15 and k.get('quoc_gia') not in NUOC_NOI_TIENG_ANH: ly_do = 'tiêu đề tiếng Hindi / nội dung Ấn Độ'
        elif tieu_de_nghi(k.get('mau') or []): ly_do = 'tiêu đề lặp / chỉ có hashtag'
        elif any(tiktok_trung(t, k.get('handle'), k.get('ten')) for t in k.get('tiktok', [])):
            ly_do = 'đã có TikTok ' + next(filter(None, (tiktok_trung(t, k.get('handle'), k.get('ten')) for t in k['tiktok'])))
        else: continue
        moi.update(bo_sau_xuat(k, f'lọc lại: {ly_do}', 'loc_lai'))
    ghi_bo(moi)
    print(f'Lọc lại: bỏ {len(moi)} kênh đạt chưa giao:', ', '.join(v['link'] for v in moi.values()))


def tiktok_trung(tt, handle, ten):
    """Tài khoản TikTok cùng @ có phải kênh tương tự (chính chủ hoặc đăng lại) không → lý do loại, hoặc None.
    Duyệt 1023 kênh đạt ngày 21/10: tài khoản >= 10 video gần như đều là chính chủ (bio có link kênh, email, tên
    gần giống như @TiersListKing ↔ "Tiers List Kings") → loại hẳn, không cần so tên. Có tích xanh thì loại luôn
    (người dùng 22/10: kênh có TikTok tích xanh phải bỏ)."""
    if tt.get('xanh'): return f"@{tt['u']} ({tt.get('ten')}, tích xanh)"
    if tt.get('video') is None: return f"@{tt['u']} ({tt.get('ten')}, không đọc được số bài)"   # xem tiktok_nhung
    v, f, bio = tt['video'], tt.get('follower') or 0, (tt.get('bio') or '').lower()
    mo_ta = f"@{tt['u']} ({tt.get('ten')}, {f} follower, {v} video)"
    if v < 3: return None
    if v >= 10 or f >= 1000: return mo_ta
    a, b = gon(tt.get('ten')), gon(ten)
    giong = len(a) >= 3 and (a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.7)
    if giong or 'youtube' in bio or 'youtu.be' in bio or (len(b) >= 4 and b in gon(bio)) or gon(handle) in gon(bio):
        return mo_ta
    return None


def bien_the(handle, ten):
    h = (handle or '').lstrip('@')
    ra = []
    if re.fullmatch(r'[A-Za-z0-9._-]+', h):
        goc = re.sub(r'-[a-z0-9]{3}$', '', h)
        ra += [h.replace('-', ''), h.replace('-', '_'), goc.replace('-', '')]
    t = gon(ten)
    if 3 <= len(t) <= 24 and re.fullmatch(r'[\x20-\x7e]+', ten or ''): ra.append(t)
    kq = []
    for x in ra:
        x = x.strip('.')[:24]
        if len(x) >= 2 and x.lower() not in [k.lower() for k in kq]: kq.append(x)
    return kq[:4]


NOI = dict(video=30, trung_vi=3000, nhieu_view=5)   # 29/12 người dùng "luật đừng căng quá": mức nới cho việc họ tự giao Gemini


def tiktok_nho(tt):
    """Tài khoản TikTok cùng tên gần như bỏ trống (dưới 10 bài, dưới 1.000 follower, không tích xanh)."""
    return not tt.get('xanh') and tt.get('video') is not None and tt['video'] < 10 and (tt.get('follower') or 0) < 1000


def danh_gia(c, tranh, noi=False):
    """noi=True: thiếu nhẹ thì vẫn cho đạt, ghi vào kq['vuong_nhe'] để người dùng tự chọn. Kho đêm vẫn dùng mức cũ."""
    kq = dict(c, pb=PHIEN_BAN)
    nhe = []
    min_video, min_nhieu, min_tv = (NOI['video'], NOI['nhieu_view'], min(NOI['trung_vi'], TRUNG_VI_TOI_THIEU)) if noi else (MIN_VIDEO, MIN_1K, TRUNG_VI_TOI_THIEU)
    k_h = (c.get('handle') or '').lower()
    if c['cid'] in tranh or (k_h and k_h in tranh):
        kq['bo'] = f"trùng: {tranh.get(c['cid']) or tranh.get(k_h)}"; return kq
    a = doc_about(c['cid'])
    if a.get('khong_ton_tai'): kq['bo'] = 'kênh không tồn tại'; return kq
    if a.get('khong_about'): kq['bo'] = 'không có trang About (kênh Topic tự tạo)'; return kq
    kq.update({k: v for k, v in a.items() if k != 'mo_ta'})
    if a['quoc_gia'] in NUOC_LOAI: kq['bo'] = f"kênh Nam Á ({a['quoc_gia']})"; return kq
    nv, tv = a['so_video'] or 0, a['tong_view'] or 0
    kq['view_tb'] = tv // nv if nv else 0
    if nv < min_video: kq['bo'] = f'ít video ({nv})'; return kq
    tt_link = [l for l in a['links'] if 'tiktok' in l.lower()] + a['tiktok_html']
    if tt_link or 'tiktok.com' in a['mo_ta'].lower():
        kq['bo'] = f'có link TikTok trên YouTube: {(tt_link or ["trong mô tả"])[0]}'; return kq
    sh = doc_tab(c['cid'], 'shorts')
    vs = sorted((v or 0 for v, _ in sh), reverse=True)
    kq['so_shorts_mau'] = len(sh)
    kq['shorts_1k'] = sum(1 for v in vs if v >= VIEW_TOI_THIEU)
    kq['trung_vi'] = vs[len(vs) // 2] if vs else 0
    if len(sh) < SHORTS_TOI_THIEU: kq['bo'] = f'ít Shorts ({len(sh)}/{SHORTS_DU}, cần >= {SHORTS_TOI_THIEU})'; return kq
    dai = []   # 06/12: bỏ đọc tab video dài, kênh phải sống bằng Shorts
    kq['so_dai_mau'] = len(dai)
    kq['dai_1k'] = sum(1 for v, _ in dai if (v or 0) >= VIEW_TOI_THIEU)
    kq['chia_phan'] = bool(dai)
    tieu_de = [t for _, t in sh + dai]
    kq['mau'] = [t[:90] for t in tieu_de[:8]]
    if len(sh) + len(dai) < min_video: kq['bo'] = f'ít video dùng được ({len(sh)} Shorts + {len(dai)} video dài)'; return kq
    if len(sh) < MIN_VIDEO: nhe.append(f'ít bài ({len(sh)} Shorts)')
    if kq['shorts_1k'] + kq['dai_1k'] < min_nhieu:
        kq['bo'] = f"ít video >={VIEW_TOI_THIEU} view ({kq['shorts_1k']}/{len(sh)} Shorts + {kq['dai_1k']}/{len(dai)} dài)"; return kq
    if TRUNG_VI_TOI_THIEU:
        tat_ca = sorted((v or 0 for v, _ in sh + dai), reverse=True)
        kq['trung_vi_chung'] = tat_ca[len(tat_ca) // 2]
        if kq['trung_vi_chung'] < min_tv:
            kq['bo'] = f"video thường dưới {min_tv} view (trung vị {kq['trung_vi_chung']})"; return kq
        if kq['trung_vi_chung'] < TRUNG_VI_TOI_THIEU: nhe.append(f"view vừa ({kq['trung_vi_chung']} mỗi bài)")
    nn, en = ngon_ngu(tieu_de, a['mo_ta'])
    kq['ngon_ngu'], kq['en'] = nn, round(en, 2)
    if en < 0.9:   # 24/10 người dùng: không cần tiếng Anh nếu xem là hiểu (không lời) → AI chấm sau (cham_khong_loi.py)
        if chu_an_do(tieu_de + [a['mo_ta']]): kq['bo'] = f'chữ Ấn Độ ({nn})'; return kq
        kq.update(khong_loi='cho_ai', mo_ta_ngan=a['mo_ta'][:300], mau_ai=[x[:90] for x in tieu_de[:20]])
    kq['hindi'] = round(ty_le_hindi(tieu_de, a['mo_ta']), 2)
    if kq['hindi'] >= 0.15 and a['quoc_gia'] not in NUOC_NOI_TIENG_ANH: kq['bo'] = f"tiêu đề tiếng Hindi / nội dung Ấn Độ ({kq['hindi']:.0%})"; return kq
    if ten_hindi(c.get('handle'), c.get('ten')): kq['bo'] = 'tên/@ kênh tiếng Hindi'; return kq
    if tieu_de_nghi(kq['mau']): kq['bo'] = 'tiêu đề lặp / chỉ có hashtag'; return kq
    kq['tiktok'] = []
    for u in bien_the(c.get('handle'), c.get('ten')):
        co, tt = tiktok(u)
        if not co: continue
        kq['tiktok'].append(tt)
        trung = tiktok_trung(tt, c.get('handle'), c.get('ten'))
        if trung and noi and tiktok_nho(tt): nhe.append(f'có TikTok cùng tên gần như bỏ trống: {trung}'); continue
        if trung: kq['bo'] = f'đã có TikTok {trung}'; return kq
    if nhe: kq['vuong_nhe'] = nhe
    if kq.get('khong_loi') != 'cho_ai': kq['dat'] = True
    return kq


# ---------- chạy ----------
def tung_dong(f):
    if not os.path.exists(f):
        return
    with open(f, encoding="utf-8-sig") as fp:
        for dong in fp:
            if dong.strip():
                yield json.loads(dong)


def doc_jsonl(f):
    if not os.path.exists(f): return []
    return [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]


def link(k):
    h = k.get('handle')
    return (f"https://www.youtube.com/{urllib.parse.quote(h, safe='@._-')}/shorts" if h
            else f"https://www.youtube.com/channel/{k['cid']}/shorts")


def cach_dang(k):
    """Kênh có đọc video dài (ít Shorts hoặc Shorts ít view): nạp cả video dài, bật chia phần. Luật cũ: chưa biết."""
    if k.get('chia_phan'): return 'cả video dài (chia phần)'
    return 'Shorts' if k.get('pb', 1) >= PHIEN_BAN else ''


def da_dung():
    """{channel_id: profile đã nhận kênh} từ các lô lấy link trong file này (data/phan_bo_*.json có nguồn tim_link_2110),
    trạng thái đọc ở data/ap_dung_<ngày>.json."""
    kq = {}
    for f in sorted(glob.glob(os.path.join(DA, 'data', 'phan_bo_*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        if 'tim_link_2110' not in d.get('nguon', ''): continue
        f_tt = f.replace('phan_bo_', 'ap_dung_')
        tt = json.load(open(f_tt, encoding='utf-8')) if os.path.exists(f_tt) else {}
        for x in d['phan_bo']:
            t = tt.get(str(x['profile_id']), {})
            trang = ('đã bật lịch' if t.get('bat') == 'ok' else 'đã nạp video, chưa bật lịch' if t.get('nap', {}).get('videoCount')
                     else 'đã gán, chưa nạp video')
            kq[x['channel_id']] = dict(pid=x['profile_id'], ten=x['ten_profile'], lo=x['lo'], gio=', '.join(x['gio'] or []),
                                       ngay=d['ngay'], trang=trang)
    return kq


def doc_gui():
    return json.load(open(GUI_MAY_KHAC, encoding='utf-8')) if os.path.exists(GUI_MAY_KHAC) else {}


def da_giao():
    """Kênh không được giao / xét lại nữa: đã giao profile máy này (da_dung) hoặc đã gửi máy khác (doc_gui)."""
    return {**doc_gui(), **da_dung()}


def bao_cao(muc_tieu):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    tat = {}
    for k in doc_jsonl(DANH_GIA): tat[k['cid']] = k
    dat = [k for k in tat.values() if k.get('dat')]
    uu = {n: i for i, n in enumerate(NUOC_NOI_TIENG_ANH)}
    dat.sort(key=lambda k: (uu.get(k.get('quoc_gia'), 9 if k.get('quoc_gia') else 8), -k['shorts_1k'], -k['view_tb']))
    dd, bo = da_dung(), doc_bo()   # bo: kênh đạt nhưng bỏ sau khi xuất (kiem_tich_xanh.py, kiểm lại, lọc lại)
    gui = doc_gui()   # đã giao máy khác
    dat = dat[:muc_tieu] + [k for k in dat[muc_tieu:] if k['cid'] in dd or k['cid'] in gui]   # kênh đã giao luôn nằm trong danh sách
    txt = os.path.join(OUT, f'{len(dat)}_link_youtube_21-10.txt')
    open(txt, 'w', encoding='utf-8').write('\n'.join(link(k) for k in dat) + '\n')
    wb = Workbook(); ws = wb.active; ws.title = 'Link đạt'
    cot = ['STT', 'Link', 'Tên kênh', 'Sub', 'Số video', 'View TB', 'Shorts >=1000 view (60 mới nhất)',
           'Trung vị view 60 Shorts', 'Quốc gia', 'Tiếng Anh (0-1)', 'TikTok cùng @ (trống / người khác, ít bài)',
           'Key tìm', 'Tiêu đề mẫu (Shorts mới nhất)', 'ĐÃ DÙNG CHO PROFILE', 'Cách đăng', 'Shorts + video dài (mẫu 60/tab)',
           'Không lời (AI chấm, kênh không phải tiếng Anh)']
    ws.append(cot)
    for c in ws[1]: c.font = Font(bold=True)
    xanh, do, lam = PatternFill('solid', fgColor='C6EFCE'), PatternFill('solid', fgColor='FFC7CE'), PatternFill('solid', fgColor='DDEBF7')
    for i, k in enumerate(dat, 1):
        tt = '; '.join(f"@{t['u']} ({t['ten']}, {t['follower']} fl, {t['video']} vid)" for t in k.get('tiktok', []))
        d, b, g = dd.get(k['cid']), bo.get(k['cid']), gui.get(k['cid'])
        ws.append([i, link(k), k.get('ten'), k.get('sub'), k.get('so_video'), k.get('view_tb'), k.get('shorts_1k'),
                   k.get('trung_vi'), k.get('quoc_gia') or '', k.get('en'), tt, k.get('key'), ' | '.join(k.get('mau', [])[:4]),
                   f"profile {d['pid']} ({d['ten']}, {d['lo']}) – lấy {d['ngay']} – {d['trang']}" if d
                   else f"GỬI {g['may'].upper()} – {g['ngay']} – STT {g.get('stt')} @{g.get('at')}" if g
                   else f"BỎ – {b['ly_do']} – {b['ngay']}" if b else '',
                   cach_dang(k), f"{k['so_shorts_mau']} + {k['so_dai_mau']}" if 'so_dai_mau' in k else k.get('so_shorts_mau'),
                   k.get('khong_loi') or ''])
        if d or g or b:
            for c in ws[ws.max_row]: c.fill = xanh if d else lam if g else do
    for col, w in zip('ABCDEFGHIJKLMNOPQ', (6, 55, 30, 10, 9, 10, 14, 12, 16, 10, 45, 22, 90, 60, 26, 14, 40)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    dung = [(i, k, dd[k['cid']]) for i, k in enumerate(dat, 1) if k['cid'] in dd]
    if dung:   # sheet riêng: link ↔ profile, xếp theo profile
        w2 = wb.create_sheet('Đã dùng')
        w2.append(['Profile ID', 'Tên profile', 'Lô', 'Link kênh', 'Tên kênh', 'Giờ đăng (giờ máy)', 'Trạng thái', 'Ngày lấy',
                   'STT trong 1000 link'])
        for c in w2[1]: c.font = Font(bold=True)
        for i, k, d in sorted(dung, key=lambda x: x[2]['pid']):
            w2.append([d['pid'], d['ten'], d['lo'], link(k), k.get('ten'), d['gio'], d['trang'], d['ngay'], i])
        for col, w in zip('ABCDEFGHI', (10, 18, 8, 55, 30, 16, 26, 11, 10)): w2.column_dimensions[col].width = w
        w2.freeze_panes = 'A2'
        sap = sorted(dung, key=lambda x: x[2]['pid'])
        open(os.path.join(OUT, 'link_DA_DUNG.txt'), 'w', encoding='utf-8').write(
            '# Link ĐÃ DÙNG (link → profile). Không giao lại cho acc khác.\n' +
            ''.join(f"{link(k)}\tprofile {d['pid']}\t{d['ten']}\t{d['lo']}\tlấy {d['ngay']}\n" for i, k, d in sap))
        # @ còn trống trên TikTok lên đầu (người dùng chọn nhóm này cho lô 22/10: profile đặt được đúng @ kênh)
        chua = sorted((k for k in dat if k['cid'] not in dd and k['cid'] not in gui and k['cid'] not in bo),
                      key=lambda k: bool(k.get('tiktok')))
        open(os.path.join(OUT, 'link_CHUA_DUNG.txt'), 'w', encoding='utf-8').write(
            ''.join(link(k) + ('\t' + cach_dang(k) if k.get('chia_phan') else '') + '\n' for k in chua))
        gui_ds = [k for k in dat if k['cid'] not in dd and k['cid'] in gui]
        if gui_ds:
            open(os.path.join(OUT, 'link_GUI_MAY_KHAC.txt'), 'w', encoding='utf-8').write(
                '# Link ĐÃ GIAO MÁY KHÁC (link → máy, ngày, STT trong bảng gửi). Máy này không dùng.\n' +
                ''.join(f"{link(k)}\t{gui[k['cid']]['may']}\t{gui[k['cid']]['ngay']}\tSTT {gui[k['cid']].get('stt')}\n" for k in gui_ds))
        bo_ds = [k for k in dat if k['cid'] not in dd and k['cid'] not in gui and k['cid'] in bo]
        if bo_ds:
            open(os.path.join(OUT, 'link_BO.txt'), 'w', encoding='utf-8').write(
                '# Link BỎ, không dùng (link → lý do)\n' + ''.join(f"{link(k)}\t{bo[k['cid']]['ly_do']}\n" for k in bo_ds))
        print(f'Chú thích: {len(dung)} link đã dùng, {len(gui_ds)} link giao máy khác, {len(bo_ds)} link bỏ, {len(chua)} link chưa dùng'
              f" ({sum(not k.get('tiktok') for k in chua)} @ trống trên TikTok, {sum(bool(k.get('chia_phan')) for k in chua)}"
              ' cần chia phần) → link_DA_DUNG.txt / link_BO.txt / link_CHUA_DUNG.txt')
        from collections import Counter
        print('Lý do bỏ sau khi xuất:', dict(Counter(re.sub(r'\s*[(@].*', '', bo[k['cid']]['ly_do']) for k in bo_ds).most_common()))
    xl = os.path.join(OUT, f'{len(dat)}_link_youtube_21-10.xlsx')
    wb.save(xl)
    from collections import Counter
    ly_do = Counter(re.sub(r'\s*[(:@].*', '', k['bo']) for k in tat.values() if k.get('bo'))
    print(f'Đã đánh giá {len(tat)} kênh, đạt {sum(1 for k in tat.values() if k.get("dat"))}, xuất {len(dat)} → {txt}')
    print('Lý do loại:', dict(ly_do.most_common()))
    print('Quốc gia (đạt):', dict(Counter(k.get('quoc_gia') or 'không ghi' for k in dat).most_common(12)))
    return txt, xl


KEY_THEO_CHU_DE = [   # 24/11 (lần 10): pid 64 hoạt hình hài kiểu Hàn / dubbed tiếng Anh; dự phòng cho pid 446 (ranking fails/jumpscare) và 481 (ranking động vật lạ / vẹt)
    'korean animation shorts', 'korean funny animation', 'funny animation dubbed english', 'webtoon comedy animation',
    'grim reaper funny animation', 'office worker animation funny', 'animated comedy skits', 'funny cartoon story shorts',
    'ranking jumpscare moments', 'ranking trampoline fails', 'ranking weird animals', 'ranking funny parrots',
    'ranking pool fails shorts', 'ranking unexpected fails',
]
KEY_THEO_CHU_DE_2411 = [
    'funny superhero memes', 'spider-man funny moments shorts', 'marvel memes shorts', 'batman funny shorts',
    'funny animation shorts english', 'animated skit shorts', 'cartoon comedy shorts', 'stickman animation funny',
    'ranking gta 6 shorts', 'guess the price shorts', 'ranking random items shorts', 'ranking homeless moments',
]
KEY_THEO_CHU_DE_2111 = [
    'nba highlights shorts', 'basketball highlights shorts', 'kobe bryant moments shorts', 'stephen curry shorts',
    'basketball funny moments', 'nba best plays shorts', 'streetball mixtape shorts', 'basketball trick shots shorts',
    'naruto moments shorts', 'naruto edits shorts', 'anime moments shorts', 'anime ranking shorts',
    'anime fights shorts', 'anime best scenes shorts', 'naruto best fights', 'anime tier list shorts',
    'lego build shorts', 'lego minifigure shorts', 'lego meme shorts', 'lego stop motion shorts',
    'lego funny moments', 'lego speed build shorts',
]
KEY_THEO_CHU_DE_0511 = [
    'wholesome moments shorts', 'wholesome couples shorts', 'heartwarming moments shorts', 'emotional family moments',
    'soldier homecoming surprise', 'dad daughter moments', 'cute couple moments', 'proposal reaction shorts',
    'faith in humanity restored', 'acts of kindness shorts', 'family reunion surprise', 'healing emotional shorts',
    'rusty restoration shorts', 'old toy restoration', 'restoring abandoned car', 'barn find restoration',
    'vintage toy repair', 'car paint correction shorts', 'headlight restoration shorts', 'old tools restoration',
    'rust removal satisfying', 'rc car repair', 'bike restoration shorts', 'asmr repair restoration',
]


def chay(muc_tieu, so_luong, kiem_lai=False, tich_xanh=True, chi_key=None):
    """kiem_lai: chỉ chấm lại mọi kênh đạt chưa giao (kênh bị xoá / để riêng tư / bị dùng nơi khác từ lúc tìm), không tìm key mới."""
    os.makedirs(OUT, exist_ok=True)
    tranh = bo_tranh()
    print(f'Tránh trùng: {len(tranh)} kênh', flush=True)
    cuoi = {k['cid']: k for k in tung_dong(DANH_GIA)}   # dòng sau ghi đè dòng trước
    dd, bo = da_giao(), doc_bo()

    def can_xet(k):
        if k['cid'] in dd or k['cid'] in bo: return False   # đã giao cho profile / máy khác / đã bỏ sau khi xuất
        if 'loi' in k or (k.get('dat') and 'mau' not in k): return True
        if k.get('dat'): return kiem_lai or k.get('pb', 1) < PHIEN_BAN
        if not kiem_lai and k.get('bo', '').startswith('ít video >=') and k.get('trung_vi') == 0 and k.get('shorts_1k') == 0:
            return True   # 11/12: bi loai oan vi khong doc duoc luot xem Shorts (moi view = 0) → xet lai
        if not kiem_lai and k.get('bo', '').startswith('không phải tiếng Anh') and 'khong_loi' not in k:
            return True   # bị loại vì ngôn ngữ trước 24/10: xét lại cho luật không lời
        return not kiem_lai and k.get('pb', 1) < PHIEN_BAN and k.get('bo', '').startswith('ít Shorts')   # chưa tính video dài

    lai = [dict({f: k.get(f) for f in ('cid', 'handle', 'ten', 'sub', 'key')}, da_dat=bool(k.get('dat')))
           for k in cuoi.values() if can_xet(k) and not chi_key]   # chi_key: chỉ tìm key mới, không chấm lại kênh cũ
    lai_cid = {c['cid'] for c in lai}
    key_xong = {k['key'] for k in doc_jsonl(KEY_XONG)}
    dat = sum(1 for c, k in cuoi.items() if k.get('dat') and c not in lai_cid and c not in bo)
    da_gui, khoa_ghi = set(cuoi), threading.Lock()
    print(f'Đã có {len(cuoi)} kênh đánh giá ({dat} đạt, kể cả {len(dd)} đã giao), xét lại {len(lai)} kênh '
          f"({sum(c['da_dat'] for c in lai)} kênh đạt chưa giao, còn lại lỗi lần trước / bị loại theo luật cũ)", flush=True)
    keys = list(chi_key) if chi_key else sorted((f'{g} {d}' for d in DUOI for g in KEY_GOC), key=thu_tu_key)   # sort ổn định: giữ thứ tự cũ trong nhóm
    keys = list(dict.fromkeys(keys))
    if chi_key: muc_tieu = dat + 10 ** 6   # chạy hết key đã chỉ định
    bat_dau = time.time()

    def mot(c):
        da_dat = c.pop('da_dat', False)
        try:
            kq = danh_gia(c, tranh)
        except Exception as e:
            kq = dict(c, loi=f'{type(e).__name__}: {e}'[:300])
        with khoa_ghi:
            if da_dat and 'loi' in kq: pass   # giữ dòng đạt cũ, lần chạy sau xét lại
            elif da_dat and kq.get('bo'):     # đã xuất file rồi: giữ dòng cũ (file 1000 link không đổi), ghi link_BO
                ghi_bo(bo_sau_xuat(kq, f"kiểm lại {time.strftime('%d/%m')}: {kq['bo']}", 'kiem_lai'))
                print(f"BỎ sau kiểm lại {kq.get('handle')}: {kq['bo']}", flush=True)
            else:
                open(DANH_GIA, 'a', encoding='utf-8').write(json.dumps(kq, ensure_ascii=False) + '\n')
        return kq

    def in_kq(k):
        print(f"[{dat}/{muc_tieu} | {(time.time() - bat_dau) / 60:.0f}p] {'ĐẠT' if k.get('dat') else 'LỖI'} "
              f"{k.get('handle')} | {k.get('ten')} | sub {k.get('sub')} | {k.get('so_video')} video | "
              f"TB {k.get('view_tb')} | 1k {k.get('shorts_1k')}+{k.get('dai_1k')} | {k.get('quoc_gia')} {k.get('loi', '')}", flush=True)

    with ThreadPoolExecutor(so_luong) as ex:
        dang = {ex.submit(mot, c) for c in lai}
        for key in keys:
            if dat >= muc_tieu: break
            if key in key_xong: continue
            try:
                ds = tim_kenh(key)
            except Exception as e:
                print('Lỗi tìm', key, e, flush=True); time.sleep(30); continue
            moi = []
            for c in ds:   # một kênh có thể hiện 2 lần trong cùng kết quả tìm
                if c['cid'] in da_gui: continue
                da_gui.add(c['cid']); moi.append(c); dang.add(ex.submit(mot, c))
            open(KEY_XONG, 'a', encoding='utf-8').write(json.dumps({'key': key, 'kq': len(ds), 'moi': len(moi)}) + '\n')
            while len(dang) > so_luong * 15 or (dang and dat >= muc_tieu):   # không tìm quá xa phần đánh giá
                xong_, dang = wait(dang, return_when=FIRST_COMPLETED)
                for f in xong_:
                    k = f.result()
                    if k.get('dat'): dat += 1
                    if k.get('dat') or k.get('loi'): in_kq(k)
            print(f"-- key '{key}': {len(ds)} kênh, {len(moi)} mới | đạt {dat}", flush=True)
        for f in as_completed(dang):
            k = f.result()
            if k.get('dat'): dat += 1
            if k.get('dat') or k.get('loi'): in_kq(k)
    print(f'XONG phần YouTube: đạt {dat}', flush=True)
    if not kiem_lai and not chi_key:   # kênh không phải tiếng Anh qua hết luật khác: AI chấm "xem là hiểu không cần lời"
        try:
            import cham_khong_loi   # tuỳ chọn: AI chấm kênh không lời
            cham_khong_loi.chay()
        except ImportError:
            print('(Bỏ qua AI chấm kênh không lời: kênh khong_loi=cho_ai để người dùng xem tay)', flush=True)
    if tich_xanh:   # bước c, kênh >= 100k sub: tìm theo tên trên TikTok (trình duyệt, 1 luồng)
        import kiem_tich_xanh
        kiem_tich_xanh.chay()
        kiem_tich_xanh.ghi_bo()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--muc-tieu', type=int, default=1000)
    ap.add_argument('--luong', type=int, default=4)
    ap.add_argument('--bao-cao', action='store_true')
    ap.add_argument('--kiem-lai', action='store_true', help='chấm lại mọi kênh đạt chưa giao (trước khi giao link), không tìm key mới')
    ap.add_argument('--bo-qua-tich-xanh', action='store_true', help='không chạy bước tìm TikTok theo tên (kiem_tich_xanh.py)')
    ap.add_argument('--key-moi', action='store_true', help='chỉ tìm KEY_THEO_CHU_DE (profile thiếu link), không chấm lại kênh cũ, không ghi lại file báo cáo')
    ap.add_argument('--loc-lai', action='store_true', help='áp lại luật lọc tên/tiêu đề cho kênh đạt chưa giao rồi thôi')
    a = ap.parse_args()
    if a.loc_lai:
        loc_lai(); sys.exit()
    if not a.bao_cao:
        chay(0 if a.kiem_lai else a.muc_tieu, a.luong, kiem_lai=a.kiem_lai, tich_xanh=not a.bo_qua_tich_xanh,
             chi_key=KEY_THEO_CHU_DE if a.key_moi else None)
    if not a.key_moi:
        bao_cao(a.muc_tieu)
