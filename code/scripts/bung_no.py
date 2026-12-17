# -*- coding: utf-8 -*-
"""BAT BUNG NO (14/12, nguoi dung: "nghien cuu co de y cac su bung no, chu de, dang nao moi len khong?").
Truoc day fl_don_bay chi tinh TRUNG BINH theo chu de → nick/video no (vd #681 vanlife +995 fl/ngay) bi chim.
Chi doc. Moi sang (buoi_sang, sau do_luot_xem + quet follower):
  - NICK NO: +fl 24h >= 100 HOAC >= 5x trung binh +fl/ngay 7 ngay truoc (va >= 30)
  - VIDEO NO: view >= 10.000 HOAC >= 10x trung vi view cua nick (va >= 3.000)
  Ghep chu de / kenh nguon / do dai / gio dang / hashtag → data/nghien_cuu/bung_no_<ddmm>.json + .md
  Cong don lich su data/nghien_cuu/bung_no_lich_su.jsonl (1 dong / video no, khong trung) → bang tong: chu de / do dai / gio / hashtag nao hay no.
    py -X utf8 scripts/bung_no.py
"""
import collections, datetime as dt, glob, json, os, re, statistics, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
DD = dt.datetime.now().strftime("%d%m")
NC = os.path.join(DA, "data", "nghien_cuu")


def moi_nhat(mau):
    fs = sorted(glob.glob(os.path.join(DA, mau)), key=os.path.getmtime)
    return fs


def doc_jl(f):
    ra = []
    for l in open(f, encoding="utf-8"):
        try: ra.append(json.loads(l))
        except ValueError: pass
    return ra


def fl_theo_ngay():
    """{pid: [(ngay_ts, fl)]} tu cac file quet follower (8 file moi nhat)."""
    ra = collections.defaultdict(list)
    for f in moi_nhat("data/sheet_tt_us/quet_*.jsonl")[-9:]:
        for r in doc_jl(f):
            if r.get("fl") is None or not r.get("luc"): continue
            t = dt.datetime.fromisoformat(r["luc"].replace("Z", "+00:00")).timestamp()
            ra[r["pid"]].append((t, r["fl"]))
    return {p: sorted(v) for p, v in ra.items()}


def do_dai(ms):
    s = (ms or 0) / 1000
    return "<=30s" if s <= 30 else "31-60s" if s <= 60 else "61-120s" if s <= 120 else "121-180s" if s <= 180 else ">180s"


def so_studio(aw_no):
    """14/12: xem het / giu 3s / % view tu FYP / fl moi tren 1000 view — nhom video no vs thuong."""
    nhom = {"nổ": [], "thường": []}
    import hieu_qua_kenh as hq
    for (_, aw), d in hq.studio().items():
        nhom["nổ" if aw in aw_no else "thường"].append(d)
    ra = []
    for k, ds in nhom.items():
        if not ds: ra.append(f"- {k}: chưa có số"); continue
        tb = lambda f: round(statistics.mean(x for x in map(f, ds) if x is not None), 3) if any(f(d) is not None for d in ds) else None
        ra.append(f"- {k} ({len(ds)} video): xem hết {tb(lambda d: d.get('xem_het'))} · giữ 3s {tb(lambda d: d.get('giu_3s'))}"
                  f" · % xem TB {tb(lambda d: d.get('ti_le_xem_tb'))} · từ FYP {tb(lambda d: (d.get('nguon') or {}).get('fy'))}"
                  f" · fl mới/1000 view {tb(lambda d: 1000 * (d.get('follow_moi') or 0) / d['view_studio'])}")
    return ra


def main():
    import hieu_qua_kenh as hq, web_do
    gan = hq.phan_cong()
    con = set(web_do._tuoi_nick(dt.date.today().isoformat()))
    def dung(p, a):
        return (p in con and p in gan and (a.get("createTime") or 0) >= gan[p][1].timestamp()
                and not a.get("isPrivate") and not a.get("isDelete") and a.get("play") is not None)

    the = {x["pid"]: x for x in json.load(open(moi_nhat("data/suc_khoe_nick/[0-9]*.json")[-1], encoding="utf-8"))["the"]}
    # 14/12: chu de THAT theo tieu de video (nhan gan kenh sai ~1/5 nick, #681 'du lich' that ra la van/nha nho)
    try:
        sys.path.insert(0, S); import web_do
        cd_that, ngach_that, _, _ = web_do.chu_de_that(hq.loc(web_do.kho_video(), gan))
        for pid, x in the.items():
            if pid in cd_that: x["chu_de"] = f"{cd_that[pid]} › {ngach_that.get(pid) or '?'}"
    except Exception as loi: print("  khong tinh duoc chu de that:", loi)
    flx = fl_theo_ngay()
    nick_no = []
    hop_le = web_do.fl_theo_ngay()
    for pid, ds in flx.items():
        if pid not in con or pid not in gan: continue
        ds = [(t, fl) for t, fl in ds if t >= gan[pid][1].timestamp()
              and hop_le.get(dt.date.fromtimestamp(t).isoformat(), {}).get(pid) == fl]
        if len(ds) < 2: continue
        t1, f1 = ds[-1]
        truoc = [x for x in ds if x[0] <= t1 - 20 * 3600]
        if not truoc: continue
        t0, f0 = truoc[-1]; tang = (f1 - f0) / max((t1 - t0) / 86400, 0.5)
        cu = [x for x in ds if x[0] <= t0 - 3 * 86400] or ds[:1]
        tb_cu = (f0 - cu[0][1]) / max((t0 - cu[0][0]) / 86400, 1) if cu[0][0] < t0 else 0
        if tang >= 100 or (tang >= 30 and tang >= 5 * max(tb_cu, 1)):
            x = the.get(pid, {})
            nick_no.append({"pid": pid, "nick": x.get("nick"), "fl": f1, "fl_24h": round(tang), "tb_truoc": round(tb_cu, 1),
                            "chu_de": x.get("chu_de"), "kenh": x.get("kenh"), "so_bai": x.get("so_bai")})
    nick_no.sort(key=lambda d: -d["fl_24h"])

    flv = moi_nhat("data/luot_xem/[0-9]*.jsonl")[-1]
    st_aw = hq.studio()
    video_no = []
    for r in doc_jl(flv):
        v = [a for a in (r.get("video") or []) if dung(r["pid"], a)]
        if not v: continue
        tv = statistics.median(a["play"] for a in v)
        x = the.get(r["pid"], {})
        for a in v:
            if a["play"] >= 10000 or (a["play"] >= 3000 and a["play"] >= 10 * max(tv, 1)):
                gio_vn = dt.datetime.fromtimestamp(a.get("createTime") or 0).hour
                aw = str(a.get("awemeId") or "")
                std = st_aw.get((r["pid"], aw)) or {}
                video_no.append({"pid": r["pid"], "nick": x.get("nick"), "aweme": aw, "view": a["play"], "tv_nick": tv,
                                 "like": a.get("like"), "share": a.get("share"), "save": a.get("save"),
                                 "do_dai": do_dai(a.get("duration")), "giay": round((a.get("duration") or 0) / 1000),
                                 "gio_vn": gio_vn, "ngay_dang": dt.datetime.fromtimestamp(a.get("createTime") or 0).strftime("%d/%m"),
                                 "chu_de": x.get("chu_de"), "kenh": x.get("kenh"),
                                 "st_xem_het": round(100 * float(std["xem_het"]), 1) if std.get("xem_het") is not None else None,
                                 "st_xem_tb_giay": std.get("xem_tb_giay"),
                                 "st_follow_moi": std.get("follow_moi"),
                                 "tag": re.findall(r"#(\w+)", a.get("desc") or "")[:8], "desc": (a.get("desc") or "")[:140]})
    video_no.sort(key=lambda d: -d["view"])

    # cong don lich su (khong trung aweme) + cap nhat view moi
    fls = os.path.join(NC, "bung_no_lich_su.jsonl")
    ls = {d["aweme"]: d for d in doc_jl(fls)} if os.path.exists(fls) else {}
    for d in video_no:
        d2 = dict(ls.get(d["aweme"], {"thay_lan_dau": DD})); d2.update(d); ls[d["aweme"]] = d2
    with open(fls, "w", encoding="utf-8") as f:
        for d in ls.values(): f.write(json.dumps(d, ensure_ascii=False) + "\n")

    # bang tong: ti le video no theo chu de / do dai / gio (mau so = tong video da do, tranh nhieu nick = nhieu no)
    mau = collections.Counter(); mau_dd = collections.Counter(); mau_gio = collections.Counter()
    for r in doc_jl(flv):
        x = the.get(r["pid"], {})
        for a in (r.get("video") or []):
            if not dung(r["pid"], a): continue
            mau[x.get("chu_de")] += 1; mau_dd[do_dai(a.get("duration"))] += 1
            mau_gio[dt.datetime.fromtimestamp(a.get("createTime") or 0).hour] += 1
    def bang(key, m):
        c = collections.Counter(key(d) for d in video_no)
        return sorted(((k, c[k], m[k], round(100 * c[k] / m[k], 2) if m[k] else 0) for k in c), key=lambda t: -t[3])
    tag = collections.Counter(t.lower() for d in ls.values() for t in d.get("tag", []))
    # Ngach nho dang bung no (nhom theo chu_de 'lon › ngach')
    ng_grp = collections.defaultdict(list)
    for d in video_no:
        ng_grp[d.get("chu_de") or "?"].append(d)
    ngach_dang_len = []
    for nm, ds in ng_grp.items():
        if len(ds) < 2 or nm == "?": continue
        fl_st = [d.get("st_follow_moi") for d in ds if d.get("st_follow_moi") is not None]
        ngach_dang_len.append({
            "ngach": nm, "so_video": len(ds), "view_tong": sum(d.get("view") or 0 for d in ds),
            "view_max": max(d.get("view") or 0 for d in ds), "fl_moi_studio": sum(fl_st) if fl_st else None,
        })
    ngach_dang_len.sort(key=lambda x: (-x["so_video"], -x["view_tong"]))
    kq = {"luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "nick_no": nick_no, "video_no": video_no,
          "theo_chu_de": bang(lambda d: d["chu_de"], mau), "theo_do_dai": bang(lambda d: d["do_dai"], mau_dd),
          "theo_gio_vn": bang(lambda d: d["gio_vn"], mau_gio), "ngach_dang_len": ngach_dang_len[:15],
          "tag_hay_no": tag.most_common(25), "tong_lich_su": len(ls)}
    for ten in (f"bung_no_{DD}.json", "bung_no_moi_nhat.json"):
        json.dump(kq, open(os.path.join(NC, ten), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    o = [f"# Bùng nổ {kq['luc']}", "", f"## Nick nổ (+fl 24h): {len(nick_no)}"]
    o += [f"- #{d['pid']} @{d['nick']} +{d['fl_24h']} fl (trước ~{d['tb_truoc']}/ngày) · {d['fl']} fl · {d['chu_de']} · {d['kenh']}" for d in nick_no[:20]]
    o += ["", f"## Video nổ: {len(video_no)} (lịch sử {len(ls)})"]
    o += [f"- {d['view']:,} view (nick TV {d['tv_nick']:.0f}) · #{d['pid']} · {d['chu_de']} · {d['giay']}s · đăng {d['ngay_dang']} {d['gio_vn']}h VN" + (f" · +{d['st_follow_moi']} fl Studio ({d['st_xem_het']}%)" if d.get("st_follow_moi") is not None else "") + f" · {d['desc'][:70]}" for d in video_no[:20]]
    if ngach_dang_len:
        o += ["", "## Ngách nhỏ đang nổ nhiều"] + [f"- {x['ngach']}: {x['so_video']} video nổ, tổng {x['view_tong']:,} view" + (f", +{x['fl_moi_studio']} fl Studio" if x.get("fl_moi_studio") else "") for x in ngach_dang_len[:10]]
    o += ["", "## Tỉ lệ video nổ theo chủ đề (nổ / tổng video đo, %)"] + [f"- {k}: {c}/{m} = {p}%" for k, c, m, p in kq["theo_chu_de"]]
    o += ["", "## Theo độ dài"] + [f"- {k}: {c}/{m} = {p}%" for k, c, m, p in kq["theo_do_dai"]]
    o += ["", "## Theo giờ đăng (giờ VN)"] + [f"- {k}h: {c}/{m} = {p}%" for k, c, m, p in kq["theo_gio_vn"][:8]]
    o += ["", "## Số Studio: video nổ vs video thường (TB, cộng dồn từ soi_chi_so_studio)"] + so_studio(set(ls))
    o += ["", "## Hashtag hay có trong video nổ (cộng dồn)", ", ".join(f"#{t}×{n}" for t, n in kq["tag_hay_no"])]
    open(os.path.join(NC, f"bung_no_{DD}.md"), "w", encoding="utf-8").write("\n".join(o) + "\n")
    print("\n".join(o[:30]))


if __name__ == "__main__":
    main()
