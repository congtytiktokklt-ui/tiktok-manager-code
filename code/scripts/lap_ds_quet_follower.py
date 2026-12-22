"""Lập danh sách profile để quét follower (bước 1 của quy trình quét full follower).
Đọc profiles.db ở chế độ CHỈ ĐỌC; lấy mọi profile chưa xoá có @ TikTok; LOẠI acc ĐÃ BÁN: mọi folder có tên chứa 'BÁN'
(theo TÊN vì mỗi máy đánh số folder khác) + các id trong data/da_ban.json (nếu có).
Dùng: python -X utf8 scripts/lap_ds_quet_follower.py <tệp ra .json>
Ví dụ: python -X utf8 scripts/lap_ds_quet_follower.py data/sheet_tt_us/ds_quet_1011.json
Sau đó: doc_bio.py --mo -> doc_bio.py <ds> <kq> -> doc_bio.py --dong (hoặc quet_hang_ngay.py)."""
import sys, os, json, sqlite3, collections, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
from db_app import ket_noi   # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ra = sys.argv[1]
c = ket_noi()
fo = dict(c.execute("select id, name from folders"))
f_ban = {i for i, n in fo.items() if "BÁN" in unicodedata.normalize("NFC", n or "").upper()}
f = os.path.join(DA, "data", "da_ban.json")
ban = set(map(int, json.load(open(f, encoding="utf-8")))) if os.path.exists(f) else set()
# 22/12: nick da doi @ ma app van giu @ cu (quet bao 10221) → data/ten_moi.json {pid: {cu, moi}}; app cap nhat @ thi tu bo qua
f = os.path.join(DA, "data", "ten_moi.json")
ten_moi = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
ds, dem, bo = [], collections.Counter(), collections.Counter()
for pid, t, f in c.execute("select id, tiktok_account, folder_id from profiles where deleted_at is null order by id"):
    try: u = (json.loads(t or "{}").get("user") or {}).get("uniqueId") or ""
    except ValueError: u = ""
    if not u: continue
    if (ten_moi.get(str(pid)) or {}).get("cu") == u: u = ten_moi[str(pid)]["moi"]
    if pid in ban or f in f_ban: bo[fo.get(f)] += 1; continue
    ds.append({"pid": pid, "uid": u}); dem[fo.get(f)] += 1
os.makedirs(os.path.dirname(os.path.abspath(ra)), exist_ok=True)
json.dump(ds, open(ra, "w", encoding="utf-8"), ensure_ascii=False)
print(len(ds), "profile ->", ra); print("theo folder:", dict(dem)); print("đã loại (đã bán):", dict(bo))
