# -*- coding: utf-8 -*-
"""PHAT HIEN (25/12/2026, xay lai): dieu gi di kem voi nick tang follow nhanh. Chi doc, 0 luot AI.

Ban cu so trung binh tho ca may → nick gia / 1 nick no keo lech. Ban nay:
- Dem TY LE nick dat moc (tu 10/ngay, tu 3/ngay, dung im), khong lay trung binh → 1 nick no khong keo ca nhom.
- Chi so nick CUNG may, CUNG nhom tuoi, CUNG nhip dang (Mantel-Haenszel). Dac diem khac chu de: phai dung ca khi so trong cung chu de.
- Doi chieu tuan truoc (tep 7 ngay truoc, khong chung ngay do) va tung may.
- Khong xet bai/ngay, view, tuoi: bai/ngay do may tu giam cho nick yeu (nguoc nhan qua), view va tuoi khong chinh duoc.
- Xet ~190 phep so nen nguong cao: "ro" |z|>=3, "dau hieu" |z|>=2,3; tuan truoc phai cung chieu, may nao cung thay lech it nhat 10%.
Van la TUONG QUAN: goi y de thu, chua phai nguyen nhan.
Nguon: data/nghien_cuu/fl_don_bay_<ddmm>.json (fl_don_bay.py, moi sang).   py -X utf8 scripts/phat_hien.py
"""
from __future__ import annotations

import collections, datetime as dt, json, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hashtag_do  # noqa: E402

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IT_NHAT, RO, DAU_HIEU = 15, 3.0, 2.3
DO = {"nhanh": lambda f: f >= 10, "kha": lambda f: f >= 3, "dung": lambda f: f <= .15}   # follow/ngay; dung = toi da 1 follow/tuan
COT = ("pid", "fl", "chu_de", "ngach", "tuoi_nick", "bai_ngay", "dang", "giay", "sub", "chrome", "pt_ht3", "pt_yt", "pt_emoji", "pt_ai", "so_chu", "kenh")


def _tep(ngay: dt.date) -> str: return os.path.join(DA, "data", "nghien_cuu", f"fl_don_bay_{ngay:%d%m}.json")


def _doc(ngay: dt.date) -> list | None:
    try:
        # ten tep khong co nam → chi nhan tep ghi dung ngay do
        if abs((dt.date.fromtimestamp(os.path.getmtime(_tep(ngay))) - ngay).days) > 1: return None
        with open(_tep(ngay), encoding="utf-8") as f: return [[x.get(k) for k in COT] for x in json.load(f)["nick"]]
    except (OSError, ValueError, KeyError): return None


def _studio() -> list:
    try:
        with open(os.path.join(DA, "data", "nghien_cuu", "fl_don_bay_moi_nhat.json"), encoding="utf-8") as f: ds = json.load(f).get("studio_ngach") or []
        return [{k: x[k] for k in ("chu_de", "ngach", "so_du", "fl_1k_tv")} for x in ds if x.get("fl_1k_tv") is not None]
    except (OSError, ValueError, KeyError): return []


def rieng() -> dict:
    """So tho may nay: lan tinh moi nhat (toi da 2 ngay truoc) va dung 7 ngay truoc do."""
    import cum
    for lui in range(3):
        ng = dt.date.today() - dt.timedelta(days=lui)
        nay = _doc(ng)
        if nay: return {"ma": cum.may_nay()["ma_may"], "ngay": ng.isoformat(), "nay": nay, "truoc": _doc(ng - dt.timedelta(days=7)) or [], "studio": _studio(), "hashtag": hashtag_do.ban_luu()}
    return {"ma": cum.may_nay()["ma_may"], "ngay": None, "nay": [], "truoc": []}


def _giay(g): return None if not g else "dưới 30 giây" if g <= 30 else "31–60 giây" if g <= 60 else "trên 1 phút"
def _sub(s): return None if not s else "dưới 20 nghìn sub" if s < 20000 else "20–100 nghìn sub" if s < 100000 else "trên 100 nghìn sub"
def _nua(p): return None if p is None else p >= .5


DAC_DIEM = [   # (nhom, ham lay gia tri, {gia tri: ten hien})
    ("Độ dài video", lambda x: _giay(x["giay"]), None), ("Cỡ kênh nguồn", lambda x: _sub(x["sub"]), None),
    ("Loại video nguồn", lambda x: x["dang"], {"shorts": "Shorts", "video": "video thường"}),
    ("Hashtag", lambda x: _nua(x["pt_ht3"]), {True: "từ 3 hashtag mỗi bài", False: "ít hơn 3 hashtag"}),
    ("Hashtag kiểu YouTube", lambda x: _nua(x["pt_yt"]), {True: "có #shorts, #youtube", False: "không có #shorts, #youtube"}),
    ("Emoji", lambda x: _nua(x["pt_emoji"]), {True: "có emoji", False: "không emoji"}),
    ("Người viết mô tả", lambda x: _nua(x["pt_ai"]), {True: "AI viết", False: "giữ mô tả gốc"}),
    ("Độ dài mô tả", lambda x: None if x["so_chu"] is None else "dưới 80 chữ cái" if x["so_chu"] <= 80 else "trên 80 chữ cái", None),
    ("Bản Chrome", lambda x: x["chrome"], None)]


def _tang(x, them=()):
    t = x["tuoi_nick"] or 0
    return (x["may"], 0 if t <= 6 else 1 if t <= 14 else 2, (x["bai_ngay"] or 0) > 1.2, *them)


def so_sanh(ds: list[dict], trong, do="nhanh", tang=_tang) -> dict | None:
    """Mantel-Haenszel: nhom `trong` so voi phan con lai trong tung tang (tang khong co ai de so thi bo).
    so/k = nick so duoc / nick dat moc · pt, nen = % dat moc cua nhom / cua nick tuong duong · lan = ti so · z."""
    o = collections.defaultdict(lambda: [0, 0, 0, 0]); dat = DO[do]
    for x in ds:
        t = trong(x)
        if t is None: continue
        b = o[tang(x)]; i = 0 if t else 2
        b[i] += 1; b[i + 1] += dat(x["fl"])
    tu = mau = lech = ps = ky = 0.0; nn = kk = doi = 0
    for n1, k1, n0, k0 in o.values():
        if not n1 or not n0: continue
        N, m = n1 + n0, k1 + k0
        nn += n1; kk += k1; doi += n0; ky += n1 * k0 / n0
        tu += k1 * n0 / N; mau += k0 * n1 / N; lech += k1 - n1 * m / N
        ps += n1 * n0 * m * (N - m) / (N * N * (N - 1))
    if not ps: return None
    z = max(abs(lech) - .5, 0) / math.sqrt(ps) * (1 if lech > 0 else -1)
    return {"so": nn, "doi": doi, "k": kk, "pt": round(100 * kk / nn, 1), "nen": round(100 * ky / nn, 1), "lan": round(tu / mau, 2) if mau else None, "z": round(z, 2)}


def _xet(nay, truoc, trong, do, tang_ky=None) -> dict | None:
    """1 phep so + 3 phep kiem: cung chu de, tuan truoc, tung may."""
    a = so_sanh(nay, trong, do)
    if not a or min(a["so"], a["doi"]) < IT_NHAT: return None
    chieu = 1 if a["z"] > 0 else -1 if a["z"] < 0 else 0
    ky = so_sanh(nay, trong, do, tang_ky) if tang_ky else a
    b = so_sanh(truoc, trong, do)
    cung = None if not b or min(b["so"], b["doi"]) < IT_NHAT or b["lan"] is None else (b["lan"] - 1) * chieu > 0
    may = {}
    for m in sorted({x["may"] for x in nay}):
        c = so_sanh([x for x in nay if x["may"] == m], trong, do)
        if c and min(c["so"], c["doi"]) >= 8 and c["lan"] is not None: may[m] = c["lan"]
    chua_thay = [m for m, v in may.items() if (v < 1.1 if chieu > 0 else v > .9)]   # may khong thay khac (hoac nguoc)
    z = min(abs(a["z"]), max((ky or {"z": 0})["z"] * chieu, 0))
    return {**a, "do": do, "tot": chieu * (-1 if do == "dung" else 1), "z": round(z, 2), "truoc": b and b["lan"], "cung": cung, "may": may, "chua_thay": chua_thay,
            "muc": "ro" if z >= RO and cung and not chua_thay else "dau_hieu" if z >= DAU_HIEU and cung else ""}


def _manh_nhat(cac: list[dict]) -> dict | None:
    """Trong 3 cach do cua 1 nhom: lay cach ro nhat; 2 cach cho ket qua trai nhau thi coi nhu chua ro."""
    cac = [x for x in cac if x]
    if not cac: return None
    r = max(cac, key=lambda x: ({"ro": 2, "dau_hieu": 1, "": 0}[x["muc"]], x["z"]))
    if any(x["z"] >= 1.96 and x["tot"] * r["tot"] < 0 for x in cac): r = {**r, "muc": ""}
    return r


def gop(cac_may: list[dict]) -> dict:
    """Gop so tho cac may → phat hien da xep hang."""
    def bung(k): return [{**dict(zip(COT, r)), "may": m["ma"]} for m in cac_may for r in m.get(k) or []]
    nay, truoc = bung("nay"), bung("truoc")
    dd, khong = [], []
    for nhom, ham, ten in DAC_DIEM:
        gt = sorted({ham(x) for x in nay} - {None, "?"}, key=str); bang = {}
        for g in gt:
            trong = lambda x, g=g: None if ham(x) in (None, "?") else ham(x) == g
            for do in DO: bang[g, do] = _xet(nay, truoc, trong, do, lambda x: _tang(x, (x["chu_de"],)))
        cac = [r for g in gt if (r := _manh_nhat([bang[g, do] for do in DO]))]   # xet tung muc rieng: muc tot va muc kem cua 1 dac diem luon trai nhau
        if not cac: continue
        nhat = max(cac, key=lambda r: ({"ro": 2, "dau_hieu": 1, "": 0}[r["muc"]], r["z"]))
        if nhat["muc"]:
            muc = [{"ten": (ten or {}).get(g, str(g)), **bang[g, nhat["do"]]} for g in gt if bang[g, nhat["do"]]]
            dd.append({"nhom": nhom, "do": nhat["do"], "muc": nhat["muc"], "z": nhat["z"], "ds": muc})
        elif nhat["z"] < 1.96 and sorted((max((r["so"] for d in DO if (r := bang[g, d])), default=0) for g in gt), reverse=True)[1:2] >= [80]: khong.append(nhom)
    dd.sort(key=lambda x: (x["muc"] != "ro", -x["z"]))
    bang = []
    for loai, ham in (("ngach", lambda x: None if x["ngach"] in (None, "", "?") else x["chu_de"] + " › " + x["ngach"]), ("chu_de", lambda x: x["chu_de"])):
        for g in sorted({ham(x) for x in nay} - {None, "?"}):
            trong = lambda x, g=g: ham(x) == g
            r = _manh_nhat([_xet(nay, truoc, trong, do) for do in DO])
            if not r: continue
            co = sorted((x for x in nay if trong(x)), key=lambda x: -x["fl"]); k = so_sanh(nay, trong, "nhanh") or {}
            bang.append({"loai": loai, "ten": g, **r, "nick": len(co), "kenh": len({x["kenh"] for x in co}), "nhanh": sum(DO["nhanh"](x["fl"]) for x in co),
                         "dung": sum(DO["dung"](x["fl"]) for x in co), "lan_nhanh": k.get("lan"),
                         "vi_du": [{"may": x["may"], "pid": x["pid"], "fl": round(x["fl"], 1)} for x in co[:3] if x["fl"] >= 3]})
    co = [x for x in bang if x["muc"]]
    # ngach da noi thi thoi nhac lai chu de me cung chieu
    ph = [x for x in co if x["loai"] == "ngach" or not any(y["loai"] == "ngach" and y["ten"].startswith(x["ten"] + " › ") and y["tot"] == x["tot"] for y in co)]
    ph.sort(key=lambda x: (x["muc"] != "ro", -x["z"]))
    st = collections.defaultdict(list)   # follow/1.000 xem do trong Studio: trung vi tung may, trong so = so nick
    for m in cac_may:
        for x in m.get("studio") or []: st[x["chu_de"] + " › " + x["ngach"]].append((x["so_du"], x["fl_1k_tv"]))
    st = [{"ten": t, "nick": sum(n for n, _ in v), "fl_1k": round(sum(n * f for n, f in v) / sum(n for n, _ in v), 2)} for t, v in st.items() if sum(n for n, _ in v) >= 5]
    return {"may": {m["ma"]: m["ngay"] for m in cac_may if m.get("ngay")}, "nick": len(nay), "so_cd": dict(collections.Counter(x["chu_de"] for x in nay if x["chu_de"])), "nhanh": sum(DO["nhanh"](x["fl"]) for x in nay), "dung": sum(DO["dung"](x["fl"]) for x in nay),
            "ngach": ph, "dac_diem": dd, "khong": khong, "bang": sorted((x for x in bang if x["loai"] == "ngach"), key=lambda x: (-x["nhanh"] / x["nick"], x["dung"] / x["nick"])),
            "studio": sorted(st, key=lambda x: -x["fl_1k"]), "hashtag": hashtag_do.gop([m.get("hashtag") for m in cac_may])}


# ---------- cho web: may nay + hoi may kia (may kia tat → dung ban da luu, trang ghi ro ngay) ----------
def _kia(m: dict) -> dict | None:
    tep = os.path.join(DA, "data", "web_nho", f"phat_hien_{m['ma']}.json")
    try:
        from duong_noi import lay
        d = json.loads(lay(m["dia_chi"], "/app/api/phat-hien?rieng=1", 15)[0])
        if d.get("ma") != m["ma"]: raise ValueError
        os.makedirs(os.path.dirname(tep), exist_ok=True)
        with open(tep + ".tam", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(tep + ".tam", tep); return d
    except Exception:
        try:
            with open(tep, encoding="utf-8") as f: d = json.load(f)
            return d if (dt.date.today() - dt.date.fromisoformat(d["ngay"])).days <= 3 else None
        except (OSError, ValueError, TypeError, KeyError): return None


def cho_web() -> dict:
    import cum, web_do
    def lam():
        kia = [m for m in cum.ds_may() if m.get("dia_chi")]
        ds = [rieng()] + [_kia(m) for m in kia]
        return {"luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "can": [ds[0]["ma"]] + [m["ma"] for m in kia], **gop([x for x in ds if x and x["ngay"]])}
    return web_do._nho_tam("phat_hien", 900, lam)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, os.path.join(DA, "scripts"))
    g = gop([rieng()] + [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:] if p.endswith(".json")])
    print({k: v for k, v in g.items() if not isinstance(v, list)}, "khong thay khac:", g["khong"])
    for x in g["ngach"]: print(x["muc"], x["do"], x["ten"], f"{x['k']}/{x['so']} {x['pt']}% nen {x['nen']}% x{x['lan']} z{x['z']} truoc x{x['truoc']} may {x['may']} kenh {x['kenh']} tot {x['tot']}")
    for x in g["dac_diem"]: print(x["muc"], x["do"], x["nhom"], [(y["ten"], y["lan"], y["z"], y["tot"], y["muc"]) for y in x["ds"]])
    for x in g["studio"]: print(x)
