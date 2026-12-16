"""Rai proxy: moi nick CHUA DANG NHAP mot server Nord Phap RIENG (1 IP / 1 nick), de bot bi
lien doi khi TikTok thay nhieu acc cung IP. GIU nguyen tai khoan Nord (user/pass), chi doi server; https, cong 89.
Chon nick: chua co @ (tiktok_account rong), folder khong co chu "BAN", proxy hien tai la *.nordvpn.com, khong dang mo.
Server moi: lay tu nord_servers (Paris + Marseille), load <= LOAD_MAX, loai bo moi server DANG duoc profile khac dung
(tranh trung IP), moi nick mot server khac nhau. Uu tien server load thap.
    py -X utf8 scripts/rai_proxy_fr.py          -> chi in ke hoach (THU)
    py -X utf8 scripts/rai_proxy_fr.py --that   -> proxy_set theo lo 10, doc lai DB kiem tra
Ban cu ghi data/rai_proxy_<ddmm_HHMM>.json. Khong in user/pass Nord."""
import sys, os, json, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import call
import nord_chung
DB = __import__("db_app").DB.replace(chr(92), "/")
LOAD_MAX = 50
J = lambda r: json.loads(r["result"]["content"][0]["text"])


def db(sql, *a):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    r = c.execute(sql, a).fetchall(); c.close(); return r


def co_at(tk):
    if not tk: return False
    try: return bool((json.loads(tk).get("user") or {}).get("uniqueId"))
    except Exception: return False


# --- Nick can rai: chi folder chinh (nick nuoi), chua dang nhap, khong dang mo ---
FOLDER_CHINH = json.load(open(os.path.join(DA, "data", "cau_hinh.json"), encoding="utf-8"))["folder_chinh"]
dang_mo = {x.get("id") if isinstance(x, dict) else x for x in J(call("browser_running", {})).get("running", [])}
can = []
for pid, ten, fol, host, port, u, p, tk in db("""select pr.id, pr.name, coalesce(f.name,''), pr.proxy_host, pr.proxy_port,
        pr.proxy_username, pr.proxy_password, pr.tiktok_account from profiles pr left join folders f on f.id=pr.folder_id
        where pr.deleted_at is null and pr.proxy_host like '%nordvpn.com' order by pr.id"""):
    if co_at(tk): continue                        # da dang nhap -> bo
    if fol != FOLDER_CHINH: continue              # chi nick nuoi; bo folder BAN / tat lich / khong xac dinh
    if pid in dang_mo: continue
    can.append((pid, ten, host, u, p))
assert can, "Khong co nick chua dang nhap nao de rai."

# Chi rai nick BI DON: server hien tai dang bi >=2 nick (trong danh sach) dung chung.
# Nick dang mot minh mot server (1 IP rieng) -> de im, khong doi.
import collections as _cl
dem_host = _cl.Counter(h for _, _, h, _, _ in can)
can = [x for x in can if dem_host[x[2]] >= 2]
assert can, "Khong co nick nao bi don IP — tat ca da moi nick mot server rieng."

# --- Pool server Phap, loai server dang dung ---
dang_dung = {h for h, in db("select proxy_host from profiles where deleted_at is null and proxy_host<>''")} | nord_chung.host_may_khac()
pool, thay = [], set()
for city in ("Paris", "Marseille"):
    for s in (J(call("nord_servers", {"country": "FR", "city": city, "limit": 30})).get("servers") or []):
        h = s["hostname"]
        if s["load"] <= LOAD_MAX and h not in dang_dung and h not in thay:
            thay.add(h); pool.append(h)
if len(pool) < len(can):   # 16/12: app chi tra 30 server/thanh pho → lay them tu danh sach day du cua Nord
    for city in ("Paris", "Marseille"):
        for h in nord_chung.server_day_du("FR", city, dang_dung | thay, LOAD_MAX):
            thay.add(h); pool.append(h)
assert len(pool) >= len(can), f"Chi co {len(pool)} server trong, can {len(can)} nick."

# --- Gan 1 server / 1 nick ---
ke_hoach = {}
for (pid, ten, host_cu, u, p), host_moi in zip(can, pool):
    ke_hoach[pid] = {"ten": ten, "host_cu": host_cu, "host_moi": host_moi}
    print(f"{ten} (id {pid}): {host_cu.split('.')[0]} -> {host_moi.split('.')[0]}")
print(f"\nTong: rai {len(ke_hoach)} nick | server moi deu khac nhau: "
      f"{len({k['host_moi'] for k in ke_hoach.values()}) == len(ke_hoach)} | server con du: {len(pool) - len(can)}")

if "--that" not in sys.argv:
    print("\n(CHAY THU — chua ghi gi. Them --that de lam that.)"); sys.exit(0)

tep = os.path.join(DA, "data", f"rai_proxy_{dt.datetime.now():%d%m_%H%M}.json")
json.dump(ke_hoach, open(tep, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
cred = {pid: (u, p) for pid, _, _, u, p in can}
items = [{"profile": pid, "proxy": f"https://{k['host_moi']}:89:{cred[pid][0]}:{cred[pid][1]}"} for pid, k in ke_hoach.items()]
for i in range(0, len(items), 10):
    r = J(call("proxy_set", {"items": items[i:i + 10]}))
    if not r.get("ok"): print("proxy_set LOI:", r); sys.exit(1)
sai = [pid for pid, k in ke_hoach.items()
       if db("select proxy_type, proxy_host, proxy_port from profiles where id=?", pid)[0] != ("https", k["host_moi"], 89)]
print(f"Da rai {len(ke_hoach)} nick; doc lai DB sai: {sai or 0} | ban cu: {tep}")
