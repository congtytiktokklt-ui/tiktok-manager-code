"""Kiểm hàng chờ của profile đang bật lịch: video sắp đăng + mẫu rải đều cả hàng còn công khai không (YouTube oEmbed:
200 = công khai, 403 = riêng tư, 404 = đã xoá). DB chỉ đọc. Kết quả: kiem_rieng_tu.json cạnh script."""
import sqlite3, os, json, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
DAU, MAU = 10, 10
db = sqlite3.connect(f"file:{__import__('db_app').DB.replace(chr(92), '/')}?mode=ro", uri=True)
ds = {}
for pid, url in db.execute("select profile_id, youtube_url from profile_schedules where enabled = 1 order by profile_id"):
    hang = [r[0] for r in db.execute("select video_id from channel_videos where profile_id = ? and status = 'pending' "
                                     "and auto = 0 order by sort_seq, published_at, id", (pid,))]
    con = hang[DAU:]
    mau = [con[i * len(con) // MAU] for i in range(MAU)] if len(con) >= MAU else con
    ds[pid] = dict(url=url, con=len(hang), dau=hang[:DAU], mau=mau)

def kiem(v):
    try:
        urllib.request.urlopen(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={v}&format=json", timeout=15)
        return v, 200
    except urllib.error.HTTPError as e:
        return v, e.code
    except Exception:
        return v, 0

tat_ca = sorted({v for d in ds.values() for v in d["dau"] + d["mau"]})
print(f"{len(ds)} profile bật lịch, kiểm {len(tat_ca)} video...", flush=True)
with ThreadPoolExecutor(6) as ex:
    kq = dict(ex.map(kiem, tat_ca))
for d in ds.values():
    d["dau_kq"] = [kq[v] for v in d["dau"]]
    d["mau_kq"] = [kq[v] for v in d["mau"]]
json.dump(ds, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kiem_rieng_tu.json"), "w", encoding="utf-8"),
          ensure_ascii=False)
from collections import Counter
print("Mã trả về:", Counter(kq.values()))
print("\nProfile có video sắp đăng / mẫu không công khai (403 riêng tư, 404 xoá):")
for pid, d in ds.items():
    xd = sum(c in (403, 404) for c in d["dau_kq"]); xm = sum(c in (403, 404) for c in d["mau_kq"])
    if xd or xm:
        print(f"  {pid:4} còn {d['con']:4} | 10 video kế: {xd}/{len(d['dau_kq'])} hỏng {''.join('.' if c == 200 else 'R' if c == 403 else 'X' if c == 404 else '?' for c in d['dau_kq'])}"
              f" | mẫu cả hàng: {xm}/{len(d['mau_kq'])} hỏng | {d['url']}")
