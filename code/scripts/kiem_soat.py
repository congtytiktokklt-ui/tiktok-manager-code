# -*- coding: utf-8 -*-
"""KIEM SOAT NGACH DANG LAM + NICK BETA (25/12/2026, nguoi dung: "khong chi cac cai moi tim, cac cai dang lam va test cung phai kiem soat").
Chi doc, 0 luot AI, khong tu doi gi. Web: /chi-tiet?muc=chu-de (web_chu_de.py) + o nick beta o Nghien cuu → Lam video.

    py -X utf8 scripts/kiem_soat.py          # in bang ca cum

Cach so (tranh ket luan sai do nick moi vao / doi kenh / 1 nick no):
- Follow/ngay tuan nay va tuan truoc cua CUNG nick, CUNG kenh. Dem so nick len / xuong, khong lay trung binh.
- Ca may co the cung len hoac cung xuong (TikTok, loi tai) → ngach bi coi la tut khi ty le nick len thap hon han phan con lai.
- "Dang tut" / "Dang len" phai dung it nhat 2 trong 3 ngay gan nhat. Duoi 8 nick so duoc: ghi it so, khong xep.
Nguon: data/nghien_cuu/fl_don_bay_<ddmm>.json (moi sang), data/kho_video/kho_video.jsonl.
"""
from __future__ import annotations

import collections, datetime as dt, json, math, os, statistics as stt, sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
IT = 8


def _ky(ngay: dt.date) -> list | None:
    """[[pid, fl nay, fl truoc | None, ngach, kenh]] cua 1 ngay; None neu ngay do khong co so."""
    import phat_hien as ph
    nay = ph._doc(ngay)
    if not nay: return None
    truoc = {}
    for r in ph._doc(ngay - dt.timedelta(days=7)) or []:
        x = dict(zip(ph.COT, r)); truoc[x["pid"], x["kenh"]] = x["fl"]
    ra = []
    for r in nay:
        x = dict(zip(ph.COT, r)); ng = x["ngach"]
        ra.append([x["pid"], round(x["fl"], 2), None if (v := truoc.get((x["pid"], x["kenh"]))) is None else round(v, 2),
                   f"{x['chu_de']} › {ng}" if ng not in (None, "", "?") else x["chu_de"], x["kenh"]])
    return ra


def _view(moc: dt.date) -> tuple[dict, dict]:
    """{pid: [view 48h thuong tuan nay, tuan truoc]} (bai 2-9 va 9-16 ngay tuoi, tu 2 bai moi ben) va {pid: [so bai 7 ngay, bai tren 1 phut 7 ngay]}."""
    bai, dem = collections.defaultdict(dict), collections.defaultdict(lambda: [0, 0])
    a, b, c, d = ((moc - dt.timedelta(days=n)).isoformat() for n in (2, 9, 16, 7))
    with open(os.path.join(DA, "data", "kho_video", "kho_video.jsonl"), encoding="utf-8") as f:
        for l in f:
            try: r = json.loads(l)
            except ValueError: continue
            if (r.get("ngay") or "") > c and not r.get("da_xoa"): bai[r["pid"]][r["aweme"]] = r
    v = {}
    for p, ds in bai.items():
        nay = [x["view_48h"] for x in ds.values() if b < x["ngay"] <= a and x.get("view_48h") is not None]
        cu = [x["view_48h"] for x in ds.values() if c < x["ngay"] <= b and x.get("view_48h") is not None]
        if len(nay) >= 2 and len(cu) >= 2: v[p] = [int(stt.median(nay)), int(stt.median(cu))]
        for x in ds.values():
            if x["ngay"] > d: dem[p][0] += 1; dem[p][1] += (x.get("giay") or 0) >= 60
    return v, dem


def rieng() -> dict:
    """So tho may nay: 3 ngay gan nhat co so, view, nick trong folder beta."""
    import cum, db_app
    hom, ky = dt.date.today(), []
    for lui in range(5):
        ng = hom - dt.timedelta(days=lui); k = _ky(ng)
        if k: ky.append([ng.isoformat(), k])
        if len(ky) == 3: break
    ma = cum.may_nay()["ma_may"]
    if not ky: return {"ma": ma, "ky": [], "view": {}, "beta": []}
    v, dem = _view(dt.date.fromisoformat(ky[0][0])); fl = {r[0]: r for r in ky[0][1]}
    c = db_app.ket_noi()
    ds = c.execute("select p.id from profiles p join folders f on f.id=p.folder_id where lower(f.name) like '%beta%' and p.deleted_at is null order by p.id").fetchall(); c.close()
    beta = [{"pid": p, "ngach": (fl.get(p) or [0] * 5)[3] or "", "kenh": (fl.get(p) or [0] * 5)[4] or "", "fl": fl[p][1] if p in fl else None, "truoc": fl[p][2] if p in fl else None,
             "bai": dem[p][0] if p in dem else 0, "dai": dem[p][1] if p in dem else 0, "view": (v.get(p) or [None])[0]} for p, in ds]
    soi = {}   # 29/12: canh_beta.py soi rieng nick beta moi sang
    if beta:
        try:
            with open(os.path.join(DA, "data", "canh_beta", "moi_nhat.json"), encoding="utf-8") as f: soi = json.load(f)
        except (OSError, ValueError): pass
        if soi:
            try: import canh_beta; soi["dai"] = canh_beta.dai_nay()   # 30/12: nick nao con dang bai duoi 1 phut
            except Exception: pass   # app khoa DB: van hien phan con lai
    return {"ma": ma, "ky": ky, "view": {str(p): x for p, x in v.items()}, "beta": beta, "soi": soi}


def _huong(rs: list, tat: list) -> tuple[int, int, float]:
    """(so nick len, so nick xuong, z so voi phan con lai). Doi tu 20% va tu 0,5 follow/ngay moi tinh."""
    def dem(xs):
        l = x = 0
        for r in xs:
            if r[2] is None or abs(r[1] - r[2]) < max(.5, .2 * abs(r[2])): continue
            if r[1] > r[2]: l += 1
            else: x += 1
        return l, x
    l, x = dem(rs); tl, tx = dem(tat); kl, kx = tl - l, tx - x
    if l + x < 5 or kl + kx < 20: return l, x, 0.0
    p = (kl + 1) / (kl + kx + 2); n = l + x
    return l, x, round((l - n * p) / math.sqrt(n * p * (1 - p)), 2)


def _trang_thai(rs: list, tat: list) -> str:
    l, x, z = _huong(rs, tat)
    return "tut" if x > l and z <= -1.64 else "len" if l > x and z >= 1.64 else ""


def gop(cac: list[dict]) -> dict:
    cac = [m for m in cac if m and m["ky"]]
    if not cac: return {"may": {}, "ngach": [], "beta": []}
    # ghep theo thu tu ky (0 = moi nhat) de 2 may cung nhip
    ky = [[[f"{m['ma']}-{r[0]}", *r[1:]] for m in cac if i < len(m["ky"]) for r in m["ky"][i][1]] for i in range(3)]
    ky = [k for k in ky if k]; view = {f"{m['ma']}-{p}": v for m in cac for p, v in m["view"].items()}
    nay = ky[0]; kha_chung = sum(r[1] >= 3 for r in nay) / len(nay); dung_chung = sum(r[1] <= .15 for r in nay) / len(nay); ds = []
    for ten in sorted({r[3] for r in nay if r[3] and r[3] != "?"}):
        rs = [r for r in nay if r[3] == ten]
        if len(rs) < 5: continue
        tt = [_trang_thai([r for r in k if r[3] == ten], k) for k in ky]
        l, x, z = _huong(rs, nay); so = sum(r[2] is not None for r in rs)
        huong = next((h for h in ("tut", "len") if tt[0] == h and tt.count(h) >= min(2, len(tt))), "") if so >= IT else ""
        kha, dung = sum(r[1] >= 3 for r in rs) / len(rs), sum(r[1] <= .15 for r in rs) / len(rs)
        cong = sum(max(0, r[1]) for r in rs); dau = max(rs, key=lambda r: r[1])
        vv = [view[r[0]] for r in rs if r[0] in view]; vl = sum(a > b for a, b in vv)
        # 25/12: "yeu" chi khi it nick len HAN va dung im NHIEU han ca may, de khong goi yeu ngach vua vao nick moi
        loai = ("it_so" if len(rs) < IT else "tut" if huong == "tut" else "manh" if kha >= 1.4 * kha_chung and dung <= dung_chung else
                "yeu" if kha <= .5 * kha_chung and dung >= dung_chung + .1 else "deu")
        ds.append({"ten": ten, "loai": loai, "huong": huong, "nick": len(rs), "so": so, "len": l, "xuong": x, "z": z, "kha": sum(r[1] >= 3 for r in rs), "dung": sum(r[1] <= .15 for r in rs),
                   "cong": round(cong, 1), "mot_nick": round(100 * dau[1] / cong) if cong >= 10 and dau[1] > 0 else None, "kenh": len({r[4] for r in rs}),
                   "view": int(stt.median(a for a, _ in vv)) if len(vv) >= 5 else None, "view_cu": int(stt.median(b for _, b in vv)) if len(vv) >= 5 else None, "view_len": vl, "view_so": len(vv),
                   "dau": [{"may": r[0].split("-")[0], "pid": int(r[0].split("-")[1]), "fl": r[1], "cu": r[2]} for r in sorted(rs, key=lambda r: -r[1])[:3] if r[1] >= 1],
                   "roi": [{"may": r[0].split("-")[0], "pid": int(r[0].split("-")[1]), "fl": r[1], "cu": r[2]} for r in sorted((r for r in rs if r[2] is not None and r[2] - r[1] >= 3), key=lambda r: r[1] - r[2])[:3]]})
    hang = {"tut": 0, "manh": 1, "deu": 2, "yeu": 3, "it_so": 4}
    l, x, _ = _huong(nay, nay)
    return {"may": {m["ma"]: m["ky"][0][0] for m in cac}, "nick": len(nay), "kha": round(100 * kha_chung), "dung": round(100 * dung_chung), "len": l, "xuong": x,
            "ngach": sorted(ds, key=lambda d: (hang[d["loai"]], -d["kha"] / d["nick"], -d["nick"])), "beta": [{**b, "may": m["ma"]} for m in cac for b in m["beta"]],
            "soi": next(({**m["soi"], "may": m["ma"]} for m in cac if m.get("soi")), None)}


def cho_web() -> dict:
    import cum, web_do
    from duong_noi import lay
    def kia(m):
        try:
            d = json.loads(lay(m["dia_chi"], "/app/api/kiem-soat?rieng=1", 25)[0])
            return d if d.get("ma") == m["ma"] else None
        except Exception: return None
    def lam():
        xa = [m for m in cum.ds_may() if m.get("dia_chi")]
        return {"luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "can": [cum.may_nay()["ma_may"]] + [m["ma"] for m in xa], **gop([web_do._nho_tam("kiem_soat_rieng", 1800, rieng)] + [kia(m) for m in xa])}
    return web_do._nho_tam("kiem_soat", 900, lam)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    g = gop([rieng()] + [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:] if p.endswith(".json")])
    print({k: v for k, v in g.items() if k not in ("ngach", "beta")})
    for d in g["ngach"]: print(f"{d['loai']:5} {d['huong']:3} {d['ten'][:44]:44} nick {d['nick']:3} kha {d['kha']:3} dung {d['dung']:3} | so {d['so']:3} len {d['len']:2} xuong {d['xuong']:2} z {d['z']:5} | view {d['view']}/{d['view_cu']} len {d['view_len']}/{d['view_so']} | 1 nick {d['mot_nick']}%")
    for b in g["beta"]: print(b)
