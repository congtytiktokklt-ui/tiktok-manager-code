# -*- coding: utf-8 -*-
"""06/12 MUC TIEU CAO NHAT = TANG FOLLOWER NHANH NHAT. Chi doc. Tinh +fl/nick/ngay that (theo gio doc) va ghep voi dac diem nick/video
de tim don bay cho FL (khong chi view). Ghi data/nghien_cuu/fl_don_bay_<ddmm>.md/.json.   py -X utf8 scripts/fl_don_bay.py"""
import collections, datetime as dt, glob, json, os, statistics as S, sys
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
DD = dt.datetime.now().strftime("%d%m")

def quet():
    ra = []
    for f in glob.glob(os.path.join(DA, "data/sheet_tt_us/quet_*.jsonl")):
        d = {}
        for l in open(f, encoding="utf-8"):
            try: r = json.loads(l)
            except ValueError: continue
            if r.get("code") == 0 and r.get("fl") is not None and r.get("luc"):
                d[r["pid"]] = (dt.datetime.fromisoformat(r["luc"].replace("Z", "+00:00")), r["fl"])
        if d: ra.append(d)
    return sorted(ra, key=lambda d: min(v[0] for v in d.values()))

Q = quet()
fl_ngay = {}   # pid -> +fl/ngay trung binh 7 ngay (diem dau .. diem cuoi), >=3 ngay
fl_hom = {}
for pid in Q[-1]:
    pts = sorted((d[pid] for d in Q if pid in d))
    pts = [p for p in pts if p[0] >= pts[-1][0] - dt.timedelta(days=7)]
    if len(pts) >= 3:
        gio = (pts[-1][0] - pts[0][0]).total_seconds() / 3600
        if gio >= 48: fl_ngay[pid] = (pts[-1][1] - pts[0][1]) / gio * 24
    if len([d for d in Q if pid in d]) >= 2:
        a, b = [d[pid] for d in Q if pid in d][-2:]
        gio = (a[0] - b[0]).total_seconds() / 3600
        if gio >= 6: fl_hom[pid] = (a[1] - b[1]) / gio * 24

V = collections.defaultdict(list)
for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
    try: r = json.loads(l)
    except ValueError: continue
    if r.get("ngay", "") >= "2026-11-29": V[r["pid"]].append(r)

N = {}
for pid, rs in V.items():
    if pid not in fl_ngay or rs[0].get("folder") != 2: continue
    gia = [r["giay"] for r in rs if r.get("giay")]
    v = [r["play"] or 0 for r in rs if (r.get("tuoi_video_h") or 0) >= 24]
    ngay = len({r["ngay"] for r in rs})
    N[pid] = dict(pid=pid, fl=fl_ngay[pid], fl_hom=fl_hom.get(pid), chu_de=rs[0]["chu_de"], chrome=rs[0].get("chrome"), nuoi=rs[0].get("nuoi"), lo=rs[0].get("lo"),
        dang=collections.Counter(r["nguon_dang"] for r in rs).most_common(1)[0][0] or "?", giay=int(S.median(gia)) if gia else None,
        bai_ngay=round(len(rs) / max(ngay, 1), 1), tv=int(S.median(v)) if v else None, hashtag=round(S.mean(r["so_hashtag"] or 0 for r in rs), 1),
        sub=rs[0].get("kenh_sub"), fl0=rs[0].get("fl_nick"), kenh=rs[0]["kenh"], tuoi=rs[0].get("tuoi_nick_luc_dang"),
        cap=rs[0].get("post_order"))
L = list(N.values())
def nhom(key, f=lambda x: x, toi_thieu=8):
    g = collections.defaultdict(list)
    for x in L:
        k = f(x[key])
        if k is not None: g[k].append(x["fl"])
    return {k: (len(v), round(S.mean(v), 2), round(S.median(v), 2)) for k, v in g.items() if len(v) >= toi_thieu}
def b_giay(g): return None if g is None else "<=30s" if g <= 30 else "31-60s" if g <= 60 else "61-120s" if g <= 120 else ">120s"
def b_sub(s): return None if not s else "<20k" if s < 20000 else "20k-100k" if s < 100000 else ">=100k"
def b_tv(v): return None if v is None else "<100" if v < 100 else "100-500" if v < 500 else "500-2k" if v < 2000 else ">=2k"
def b_bai(b): return "<=1/ngay" if b <= 1.2 else "~2/ngay" if b <= 2.5 else ">2.5/ngay"
tong = [x["fl"] for x in L]
out = [f"# +FL/nick/ngay theo don bay ({dt.datetime.now():%d/%m %H:%M})", "",
       f"{len(L)} nick folder nuoi, >=3 lan quet / >=48h trong 7 ngay. TB {S.mean(tong):.2f}, trung vi {S.median(tong):.2f} fl/nick/ngay. Moi dong: (so nick, TB, trung vi). Tuong quan, CHUA phai nhan qua.", ""]
res = {}
for ten, key, f in [("Chu de", "chu_de", lambda x: x), ("Dang nguon", "dang", lambda x: x), ("Do dai video TB", "giay", b_giay), ("Bai/ngay", "bai_ngay", b_bai),
                    ("Sub kenh nguon", "sub", b_sub), ("View trung vi nick", "tv", b_tv), ("Chrome", "chrome", lambda x: x), ("Nuoi", "nuoi", lambda x: x), ("Thu tu lay video", "cap", lambda x: x)]:
    r = nhom(key, f); res[ten] = r
    out.append(f"## {ten}"); out += [f"- {k}: {n} nick | TB {m} | TV {md}" for k, (n, m, md) in sorted(r.items(), key=lambda z: -z[1][1])]; out.append("")
top = sorted(L, key=lambda x: -x["fl"])[:15]
out.append("## 15 nick len FL nhanh nhat"); out += [f"- #{x['pid']} +{x['fl']:.1f}/ngay | {x['chu_de']} | {x['kenh']} ({x['dang']}, {x['giay']}s, {x['bai_ngay']} bai/ngay, view TV {x['tv']}, Chrome {x['chrome']})" for x in top]
dich = [x for x in L if x["fl"] <= 0.05]
out.append(f"\n## {len(dich)}/{len(L)} nick gan nhu KHONG len FL (<=0.05/ngay); theo chu de: " + str(dict(collections.Counter(x['chu_de'] for x in dich).most_common(8))))
open(os.path.join(DA, "data/nghien_cuu", f"fl_don_bay_{DD}.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(nick=L, nhom=res), open(os.path.join(DA, "data/nghien_cuu", f"fl_don_bay_{DD}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\n".join(out))
