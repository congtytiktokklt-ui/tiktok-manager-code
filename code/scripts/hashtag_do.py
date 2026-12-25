# -*- coding: utf-8 -*-
"""HASHTAG + SU KIEN (25/12/2026, nguoi dung: "nghien cuu ki hashtag, su kien hot keo view" → dua vao Nghien cuu). Chi doc, 0 luot AI.

Moi bai co hashtag X duoc so voi cac bai KHAC CUA CHINH NICK DO dang cach toi da 5 ngay (bai du 48 gio) → nick manh/yeu khong keo lech.
Moi nick tinh toi da 5 phieu, khoang tin cay lay lai mau theo NICK. Van la TUONG QUAN: bai gan tag Noel cung la video Noel.
Su kien: dem video dung dip / trai mua se len song trong 7 ngay toi (theo thu tu hang cho + so khung gio moi ngay).
Ra data/nghien_cuu/hashtag_moi_nhat.json → phat_hien.py gop hai may → web muc Phat hien.   py -X utf8 scripts/hashtag_do.py
"""
from __future__ import annotations

import collections, datetime as dt, glob, json, math, os, random, re, statistics as st, sys

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
RA = os.path.join(DA, "data", "nghien_cuu", "hashtag_moi_nhat.json")
SO_NGAY, CACH, PHIEU = 28, 5, 5
XIN_VIEW = {"fyp", "foryou", "foryoupage", "fy", "viral", "viralvideo", "viralvideos", "trending", "trend", "xyzbca", "fypシ"}
YT = {"shorts", "short", "ytshorts", "youtubeshorts", "youtube", "shortsvideo", "shortsfeed", "viralshorts", "trendingshorts"}


def _thu(nam, thang, thu, lan):
    """Ngay thu `thu` (0 = thu hai) lan thu `lan` trong thang; lan = -1: lan cuoi."""
    if lan > 0:
        d = dt.date(nam, thang, 1)
        return d + dt.timedelta((thu - d.weekday()) % 7 + 7 * (lan - 1))
    d = (dt.date(nam, thang, 28) + dt.timedelta(4)).replace(day=1) - dt.timedelta(1)
    return d - dt.timedelta((d.weekday() - thu) % 7)


def su_kien(nam: int) -> list[dict]:
    """Dip lon o My. truoc = bat dau dang truoc may ngay; mau = chu tim trong tieu de / hashtag."""
    D = dt.date
    le = _thu(nam, 11, 3, 4)
    ds = [("nam_moi", "Năm mới", D(nam, 1, 1), 4, r"new ?year(?!.*(chinese|lunar))|\bnye\b"), ("valentine", "Valentine", D(nam, 2, 14), 12, r"valentine"),
          ("st_patrick", "St. Patrick", D(nam, 3, 17), 8, r"st\.? ?patrick"), ("me", "Ngày của Mẹ", _thu(nam, 5, 6, 2), 10, r"mother'?s ?day"),
          ("tuong_niem", "Memorial Day", _thu(nam, 5, 0, -1), 7, r"memorial ?day"), ("d_day", "D-Day", D(nam, 6, 6), 5, r"\bd-?day\b|normandy"),
          ("cha", "Ngày của Cha", _thu(nam, 6, 6, 3), 10, r"father'?s ?day"), ("quoc_khanh", "Quốc khánh Mỹ", D(nam, 7, 4), 8, r"(4th|fourth) ?of ?july|independence ?day"),
          ("halloween", "Halloween", D(nam, 10, 31), 25, r"halloween|spooky ?season"), ("cuu_binh", "Ngày Cựu binh", D(nam, 11, 11), 6, r"veterans? ?day"),
          ("ta_on", "Lễ Tạ ơn", le, 12, r"thanksgiving"), ("noel", "Noel", D(nam, 12, 25), 26, r"christmas|\bxmas|\bsanta ?(claus)?\b")]
    return [{"ma": m, "ten": t, "ngay": n, "tu": n - dt.timedelta(tr), "den": n + dt.timedelta(1), "mau": re.compile(x, re.I)} for m, t, n, tr, x in ds]


def dip(sk_ma: str, ngay: dt.date) -> dict:
    """Lan gan nhat cua su kien so voi `ngay` (xet ca nam truoc, nam sau)."""
    return min((s for y in (ngay.year - 1, ngay.year, ngay.year + 1) for s in su_kien(y) if s["ma"] == sk_ma), key=lambda s: abs((s["ngay"] - ngay).days))


def dung_mua(s: dict, ngay: dt.date) -> bool: return s["tu"] <= ngay <= s["den"]


# ---------- do hashtag ----------
def doc_bai(den: dt.date, so_ngay: int = SO_NGAY) -> list[dict]:
    tu = (den - dt.timedelta(so_ngay)).isoformat(); kv, mo_ta = {}, {}
    with open(os.path.join(DA, "data", "kho_video", "kho_video.jsonl"), encoding="utf-8") as f:
        for l in f:
            try: r = json.loads(l)
            except ValueError: continue
            if (r.get("ngay") or "") >= tu and (r.get("tuoi_video_h") or 0) >= 48 and r.get("play") is not None: kv[str(r["aweme"])] = r
    for p in glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9][0-9][0-9][0-9].jsonl")):
        with open(p, encoding="utf-8") as f:
            for l in f:
                try: x = json.loads(l)
                except ValueError: continue
                for v in x.get("video") or []:
                    if v.get("desc") and str(v.get("awemeId")) in kv: mo_ta[str(v["awemeId"])] = v["desc"]
    return [{"pid": r["pid"], "ngay": dt.date.fromisoformat(r["ngay"]), "log": math.log1p(max(0, r["play"])),
             "tag": sorted({t.lower() for t in re.findall(r"#([^\s#]+)", mo_ta[a])})} for a, r in kv.items() if a in mo_ta]


def so(theo_nick: dict, dk, lan: int = 300) -> dict | None:
    """→ {bai, nick, l: chenh log trung binh, se}. Chi tinh nick co ca bai dat va bai khong dat trong 5 ngay."""
    nick, bai = [], 0
    for xs in theo_nick.values():
        A = [x for x in xs if dk(x)]
        if not A or len(A) == len(xs): continue
        B = [x for x in xs if not dk(x)]; ch = []
        for a in A:
            nen = [b["log"] for b in B if abs((b["ngay"] - a["ngay"]).days) <= CACH]
            if nen: ch.append(a["log"] - st.median(nen) if len(nen) > 2 else a["log"] - st.mean(nen))
        if ch: nick.append((st.mean(ch), min(len(ch), PHIEU))); bai += len(ch)
    if len(nick) < 8: return None
    # moc 0: bai bat ky cua nick cung lech so voi trung vi (phan bo view lech phai) → tru do lech nen
    def tb(ds): return sum(v * w for v, w in ds) / sum(w for _, w in ds)
    rd = random.Random(7); lay = [tb([nick[rd.randrange(len(nick))] for _ in nick]) for _ in range(lan)]
    return {"bai": bai, "nick": len(nick), "l": round(tb(nick), 4), "se": round(st.stdev(lay), 4)}


def do_hashtag(bai: list[dict]) -> dict:
    by = collections.defaultdict(list)
    for x in bai: by[x["pid"]].append(x)
    # chon bua 30% bai, 6 lan → do lech cua chinh cach do (view lech phai nen trung binh hon trung vi) roi tru di
    nen = [so(by, lambda x, rd=random.Random(i): rd.random() < .3, 2) for i in range(6)]
    lech = st.mean(x["l"] for x in nen) if all(x and x["nick"] >= 100 for x in nen) else 0.0
    def r(ten, dk):
        k = so(by, dk)
        return k and {"ten": ten, **k, "l": round(k["l"] - lech, 4)}
    sk = {m["ma"]: m["ten"] for m in su_kien(2026)}
    # cache theo ngay: moi su kien hoi lai nhieu lan
    nho = {}
    def mua(ma, ng):
        if (ma, ng) not in nho: nho[ma, ng] = dung_mua(dip(ma, ng), ng)
        return nho[ma, ng]
    mau = {m["ma"]: m["mau"] for m in su_kien(2026)}
    def co_sk(x, ma): return any(mau[ma].search(t) for t in x["tag"])
    so_tag = [("Không có hashtag", lambda x: not x["tag"]), ("1–2 hashtag", lambda x: 1 <= len(x["tag"]) <= 2), ("3–5 hashtag", lambda x: 3 <= len(x["tag"]) <= 5),
              ("6 hashtag", lambda x: len(x["tag"]) == 6), ("Từ 7 hashtag", lambda x: len(x["tag"]) >= 7)]
    loai = [("Tag cộng đồng (…tok)", lambda x: any(t.endswith("tok") for t in x["tag"])), ("Tag xin lên xu hướng (#fyp, #viral)", lambda x: bool(XIN_VIEW & set(x["tag"]))),
            ("Tag YouTube (#shorts)", lambda x: bool(YT & set(x["tag"])))]
    dip_ds = [(f"{t} đúng dịp", lambda x, m=m: co_sk(x, m) and mua(m, x["ngay"])) for m, t in sk.items()] + \
             [(f"{t} trái mùa", lambda x, m=m: co_sk(x, m) and not mua(m, x["ngay"])) for m, t in sk.items()]
    dem, nk = collections.Counter(), collections.defaultdict(set)
    for x in bai:
        for t in x["tag"]: dem[t] += 1; nk[t].add(x["pid"])
    tung = [t for t, n in dem.most_common() if n >= 40 and len(nk[t]) >= 10]
    lam = lambda ds: [k for t, dk in ds if (k := r(t, dk))]
    return {"so_tag": lam(so_tag), "loai": lam(loai), "dip": lam(dip_ds), "tag": lam([("#" + t, lambda x, t=t: t in x["tag"]) for t in tung]), "bai": len(bai), "nick": len(by)}


# ---------- hang cho: video dung dip / trai mua trong 7 ngay toi ----------
def hang_cho(hom: dt.date, c=None) -> dict:
    if c is None:
        import db_app
        c = db_app.ket_noi()
    khung = {}
    for p, ts in c.execute("select profile_id,time_slots from profile_schedules where enabled=1 and video_source='youtube'").fetchall():
        try: khung[p] = len(json.loads(ts or "[]"))
        except ValueError: khung[p] = 1
    sk = su_kien(hom.year); thu_tu, sap = collections.Counter(), []
    for p, td in c.execute("select profile_id,title from channel_videos where status='pending' and source='youtube' and auto=0 order by profile_id,sort_seq,published_at,id"):
        if p not in khung: continue
        n = thu_tu[p]; thu_tu[p] += 1
        for s in sk:
            if s["mau"].search(td or ""): sap.append((s["ma"], p, hom + dt.timedelta(n // max(1, khung[p]))))
    trai, co = collections.defaultdict(set), collections.defaultdict(set)
    dem = collections.Counter()
    for ma, p, ng in sap:
        co[ma].add(p)
        if (ng - hom).days <= 7 and not dung_mua(dip(ma, ng), ng): trai[ma].add(p); dem[ma] += 1
    ten = {s["ma"]: s["ten"] for s in sk}
    toi = [d for m in ten if (d := next((s for y in (hom.year, hom.year + 1) for s in su_kien(y) if s["ma"] == m and s["den"] >= hom), None))]
    toi = sorted(toi, key=lambda s: s["ngay"])
    return {"trai_mua": [{"ten": ten[m], "bai": dem[m], "nick": len(v)} for m, v in sorted(trai.items(), key=lambda x: -dem[x[0]])],
            "sap_toi": [{"ma": s["ma"], "ten": s["ten"], "ngay": s["ngay"].isoformat(), "tu": s["tu"].isoformat(), "nick": len(co[s["ma"]])} for s in toi if (s["ngay"] - hom).days <= 60][:4]}


def gop(cac: list[dict]) -> dict:
    """Gop cac may: trung binh theo do chac. Chi noi 'ro' khi |z| du lon VA khong may nao cho ket qua nguoc."""
    cac = [x for x in cac if x]
    if not cac: return {}
    def nhom(k, z_ro, z_dh):
        o = collections.defaultdict(list)
        for m in cac:
            for x in m.get(k) or []: o[x["ten"]].append(x)
        ra = []
        for ten, v in o.items():
            w = [1 / max(x["se"], .02) ** 2 for x in v]; l = sum(a * x["l"] for a, x in zip(w, v)) / sum(w); se = 1 / math.sqrt(sum(w)); z = l / se
            nguoc = any(x["l"] * l < 0 and abs(x["l"]) > .05 for x in v); nick = sum(x["nick"] for x in v)
            ra.append({"ten": ten, "bai": sum(x["bai"] for x in v), "nick": nick, "pt": round(100 * (math.exp(l) - 1)), "thap": round(100 * (math.exp(l - 1.96 * se) - 1)),
                       "cao": round(100 * (math.exp(l + 1.96 * se) - 1)), "z": round(z, 2), "may": len(v), "muc": "" if nguoc or nick < 20 else "ro" if abs(z) >= z_ro else "dau_hieu" if abs(z) >= z_dh else ""})
        return ra
    tag = nhom("tag", 3.3, 2.6)   # ~100–200 tag → nguong cao de khoi trung may rui
    trai, toi = collections.defaultdict(lambda: [0, 0]), {}
    for m in cac:
        for x in m.get("trai_mua") or []: trai[x["ten"]][0] += x["bai"]; trai[x["ten"]][1] += x["nick"]
        for x in m.get("sap_toi") or []: toi.setdefault(x["ma"], {**x, "nick": 0})["nick"] += x["nick"]
    return {"ngay": min(x["ngay"] for x in cac), "bai": sum(x["bai"] for x in cac), "nick": sum(x["nick"] for x in cac),
            "so_tag": nhom("so_tag", 3, 1.96), "loai": nhom("loai", 3, 1.96), "dip": sorted(nhom("dip", 3, 1.96), key=lambda x: -x["z"]),
            "tot": sorted((x for x in tag if x["muc"] and x["pt"] > 0), key=lambda x: -x["z"])[:12], "kem": sorted((x for x in tag if x["muc"] and x["pt"] < 0), key=lambda x: x["z"])[:8], "da_xet": len(tag),
            "trai_mua": [{"ten": t, "bai": b, "nick": n} for t, (b, n) in sorted(trai.items(), key=lambda x: -x[1][0])], "sap_toi": sorted(toi.values(), key=lambda x: x["ngay"])}


def ban_luu() -> dict | None:
    """So may nay da tinh (cu qua 3 ngay thi bo)."""
    try:
        with open(RA, encoding="utf-8") as f: d = json.load(f)
        return d if (dt.date.today() - dt.date.fromisoformat(d["ngay"])).days <= 3 else None
    except (OSError, ValueError, KeyError): return None


def chay() -> dict:
    hom = dt.date.today()
    d = {"ngay": hom.isoformat(), **do_hashtag(doc_bai(hom)), **hang_cho(hom)}
    with open(RA + ".tam", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(RA + ".tam", RA); return d


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    g = gop([chay()])
    for k, v in g.items():
        if not isinstance(v, list): print(k, v); continue
        print("==", k)
        for x in v: print("  ", *(f"{a}={b}" for a, b in x.items()))
