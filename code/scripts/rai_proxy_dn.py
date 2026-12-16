"""Rai proxy cho nick DA DANG NHAP dang bi don IP (nhieu nick chung 1 server Nord Phap). Chay theo LO nho.
Chi doi server (cung Phap, cung tai khoan Nord, https cong 89); KHONG dang nhap lai. Mac dinh chay THU.
    py -X utf8 scripts/rai_proxy_dn.py 85 86 87 88 89          -> in ke hoach (THU)
    py -X utf8 scripts/rai_proxy_dn.py 85 86 87 88 89 --that   -> proxy_set + doc lai DB
Bo qua nick: khong o folder chinh, dang mo, co gio dang trong +-30 phut, server hien tai khong bi don,
(06/12: ho tro ca nick UK — server Anh London + Manchester). Server moi Phap: Paris + Marseille xen ke, load <= 50, khong trung server nao dang dung.
Ban cu: data/rai_proxy_dn_<ddmm_HHMM>.json. Khong in user/pass Nord.
08/12 --sang-my: nick FR/UK DOI NUOC sang server My (New York + Los Angeles xen ke, 1 nick/server), bo dieu kien "server bi don"
  (thi nghiem 10 nick FR sang My, nguoi dung 08/12). Vd: py -X utf8 scripts/rai_proxy_dn.py 55 57 --sang-my [--that]"""
import sys, os, json, sqlite3, datetime as dt, collections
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


ids = [int(x) for x in sys.argv[1:] if x.isdigit()]
SANG_MY = "--sang-my" in sys.argv
assert ids, "Can liet ke id nick, vd: 85 86 87 88 89"
FOLDER_CHINH = json.load(open(os.path.join(DA, "data", "cau_hinh.json"), encoding="utf-8"))["folder_chinh"]
dang_mo = {x.get("id") if isinstance(x, dict) else x for x in J(call("browser_running", {})).get("running", [])}
dem_host = collections.Counter(h for h, in db("select proxy_host from profiles where deleted_at is null and proxy_host<>''"))
bay_gio = dt.datetime.now().hour * 60 + dt.datetime.now().minute


def gan_gio_dang(pid):
    cfg = J(call("schedule_get", {"profile": pid})).get("config", {})
    for s in cfg.get("timeSlots") or []:
        h, m = (int(x) for x in s.split(":")[:2])
        d = abs(h * 60 + m - bay_gio)
        if min(d, 1440 - d) <= 30: return s
    return None


can, bo = [], []
for pid in ids:
    r = db("""select pr.id, pr.name, coalesce(f.name,''), pr.proxy_host, pr.proxy_username, pr.proxy_password
              from profiles pr left join folders f on f.id=pr.folder_id where pr.id=? and pr.deleted_at is null""", pid)
    if not r: bo.append((pid, "khong co / da xoa")); continue
    _, ten, fol, host, u, p = r[0]
    if fol != FOLDER_CHINH: bo.append((pid, f"folder '{fol}'")); continue
    if not host.startswith(("fr", "uk")): bo.append((pid, "khong phai server Phap/Anh")); continue
    if dem_host[host] < 2 and not SANG_MY: bo.append((pid, "server da rieng")); continue
    if pid in dang_mo: bo.append((pid, "dang mo")); continue
    s = gan_gio_dang(pid)
    if s: bo.append((pid, f"sat gio dang {s}")); continue
    can.append((pid, ten, host, u, p))
for pid, ly in bo: print(f"BO #{pid}: {ly}")
assert can, "Khong nick nao du dieu kien."

dang_dung = set(dem_host) | nord_chung.host_may_khac()
thay = set()


def kho_server(nuoc, tp1, tp2):
    a, b = [], []
    for city, lst in ((tp1, a), (tp2, b)):
        for s in (J(call("nord_servers", {"country": nuoc, "city": city, "limit": 30})).get("servers") or []):
            h = s["hostname"]
            if s["load"] <= LOAD_MAX and h not in dang_dung and h not in thay:
                thay.add(h); lst.append(h)
        for h in nord_chung.server_day_du(nuoc, city, dang_dung | thay, LOAD_MAX):   # 16/12: app chi tra 30 server/thanh pho
            thay.add(h); lst.append(h)
    return [h for pair in zip(a, b) for h in pair] + a[len(b):] + b[len(a):]   # xen ke 2 thanh pho


POOL = {"fr": kho_server("FR", "Paris", "Marseille") if any(h.startswith("fr") for _, _, h, _, _ in can) else [],
        "uk": kho_server("GB", "London", "Manchester") if any(h.startswith("uk") for _, _, h, _, _ in can) else []}
if SANG_MY:
    POOL = {"us": kho_server("US", "New York", "Los Angeles")}
ghep = []
for x in can:
    nuoc = "us" if SANG_MY else x[2][:2]
    assert POOL[nuoc], f"Het server {nuoc} trong."
    ghep.append((x, POOL[nuoc].pop(0)))

ke_hoach = {}
for (pid, ten, host_cu, u, p), host_moi in ghep:
    ke_hoach[pid] = {"ten": ten, "host_cu": host_cu, "host_moi": host_moi}
    print(f"{ten} (id {pid}): {host_cu.split('.')[0]} -> {host_moi.split('.')[0]}")
print(f"\nTong: {len(ke_hoach)} nick | server moi khac nhau: {len({k['host_moi'] for k in ke_hoach.values()}) == len(ke_hoach)}")

if "--that" not in sys.argv:
    print("\n(CHAY THU — chua ghi gi. Them --that de lam that.)"); sys.exit(0)

tep = os.path.join(DA, "data", f"rai_proxy_dn_{dt.datetime.now():%d%m_%H%M}.json")
json.dump(ke_hoach, open(tep, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
cred = {pid: (u, p) for pid, _, _, u, p in can}
items = [{"profile": pid, "proxy": f"https://{k['host_moi']}:89:{cred[pid][0]}:{cred[pid][1]}"} for pid, k in ke_hoach.items()]
r = J(call("proxy_set", {"items": items}))
if not r.get("ok"): print("proxy_set LOI:", {k: v for k, v in r.items() if k != "items"}); sys.exit(1)
sai = [pid for pid, k in ke_hoach.items()
       if db("select proxy_type, proxy_host, proxy_port from profiles where id=?", pid)[0] != ("https", k["host_moi"], 89)]
print(f"Da rai {len(ke_hoach)} nick; doc lai DB sai: {sai or 0} | ban cu: {tep}")
# 08/12: proxy_refresh cap nhat IP WebRTC + geo/timezone trong van tay theo proxy moi (truoc day thieu buoc nay → van tay
# giu vi tri cu). Tung nick 1, cach 5 giay (goi chung nhieu nick 1 luc bi "Proxy die" do 1 acc Nord). Loi thi in ra de chay lai.
import time
loi_rf = []
for pid in ke_hoach:
    time.sleep(5)
    kq = (J(call("proxy_refresh", {"profiles": [pid]})).get("results") or [{}])[0]
    if not kq.get("ok"): loi_rf.append(pid)
    print(f"  proxy_refresh #{pid}: {'ok' if kq.get('ok') else kq.get('error', '?')[:60]}")
if loi_rf: print(f"CHUA cap nhat van tay: {loi_rf} → cho 15 phut roi goi proxy_refresh lai tung nick")
