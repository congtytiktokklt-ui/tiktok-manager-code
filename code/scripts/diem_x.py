"""DIEM X + VPH nhu vidIQ, tu tinh bang YouTube API (25/12/2026, nguoi dung: "duoc day nhung can thu nghiem thoi, ban cung lam nua").
  x   = luot xem / trung vi 50 Shorts moi nhat cua CHINH kenh do (bo video duoi 2 ngay va chinh no khoi moc)
  VPH = luot xem moi gio. Do 2 lan cach nhau >=2 gio moi la VPH that; chua co lan 2 thi chi la TB tu luc dang (ghi "tb").
CHI DOC YouTube, khong dung app. Dang THU: luot_youtube.py chia viec nghien cuu thanh T (Gemini thay x/VPH) va C (nhu cu).

    py -X utf8 scripts/diem_x.py hoi-cuu [--ngay-goc]      # diem x co bao truoc view TikTok cua nick minh khong
    py -X utf8 scripts/diem_x.py san "rusty restoration" "tiny house build"   # tim video moi vuot troi, ghi moc do
    py -X utf8 scripts/diem_x.py do-lai                    # do lan 2 → VPH that
    py -X utf8 scripts/diem_x.py bao                       # so T voi C
"""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import math
import os
import statistics as stt
import sys
import time

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
KHO = os.path.join(DA, "data", "diem_x")
NEN, MOC, VIEC, SAN = (os.path.join(KHO, x) for x in ("nen_kenh.json", "moc_do.json", "viec.jsonl", "san.json"))
NGAY_MOI = 45          # chi cham video dang trong 45 ngay
VIEW_MIN = 20_000
MAX_KENH = 25          # kenh moi can do moi lan goi (2 luot API/kenh)
CHUA_API = 1500        # duoi muc nay thoi cham diem, chua luot cho viec khac
GIO_CACH = 2


def _g():
    import gemini_youtube as g
    return g


def _tuoi_gio(ngay: str) -> float | None:
    """Gio tu luc dang. Chuoi co gio (…T10:00:00Z) thi dung gio that, chi co ngay thi coi la giua ngay."""
    try:
        t = dt.datetime.fromisoformat(ngay.replace("Z", "+00:00")) if "T" in ngay else dt.datetime.fromisoformat(ngay + "T12:00:00+00:00")
    except (ValueError, AttributeError): return None
    return max(1.0, (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 3600)


def _dang(v: dict) -> str:
    return v.get("dang") or v.get("ngay") or ""


# ---------- Tinh ----------
def tinh_nen(vs: list[dict]) -> dict | None:
    """Moc cua kenh tu cac Shorts moi nhat: trung vi view, bo bai duoi 2 ngay. Duoi 8 bai thi khong du de noi."""
    cu = [v for v in vs if (_tuoi_gio(_dang(v)) or 0) >= 48]
    if len(cu) < 8: return None
    return {"tv": int(stt.median(v["view"] for v in cu)), "n": len(cu), "view": {v["id"]: v["view"] for v in cu}}


def diem(view: int, vid: str, nen: dict | None) -> float | None:
    if not nen: return None
    con = [b for a, b in nen["view"].items() if a != vid]
    tv = stt.median(con) if len(con) >= 8 else nen["tv"]
    return round(view / tv, 1) if tv >= 100 else None


def vph_that(moc: list, view: int, luc: float) -> float | None:
    """moc = [[luc, view]]. Lay moc gan nhat cach >= GIO_CACH gio va khong qua 4 ngay."""
    for t, v in reversed(moc or []):
        gio = (luc - t) / 3600
        if GIO_CACH <= gio <= 96: return round(max(0, view - v) / gio, 1)
    return None


# ---------- Do ----------
def nen_kenh(cids: list[str], toi_da: int = MAX_KENH) -> dict:
    g = _g()
    kho = g._doc_json(NEN, {}) or {}
    han = time.time() - 3 * 86400
    can = [c for c in dict.fromkeys(cids) if c and (kho.get(c) or {}).get("luc", 0) < han][:toi_da]
    for c in can:
        if g.yt_quota_con()["con"] < CHUA_API: break
        pl = g._yt_get("playlistItems", {"part": "contentDetails", "playlistId": "UUSH" + c[2:], "maxResults": 50})
        ids = [x["contentDetails"]["videoId"] for x in (pl or {}).get("items", [])]
        if pl is None: continue           # loi mang / kenh khong co Shorts: lan sau thu lai
        import luot_youtube as ly
        n = tinh_nen(ly.chi_tiet(ids)) if ids else None
        kho[c] = {"luc": time.time(), "nen": n}
    if can:
        kho = {k: v for k, v in kho.items() if v.get("luc", 0) > time.time() - 30 * 86400}
        g._ghi_json(NEN, kho)
    return {c: kho[c]["nen"] for c in cids if c in kho}


def ghi_moc(vs: list[dict]) -> dict:
    """Ghi view hien tai cua tung video; tra {id: VPH that} neu truoc do da do."""
    g = _g()
    kho = g._doc_json(MOC, {}) or {}
    luc, ra = time.time(), {}
    for v in vs:
        m = kho.setdefault(v["id"], [])
        if (h := vph_that(m, v["view"], luc)) is not None: ra[v["id"]] = h
        if not m or luc - m[-1][0] > 1800: m.append([luc, v["view"]])
        kho[v["id"]] = m[-8:]
    g._ghi_json(MOC, {k: m for k, m in kho.items() if m and m[-1][0] > luc - 14 * 86400})
    return ra


def cham(vs: list[dict]) -> list[dict]:
    """Them x, vph (co the kem vph_that) vao video MOI va du view. Video khac de nguyen."""
    ds = [v for v in vs if v.get("cid") and v.get("view", 0) >= VIEW_MIN and _dang(v) and (_tuoi_gio(_dang(v)) or 1e9) <= NGAY_MOI * 24]
    ds.sort(key=lambda v: -v["view"])
    if not ds: return vs
    nen, that = nen_kenh([v["cid"] for v in ds]), ghi_moc(ds)
    for v in ds:
        if (x := diem(v["view"], v["id"], nen.get(v["cid"]))) is not None: v["x"] = x
        v["vph"] = round(v["view"] / _tuoi_gio(_dang(v)))
        if v["id"] in that: v["vph_that"] = that[v["id"]]
    return vs


def chu(v: dict) -> str:
    """Doan ngan de dan vao dong video."""
    if "vph" not in v: return ""
    x = f" x{v['x']:g}" if v.get("x") is not None else ""
    return x + (f" {v['vph_that']:g} views/hour now" if v.get("vph_that") is not None else f" ~{v['vph']} views/hour avg")


# ---------- Thu T/C ----------
def nhom(de_bai: str) -> str:
    """Moi viec mot nhom, doi theo ngay: cung de bai hom khac co the sang nhom kia."""
    return "TC"[int(hashlib.md5(f"{de_bai}|{dt.date.today()}".encode()).hexdigest(), 16) % 2]


def ghi_viec(so, de_bai: str) -> None:
    os.makedirs(KHO, exist_ok=True)
    try: may = json.load(open(os.path.join(DA, "data", "may.json"), encoding="utf-8")).get("ma_may")
    except (OSError, ValueError): may = None
    with open(VIEC, "a", encoding="utf-8") as f:
        f.write(json.dumps({"luc": dt.datetime.now().isoformat(timespec="seconds"), "may": may, "nhom": so.nhom, "de_bai": de_bai[:160],
                            "video": len(so.v), "kenh": len(so.k), "co_diem": sum("x" in v for v in so.v.values()),
                            "hay": [so.k[m]["cid"] for m in so.hay]}, ensure_ascii=False) + "\n")


def bao() -> None:
    import tim_link_yt as t
    try: viec = [json.loads(d) for d in open(VIEC, encoding="utf-8") if d.strip()]
    except OSError: viec = []
    viec = list({(x["de_bai"], x["luc"][:10]): x for x in viec}.values())     # 1 viec nhieu dot → lay dong cuoi
    dg = {k["cid"]: k for k in t.tung_dong(t.DANH_GIA)}
    for n, ten in (("T", "Gemini thay x/VPH"), ("C", "nhu cu")):
        ds = [x for x in viec if x["nhom"] == n and (n == "C" or x["co_diem"])]
        hay = [c for x in ds for c in x["hay"]]
        xet = [dg[c] for c in hay if c in dg]
        dat = [k for k in xet if k.get("dat")]
        print(f"{n} {ten}: {len(ds)} viec | {len(hay)} kenh Gemini chon, da xet {len(xet)}, qua loc {len(dat)}"
              + (f" | trung vi view kenh dat {int(stt.median(k.get('trung_vi_chung') or 0 for k in dat)):,}" if dat else ""))
    print("Can >=10 viec moi nhom moi so duoc. Dich cuoi van la follow cua nick gan kenh, khong phai so kenh.")


# ---------- San: tu tim video moi vuot troi ----------
def san(tu_khoa: list[str]) -> list[dict]:
    import luot_youtube as ly
    g = _g(); tat = {}
    for q in tu_khoa:
        if g.yt_quota_con()["con"] < ly.CHUA_LUOT_API: print("con it luot YouTube, dung"); break
        vs = ly.tim_moi(q)
        for v in vs: tat.setdefault(v["id"], {**v, "tu_khoa": q})
        print(f"  {q}: {len(vs)} video")
    ds = list(tat.values())
    for i in range(0, len(ds), 40): cham(ds[i:i + 40])
    ds = sorted((v for v in ds if v.get("x")), key=lambda v: -v["x"])
    cu = {v["id"]: v for v in g._doc_json(SAN, []) or []}
    g._ghi_json(SAN, list({**cu, **{v["id"]: v for v in ds}}.values()))
    return ds


def in_bang(ds: list[dict], so: int = 40) -> None:
    for v in ds[:so]:
        print(f"x{v['x']:<6g} {v['view']:>11,} view {v.get('vph_that', '~' + str(v['vph'])):>8}/gio {v['ngay']} {v['giay']:>3}s [{v['tieng'] or '??'}] {v['kenh'][:24]:24} | {v['title'][:60]} | {v['id']} | {v['tu_khoa']}")


def do_lai() -> list[dict]:
    import luot_youtube as ly
    g = _g(); ds = {v["id"]: v for v in g._doc_json(SAN, []) or []}
    for v in ly.chi_tiet(list(ds)): ds[v["id"]]["view"] = v["view"]
    that = ghi_moc(list(ds.values()))
    for i, h in that.items(): ds[i]["vph_that"] = h
    g._ghi_json(SAN, list(ds.values()))
    return sorted(ds.values(), key=lambda v: -(v.get("vph_that") or 0))


# ---------- Hoi cuu: so voi view TikTok that ----------
def nghich_dao(A: list[list[float]]) -> list[list[float]]:
    n = len(A); M = [list(map(float, r)) + [float(i == j) for j in range(n)] for i, r in enumerate(A)]
    for i in range(n):
        q = max(range(i, n), key=lambda r: abs(M[r][i])); M[i], M[q] = M[q], M[i]
        M[i] = [a / M[i][i] for a in M[i]]
        for r in range(n):
            if r != i: M[r] = [a - M[r][i] * b for a, b in zip(M[r], M[i])]
    return [r[n:] for r in M]


def hoi_cuu(ngay_goc: bool = False) -> None:
    import db_app
    c = db_app.ket_noi(); cv = collections.defaultdict(dict)
    for p, v, vc in c.execute("select profile_id,video_id,view_count from channel_videos where source='youtube' and view_count>0"): cv[p][v] = vc
    tv = {p: stt.median(x.values()) for p, x in cv.items() if len(x) >= 20}
    R = []
    for d in open(os.path.join(DA, "data", "kho_video", "kho_video.jsonl"), encoding="utf-8"):
        h = json.loads(d); p, y = h["pid"], h.get("view_48h")
        if y is None or h.get("da_xoa") or h.get("rieng_tu") or p not in tv or h.get("yt_id") not in cv[p]: continue
        R.append({"p": p, "y": y, "id": h["yt_id"], "v": cv[p][h["yt_id"]], "m": tv[p], "x": cv[p][h["yt_id"]] / tv[p], "thu": h.get("bai_thu") or 1, "trung": h["trung"], "tao": h["tao"]})
    if ngay_goc:
        tep = os.path.join(KHO, "ngay_goc.json"); g = _g(); ng = g._doc_json(tep, {}) or {}
        thieu = [i for i in dict.fromkeys(r["id"] for r in R) if i not in ng]
        for i in range(0, len(thieu), 50):
            if g.yt_quota_con()["con"] < CHUA_API: break
            for it in (g._yt_get("videos", {"part": "snippet", "id": ",".join(thieu[i:i + 50])}) or {}).get("items", []): ng[it["id"]] = it["snippet"]["publishedAt"]
        g._ghi_json(tep, ng)
        for r in R:
            if r["id"] in ng: r["tuoi"] = (dt.datetime.fromisoformat(r["tao"]) - dt.datetime.fromisoformat(ng[r["id"]].replace("Z", "+00:00"))).total_seconds() / 86400
        print("co ngay goc:", sum("tuoi" in r for r in R))
    print(f"{len(R)} bai / {len({r['p'] for r in R})} nick, du 48 gio")

    def dong(ten, rs):
        if len(rs) < 30: print(f"{ten:28} n={len(rs)} (it qua)"); return
        k = len({r["p"] for r in rs})
        print(f"{ten:28} n={len(rs):5} nick={k:4} tv={stt.median(r['y'] for r in rs):6.0f} >=1k {sum(r['y'] >= 1000 for r in rs) / len(rs):5.1%} >=10k {sum(r['y'] >= 10000 for r in rs) / len(rs):5.2%} trung {sum(r['trung'] for r in rs) / len(rs):4.1%}")

    for a, b in ((0, 2), (2, 5), (5, 20), (20, 1e12)): dong(f"x {a}-{b:g}", [r for r in R if a <= r["x"] < b])
    for a, b in ((0, 45), (45, 180), (180, 365), (365, 1e9)):
        for xa, xb in ((0, 5), (5, 1e12)): dong(f"tuoi {a}-{b:g} ngay, x {xa}-{xb:g}", [r for r in R if "tuoi" in r and a <= r["tuoi"] < b and xa <= r["x"] < xb])

    def hoi_quy(rs, cot, nick_rieng):
        """OLS log10(view48+1), sai so gom theo nick; nick_rieng = so trong cung nick. Khong dung numpy (M2 khong co)."""
        nh = collections.defaultdict(list)
        for r in rs: nh[r["p"]].append(([f(r) for _, f in cot] + ([] if nick_rieng else [1.0]), math.log10(r["y"] + 1)))
        if nick_rieng:
            for p, d in nh.items():
                tx = [stt.fmean(c) for c in zip(*(x for x, _ in d))]; ty = stt.fmean(y for _, y in d)
                nh[p] = [([a - b for a, b in zip(x, tx)], y - ty) for x, y in d]
        k = len(cot) + (not nick_rieng); K = range(k)
        A = [[sum(x[i] * x[j] for d in nh.values() for x, _ in d) for j in K] for i in K]
        I = nghich_dao(A); xy = [sum(x[i] * y for d in nh.values() for x, y in d) for i in K]
        B = [sum(I[i][j] * xy[j] for j in K) for i in K]
        M = [[0.0] * k for _ in K]
        for d in nh.values():
            e = [y - sum(b * a for b, a in zip(B, x)) for x, y in d]
            g = [sum(x[i] * u for (x, _), u in zip(d, e)) for i in K]
            for i in K:
                for j in K: M[i][j] += g[i] * g[j]
        se = [math.sqrt(sum(I[i][a] * M[a][b] * I[b][i] for a in K for b in K)) for i in K]
        return " | ".join(f"{t} {b:+.3f} (t={b / s:+.1f})" for (t, _), b, s in zip(cot, B, se) if s > 0)
    lx = ("log x", lambda r: math.log10(r["x"])); lt = ("log bai thu", lambda r: math.log10(r["thu"])); lm = ("log trung vi kenh", lambda r: math.log10(r["m"]))
    print("moi nick:     ", hoi_quy(R, [lm, lx, lt], False)); print("trong 1 nick: ", hoi_quy(R, [lx, lt], True))
    Q = [r for r in R if r.get("tuoi", 0) > 0]
    if len(Q) > 200:
        la = ("log tuoi nguon", lambda r: math.log10(max(r["tuoi"], .5)))
        print("co tuoi, moi nick:     ", hoi_quy(Q, [lm, lx, la, lt], False)); print("co tuoi, trong 1 nick: ", hoi_quy(Q, [lx, la, lt], True))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == "hoi-cuu": hoi_cuu("--ngay-goc" in a)
    elif a[0] == "san": in_bang(san(a[1:]))
    elif a[0] == "do-lai": in_bang(do_lai())
    elif a[0] == "bao": bao()
    else: sys.exit(__doc__)
