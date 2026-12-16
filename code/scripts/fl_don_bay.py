# -*- coding: utf-8 -*-
"""06/12 MUC TIEU CAO NHAT = TANG FOLLOWER NHANH NHAT. Chi doc. Tinh +fl/nick/ngay that (theo gio doc) va ghep voi dac diem nick/video
de tim don bay cho FL (khong chi view). Ghi data/nghien_cuu/fl_don_bay_<ddmm>.md/.json.   py -X utf8 scripts/fl_don_bay.py"""
import collections, datetime as dt, glob, json, os, statistics as S, sys
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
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
try:
    import kho_du_lieu
    _kv_sql = kho_du_lieu.doc_kho_video()
    for _pid, _rs in _kv_sql.items():
        _rs_loc = [r for r in _rs if r.get("ngay", "") >= "2026-11-29"]
        if _rs_loc: V[_pid] = _rs_loc
except Exception:
    for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("ngay", "") >= "2026-11-29": V[r["pid"]].append(r)

N = {}
# 14/12: chu de THAT theo tieu de video (nhan gan kenh sai ~1/5 nick) — web_do.chu_de_that
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import web_do
    CD_THAT, NGACH_THAT, _, _ = web_do.chu_de_that(V)
except Exception as _loi:
    print("khong tinh duoc chu de that:", _loi); CD_THAT, NGACH_THAT = {}, {}
for pid, rs in V.items():
    if pid not in fl_ngay or rs[0].get("folder") != 2: continue
    gia = [r["giay"] for r in rs if r.get("giay")]
    v = [r["play"] or 0 for r in rs if (r.get("tuoi_video_h") or 0) >= 24]
    ngay = len({r["ngay"] for r in rs})
    N[pid] = dict(pid=pid, fl=fl_ngay[pid], fl_hom=fl_hom.get(pid), chu_de=CD_THAT.get(pid) or rs[0]["chu_de"],
        ngach=NGACH_THAT.get(pid) or "?", chrome=rs[0].get("chrome"), nuoi=rs[0].get("nuoi"), lo=rs[0].get("lo"),
        dang=collections.Counter(r["nguon_dang"] for r in rs).most_common(1)[0][0] or "?", giay=int(S.median(gia)) if gia else None,
        bai_ngay=round(len(rs) / max(ngay, 1), 1), tv=int(S.median(v)) if v else None, hashtag=round(S.mean(r["so_hashtag"] or 0 for r in rs), 1),
        sub=rs[0].get("kenh_sub"), fl0=rs[0].get("fl_nick"), kenh=rs[0]["kenh"], tuoi=rs[0].get("tuoi_nick_luc_dang"),
        cap=rs[0].get("post_order"),
        # 10/12 them cac "don bay" giong ben view (ty le bai co dac diem) + follower/1k view
        pt_ht3=sum(1 for r in rs if (r.get("so_hashtag") or 0) >= 3) / len(rs), pt_yt=sum(1 for r in rs if r.get("hashtag_yt")) / len(rs),
        pt_emoji=sum(1 for r in rs if r.get("emoji")) / len(rs), pt_ai=sum(1 for r in rs if r.get("ai_caption")) / len(rs),
        pt_part=sum(1 for r in rs if r.get("co_part")) / len(rs), so_chu=int(S.median([r.get("so_chu") or 0 for r in rs])),
        tuoi_nick=max([r.get("tuoi_nick_luc_dang") or 0 for r in rs]),
        view_ngay=sum((r["play"] or 0) for r in rs if (r.get("tuoi_video_h") or 0) >= 24) / max(ngay, 1))
    N[pid]["fl_1k"] = round(fl_ngay[pid] / (N[pid]["view_ngay"] / 1000), 2) if N[pid]["view_ngay"] >= 500 else None   # < 500 view/ngay: so qua nho, bo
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
def b_pt(p): return "từ nửa số bài trở lên" if p >= 0.5 else "ít hơn nửa số bài"
def b_chu(c): return "≤40 ký tự" if c <= 40 else "41–80 ký tự" if c <= 80 else ">80 ký tự"
def b_tuoi(t): return "0–6 ngày" if t <= 6 else "7–14 ngày" if t <= 14 else "≥15 ngày"


def _ghep_studio():
    """Doc data/kho_video/studio_*.jsonl (ban moi nhat theo aweme) -> (studio_ngach, studio_chu_de)."""
    st_aw = {}
    for f in sorted(glob.glob(os.path.join(DA, "data/kho_video/studio_*.jsonl")), key=os.path.getmtime):
        try:
            with open(f, encoding="utf-8") as fp:
                for l in fp:
                    try: d = json.loads(l)
                    except ValueError: continue
                    aw = str(d.get("aweme") or "")
                    if not aw or "loi" in d or not d.get("view_studio"): continue
                    st_aw[aw] = d
        except OSError:
            continue
    aw_pid = {}
    for pid, rs in V.items():
        for r in rs:
            aw = str(r.get("aweme") or "")
            if aw: aw_pid[aw] = pid
    by_ngach = collections.defaultdict(list)
    by_cd = collections.defaultdict(list)
    for aw, d in st_aw.items():
        pid = d.get("pid") or aw_pid.get(aw)
        if pid is None: continue
        cd = CD_THAT.get(pid) or (V.get(pid, [{}])[0].get("chu_de")) or "?"
        ng = NGACH_THAT.get(pid) or "?"
        by_ngach[(cd, ng)].append(d)
        by_cd[cd].append(d)

    def tong_hop(ds):
        xh = [float(x["xem_het"]) for x in ds if x.get("xem_het") is not None]
        xtb = [float(x["xem_tb_giay"]) for x in ds if x.get("xem_tb_giay") is not None]
        fy = [float((x.get("nguon") or {}).get("fy")) for x in ds if (x.get("nguon") or {}).get("fy") is not None]
        vs_sum = sum(float(x.get("view_studio") or 0) for x in ds)
        fl_sum = sum(float(x.get("follow_moi") or 0) for x in ds)
        return {
            "so_video": len(ds),
            "xem_het_tv": round(100 * S.median(xh), 1) if xh else None,
            "xem_tb_giay_tv": round(S.median(xtb), 1) if xtb else None,
            "fl_moi_tong": int(fl_sum),
            "view_studio_tong": int(vs_sum),
            "fl_1k_studio": round(1000 * fl_sum / vs_sum, 2) if vs_sum >= 1000 else None,
            "ty_le_fy": round(100 * S.median(fy), 1) if fy else None,
        }

    studio_ngach = []
    for (cd, ng), ds in by_ngach.items():
        if len(ds) < 3: continue
        r = tong_hop(ds)
        if r["fl_1k_studio"] is None: continue
        studio_ngach.append({"chu_de": cd, "ngach": ng, **r})
    studio_ngach.sort(key=lambda x: (-(x["fl_1k_studio"] or 0), -x["so_video"]))

    studio_cd = {}
    for cd, ds in by_cd.items():
        if len(ds) < 3: continue
        studio_cd[cd] = tong_hop(ds)
    return studio_ngach, studio_cd


STUDIO_NGACH, STUDIO_CHU_DE = _ghep_studio()

def _theo_tuoi():
    """Tach nhom theo tuoi_nick cho cac don bay de nhieu tuoi (dang, chrome, bai_ngay)."""
    kq = {}
    L_tuoi = {t: [x for x in L if b_tuoi(x["tuoi_nick"]) == t] for t in ("0–6 ngày", "7–14 ngày", "≥15 ngày")}
    for ten, key, f in [("Dạng nguồn", "dang", lambda x: x), ("Chrome", "chrome", lambda x: x), ("Bài/ngày", "bai_ngay", b_bai)]:
        kq[ten] = {}
        for t_lbl, sub in L_tuoi.items():
            g = collections.defaultdict(list)
            for x in sub:
                k = f(x[key])
                if k is not None: g[k].append(x["fl"])
            kq[ten][t_lbl] = {k: {"n": len(v), "tb": round(S.mean(v), 2), "tv": round(S.median(v), 2)}
                              for k, v in g.items() if len(v) >= 5}
    return kq

THEO_TUOI = _theo_tuoi()
tong = [x["fl"] for x in L]
out = [f"# +FL/nick/ngay theo don bay ({dt.datetime.now():%d/%m %H:%M})", "",
       f"{len(L)} nick folder nuoi, >=3 lan quet / >=48h trong 7 ngay. TB {S.mean(tong):.2f}, trung vi {S.median(tong):.2f} fl/nick/ngay. Moi dong: (so nick, TB, trung vi). Tuong quan, CHUA phai nhan qua.", ""]
res = {}
for ten, key, f in [("Chu de", "chu_de", lambda x: x), ("Dang nguon", "dang", lambda x: x), ("Do dai video TB", "giay", b_giay), ("Bai/ngay", "bai_ngay", b_bai),
                    ("Sub kenh nguon", "sub", b_sub), ("View trung vi nick", "tv", b_tv), ("Chrome", "chrome", lambda x: x), ("Nuoi", "nuoi", lambda x: x), ("Thu tu lay video", "cap", lambda x: x),
                    ("Hashtag >=3 / bai", "pt_ht3", b_pt), ("Hashtag kieu YouTube", "pt_yt", b_pt), ("Emoji trong caption", "pt_emoji", b_pt), ("Caption do AI viet", "pt_ai", b_pt),
                    ("Bai co 'Part N'", "pt_part", b_pt), ("Do dai caption", "so_chu", b_chu), ("Tuoi nick", "tuoi_nick", b_tuoi)]:
    r = nhom(key, f); res[ten] = r
    out.append(f"## {ten}"); out += [f"- {k}: {n} nick | TB {m} | TV {md}" for k, (n, m, md) in sorted(r.items(), key=lambda z: -z[1][1])]; out.append("")
top = sorted(L, key=lambda x: -x["fl"])[:15]
out.append("## 15 nick len FL nhanh nhat"); out += [f"- #{x['pid']} +{x['fl']:.1f}/ngay | {x['chu_de']} | {x['kenh']} ({x['dang']}, {x['giay']}s, {x['bai_ngay']} bai/ngay, view TV {x['tv']}, Chrome {x['chrome']})" for x in top]
dich = [x for x in L if x["fl"] <= 0.05]
out.append(f"\n## {len(dich)}/{len(L)} nick gan nhu KHONG len FL (<=0.05/ngay); theo chu de: " + str(dict(collections.Counter(x['chu_de'] for x in dich).most_common(8))))
if STUDIO_NGACH:
    out.append("\n## Studio: Top ngach keo follower / 1000 view (>=3 video)")
    out += [f"- {x['chu_de']} › {x['ngach']} ({x['so_video']} vid): {x['fl_1k_studio']} fl/1k · xem het {x['xem_het_tv']}% · {x['xem_tb_giay_tv']}s · +{x['fl_moi_tong']} fl" for x in STUDIO_NGACH[:20]]
out.append("\n## Kiem nhieu tuoi nick (nhom >=15 ngay)")
for _t, _mp in THEO_TUOI.items():
    _g15 = _mp.get("≥15 ngày") or {}
    if _g15:
        out.append(f"- {_t}: " + " | ".join(f"{k} ({v['n']}n: TB {v['tb']}, TV {v['tv']})" for k, v in _g15.items()))
open(os.path.join(DA, "data/nghien_cuu", f"fl_don_bay_{DD}.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(nick=L, nhom=res, theo_tuoi=THEO_TUOI, studio_ngach=STUDIO_NGACH, studio_chu_de=STUDIO_CHU_DE),
          open(os.path.join(DA, "data/nghien_cuu", f"fl_don_bay_{DD}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

# 10/12 ban cho WEB (giong don_bay_moi_nhat.json ben view): nhom lech >= 1,5 lan so voi ca may, kiem nhieu tuoi >=15 ngay
_NHIEU_TUOI = {"Dạng nguồn", "Chrome", "Bài/ngày"}

def _ban_web():
    n = len(L); tb = S.mean(tong) if tong else 0
    dung_im = sum(1 for x in L if x["fl"] <= 0.05)
    f1k = [x["fl_1k"] for x in L if x.get("fl_1k") is not None]
    L15 = [x for x in L if x["tuoi_nick"] >= 15]
    tb15 = S.mean([x["fl"] for x in L15]) if L15 else tb
    bang, noi_bat = [], []
    for ten, key, f in [t for t in CAC_NHOM]:
        g = collections.defaultdict(list)
        for x in L:
            k = f(x[key])
            if k is not None: g[k].append(x)
        g15 = collections.defaultdict(list)
        for x in L15:
            k = f(x[key])
            if k is not None: g15[k].append(x)
        for k, xs in g.items():
            if len(xs) < 5: continue
            fl = [x["fl"] for x in xs]; tbn = S.mean(fl)
            dt_ = "đủ" if len(xs) >= 15 else "sơ bộ" if len(xs) >= 8 else "ít"
            f1 = [x["fl_1k"] for x in xs if x.get("fl_1k") is not None]
            xs15 = g15.get(k, [])
            tb_15 = round(S.mean([x["fl"] for x in xs15]), 2) if len(xs15) >= 8 else None
            lech15 = round(tb_15 / tb15, 2) if (tb_15 is not None and tb15 > 0) else None
            r = dict(don_bay=ten, nhom=str(k), n=len(xs), tb=round(tbn, 2), tv=round(S.median(fl), 2), dung_im=round(100 * sum(1 for v in fl if v <= 0.05) / len(xs)),
                     fl_1k=round(S.median(f1), 2) if len(f1) >= 3 else None, lech=round(tbn / tb, 2) if tb > 0 else None,
                     n_15=len(xs15), tb_15=tb_15, lech_15=lech15, do_tin=dt_)
            bang.append(r)
            if r["lech"] and (r["lech"] >= 1.5 or r["lech"] <= 0.67) and dt_ != "ít":
                if ten in _NHIEU_TUOI:
                    # Chi dua vao noi_bat khi nhom >=15 ngay giu DUNG chieu lech
                    if len(xs15) < 15 or lech15 is None:
                        continue
                    cung_chieu = (r["lech"] >= 1.5 and lech15 >= 1.2) or (r["lech"] <= 0.67 and lech15 <= 0.85)
                    if not cung_chieu:
                        continue
                    noi_bat.append(f"{ten} = {k}: ≥15 ngày TB +{tb_15:.2f} ({'gấp ' + str(lech15) if lech15 >= 1 else 'chỉ ' + str(lech15)} lần cùng tuổi) — {dt_}")
                else:
                    noi_bat.append(f"{ten} = {k}: {len(xs)} nick, +{tbn:.2f} fl/nick/ngày ({'gấp ' + str(r['lech']) if r['lech'] >= 1 else 'chỉ ' + str(r['lech'])} lần cả máy) — {dt_}")
    noi_bat.sort(key=lambda s: 0 if s.endswith("đủ") else 1)
    top = sorted(L, key=lambda x: -x["fl"])[:5]
    return dict(luc=dt.datetime.now().strftime("%Y-%m-%d %H:%M"), n_nick=n, tb=round(tb, 2), tv=round(S.median(tong), 2) if tong else 0, dung_im=dung_im,
                pt_dung_im=round(100 * dung_im / n) if n else 0, fl_1k=round(S.median(f1k), 2) if f1k else None, n_fl_1k=len(f1k),
                top=[dict(pid=x["pid"], fl=round(x["fl"], 1), chu_de=x["chu_de"], tv=x["tv"], bai_ngay=x["bai_ngay"]) for x in top],
                noi_bat=noi_bat[:10], bang=bang, theo_tuoi=THEO_TUOI, studio_ngach=STUDIO_NGACH[:25], studio_chu_de=STUDIO_CHU_DE)
CAC_NHOM = [("Chủ đề", "chu_de", lambda x: x), ("Dạng nguồn", "dang", lambda x: x), ("Độ dài video TB", "giay", b_giay), ("Bài/ngày", "bai_ngay", b_bai),
            ("Sub kênh nguồn", "sub", b_sub), ("View trung vị của nick", "tv", b_tv), ("Chrome", "chrome", lambda x: x), ("Hashtag ≥3 / bài", "pt_ht3", b_pt),
            ("Hashtag kiểu YouTube", "pt_yt", b_pt), ("Emoji trong caption", "pt_emoji", b_pt), ("Caption do AI viết", "pt_ai", b_pt), ("Bài có 'Part N'", "pt_part", b_pt),
            ("Độ dài caption", "so_chu", b_chu), ("Tuổi nick", "tuoi_nick", b_tuoi)]
if L:
    json.dump(_ban_web(), open(os.path.join(DA, "data/nghien_cuu", "fl_don_bay_moi_nhat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(out))
