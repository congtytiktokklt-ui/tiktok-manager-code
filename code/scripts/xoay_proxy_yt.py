"""27/12: xoay IP proxy YouTube (ProxyMart, IPv6 xoay) qua API cua nha ban. Hien CHI thu tay 1-2 cong, chua co task tu dong.
    py -X utf8 scripts/xoay_proxy_yt.py nhap              # nguoi dung tu dan ma khoa (an chu), cat o data/bi_mat (khong len kho chung)
    py -X utf8 scripts/xoay_proxy_yt.py [--so 2]          # THU: chi do cong nao dang bi YouTube chan, khong goi API
    py -X utf8 scripts/xoay_proxy_yt.py [--so 2] --that   # do → goi API doi IP → cho → do lai
Khong sua danh sach proxy trong app. Khong in ma khoa, tai khoan, mat khau."""
import concurrent.futures as cf, datetime as dt, getpass, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import hoi_sinh_proxy_yt as hs
from do_proxy_yt_that import thu
KHOA = os.path.join(DA, "data", "bi_mat", "proxymart.txt")
SO = os.path.join(DA, "data", "canh_app", "xoay_proxy.jsonl")
API = "https://api.proxymart.net/api/change-ip"
DAI = "23.141.116."     # chi lo proxy xoay; proxy IPv4 cu khong co API nay
TRAN = 5                # toi da so cong moi lan chay tay
CHO = 12                # giay cho IP moi


def doc_khoa():
    try:
        with open(KHOA, encoding="utf-8-sig") as f: return f.read().strip()
    except OSError: return ""


def nhap():
    k = getpass.getpass("Dan ma khoa API ProxyMart roi bam Enter (chu se khong hien): ").strip()
    if not re.fullmatch(r"[\w.\-]{8,200}", k): print("❌ Mã khoá trông không đúng, chưa lưu."); return 1
    os.makedirs(os.path.dirname(KHOA), exist_ok=True)
    with open(KHOA, "w", encoding="utf-8") as f: f.write(k)
    print("✅ Đã lưu mã khoá trên máy này."); return 0


def cong(dong): return hs._url(dong).split("@")[-1].strip("/")      # chi ip:cong


def ip_ra(dong):
    """IP ma YouTube nhin thay ('' = khong doc duoc)."""
    u = hs._url(dong)
    try:
        o = urllib.request.build_opener(urllib.request.ProxyHandler({"http": u, "https": u}))
        t = o.open("https://www.youtube.com/sw.js_data", timeout=20).read().decode("utf-8", "replace")
    except Exception: return ""
    m = re.search(r'"((?:[0-9a-f]{1,4}:){3,7}[0-9a-f:]*|\d{1,3}(?:\.\d{1,3}){3})"', t)
    return m[1] if m else ""


def goi_api(dong, khoa, mo=urllib.request.urlopen):
    """→ (ma HTTP, cau tra loi da xoa ma khoa). Khong tu goi lai khi loi."""
    host, port = cong(dong).rsplit(":", 1)
    url = API + "?" + urllib.parse.urlencode({"api_key": khoa, "host": host, "port": port})
    try:
        with mo(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r: ma, chu = r.status, r.read(2000)
    except urllib.error.HTTPError as e: ma, chu = e.code, e.read(2000)
    except Exception as e: return 0, type(e).__name__
    chu = chu.decode("utf-8", "replace").replace(khoa, "***")
    return ma, re.sub(r"\S+:\S+@", "***@", chu)[:300]


def do(ds):
    with cf.ThreadPoolExecutor(6) as ex:
        a, b = ex.map(ip_ra, ds), ex.map(thu, enumerate(hs._url(d) for d in ds))
        return list(zip(a, (x[1] for x in b)))


def chay(so, that):
    ds = [d for d in hs._dong(hs.doc_cau_hinh()[0]) if cong(d).startswith(DAI)][:so]
    if not ds: print("Không thấy proxy xoay trong app."); return 1
    truoc = do(ds)
    for d, (ip, kq) in zip(ds, truoc): print(f"TRƯỚC {cong(d)} | IP {ip or 'không đọc được'} | {kq}")
    khoa = doc_khoa()
    if not that: print(f"THỬ, chưa gọi API. Mã khoá: {'có' if khoa else 'CHƯA CÓ'}"); return 0
    if not khoa: print("❌ Chưa có mã khoá: chạy lệnh 'nhap' trước."); return 1
    tl = []
    for d in ds: tl.append(goi_api(d, khoa)); print(f"API {cong(d)} → {tl[-1]}")
    time.sleep(CHO); sau = do(ds)
    with open(SO, "a", encoding="utf-8") as f:
        for d, t, a, s in zip(ds, truoc, tl, sau):
            print(f"SAU   {cong(d)} | IP {s[0] or 'không đọc được'} | {s[1]}")
            f.write(json.dumps(dict(luc=f"{dt.datetime.now():%Y-%m-%d %H:%M}", cong=cong(d), truoc=t, api=a, sau=s), ensure_ascii=False) + "\n")
    print(f"Đổi được IP: {sum(bool(t[0] and s[0] and t[0] != s[0]) for t, s in zip(truoc, sau))}/{len(ds)} · tải được: {sum(t[1] == 'OK' for t in truoc)} → {sum(s[1] == 'OK' for s in sau)}")
    return 0


if __name__ == "__main__":
    if "nhap" in sys.argv: sys.exit(nhap())
    so = int(sys.argv[sys.argv.index("--so") + 1]) if "--so" in sys.argv else 2
    sys.exit(chay(max(1, min(so, TRAN)), "--that" in sys.argv))
