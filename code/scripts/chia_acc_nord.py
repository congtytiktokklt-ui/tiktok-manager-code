"""Chia profile cũ đều cho các acc Nord theo id (id % so_acc, giống tao_lo_3acc.ACC_THEO_DU).
Chạy được ở MỌI MÁY: đọc DB + pool Nord của chính máy đó (app phải mở). Mỗi máy chỉ chia pool của mình.
Chỉ đổi user/pass Nord, GIỮ nguyên server. Bỏ qua folder có chữ "BÁN", profile đang mở, profile gần giờ đăng (±15').
Trần tự đặt 250 profile/acc: vượt thì cảnh báo (vẫn chia) — cần thêm acc Nord hoặc bớt profile.
Dùng: py -X utf8 scripts/chia_acc_nord.py [--that]     (mặc định chạy THỬ)"""
import sys, os, json, sqlite3, datetime as dt
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import call
from tao_lo_3acc import ACC_THEO_DU, DB
def db(sql, *a):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); r = c.execute(sql, a).fetchall(); c.close(); return r
J = lambda r: json.loads(r["result"]["content"][0]["text"])
tk = {r[0]: (r[1], r[2], r[3]) for r in db("select id, username, password, label from nord_accounts")}
if not ACC_THEO_DU: sys.exit("Chưa có acc Nord trong app (nord_accounts = 0) — thêm acc trong tab Nord Proxy rồi chạy lại.")
ten_acc = {v[0]: v[2] for v in tk.values()}
dang_mo = {(x.get("id") if isinstance(x, dict) else x) for x in J(call("browser_running", {})).get("running", [])}
gio = dt.datetime.now()
can = []
for pid, ten, fol, host, port, u in db("""select p.id, p.name, coalesce(f.name,''), p.proxy_host, p.proxy_port, p.proxy_username
        from profiles p left join folders f on f.id=p.folder_id where p.deleted_at is null and p.proxy_host like "%nordvpn.com" order by p.id"""):
    dich = ACC_THEO_DU[pid % len(ACC_THEO_DU)]
    if u == tk[dich][0]: continue
    ly_do = "folder BÁN" if "BÁN" in fol.upper() else "đang mở" if pid in dang_mo else ""
    if not ly_do:
        try:
            s = J(call("schedule_get", {"profile": pid}))
            for hm in (s.get("schedule") or s).get("slots") or []:
                h = dt.datetime.combine(gio.date(), dt.time(*map(int, str(hm.get("time", hm) if isinstance(hm, dict) else hm).split(":")[:2])))
                if abs((h - gio).total_seconds()) < 900: ly_do = f"gần giờ đăng {h:%H:%M}"
        except Exception: pass
    can.append((pid, ten, host, port, ten_acc.get(u, u), tk[dich][2], dich, ly_do))
for pid, ten, host, port, cu, moi, _, ly in can:
    print(f"{ten} (id {pid}) {host.split('.')[0]}: {cu} → {moi}" + (f"  BỎ QUA: {ly}" if ly else ""))
lam = [x for x in can if not x[7]]
# Cảnh báo trần 250 profile/acc (trần tự đặt của dự án, không phải giới hạn Nord)
dem = Counter(lab for (lab,) in db("""select coalesce(n.label, p.proxy_username) from profiles p
        left join nord_accounts n on n.username=p.proxy_username
        where p.deleted_at is null and p.proxy_host like "%nordvpn.com" """))
for x in lam:
    if x[4] in dem: dem[x[4]] -= 1
    dem[x[5]] += 1
qua_tran = {k: v for k, v in dem.items() if v > 250}
if qua_tran: print("CẢNH BÁO vượt trần 250 profile/acc:", ", ".join(f"{k} {v}" for k, v in sorted(qua_tran.items())))
print(f"Cần đổi {len(lam)}, bỏ qua {len(can) - len(lam)}")
if "--that" not in sys.argv or not lam: print("(chạy THỬ)" if lam else ""); sys.exit(0)
items = [{"profile": pid, "proxy": f"https://{host}:{port}:{tk[d][0]}:{tk[d][1]}"} for pid, _, host, port, _, _, d, _ in lam]
for k in range(0, len(items), 10):
    r = J(call("proxy_set", {"items": items[k:k + 10]}))
    if not r.get("ok"): print("proxy_set lỗi", r); sys.exit(1)
sai = [pid for pid, _, host, port, _, _, d, _ in lam
       if db("select proxy_host, proxy_port, proxy_username from profiles where id=?", pid)[0] != (host, port, tk[d][0])]
print(f"Đã đổi {len(lam)}; đọc lại DB sai: {sai or 0}")
for r in db("select n.label, count(*) from profiles p join nord_accounts n on n.username=p.proxy_username where p.deleted_at is null group by 1"): print(r)
