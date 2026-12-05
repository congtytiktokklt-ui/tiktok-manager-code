"""Lập danh sách nick cần SOI VI PHẠM (đọc Studio bằng soi_studio.py). Dùng được ở MỌI máy.
Luôn loại:  acc ĐÃ BÁN (data/da_ban.json nếu có + mọi folder có tên chứa 'BÁN'),
            acc TẮT LỊCH (lịch enabled = 0, không có lịch, hoặc folder tên chứa 'tắt lịch'),
            profile chưa đăng nhập TikTok, @ người nổi tiếng gắn nhầm (follower > 10 triệu).
Tuỳ chọn:   --ten "<tiền tố>"  chỉ lấy profile có tên bắt đầu bằng chuỗi này (mặc định: mọi profile)
            --fl 400           chỉ lấy nick có follower > 400 (mặc định 0 = tất cả)
            --quet <jsonl>     lấy follower từ file quét doc_bio (chính xác); không có thì dùng số trong DB của app (số CŨ, chỉ để xếp thứ tự)
Kết quả xếp follower GIẢM DẦN (nick quan trọng soi trước).
Dùng: python -X utf8 scripts/lap_ds_soi_vi_pham.py <tệp ra .txt> [--ten "<tiền tố>"] [--fl 400] [--quet data/sheet_tt_us/quet_DDMM.jsonl]
  vd: python -X utf8 scripts/lap_ds_soi_vi_pham.py data/vi_pham_studio/ds_soi_DDMM.txt --quet data/sheet_tt_us/quet_DDMM.jsonl
Ra: 1 dòng các pid cách nhau dấu phẩy (đưa thẳng cho soi_studio.py)."""
import sys, os, json, sqlite3, collections
sys.stdout.reconfigure(encoding="utf-8")
from db_app import ket_noi   # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lay(a, ten, mac_dinh=None):
    return a[a.index(ten) + 1] if ten in a else mac_dinh


a = sys.argv[1:]
if not a or a[0].startswith("--"): print(__doc__); sys.exit()
ra, tien_to, nguong, quet = a[0], lay(a, "--ten", ""), int(lay(a, "--fl", "0")), lay(a, "--quet")
c = ket_noi()
fo = {i: (n or "") for i, n in c.execute("select id, name from folders")}
f_ban = {i for i, n in fo.items() if "BÁN" in n.upper() or "BÁN" in n}
f_tat = {i for i, n in fo.items() if "tắt lịch" in n.lower()}
f_beta = {i for i, n in fo.items() if "BETA" in n.upper()}   # folder tên có "BETA": KHÔNG soi/xoá
ban = set()
f = os.path.join(DA, "data", "da_ban.json")
if os.path.exists(f): ban = {int(k) for k in json.load(open(f, encoding="utf-8"))}
lich = {p: e for p, e in c.execute("select profile_id, enabled from profile_schedules")}
fl_quet = {}
if quet:
    for l in open(quet, encoding="utf-8"):
        x = json.loads(l)
        if x.get("fl") is not None: fl_quet[x["pid"]] = x["fl"]
ds, bo = [], collections.Counter()
for p, ten, folder, t in c.execute("select id, name, folder_id, tiktok_account from profiles where deleted_at is null"):
    if tien_to and not (ten or "").startswith(tien_to): continue
    try: j = json.loads(t or "{}")
    except ValueError: j = {}
    if not (j.get("user") or {}).get("uniqueId"): bo["chưa đăng nhập"] += 1; continue
    if p in ban or folder in f_ban: bo["đã bán"] += 1; continue
    if folder in f_beta: bo["folder BETA"] += 1; continue
    if folder in f_tat or not lich.get(p): bo["tắt lịch"] += 1; continue
    fl = fl_quet.get(p, (j.get("stats") or {}).get("followerCount") or 0)
    if fl > 10_000_000: bo["@ gắn nhầm người nổi tiếng"] += 1; continue
    if fl <= nguong and nguong > 0: bo[f"<= {nguong} fl"] += 1; continue
    ds.append((fl, p))
ds.sort(reverse=True)
open(ra, "w", encoding="utf-8").write(",".join(str(p) for _, p in ds))
print(f"{len(ds)} nick -> {ra} | đã loại: {dict(bo)} | folder đã bán: {sorted(f_ban)}, folder tắt lịch: {sorted(f_tat)}, folder BETA: {sorted(f_beta)}")
