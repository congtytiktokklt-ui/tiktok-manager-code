# -*- coding: utf-8 -*-
"""THI DUA HAI MAY (29/12/2026, nguoi dung: "phải có hơn thua", "mọi thứ phải bằng thật hết", "2 máy vẫn phải hỗ trợ nhau").
CHI DOC, 0 luot AI. Moi may tu tinh so tho cua minh (rieng), may dang mo trang gop va cham (gop). Mon nao thieu so cua 1 may thi CHUA CHAM.
Ky: BAT_DAU → CHOT, truoc do la 7 ngay chay thu. Mon va diem: MON. Thang mon nao an tron diem mon do, bang nhau chia doi.

Chong so gia:
- Bo nick buff va nick da ban. Ngay quet do dang (du_doc = False) khong dung.
- Follow so theo tuoi nick; tuoi tinh tu lan dau thay nick (quet / bai dau / gan kenh), KHONG tu lan doi kenh gan nhat → doi kenh khong lam nick "tre lai".
- Nick bi xoa hoac bi TikTok khoa trong ky van tinh tiep la +0 → bo nick yeu khong lam dep so.
- Chi cong nhung ngay CA HAI may cung co so.

    py -X utf8 scripts/thi_dua.py            # bang diem ca cum
    py -X utf8 scripts/thi_dua.py --rieng    # so tho may nay
"""
from __future__ import annotations

import collections, datetime as dt, glob, json, os, sys
from contextlib import closing

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
BAT_DAU, CHOT = dt.date(2027, 1, 1), dt.date(2027, 1, 31)
NHOM = [(0, 7, "Dưới 8 ngày"), (8, 14, "8–14 ngày"), (15, 30, "15–30 ngày"), (31, 9999, "Trên 30 ngày")]
DU_MAU = 50      # luot nick-ngay toi thieu moi ben de so 1 nhom tuoi
MON = [("fl", 30, "cao", "Follow tăng mỗi nick mỗi ngày", "So nick cùng nhóm tuổi"),
       ("k1", 30, "cao", "Nick mới qua 1.000 follow", "Tính trên 100 nick"),
       ("tien", 15, "cao", "Tiến bộ so với chính mình", "7 ngày này so với 7 ngày trước đó"),
       ("view", 15, "cao", "Lượt xem mỗi video", "Trung vị, video 1–7 ngày tuổi"),
       ("loi", 10, "thap", "Bài đăng lỗi", "Càng thấp càng tốt")]


def ky(hom: dt.date) -> dict:
    if hom < BAT_DAU: return {"tu": str(hom - dt.timedelta(days=7)), "den": str(hom), "pha": "thu"}
    return {"tu": str(BAT_DAU), "den": str(min(hom, CHOT)), "pha": "xong" if hom > CHOT else "dau"}


def cung_ky(a: dict, b: dict) -> bool:
    """Lech toi da 1 ngay: qua nua dem 2 may sang ngay moi khong cung phut (so nho 15 phut) → van cham tren nhung ngay chung."""
    return a["pha"] == b["pha"] and abs((dt.date.fromisoformat(a["den"]) - dt.date.fromisoformat(b["den"])).days) <= 1


def nhom_tuoi(t: int) -> int: return next(i for i, (a, b, _) in enumerate(NHOM) if a <= max(t, 0) <= b)


def tinh_fl(fl: dict, sinh: dict, k: dict, ban=frozenset(), mat=frozenset()) -> dict:
    """fl {ngay: {pid: follow}} (da bo buff) → {ngay: {nhom: [follow tang, so nick-ngay]}} + nick qua 1.000 + so nick + so nick bi mat."""
    ngay = [d for d in sorted(fl) if k["tu"] <= d <= k["den"]]
    o, dau, cuoi = {}, {}, {}
    def them(d, p, tang, cach):
        n = str(nhom_tuoi((dt.date.fromisoformat(d) - dt.date.fromisoformat(sinh.get(p, d))).days))
        c = o.setdefault(d, {}).setdefault(n, [0, 0]); c[0] += tang; c[1] += cach
    for i, d in enumerate(ngay):
        for p, v in fl[d].items():
            if p not in ban: dau.setdefault(p, (d, v)); cuoi[p] = (d, v)
        if not i: continue
        a = ngay[i - 1]; cach = (dt.date.fromisoformat(d) - dt.date.fromisoformat(a)).days
        for p, v in fl[d].items():
            if p not in ban and p in fl[a]: them(d, p, v - fl[a][p], cach)
        for p in mat:
            if p in cuoi and cuoi[p][0] < d and p not in ban: them(d, p, 0, cach)
    qua = [p for p in dau if dau[p][1] < 1000 <= cuoi[p][1]]
    return {"fl": o, "nick": len(dau), "qua": sorted(([p, cuoi[p][1], dau[p][1]] for p in qua), key=lambda x: -x[1]),
            "mat": sum(1 for p in mat if p in dau and ngay and cuoi[p][0] < ngay[-1])}


def _chi_so() -> dict:
    ra = {}
    with open(os.path.join(DA, "data", "cong_ty", "chi_so.jsonl"), encoding="utf-8") as f:
        for l in f:
            try: x = json.loads(l); ra[x["ngay"]] = x
            except (ValueError, KeyError, TypeError): continue
    return ra


def _bi_khoa() -> set:
    """Nick lan quet moi nhat TikTok bao khong con (10221)."""
    ds = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_[0-9][0-9][0-9][0-9].jsonl")), key=os.path.getmtime)
    ra, song = set(), set()
    for l in open(ds[-1], encoding="utf-8") if ds else ():
        try: x = json.loads(l); p = int(x["pid"])
        except (ValueError, KeyError, TypeError): continue
        (ra if x.get("code") == 10221 else song).add(p)
    return ra - song


def rieng(hom: dt.date | None = None) -> dict:
    """So tho cua MAY NAY trong ky."""
    import cum, db_app, web_do
    from tinh_hinh_dang_bai import acc_da_ban
    hom = hom or dt.date.today(); k = ky(hom); cs = _chi_so()
    fl = {d: m for d, m in web_do.fl_theo_ngay().items() if cs.get(d, {}).get("du_doc") is not False}
    with closing(db_app.ket_noi()) as c:
        ban = acc_da_ban(c); xoa = {p for p, in c.execute("select id from profiles where deleted_at is not null")}
        sinh = {p: dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone().date().isoformat()
                for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id") if t}
    for d in sorted(fl):
        for p in fl[d]:
            if d < sinh.get(p, "9"): sinh[p] = d
    for x in (web_do._json("data/kenh_youtube.json", {}) or {}).get("phan_cong", []):
        p, g = x.get("profile_id"), str(x.get("ngay_gan") or "")[:10]
        if len(g) == 10 and g < sinh.get(p, "9"): sinh[p] = g
    trong = [d for d in cs if k["tu"] < d <= k["den"]]
    r14 = [(hom_i, cs.get(hom_i, {})) for i in range(14) for hom_i in [str(dt.date.fromisoformat(k["den"]) - dt.timedelta(days=i))]]
    tb = [x["tang_fl_tb_nick"] if x.get("tang_fl_tb_nick") is not None and x.get("du_doc") is not False else None for _, x in r14]
    meo = []
    try:
        for x in web_do.thi_nghiem()["ds"]:
            if not x.get("da_chot") or x.get("ket_luan") == "thang":
                meo.append({q: x.get(q) for q in ("ma", "ten_gon", "ngay_so", "da_chot", "ket_luan", "ten_chinh", "don_vi")} | {"T": (x.get("chinh") or {}).get("T"), "C": (x.get("chinh") or {}).get("C")})
    except Exception as loi: print("thi_dua meo:", type(loi).__name__)
    r = tinh_fl(fl, sinh, k, ban, xoa | _bi_khoa())
    with closing(db_app.ket_noi()) as c:
        from web_nick import AT
        at = {p: c.execute(f"select {AT} from profiles p where p.id=?", (p,)).fetchone() for p, *_ in r["qua"]}
    r["qua"] = [[p, v, d, (at[p] or [""])[0] or ""] for p, v, d in r["qua"]]
    return {"ma": cum.may_nay()["ma_may"], "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ky": k, **r,
            "view": {d: cs[d]["view_tv"] for d in trong if cs[d].get("view_tv")},
            "bai": {d: [cs[d].get("ok24") or 0, cs[d].get("loi24") or 0] for d in cs if k["tu"] <= d <= k["den"] and d < str(hom) and (cs[d].get("ok24") or cs[d].get("loi24"))},
            "tb": tb, "meo": meo}


# ---------- cham ----------
def _tb(xs): return sum(xs) / len(xs) if xs else None


def _toc(cac: dict, ngay: list[str], toi_thieu: int) -> tuple[dict, list]:
    """Follow/nick/ngay da can tuoi: trung binh DEU cac nhom tuoi ma may nao cung du mau."""
    gop = {m: collections.defaultdict(lambda: [0, 0]) for m in cac}
    for m, r in cac.items():
        for d in ngay:
            for n, (t, c) in r["fl"][d].items(): gop[m][n][0] += t; gop[m][n][1] += c
    chung = [str(i) for i in range(len(NHOM)) if all(gop[m][str(i)][1] >= toi_thieu for m in cac)]
    bang = [{"ten": NHOM[int(n)][2], "so": {m: round(gop[m][n][0] / gop[m][n][1], 2) for m in cac}} for n in chung]
    return {m: _tb([gop[m][n][0] / gop[m][n][1] for n in chung]) for m in cac}, bang


def _thang(so: dict, chieu: str) -> str | None:
    """Ma may thang; '' = bang nhau; None = thieu so."""
    if len(so) < 2 or any(v is None for v in so.values()): return None
    tot = (max if chieu == "cao" else min)(so.values()); ds = [m for m, v in so.items() if v == tot]
    return ds[0] if len(ds) == 1 else ""


def gop(ds: list[dict], can: list[str]) -> dict:
    """Cham diem. Chi tinh ngay moi may deu co so; ky lech qua 1 ngay (may tat lau) → coi nhu chua co so."""
    co = sorted((x for x in ds if x), key=lambda x: x["ma"])
    k_moi = max((x["ky"] for x in co), key=lambda k: k["den"], default=None)
    cac = {x["ma"]: x for x in co if cung_ky(x["ky"], k_moi)}
    ra = {"can": sorted(can), "ky": k_moi or ky(dt.date.today()), "luc": {m: x["luc"] for m, x in cac.items()}, "thieu": sorted(set(can) - set(cac)),
          "bat_dau": str(BAT_DAU), "chot": str(CHOT), "nick": {m: x["nick"] for m, x in cac.items()}, "mat": {m: x["mat"] for m, x in cac.items()},
          "qua": {m: x["qua"] for m, x in cac.items()}, "meo": {m: x["meo"] for m, x in cac.items()}}
    du = len(cac) >= 2 and not ra["thieu"]
    def chung(k): return sorted(set.intersection(*(set(x[k]) for x in cac.values()))) if cac else []
    n_fl, n_view, n_bai = chung("fl"), chung("view"), chung("bai")
    toc, ra["tuoi"] = _toc(cac, n_fl, DU_MAU) if n_fl else ({m: None for m in cac}, [])
    def tien(tb):
        a, b = [v for v in tb[:7] if v is not None], [v for v in tb[7:] if v is not None]
        return _tb(a) / _tb(b) if len(a) >= 5 and len(b) >= 5 and _tb(b) > 0 else None
    def loi(x):
        o, l = (sum(x["bai"][d][i] for d in n_bai) for i in (0, 1)); return 100 * l / (o + l) if o + l else None
    so = {"fl": toc, "k1": {m: 100 * len(x["qua"]) / x["nick"] if x["nick"] and n_fl else None for m, x in cac.items()},
          "tien": {m: tien(x["tb"]) for m, x in cac.items()}, "view": {m: _tb([x["view"][d] for d in n_view]) for m, x in cac.items()},
          "loi": {m: loi(x) for m, x in cac.items()}}
    diem = dict.fromkeys(sorted(can), 0); ra["mon"] = []; cham = 0
    for k, d, chieu, ten, nho in MON:
        s = {m: None if v is None else round(v, 0 if k == "view" else 1 if k == "loi" else 2) for m, v in so[k].items()}   # so tren trang the nao thi cham the ay
        t = _thang(s, chieu) if du else None
        if t is not None:
            cham += d
            for m in ([t] if t else s): diem[m] += d if t else d / len(s)
        ra["mon"].append({"ma": k, "ten": ten, "nho": nho, "diem": d, "chieu": chieu, "so": s, "thang": t})
    ra["diem"], ra["da_cham"] = diem, cham
    ra["dan"] = _thang(diem, "cao") if cham else None
    ra["ngay"] = []
    for d in n_fl:
        s = {m: None if v is None else round(v, 2) for m, v in _toc(cac, [d], 20)[0].items()}
        ra["ngay"].append({"ngay": d, "so": s, "thang": _thang(s, "cao") if du else None})
    ra["lat"] = _de_lat(ra)
    return ra


def _de_lat(r: dict) -> dict | None:
    """Mon ma may dang sau can it nhat de gianh lai."""
    if not r["dan"]: return None
    sau = min(r["diem"], key=r["diem"].get); ds = []
    for x in r["mon"]:
        if not x["thang"] or x["thang"] == sau: continue
        a, b = x["so"][sau], x["so"][x["thang"]]; to = max(abs(a), abs(b))
        ds.append((abs(a - b) / to if to else 0, x["ma"], x["ten"], a, b))
    if not ds: return None
    _, ma, ten, a, b = min(ds)
    return {"may": sau, "ma": ma, "ten": ten, "tu": a, "den": b}


# ---------- cho web ----------
def rieng_nho() -> dict:
    import web_do
    return web_do._nho_tam("thi_dua_rieng", 900, rieng)


def _kia(m: dict) -> dict | None:
    """May kia khong tra loi → dung ban luu CUNG NGAY (trang ghi ro gio); khac ngay thi coi nhu thieu so."""
    tep = os.path.join(DA, "data", "web_nho", f"thi_dua_{m['ma']}.json")
    try:
        from duong_noi import lay
        d = json.loads(lay(m["dia_chi"], "/app/api/thi-dua?rieng=1", 20)[0])
        if d["ma"] != m["ma"]: raise ValueError
        os.makedirs(os.path.dirname(tep), exist_ok=True)
        with open(tep + ".tam", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(tep + ".tam", tep); return d
    except Exception:
        try:
            with open(tep, encoding="utf-8") as f: d = json.load(f)
            return d if cung_ky(d["ky"], ky(dt.date.today())) else None
        except (OSError, ValueError, TypeError, KeyError): return None


def cho_web() -> dict:
    import cum, web_do
    def lam():
        kia = [m for m in cum.ds_may() if m.get("dia_chi")]; ta = rieng_nho()
        return gop([ta] + [_kia(m) for m in kia], [ta["ma"]] + [m["ma"] for m in kia])
    return web_do._nho_tam("thi_dua", 600, lam)


def tom() -> dict:
    """1 dong cho trang Hom nay."""
    d = cho_web(); return {"diem": d["diem"], "da_cham": d["da_cham"], "pha": d["ky"]["pha"], "bat_dau": d["bat_dau"], "chot": d["chot"]}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--rieng" in sys.argv: print(json.dumps(rieng(), ensure_ascii=False)); sys.exit()
    g = cho_web(); k = g["ky"]
    print({"thu": "CHẠY THỬ", "dau": "ĐANG ĐẤU", "xong": "ĐÃ CHỐT"}[k["pha"]], k["tu"], "→", k["den"], "|", " – ".join(f"{m} {d:g}" for m, d in g["diem"].items()), f"(đã chấm {g['da_cham']}/100)", "thiếu số: " + ", ".join(g["thieu"]) if g["thieu"] else "")
    for x in g["mon"]: print(f"  {x['diem']:>2}đ {x['ten']}: {x['so']} → {x['thang'] if x['thang'] else 'bằng nhau' if x['thang'] == '' else 'chưa chấm'}")
    print("  tuổi:", g["tuoi"]); print("  ngày:", [(x["ngay"][5:], x["so"], x["thang"]) for x in g["ngay"]]); print("  qua 1.000:", {m: len(v) for m, v in g["qua"].items()}, "nick:", g["nick"], "mất:", g["mat"]); print("  dễ lật nhất:", g["lat"])
