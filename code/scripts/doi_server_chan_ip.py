"""Đổi server Nord trống cho profile bị Microsoft chặn IP (429 / quá nhiều lần sai) trước khi chạy lại đăng nhập.
Giữ user/pass Nord (acc Nord không đổi), kiểu https, cổng 89. Ưu tiên server trống cùng thành phố, load ≤50 thấp nhất;
thành phố hết server trống thì lấy thành phố đang ít profile nhất. Không chọn lại server cũ của các lần đổi trước
(Microsoft đã chặn IP đó). Không in user/pass. Bản cũ ghi data/doi_server_chan_ip_<ddmm_HHMM>.json.

    python -X utf8 scripts/doi_server_chan_ip.py --id=692,819              → chỉ in kế hoạch
    python -X utf8 scripts/doi_server_chan_ip.py --tep=data/a.json,data/b.json --that   → proxy_set, đọc lại DB
20/10/2026: đổi 33 acc rồi chạy lại → 33/33 vào được.
"""
import sys, os, json, glob, re, sqlite3, datetime as dt
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import call, may
import nord_chung

DB = __import__("db_app").DB.replace(chr(92), "/")
LOAD_MAX = 50


def db(sql, *a):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    r = c.execute(sql, a).fetchall()
    c.close()
    return r


def trong_dai(h):   # 16/12: --dai=13000-14999 → chi chon server trong dai so (dai nick tot dang dung; us10xxx bao Proxy die)
    d = next((x[6:] for x in sys.argv if x.startswith("--dai=")), "")
    if not d: return True
    lo, hi = map(int, d.split("-"))
    m = re.match(r"[a-z]+(\d+)\.", h)
    return bool(m) and lo <= int(m.group(1)) <= hi


def server_trong(city, dung):
    t = call("nord_servers", {"country": "US", "city": city, "limit": 30})["result"]["content"][0]["text"]
    sv = json.loads(t).get("servers") or []
    hop = lambda h: re.match(r"us\d+\.proxy\.nordvpn\.com$", h) and trong_dai(h)   # 14/12: bo socks-usNN (profile dung https 89)
    # 16/12: app tra ca server "Dedicated IP" (load ~0 nen dung dau) → 407/Proxy die voi moi acc thuong (#524 #581 us10450/us10592). Bo.
    dip = {x["hostname"].replace(".nordvpn.com", ".proxy.nordvpn.com") for x in nord_chung.server_day_du_nuoc(228)
           if any((g or {}).get("title") == "Dedicated IP" for g in x.get("groups") or [])}
    ra = [s["hostname"] for s in sorted(sv, key=lambda s: s["load"]) if s["hostname"] not in dung and s["hostname"] not in dip
          and s["load"] <= LOAD_MAX and hop(s["hostname"])]
    return ra or [h for h in nord_chung.server_us_day_du(city, dung, LOAD_MAX) if hop(h)]   # 14/12: app chi tra 30 server/thanh pho


# 14/12: thanh pho cu het server → uu tien thanh pho CUNG MUI GIO (truoc day nhay Omaha → Houston/McAllen bat ky)
MUI_GIO = {}
for _mg, _ds in {
    "E": "Ashburn Atlanta Baltimore Boston Buffalo Burlington Charleston Charlotte Columbus Detroit Huntington Indianapolis "
         "Louisville Miami Nashua New_Haven New_York Pittsburgh Providence Trenton Wilmington",
    "C": "Chicago Dallas Des_Moines Fargo Houston Jackson Kansas_City Little_Rock McAllen Milwaukee Minneapolis Montgomery "
         "Nashville New_Orleans Oklahoma_City Omaha Saint_Louis Sioux_Falls Wichita",
    "M": "Albuquerque Billings Boise Cheyenne Denver Phoenix Salt_Lake_City",
    "P": "Las_Vegas Los_Angeles Portland San_Francisco Seattle Lewiston"}.items():
    for _c in _ds.split(): MUI_GIO[_c.replace("_", " ")] = _mg


THAM = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
ids = [int(x) for x in THAM["id"].split(",")] if "id" in THAM else [
    x["profile_id"] for t in THAM.get("tep", "").split(",") if t for x in json.load(open(os.path.join(DA, t), encoding="utf-8"))]
assert ids, "gọi: --id=692,819 hoặc --tep=data/a.json,data/b.json [--that]"
ban_do = json.load(open(os.path.join(DA, "data", "nord_thanh_pho_us.json"), encoding="utf-8"))
thanh_pho = {s["hostname"]: city for city, ds in ban_do.items() for s in ds}
# Server mới hơn bản đồ: lấy thành phố từ kết quả tạo lô (tao_lo_3acc.py ghi ket_qua_tao_<tu>.jsonl)
for tep in glob.glob(os.path.join(DA, "data", "ket_qua_tao_*.jsonl")) + glob.glob(os.path.join(DA, "scripts", "ket_qua_tao_*.jsonl")):
    for x in map(json.loads, open(tep, encoding="utf-8")):
        thanh_pho.setdefault(x["host"], x["city"])
# 14/12: server moi hon ban do 02/12 (us13xxx–us14xxx) → lay thanh pho tu danh sach day du cua Nord (giu nick o thanh pho cu)
nord_chung.server_us_day_du("", set())
for _s in nord_chung._DAY_DU or []:
    try: thanh_pho.setdefault(_s["hostname"].replace(".nordvpn.com", ".proxy.nordvpn.com"), _s["locations"][0]["country"]["city"]["name"])
    except (KeyError, IndexError, TypeError): pass
dung ={h for h, in db("select proxy_host from profiles where proxy_host<>''")} | nord_chung.host_may_khac()
# Server cũ của các lần đổi trước: Microsoft đã chặn IP đó, không chọn lại dù nay đang trống.
for tep in glob.glob(os.path.join(DA, "data", "doi_server_chan_ip_*.json")) + glob.glob(os.path.join(DA, "scripts", "doi_server_16-10*.json")):
    dung |= {k["host_cu"] for k in json.load(open(tep, encoding="utf-8")).values()}
dem = Counter(thanh_pho.get(h) for h, in db("select proxy_host from profiles where deleted_at is null"))
hien = {pid: (host, u, p) for pid, host, u, p in db(
    f"select id, proxy_host, proxy_username, proxy_password from profiles where id in ({','.join(map(str, ids))})")}
assert len(hien) == len(ids) and all(u and p for _, u, p in hien.values())

# --tranh-lich=N (14/11): bỏ thành phố có lịch BẬT đăng cách < N phút giờ đăng của profile (luật 16/10 dùng N=5),
# tính cả profile vừa chuyển tới trong lượt này. Giờ đăng lấy cả khi lịch profile đang tắt (sắp bật lại).
TRANH = int(THAM.get("tranh-lich", 0))
gio = {p: [int(t[:2]) * 60 + int(t[3:]) for t in json.loads(ts or "[]")] for p, ts in db("select profile_id, time_slots from profile_schedules")}
lich_tp = {}
for p, h in db("select s.profile_id, p.proxy_host from profile_schedules s join profiles p on p.id = s.profile_id "
               "where s.enabled = 1 and p.deleted_at is null"):
    lich_tp.setdefault(thanh_pho.get(h), []).extend((m, p) for m in gio.get(p, []))


def sat_gio(pid, c):
    kc = lambda a, b: min(abs(a - b), 1440 - abs(a - b))
    return [q for m, q in lich_tp.get(c, []) if q != pid for g in gio.get(pid, []) if kc(m, g) < TRANH]


# 16/12: nhieu server Nord (ca server trong) tra 407 cho MOI acc → thu that 1 lan truoc khi chon (bo qua: --khong-thu)
_song = {}


def song(h, u, p):
    if "--khong-thu" in sys.argv:
        return True
    if h not in _song:
        import subprocess
        r = subprocess.run(["curl", "-s", "-o", "NUL", "-w", "%{http_code}", "-m", "15", "-x", f"https://{h}:89",
                            "-U", f"{u}:{p}", "https://www.tiktok.com/robots.txt"], capture_output=True, text=True, errors="replace")
        _song[h] = r.returncode == 0 and r.stdout[:1] in "23"
    return _song[h]


ke_hoach, cache = {}, {}
for pid in ids:
    host = hien[pid][0]
    city = thanh_pho.get(host)
    moi = None
    # Dự phòng: thành phố đang ít profile nhất, đếm cả profile vừa chuyển tới để rải đều.
    for c in ([city] if city else []) + sorted(ban_do, key=lambda c: (MUI_GIO.get(c) != MUI_GIO.get(city), dem[c], c)):
        if TRANH and sat_gio(pid, c):
            continue
        if c not in cache:
            cache[c] = server_trong(c, dung)
        con = [h for h in cache[c] if h not in dung]
        if not con and (c, "day_du") not in cache:   # 14/12: 30 server cua app da dung het trong luot → lay danh sach day du
            cache[(c, "day_du")] = True
            cache[c] = [h for h in nord_chung.server_us_day_du(c, dung, LOAD_MAX) if re.match(r"us\d+\.proxy\.nordvpn\.com$", h) and trong_dai(h)]
            con = [h for h in cache[c] if h not in dung]
        for h in con:
            if song(h, hien[pid][1], hien[pid][2]):
                break
        else:
            h = None
        con = [h] if h else []
        if con:
            moi, city_moi = con[0], c
            break
    if not moi and "--giu-neu-het" in sys.argv:   # 14/11: hết server trống hợp luật → giữ server cũ, không dừng cả lượt
        print(pid, host, f"({city})", "→ GIỮ server cũ (hết server trống hợp luật)")
        continue
    assert moi, f"{pid}: không tìm được server trống"
    dung.add(moi)
    lich_tp.setdefault(city_moi, []).extend((m, pid) for m in gio.get(pid, []))
    dem[city] -= 1
    dem[city_moi] += 1
    ke_hoach[pid] = {"host_cu": host, "city_cu": city, "host_moi": moi, "city_moi": city_moi}
    print(pid, host, f"({city})", "→", moi, f"({city_moi})")

print("đổi", len(ke_hoach), "| khác thành phố:", [p for p, k in ke_hoach.items() if k["city_cu"] != k["city_moi"]],
      "| host mới trùng nhau:", len(ke_hoach) - len({k["host_moi"] for k in ke_hoach.values()}))

if "--that" in sys.argv:
    tep = os.path.join(DA, "data", f"doi_server_chan_ip_{dt.datetime.now():%d%m_%H%M}.json")
    json.dump(ke_hoach, open(tep, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    items = [{"profile": pid, "proxy": f"https://{k['host_moi']}:89:{hien[pid][1]}:{hien[pid][2]}"} for pid, k in ke_hoach.items()]
    print(str(may.json_tool("proxy_set", {"items": items}))[:300])
    sai = []
    for pid, t, host, port, u, p in db(
            f"select id, proxy_type, proxy_host, proxy_port, proxy_username, proxy_password from profiles where id in ({','.join(map(str, ke_hoach))})"):
        if not (t == "https" and host == ke_hoach[pid]["host_moi"] and str(port) == "89" and (u, p) == hien[pid][1:]):
            sai.append(pid)
    print("đọc lại DB: đúng", len(ke_hoach) - len(sai), "/", len(ke_hoach), "| sai:", sai, "| bản cũ:", tep)
