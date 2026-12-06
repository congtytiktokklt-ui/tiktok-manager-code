# -*- coding: utf-8 -*-
"""SO KET QUA nhom TEST hashtag nick cu (data/thi_nghiem_hashtag_cu_0612.json). Chi doc. Moi cap: nhom T (hashtag) vs C (de trong).
Chi so: video DANG SAU luc ap dung (>=24h tuoi): view TV, %0 view, %>=1k, %co shadow, so_hashtag TB; +fl/ngay sau (tu quet follower). Dong 'T thang' dem so cap.
   py -X utf8 scripts/so_ket_qua_hashtag_cu.py"""
import collections, datetime as dt, glob, json, os, statistics as S, sys
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8")
tn = json.load(open(os.path.join(DA, "data/thi_nghiem_hashtag_cu_0612.json"), encoding="utf-8"))
t0 = dt.datetime.fromisoformat(tn["bat_dau"]).astimezone().replace(tzinfo=None)
V = collections.defaultdict(list)
for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    try: t = dt.datetime.fromisoformat(r["tao"]).replace(tzinfo=None)
    except Exception: continue
    if t >= t0: V[r["pid"]].append(r)
Q = []
for f in glob.glob(os.path.join(DA, "data/sheet_tt_us/quet_*.jsonl")):
    d = {}
    for l in open(f, encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("code") == 0 and r.get("fl") is not None and r.get("luc"): d[r["pid"]] = (dt.datetime.fromisoformat(r["luc"].replace("Z", "+00:00")).replace(tzinfo=None) + dt.timedelta(hours=7), r["fl"])
    if d: Q.append(d)
def fl_ngay(p):
    pts = sorted(d[p] for d in Q if p in d); pts = [x for x in pts if x[0] >= t0 - dt.timedelta(hours=8)]
    if len(pts) < 2: return None
    h = (pts[-1][0] - pts[0][0]).total_seconds() / 3600
    return (pts[-1][1] - pts[0][1]) / h * 24 if h >= 18 else None
def so(x):
    rs = [r for r in V[x["pid"]] if (r.get("tuoi_video_h") or 0) >= 24]
    v = [r["play"] or 0 for r in rs]
    return dict(n=len(rs), tv=S.median(v) if v else None, k1=100 * sum(a >= 1000 for a in v) / len(v) if v else None, z=100 * sum(a == 0 for a in v) / len(v) if v else None,
                co=100 * sum(bool(r["trung"]) for r in rs) / len(rs) if rs else None, ht=S.mean(r["so_hashtag"] or 0 for r in V[x["pid"]]) if V[x["pid"]] else None, fl=fl_ngay(x["pid"]))
kq = {x["pid"]: so(x) for x in tn["nick"]}
cap = collections.defaultdict(dict)
for x in tn["nick"]: cap[x["cap"]][x["nhom"]] = x["pid"]
th = hoa = 0; tong = collections.defaultdict(lambda: collections.defaultdict(list))
for c, d in cap.items():
    a, b = kq[d["T"]], kq[d["C"]]
    for k in ("tv", "k1", "z", "co", "ht", "fl"):
        if a[k] is not None and b[k] is not None: tong[k]["T"].append(a[k]); tong[k]["C"].append(b[k])
    if a["tv"] is not None and b["tv"] is not None: th += a["tv"] > b["tv"]; hoa += a["tv"] == b["tv"]
nc = sum(1 for d in cap.values() if kq[d["T"]]["tv"] is not None and kq[d["C"]]["tv"] is not None)
print(f"Bat dau {tn['bat_dau']} | cap co so lieu ca 2 ben: {nc}/{len(cap)} | T thang view TV: {th}, hoa {hoa}")
for k, ten in (("tv", "view TV"), ("k1", "%>=1k"), ("z", "%0 view"), ("co", "%co shadow"), ("ht", "so hashtag TB"), ("fl", "+fl/ngay")):
    t, c = tong[k]["T"], tong[k]["C"]
    if t: print(f"  {ten}: T {S.mean(t):.2f} (TV {S.median(t):.2f}) | C {S.mean(c):.2f} (TV {S.median(c):.2f}) | {len(t)} cap")
print("Do tin:", "du" if nc >= 15 else "so bo" if nc >= 5 else "it", "(can >=15 cap, moi nick >=3 video sau ap dung)")
