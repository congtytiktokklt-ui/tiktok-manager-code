"""Tóm tắt máy này cho MÀN HỎI ĐÁP (CHỈ ĐỌC DB của app, không mở profile):
folder + số profile mỗi folder, số profile đã đăng nhập TikTok, số lịch bật, loại proxy, profile CHƯA đăng nhập (ứng viên profile đọc).

    python -X utf8 scripts/doc_may.py
"""
import json, os, sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db_app import DB, ket_noi

c = ket_noi()
fo = dict(c.execute("select id, name from folders"))
P = []
for pid, ten, fid, ta, pt, host in c.execute("select id, name, folder_id, tiktok_account, proxy_type, proxy_host from profiles where deleted_at is null order by id"):
    try: u = (json.loads(ta or "{}").get("user") or {}).get("uniqueId")
    except ValueError: u = None
    P.append(dict(id=pid, ten=ten, folder=fo.get(fid, fid), uid=u, proxy=pt or "(không)", host=host or ""))
bat = {p for p, en in c.execute("select profile_id, enabled from profile_schedules") if en}
print("DB:", DB)
print(f"Profile: {len(P)} | đã đăng nhập TikTok: {sum(1 for p in P if p['uid'])} | lịch đang bật: {len(bat & {p['id'] for p in P})}")
print("\nFolder (id: tên → số profile):")
dem = Counter(p["folder"] for p in P)
for i, n in fo.items(): print(f"  {i}: {n} → {dem.get(n, 0)}")
print("\nLoại proxy:", dict(Counter(p["proxy"] for p in P)))
print("Máy chủ proxy (đuôi tên miền):", dict(Counter(".".join(p["host"].split(".")[-2:]) for p in P if p["host"]).most_common(5)))
try: print("Tài khoản Nord trong app:", c.execute("select id, label from nord_accounts").fetchall())
except Exception: pass
chua = [p for p in P if not p["uid"]]
print(f"\nProfile CHƯA đăng nhập TikTok ({len(chua)}) — ứng viên làm profile đọc:")
for p in chua[:15]: print(f"  #{p['id']} {p['ten']} | folder {p['folder']} | proxy {p['proxy']}")
