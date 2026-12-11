"""SOI KHAN GIA TRONG TIKTOK STUDIO (07/12, nguoi dung: "toi uu gio dang theo gio tep khan gia theo doi; Studio co nhieu phan tich").
CHI DOC: mo Chrome cua nick -> tiktokstudio/analytics/followers -> trang tu goi API /aweme/v2/data/insight/ -> doc lai cac
response do (fetch dung URL trang vua goi, khong ky them) -> luu -> dong. Khong bam/sua gi.

Lay duoc moi nick: so follower, so nguoi xem (unique viewer 7 ngay), gioi tinh, tuoi, QUOC GIA (+ thanh pho),
GIO HOAT DONG cua follower theo tung gio (~10 ngay) va theo ngay. Gio tra ve theo mui gio trinh duyet (tz_name trong URL),
script tu doi sang gio VN va gio My ET.

Chon nick (mac dinh): nick trong data/nick_bao_ve.json (nick ngon) co >= 50 fl, chua soi trong 6 ngay, it nhat truoc.
An toan: bo nick +-20 phut quanh gio dang; toi da 10 profile mo (dieu phoi); nick dang mo san thi doc nhung KHONG dong.

    py -X utf8 -u scripts/soi_khan_gia_studio.py --so 5          # 5 nick
    py -X utf8 -u scripts/soi_khan_gia_studio.py --nick 15,263     # nick chi dinh
Ra: data/khan_gia/khan_gia.jsonl (1 dong / nick / lan soi) + data/khan_gia/bao_cao_<ddmm>.md
"""
import sys, os, json, time, sqlite3, glob, statistics as st, datetime as dt
from urllib.parse import unquote
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import may
from db_app import DB
from soi_studio import gio_dang, sat_gio_dang

OUT = os.path.join(DA, "data", "khan_gia"); os.makedirs(OUT, exist_ok=True)
KHO = os.path.join(OUT, "khan_gia.jsonl")
TZ = {"America/Los_Angeles": -8, "America/New_York": -5, "America/Chicago": -6, "America/Denver": -7, "UTC": 0}
JS = r"""(async()=>{const us=[...new Set(performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/data/insight/')))];
if(!us.length) return {loi:'chua_co_api'};
const ra={tz:'',d:{}};
for(const u of us){try{const m=u.match(/tz_name=([^&]+)/); if(m) ra.tz=decodeURIComponent(m[1]);
 const j=await (await fetch(u,{credentials:'include'})).json();
 for(const [k,v] of Object.entries(j)) if(v!==null && !['extra','log_pb','status_code','status_msg'].includes(k)) ra.d[k]=v;}catch(e){}}
return ra;})()"""


def doc_nick(pid, mo_san):
    if not mo_san:
        kq = may.json_tool("browser_open", {"profiles": [pid]}, timeout=900)
        if kq.get("failed") or kq.get("loi") or kq.get("error"): return {"loi": "không mở được: " + json.dumps(kq, ensure_ascii=False)[:200]}
        time.sleep(4)
    may.json_tool("browser_goto", {"profile": pid, "url": "https://www.tiktok.com/tiktokstudio/analytics/followers",
                                   "waitUntil": "domcontentloaded"}, timeout=150)
    for _ in range(12):
        time.sleep(4)
        v = may.json_tool("browser_eval", {"profile": pid, "script": JS, "awaitPromise": True}, timeout=180).get("value")
        d = v.get("d", {}) if isinstance(v, dict) else {}
        if d.get("follower_active_history_hours") and d.get("follower_location_percent") and d.get("follower_age_distribution"): return v
    return v if isinstance(v, dict) and v.get("d") else {"loi": "Studio không trả số follower (hết phiên? nick < ngưỡng?)"}


def tom_tat(pid, v):
    d, lech = v.get("d", {}), TZ.get(v.get("tz") or "America/Los_Angeles", -8)
    gio = [x["value"] for x in (d.get("follower_active_history_hours") or []) if x.get("status") == 0 and x.get("value")]
    tb = [round(st.mean(g[i] for g in gio)) for i in range(24)] if gio else []
    doi = lambda h, dich: (h - lech + dich) % 24          # gio trinh duyet -> gio dich
    tb_vn = [0] * 24; tb_et = [0] * 24
    for h, x in enumerate(tb): tb_vn[doi(h, 7)] = x; tb_et[doi(h, -5)] = x
    vang_vn = sorted(range(24), key=lambda h: -tb_vn[h])[:3] if tb else []
    qg = [(c.get("country_name"), round(c.get("country_vv_percent") or 0, 3)) for c in (d.get("follower_location_percent") or {}).get("country_percent_list") or []]   # 11/12: Studio co the tra None
    lay = lambda k: {a["key"]: round(a["value"], 3) for a in ((d.get(k) or {}).get("value") or [])}
    return {"pid": pid, "luc": dt.datetime.now().isoformat(timespec="minutes"), "tz_nguon": v.get("tz"),
            "follower": (d.get("follower_num") or {}).get("value"), "nguoi_xem_7n": (d.get("unique_viewer_num") or {}).get("value"),
            "gioi": lay("follower_gender_percent"), "tuoi": lay("follower_age_distribution"), "quoc_gia": qg[:8],
            "my_pt": next((p for c, p in qg if c == "US"), 0), "gio_tb_vn": tb_vn, "gio_tb_et": tb_et, "gio_vang_vn": vang_vn,
            "gio_vang_et": [(h - 12) % 24 for h in vang_vn]}


def chon(c, so):
    try: bv = {int(k) for k in json.load(open(os.path.join(DA, "data/nick_bao_ve.json"), encoding="utf-8"))["nick"]}
    except (OSError, ValueError, KeyError): bv = set()
    q = sorted(glob.glob(os.path.join(DA, "data/sheet_tt_us/quet_*.jsonl")), key=os.path.getmtime)[-1]
    fl = {}
    for l in open(q, encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("fl") is not None: fl[r["pid"]] = r["fl"]
    gan = {}
    if os.path.exists(KHO):
        for l in open(KHO, encoding="utf-8"):
            r = json.loads(l); gan[r["pid"]] = r["luc"]
    moc = (dt.datetime.now() - dt.timedelta(days=6)).isoformat()
    ung = [p for p in bv if fl.get(p, 0) >= 50 and gan.get(p, "") < moc]
    return sorted(ung, key=lambda p: -fl.get(p, 0))[:so]


def main():
    a = sys.argv[1:]
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ds = [int(x) for x in a[a.index("--nick") + 1].split(",")] if "--nick" in a else chon(c, int(a[a.index("--so") + 1]) if "--so" in a else 10)
    print(f"Soi khán giả Studio: {len(ds)} nick {ds}")
    kq = []
    for pid in ds:
        s = sat_gio_dang(gio_dang(c, pid))
        if s: print(f"#{pid}: BỎ (sát giờ đăng {s})"); continue
        chay = may.json_tool("browser_running", {}).get("running") or []
        mo_san = pid in chay
        if not mo_san and len(chay) >= 10: print("DỪNG: đã có 10 profile đang mở."); break
        try:
            v = doc_nick(pid, mo_san)
        except Exception as e:
            v = {"loi": str(e)[:200]}
        finally:
            if not mo_san:
                try: may.json_tool("browser_close", {"profiles": [pid]})
                except Exception: pass
        if v.get("loi"): print(f"#{pid}: LỖI {v['loi']}"); continue
        r = tom_tat(pid, v); kq.append(r)
        open(KHO, "a", encoding="utf-8").write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"#{pid}: {r['follower']} fl, Mỹ {r['my_pt']*100:.0f}%, top {r['quoc_gia'][:3]}, giờ vàng VN {r['gio_vang_vn']}")
    if kq:
        dd = dt.datetime.now().strftime("%d%m")
        L = [f"# Khán giả Studio — {dd[:2]}/{dd[2:]} ({len(kq)} nick, chỉ đọc)", "",
             "| Nick | Follower | Mỹ | Quốc gia top | Tuổi nhiều nhất | Giờ vàng (VN) | Giờ vàng (Mỹ ET) |", "|---|---:|---:|---|---|---|---|"]
        for r in kq:
            tuoi = max(r["tuoi"], key=r["tuoi"].get) if r["tuoi"] else "-"
            L.append(f"| #{r['pid']} | {r['follower']} | {r['my_pt']*100:.0f}% | {', '.join(f'{c} {p*100:.0f}%' for c, p in r['quoc_gia'][:3])} | {tuoi} | "
                     f"{', '.join(f'{h}h' for h in r['gio_vang_vn'])} | {', '.join(f'{h}h' for h in r['gio_vang_et'])} |")
        open(os.path.join(OUT, f"bao_cao_{dd}.md"), "a", encoding="utf-8").write("\n".join(L) + "\n\n")
        print("\n".join(L))


if __name__ == "__main__":
    main()
