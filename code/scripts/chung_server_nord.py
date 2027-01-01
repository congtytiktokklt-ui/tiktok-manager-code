"""2 NICK CHUNG 1 SERVER NORD (16/12/2026, nguoi dung chon "2 nick chung 1 server" cho viec nord_het_server_1612).

Vi sao: cum da dung HET 1586 server Nord My thuong (M1 ~999, M2 ~592); 14/12 script boc nham nhom "Dedicated IP"
(407 voi MOI acc) -> nick M2 dung im + ~250 profile trong lo #829-#1128 dang giu server hong.

Lam gi: profile M2 (chua xoa, khong da ban) dang o server HONG = nhom Dedicated IP, hoac socks-us (khong phai proxy https),
hoac nick dang BAT lich 48h khong bai OK + loi proxy -> chuyen sang 1 server My THUONG ma M2 dang dung cho DUNG 1 profile
(toi da 2 profile/server). Khong lay server cua may khac / dien thoai. Giu user/pass Nord cua chinh profile, https cong 89.
Chon ban ghep (it hai nhat truoc): profile trong -> nick tat lich -> nick bat lich IT VIEW NHAT (data/luot_xem) - nick ngon de sau cung.
Hai nick co lich thi gio dang cach nhau >= 60 phut. Nick dang bat lich: bo neu sat gio dang +-15 phut (luot sau lam).
KHONG do proxy hang loat (luat vang 2): ban ghep chi lay server co bai dang OK trong 24h (hoac profile trong);
nick "chet" xac dinh qua post_history (48h khong bai OK + loi cuoi la loi proxy).

    py -X utf8 scripts/chung_server_nord.py            # THU: in ke hoach
    py -X utf8 scripts/chung_server_nord.py --that     # proxy_set + doc lai DB; ban cu data/chung_server_nord_<ddmm_HHMM>.json
    [--chi-nick]  chi lam nick dang bat lich (bo profile trong)   [--toi-da N]   [--id=822,843]  chi dinh profile
"""
import datetime as dt
import json, os, re, sys
from collections import Counter

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, nord_chung
from mcp import may

THAT = "--that" in sys.argv
TOI_DA = int(sys.argv[sys.argv.index("--toi-da") + 1]) if "--toi-da" in sys.argv else 10000
c = db_app.ket_noi()
q = lambda sql, *a: c.execute(sql, a).fetchall()


def hn(s):
    h = s["hostname"]
    return h if ".proxy." in h else h.replace(".nordvpn.com", ".proxy.nordvpn.com")


ds = nord_chung.server_day_du_nuoc(228)
assert ds, "khong lay duoc danh sach server Nord My"
DED = {hn(s) for s in ds if any((g or {}).get("title") == "Dedicated IP" for g in s.get("groups") or [])}
THUONG = {hn(s) for s in ds if hn(s) not in DED and s.get("status") == "online" and re.match(r"us\d+\.proxy\.nordvpn\.com$", hn(s))}
KHAC = nord_chung.host_may_khac()
DA_BAN = set(map(int, json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8")) or []))

ds_p = q("""select p.id, p.proxy_host, p.proxy_username, p.proxy_password, coalesce(p.tiktok_account,''), coalesce(s.enabled,0),
            coalesce(s.time_slots,'[]'), coalesce(f.name,''), p.created_at
            from profiles p left join profile_schedules s on s.profile_id=p.id left join folders f on f.id=p.folder_id
            where p.deleted_at is null and p.proxy_host like '%nordvpn.com'""")
P = {r[0]: dict(id=r[0], host=r[1], u=r[2], p=r[3], acc=r[4], bat=r[5], gio=[int(t[:2]) * 60 + int(t[3:]) for t in json.loads(r[6])],
                folder=r[7], tao=r[8] or "") for r in ds_p}
P = {k: v for k, v in P.items() if k not in DA_BAN and "BÁN" not in v["folder"].upper()}
dem = Counter(v["host"] for v in P.values())


# Khong do proxy hang loat (luat vang 2): server "song" = co bai OK 24h qua; nick "chet" = doc post_history
TU = lambda gio: (dt.datetime.utcnow() - dt.timedelta(hours=gio)).isoformat()
OK48 = {r[0] for r in q("select distinct profile_id from post_history where result='success' and posted_at>=?", TU(48))}
OK24 = {r[0] for r in q("select distinct profile_id from post_history where result='success' and posted_at>=?", TU(24))}
OK72 = {r[0] for r in q("select distinct profile_id from post_history where result='success' and posted_at>=?", TU(72))}
LOI_CUOI = {r[0]: r[1] or "" for r in q("select profile_id, error from post_history where id in (select max(id) from post_history group by profile_id)")}
LOI_PROXY = re.compile(r"tunnel|proxy|407|Proxy die", re.I)

# 1) Profile can doi
hong = []
for v in P.values():
    h = v["host"]
    if h in DED or h.startswith("socks-"):
        hong.append((v, "dedicated" if h in DED else "socks"))
    elif v["bat"] and h not in THUONG and v["id"] not in OK48 and LOI_PROXY.search(LOI_CUOI.get(v["id"], "")):
        hong.append((v, "chet"))   # server ngoai danh sach thuong + 48h khong bai OK + loi cuoi la loi proxy
    elif not v["acc"] and h not in THUONG and re.match(r"(ca-)?us\d+\.", h or ""):
        # 18/12: profile CHUA dang nhap o server My da bi Nord go (khong con trong API) → dang nhap "Proxy die ... iphey" mai.
        # Truoc chi xet nick bat lich → 35 profile cho dang nhap o M2 bi bo sot.
        hong.append((v, "server go"))
if "--chi-nick" in sys.argv:
    hong = [x for x in hong if x[0]["acc"]]
# 17/12: --id=822,843 → chi dinh profile (vd nick US dang o server nuoc khac), bo qua dieu kien "hong"
CHI_ID = next((x[5:] for x in sys.argv if x.startswith("--id=")), "")
if CHI_ID:
    hong = [(P[int(i)], "chi dinh") for i in CHI_ID.split(",") if int(i) in P]
hong.sort(key=lambda x: (not x[0]["bat"], not x[0]["acc"], x[0]["id"]))   # nick dang bat lich truoc
hong = hong[:TOI_DA]

# 2) Ban ghep: server thuong, M2 dung cho dung 1 profile, khong phai server may khac / dien thoai
# 18/12: chi chan server may khac / dien thoai THAT SU dang dung (danh sach), KHONG ap luat chia chan/le: server M2 da dung san
# (ca server "nua cua M1" tu truoc 16/12) van la IP cua M2 → ghep them 1 nick M2 khong trung IP voi may khac. Truoc: 307 server bi loai.
KHAC_THAT = {str(h).strip().lower() for h in set.__iter__(KHAC)}
ban = [v for v in P.values() if v["host"] in THUONG and dem[v["host"]] == 1 and v["host"].lower() not in KHAC_THAT
       and (v["id"] in OK72 or not v["acc"])]   # server co bai OK 72h (hoac profile trong o server thuong)
# 18/12: truoc la 24h → ngay dang bai loi ky (M2 0 bai OK tu 09:46) thi "het ban ghep" 56/64 du con 344 server 1 profile
# view gan nhat (data/luot_xem/<ddmm>.jsonl moi nhat): nick it view ghep truoc, nick ngon de sau cung
import glob
VIEW = {}
for _t in sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)[-3:]:
    for _d in open(_t, encoding="utf-8"):
        try: _x = json.loads(_d)
        except ValueError: continue
        if _x.get("ok"): VIEW[_x["pid"]] = sum((v.get("play") or 0) for v in _x.get("video") or [])
_vs = sorted(VIEW.values()); NGUONG_TOP = _vs[-max(1, len(_vs) // 10)] if _vs else 10 ** 12
ban = [v for v in ban if VIEW.get(v["id"], 0) < NGUONG_TOP]   # 10% nick nhieu view nhat KHONG bao gio bi ghep
# 01/01: nick beta / buff / bao ve de rieng server, khong ghep nick thuong vao
_BV = open(os.path.join(DA, "data", "nick_bao_ve.json"), encoding="utf-8").read()
_BV = {int(x) for x in json.loads(_BV).get("nick", {})}
ban = [v for v in ban if not re.search(r"beta|buff", v["folder"], re.I) and v["id"] not in _BV]
ban.sort(key=lambda v: (0 if not v["acc"] else 1 if not v["bat"] else 2, VIEW.get(v["id"], 0)))
# 28/12: bo server thuoc cum /24 bi ROT GOI khi di tu may nay (M2 5 cum rot 19-36% → lỗi upload/timeout; do lai sau 7 ngay)
import socket, time
try: _mg = json.load(open(os.path.join(DA, "data", "server_mat_goi.json"), encoding="utf-8"))
except (OSError, ValueError): _mg = {}
if _mg and time.time() - _mg.get("luc", 0) < 7 * 86400:
    from concurrent.futures import ThreadPoolExecutor
    def _cum(h):
        try: return socket.gethostbyname(h).rsplit(".", 1)[0]
        except OSError: return None
    with ThreadPoolExecutor(20) as _ex: _ip = list(_ex.map(_cum, [v["host"] for v in ban]))
    ban = [v for v, k in zip(ban, _ip) if k and k not in _mg["cum"]]
da_lay = set()
now = dt.datetime.now(); phut = now.hour * 60 + now.minute
kc = lambda a, b: min(abs(a - b), 1440 - abs(a - b))

ke, bo = [], []
for v, ly_do in hong:
    if v["bat"] and any(kc(g, phut) <= 15 for g in v["gio"]):
        bo.append((v["id"], "sat gio dang")); continue
    chon = None
    for b in ban:
        if b["id"] in da_lay or b["id"] == v["id"]: continue
        if b["u"] == v["u"]: continue   # 18/12: cung acc Nord + cung server = Nord chi cho 1 ket noi → phai khac acc
        if any(kc(x, y) < 60 for x in v["gio"] for y in b["gio"]): continue
        chon = b; break
    if not chon:
        bo.append((v["id"], "het ban ghep")); continue
    da_lay.add(chon["id"])
    ke.append(dict(profile=v["id"], co_nick=bool(v["acc"]), bat_lich=bool(v["bat"]), ly_do=ly_do, host_cu=v["host"],
                   host_moi=chon["host"], ghep_voi=chon["id"]))
    print(f"#{v['id']:<5} {'nick' if v['acc'] else 'trong'} {'BAT' if v['bat'] else 'tat'} ({ly_do}) {v['host']} -> {chon['host']} chung #{chon['id']}")

print(f"\nCan doi {len(hong)} | ke hoach {len(ke)} (nick bat lich {sum(k['bat_lich'] for k in ke)}, profile trong "
      f"{sum(not k['co_nick'] for k in ke)}) | bo {len(bo)}: {Counter(l for _, l in bo)}")

if THAT and ke:
    tep = os.path.join(DA, "data", f"chung_server_nord_{now:%d%m_%H%M}.json")
    json.dump(ke, open(tep, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    items = [{"profile": k["profile"], "proxy": f"https://{k['host_moi']}:89:{P[k['profile']]['u']}:{P[k['profile']]['p']}"} for k in ke]
    for i in range(0, len(items), 50):
        print(str(may.json_tool("proxy_set", {"items": items[i:i + 50]}))[:200])
    c2 = db_app.ket_noi()
    sai = [k["profile"] for k in ke if c2.execute("select proxy_host, proxy_port from profiles where id=?", (k["profile"],)).fetchone()
           != (k["host_moi"], 89) and c2.execute("select proxy_host from profiles where id=?", (k["profile"],)).fetchone()[0] != k["host_moi"]]
    print("doc lai DB: dung", len(ke) - len(sai), "/", len(ke), "| sai:", sai, "| ban luu:", tep)
