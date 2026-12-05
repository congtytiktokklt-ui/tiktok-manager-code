"""Theo lô: đăng nhập, có link YouTube, đổi @, đổi tên hiển thị, (tuỳ chọn) có bio. Chỉ đọc profiles.db.
- Đổi @ / đổi tên chỉ tính khi đổi SAU lúc tạo acc ≥1 ngày: người bán đặt sẵn tên lúc tạo acc (thường là @ viết
  lộn xộn kiểu "g#xfH_'sdzh"). Acc không có mốc thời gian (folder 1, vài acc lô 6): tên tính là đã đổi khi bỏ ký tự
  đặc biệt đi vẫn khác @ (KHÔNG dùng luật này cho acc có mốc: tên mình đặt hay là @ bỏ dấu chấm). Acc cũ folder 1 không có mốc nên không biết đã đổi @ chưa.
- Bio: app không lưu → đọc bằng scripts/doc_bio.py rồi đưa tệp kết quả vào --bio.
Dùng: python -X utf8 scripts/dem_ho_so.py [--bio <jsonl>] [--ghi-ds-bio <json>]   (ds-bio = nick đã đổi @ hoặc tên)"""
import sys, os, re, json, sqlite3
from collections import defaultdict
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = __import__("db_app").DB.replace(chr(92), "/")
d12 = json.load(open(os.path.join(DA, "scripts", "dong_lo12.json"), encoding="utf-8"))
L1, L2 = {int(k) for k in d12["lo1"]}, {int(k) for k in d12["lo2"]}
LO = [("Lô 3", 238, 337), ("Lô 4", 338, 437), ("Lô 5", 438, 587), ("Lô 6", 588, 887), ("Lô 7", 888, 987), ("Lô 8", 988, 1088)]
NGAY = 86400
THAM = dict(zip(sys.argv[1::2], sys.argv[2::2]))


def lo(pid, f):
    if pid in L1: return "Lô 1"
    if pid in L2: return "Lô 2"
    for t, a, b in LO:
        if a <= pid <= b: return t
    return f"Folder {f}"


def chu_so(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())


c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
link = {p for p, u in c.execute("select profile_id, youtube_url from profile_schedules") if (u or "").strip()}
bat = {p for p, in c.execute("select profile_id from profile_schedules where enabled=1")}
bio = set()
if "--bio" in THAM:
    bio = {x["pid"] for x in map(json.loads, open(THAM["--bio"], encoding="utf-8")) if (x.get("sig") or "").strip()}
T = defaultdict(lambda: defaultdict(set))
ds_bio = []
for pid, f, ta in c.execute("select id, folder_id, tiktok_account from profiles where deleted_at is null order by id"):
    k = lo(pid, f); T[k]["tong"].add(pid)
    try: u = json.loads(ta or "{}").get("user") or {}
    except ValueError: u = {}
    uid = u.get("uniqueId") or ""
    if not uid: continue
    T[k]["dn"].add(pid)
    if pid in link: T[k]["link"].add(pid)
    if pid in bat: T[k]["bat"].add(pid)
    tao, nick = u.get("createTime") or 0, u.get("nickName") or ""
    d_at = bool(tao) and (u.get("uniqueIdModifyTime") or 0) > tao + NGAY
    if tao:   # có mốc: đổi sau lúc tạo ≥1 ngày và khác @ (tên mình đặt hay là @ bỏ dấu chấm, vd "Wild Rank Zone")
        d_ten = (u.get("nickNameModifyTime") or 0) > tao + NGAY and nick.strip().lower() != uid.lower()
    else:     # không mốc: bỏ ký tự đặc biệt vẫn khác @ (loại tên lộn xộn người bán đặt)
        d_ten = bool(chu_so(nick)) and chu_so(nick) != chu_so(uid)
    if d_at: T[k]["doi_at"].add(pid)
    if d_ten: T[k]["doi_ten"].add(pid)
    if pid in bio: T[k]["bio"].add(pid)
    if d_at or d_ten: ds_bio.append({"pid": pid, "uid": uid})
cot = [("tong", "tổng"), ("dn", "đ.nhập"), ("link", "link YT"), ("bat", "bật lịch"), ("doi_at", "đổi @"), ("doi_ten", "đổi tên")]
if bio: cot.append(("bio", "có bio"))
print(f"{'':10}" + "".join(f"{t:>9}" for _, t in cot) + ("    @+tên+bio" if bio else ""))
tong = defaultdict(int)
for k in sorted(T, key=lambda k: (not k.startswith("Lô"), k)):
    v = T[k]; du = v["doi_at"] & v["doi_ten"] & v["bio"]
    for x, _ in cot: tong[x] += len(v[x])
    tong["du"] += len(du)
    print(f"{k:10}" + "".join(f"{len(v[x]):9}" for x, _ in cot) + (f"{len(du):13}" if bio else ""))
print(f"{'TỔNG':10}" + "".join(f"{tong[x]:9}" for x, _ in cot) + (f"{tong['du']:13}" if bio else ""))
if "--ghi-ds-bio" in THAM:
    json.dump(ds_bio, open(THAM["--ghi-ds-bio"], "w", encoding="utf-8")); print("ghi", len(ds_bio), "nick cần đọc bio →", THAM["--ghi-ds-bio"])
