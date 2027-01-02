# -*- coding: utf-8 -*-
"""SO THI NGHIEM CHUNG (22/12/2026, nguoi dung: "sao nhieu thi nghiem cu vay, thi nghiem moi chang thay may").

Mot cho DUY NHAT doc moi thi nghiem → web (web_do.thi_nghiem), goi so AI (goi_so_ai), soat luat (soat_luat) cung dung.
Loi cu da sua: thi nghiem DA CHOT van hien nhu dang cho quyet va bi dem vao tran 2; tep khong co 'nick'/'nhom' bi an lang le
(ten_theo_clip_2112); nick vao nhom muon (doi_kenh_1912) bi tinh ca nhung ngay TRUOC khi doi.

Nguon: data/thi_nghiem/so_50_50.json + data/thi_nghiem_*.json. CHI DOC.
- doc()  → danh sach thi nghiem da chuan hoa (nhanh, khong dung so do): ma, ten, bat_dau, ngay_so, trang_thai, da_chot, chot, T, C, vao
- bang() → them so do T/C (web)
    py -X utf8 scripts/so_thi_nghiem.py
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import math
import os
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
NHOM_T = {"t", "thu", "co", "75s", "moi", "test", "a"}
NHOM_C = {"c", "doi_chung", "doichung", "giu", "khong", "3p", "cu", "b", "giu_nguyen"}
DA_CHOT = ("da_chot", "xong", "huy", "dong")
CHUA_MO = ("cho_duyet", "dang_gan")   # chu_de_lon: chia nick moi theo chu de, khong co nhom doi chung → trang Chu de lo
# Ten ngan cho nguoi dung. Thi nghiem moi: ghi 'ten' de hieu ngay trong tep, khong can them o day.
TEN_GON = {"xay_nha_2512": "Nick chết lượt xem chuyển sang ngách xây nhà", "doi_kenh_1912": "Đổi kênh cho nick chết lượt xem", "ten_theo_clip_2112": "Đổi tên và bio theo clip nổi nhất của nick",
           "tach_server_2212": "Mỗi nick một server Nord riêng thay vì hai nick chung", "cap_ai2012": "Caption AI cho các nick còn lại",
           "ai0912": "Caption và hashtag do AI viết", "cta1208": "Thêm câu mời theo dõi vào caption", "gio_0812": "Đăng giờ trưa Mỹ, lần 1",
           "gio1208b": "Đăng giờ trưa Mỹ, lần 2", "3bai_0812": "Nick ngôi sao đăng 4 bài thay vì 3 bài mỗi ngày",
           "hashtag_tran75_hashtag": "Thêm hashtag theo chủ đề", "hashtag_tran75_tran": "Cắt video tối đa 75 giây",
           "kenh_nho": "Kênh nguồn dưới 50 nghìn sub", "hashtag_m2": "Hashtag theo chủ đề ở M2",
           "tai_truoc_2312": "Tải video sẵn trước giờ đăng", "video_hot_2312": "Đăng video hot nhất của chính kênh", "clip_dai_2312": "Nick mạnh chỉ đăng clip trên 15 giây"}
# 25/12: cham bang CHI SO DA HEN TU DAU (cach_so trong tep), khong ep het ve follow/ngay — truoc do thu "tai san" bai hong 4% so 26%
# ma web van bao "chua ket luan duoc". Thi nghiem moi: ghi "chinh" trong tep, 1 trong cac khoa CHINH; khong ghi = follow/ngay.
CHINH = {"fl": ("Follow mỗi nick mỗi ngày", "", 1), "hong": ("Bài đăng bị hỏng", "%", -1), "pt_1k": ("Bài đạt từ 1.000 xem", "%", 1), "fl_bai": ("Follow trên mỗi bài đăng được", "", 1),
         "view": ("Lượt xem sau 48 giờ mỗi nick", "", 1)}   # 30/12: "view" cham bang cong_bang (tru muc san co)
CHINH_CU = {"tai_truoc_2312": "hong", "video_hot_2312": "pt_1k", "clip_dai_2312": "fl_bai"}
HIEN_CHOT = 21   # ngay: da chot lau hon thi thoi hien


def _json(p):
    try:
        with open(p, encoding="utf-8-sig") as f: return json.load(f)
    except (OSError, ValueError): return None


def da_chot(trang_thai) -> bool:
    return str(trang_thai or "").startswith(DA_CHOT)


def loi_chot(trang_thai) -> str | None:
    """Quyet dinh cuoi, chu cho nguoi dung doc. Lay tu trang_thai, KHONG tinh lai tu so."""
    s = str(trang_thai or "")
    if not da_chot(s): return None
    for k, v in (("thang", "Thắng, đã áp dụng"), ("bo", "Không dùng"), ("thua", "Không dùng"), ("huy", "Đã huỷ"),
                 ("ngang", "Không khác rõ, giữ như cũ"), ("chua_ro", "Không khác rõ, giữ như cũ")):
        if k in s: return v
    return "Đã chốt"


def _so(ds): return [int(x) for x in ds if isinstance(x, int) or str(x).isdigit()]


def _tu_tep(p, d) -> list[dict] | None:
    """→ [thi nghiem]; None = tep con chay ma khong doc duoc nhom (phai bao, khong an)."""
    ma = os.path.basename(p)[len("thi_nghiem_"):-5]
    chung = {"ma": ma, "ten": d.get("ten") or d.get("gia_thuyet") or ma, "bat_dau": str(d["bat_dau"])[:10],
             "ngay_so": str(d.get("so_ket_qua") or "")[:10], "trang_thai": d.get("trang_thai") or "dang_chay",
             "nguon": os.path.basename(p), "loai": "nhanh", "chinh": d.get("chinh"), "luc": d.get("bat_dau_luc"), "cach_so": d.get("cach_so") or d.get("do") or "", "buoc_ap": "", "vao": {}}
    nick = [x for x in d.get("nick") or [] if isinstance(x, dict) and x.get("pid") is not None]
    yeu_to = [k for k in ("hashtag", "tran") if nick and all(k in x for x in nick)]
    if yeu_to:   # thiet ke 2x2: moi yeu to 1 so sanh
        ra = []
        for k in yeu_to:
            gt = sorted({str(x[k]) for x in nick})
            if len(gt) != 2: continue
            a, b = gt if gt[0].lower() in NHOM_T else gt[::-1]
            ra.append({**chung, "ma": f"{ma}_{k}", "ten": f"{chung['ten']}, yếu tố {k}: {a} so với {b}",
                       "T": [x["pid"] for x in nick if str(x[k]) == a], "C": [x["pid"] for x in nick if str(x[k]) == b]})
        return ra or None
    if nick and all("nhom" in x for x in nick):
        T = [x["pid"] for x in nick if str(x["nhom"]).lower() in NHOM_T]
        C = [x["pid"] for x in nick if str(x["nhom"]).lower() in NHOM_C]
        chung["vao"] = {x["pid"]: str(x["vao"])[:10] for x in nick if x.get("vao")}
    else:        # kieu 2 danh sach: thu_* va doi_chung_*
        T = next((_so(v) for k, v in d.items() if k.startswith("thu") and isinstance(v, list)), [])
        C = next((_so(v) for k, v in d.items() if k.startswith("doi_chung") and isinstance(v, list)), [])
    return [{**chung, "T": T, "C": C}] if T and C else None


def _qua_ngay(s, n):
    try: return (dt.date.today() - dt.date.fromisoformat(s[:10])).days > n
    except ValueError: return True


def doc(goc: str | None = None) -> tuple[list[dict], list[str]]:
    """→ (thi nghiem con chay + da chot <= HIEN_CHOT ngay, tep con chay khong doc duoc nhom)."""
    goc = goc or os.path.join(DA, "data")
    so = (_json(os.path.join(goc, "thi_nghiem", "so_50_50.json")) or {}).get("thi_nghiem") or {}
    ra, hong = [], []
    for k, v in so.items():
        if not v.get("bat_dau"): continue
        ra.append({"ma": k, "ten": v.get("mo_ta", k), "loai": v.get("loai", "nhanh"), "bat_dau": v["bat_dau"][:10],
                   "ngay_so": str(v.get("ngay_so") or "")[:10], "trang_thai": v.get("trang_thai") or "dang_chay",
                   "T": v.get("T") or [], "C": v.get("C") or [], "nguon": "so_50_50", "buoc_ap": v.get("buoc_ap", ""),
                   "cach_so": v.get("cach_so", ""), "vao": {}})
    co_so = {os.path.basename(str(v.get("tep", ""))) for v in so.values() if v.get("tep")}
    for p in sorted(glob.glob(os.path.join(goc, "thi_nghiem_*.json"))):
        ten = os.path.basename(p)
        if "sao_luu" in ten or ten in co_so: continue
        d = _json(p)
        if d is None: hong.append(ten); continue
        if not isinstance(d, dict) or not d.get("bat_dau") or d.get("trang_thai") in CHUA_MO: continue
        if d.get("nick") == []: continue   # may nay khong co nick nao tham gia (vd 3bai_0812 o M2)
        r = _tu_tep(p, d)
        if r: ra += r
        elif d.get("so_ket_qua") and not da_chot(d.get("trang_thai")): hong.append(ten)
    for t in ra:
        t["chinh"] = next((k for k in (t.get("chinh"), CHINH_CU.get(t["ma"])) if k in CHINH), "fl")
        t["ten_gon"] = TEN_GON.get(t["ma"], t["ten"]); t["da_chot"] = da_chot(t["trang_thai"]); t["chot"] = loi_chot(t["trang_thai"])
    return [t for t in ra if not (t["da_chot"] and _qua_ngay(t["ngay_so"] or t["bat_dau"], HIEN_CHOT))], hong


def qua_han(ds, ngay=1):
    """Con chay ma da qua ngay so it nhat `ngay` ngay → phai chot."""
    moc = (dt.date.today() - dt.timedelta(days=ngay)).isoformat()
    return [t for t in ds if not t["da_chot"] and t["ngay_so"] and t["ngay_so"] <= moc]


def _truoc(pids, vao, bat_dau, fl, so_ngay=7):
    """+fl/ngay (thang log) trong `so_ngay` ngay TRUOC khi vao thi nghiem → xem 2 nhom co lech san khong."""
    ra, tho = [], []
    for p in pids:
        moc = vao.get(p, bat_dau)
        dau = (dt.date.fromisoformat(moc) - dt.timedelta(days=so_ngay)).isoformat()
        a, b = fl.get(dau, {}).get(p), fl.get(moc, {}).get(p)
        if a is None or b is None or not -200 < b - a < 20000: continue
        x = (b - a) / so_ngay; tho.append(x); ra.append(math.copysign(math.log1p(abs(x)), x))
    return ra, (round(sum(tho) / len(tho), 2) if tho else None)


def _nhom(w, t, k, kv, fl):
    """So do 1 nhom. Nick vao muon (co 'vao') tinh tu ngay VAO cua chinh no, bai tinh tu hom sau (hom vao con bai kenh cu)."""
    pids, den = t[k], t["ngay_so"] or None
    if not t["vao"]: return w._nhom_so(pids, t["bat_dau"], den, kv, fl)
    theo = {}
    for p in pids: theo.setdefault(t["vao"].get(p, t["bat_dau"]), []).append(p)
    if len(theo) == 1 and next(iter(theo)) == t["bat_dau"]: return w._nhom_so(pids, t["bat_dau"], den, kv, fl)
    import statistics as st
    log, tv, flv, n_bai, n0, n1k = [], [], [], 0, 0, 0
    fl_cat = {n: v for n, v in fl.items() if not den or n <= den}
    fin = max(fl_cat, default=None)
    for tu, ds in theo.items():
        for p in ds:
            vs = [w._view48(r) for r in kv.get(p, []) if (r.get("ngay") or "") > tu and (not den or r["ngay"] <= den)]
            vs = [v for v in vs if v is not None]
            if vs:
                log.append(st.mean(math.log1p(v) for v in vs)); tv.append(st.median(vs))
                n_bai += len(vs); n0 += sum(v < 1 for v in vs); n1k += sum(v >= 1000 for v in vs)
            f = w._fl_ngay(p, tu, fl_cat) if p in fl_cat.get(tu, {}) and p in fl_cat.get(fin, {}) else None
            if f is not None and -50 < f < 5000: flv.append(f)
    n = len(flv)
    return {"nick": len(pids), "nick_co_bai": len(log), "bai": n_bai, "tang": sum(x > 0 for x in flv), "nhanh": sum(x >= 10 for x in flv),
            "ty_le_tang": round(100 * sum(x > 0 for x in flv) / n, 1) if n else None, "view_tv": round(st.median(tv)) if tv else None,
            "pt_0view": round(100 * n0 / n_bai, 1) if n_bai else None, "pt_1k": round(100 * n1k / n_bai, 1) if n_bai else None,
            "fl_ngay": round(st.mean(flv), 2) if n else None, "n_fl": n, "_log": log,
            "_fl": [math.copysign(math.log1p(abs(x)), x) for x in flv]}


def con_thieu(a, b) -> list[str]:
    """Con thieu gi de chot duoc, chu cho nguoi dung doc."""
    ra = []
    for ten, x in (("nhóm thử", a), ("đối chứng", b)):
        if x["nick"] < 15: ra.append(f"{ten} chỉ có {x['nick']} nick, cần 15"); continue
        if x["n_fl"] < max(15, .8 * x["nick"]): ra.append(f"{ten} mới {x['n_fl']}/{x['nick']} nick có số follow")
        if x["nick_co_bai"] < 15: ra.append(f"{ten} có {x['nick_co_bai']}/{x['nick']} nick có bài đủ 48 giờ, cần 15")
        if x["bai"] < 30: ra.append(f"{ten} mới {x['bai']} bài đủ 48 giờ")
    return ra


def lech_cheo(t, chay, nguong=0.2) -> list[str]:
    """Thi nghiem khac dang chay ma nhom THU cua no roi vao T va C cua `t` khong deu → khong biet hieu qua do cai nao."""
    T, C = set(t["T"]), set(t["C"])
    if not T or not C: return []
    return [o["ma"] for o in chay if o["ma"] != t["ma"]
            and abs(len(T & set(o["T"])) / len(T) - len(C & set(o["T"])) / len(C)) >= nguong]


def soat_ket_luan(kl, t_truoc, hon_truoc, cheo) -> str:
    """25/12: chi giu thang/thua khi hai nhom ngang nhau TRUOC khi thu, nhom thu doi khac han doi chung so voi chinh no,
    va khong dinh lech thi nghiem khac. Truoc day nhom thu von da hon san (11,5 → 11,5 so 2,5 → 2,5) van bao THANG."""
    goc = kl.removeprefix("som_")
    if goc not in ("thang", "thua", "trai_chieu"): return kl
    if t_truoc is not None and abs(t_truoc) >= 1.96: return "lech_san"
    if hon_truoc is not None and ((goc == "thang" and hon_truoc <= 0) or (goc == "thua" and hon_truoc >= 0)): return "lech_san"
    return "dinh_cheo" if cheo else kl


def bai_dang(t, c) -> dict[int, tuple[int, int]]:
    """{pid: (bai duoc, bai hong)} tu luc nick vao thi nghiem toi ngay so (post_history ghi gio UTC)."""
    ra = {}; den = dt.datetime.fromisoformat(t["ngay_so"]).astimezone(dt.timezone.utc).isoformat()[:19] if t["ngay_so"] else "9999"
    for p in [*t["T"], *t["C"]]:
        vao = t["vao"].get(p)
        # co ngay vao rieng: tinh tu hom sau, giong _nhom
        goc = dt.datetime.fromisoformat(vao) + dt.timedelta(days=1) if vao else dt.datetime.fromisoformat(t.get("luc") or t["bat_dau"])
        d = dict(c.execute("select result,count(*) from post_history where profile_id=? and substr(posted_at,1,19)>=? and substr(posted_at,1,19)<? group by result",
                           (p, goc.astimezone(dt.timezone.utc).isoformat()[:19], den)).fetchall())
        ra[p] = (d.get("success", 0), d.get("failed", 0))
    return ra


def _hoi_quy(X, Y):
    """Binh phuong nho nhat thuan Python (M2 khong co numpy). → (he so cot 1, sai so chuan HC3)."""
    k = len(X[0]); A = [[sum(r[i] * r[j] for r in X) for j in range(k)] + [float(i == j) for j in range(k)] for i in range(k)]
    for i in range(k):
        m = max(range(i, k), key=lambda j: abs(A[j][i])); A[i], A[m] = A[m], A[i]
        if abs(A[i][i]) < 1e-9: return None
        A[i] = [v / A[i][i] for v in A[i]]
        for j in range(k):
            if j != i and A[j][i]: A[j] = [a - A[j][i] * b for a, b in zip(A[j], A[i])]
    H = [r[k:] for r in A]; xy = [sum(r[i] * y for r, y in zip(X, Y)) for i in range(k)]; b = [sum(H[i][j] * xy[j] for j in range(k)) for i in range(k)]; v = 0
    for r, y in zip(X, Y):
        hr = [sum(H[i][j] * r[j] for j in range(k)) for i in range(k)]; e = y - sum(p * q for p, q in zip(r, b)); v += (hr[1] * e / max(.05, 1 - sum(p * q for p, q in zip(r, hr)))) ** 2
    return b[1], math.sqrt(v)


def cong_bang(t, w, kv, fl) -> dict | None:
    """30/12: hieu qua SAU KHI TRU muc san co cua tung nick (view + da follow 7 ngay truoc khi vao). Vi sao: cap_ai2012 bao 13,4 so 2,1 follow
    nhung 3 nick no chiem 59%; tru xong con khoang +45% view, lap lai o ai0912. can = muc hon nho nhat ma co nhom nay nhan ra duoc (80%).
    → {"view"|"fl": {pt, thap, cao, t, nT, nC}, "can": %} ; None = chua du so."""
    lg = lambda x: math.copysign(math.log1p(abs(x)), x)
    den = min(t["ngay_so"] or "9999", max(fl, default="0")); R = []
    for g in "TC":
        for p in t[g]:
            vao = t["vao"].get(p, t["bat_dau"]); tr = (dt.date.fromisoformat(vao) - dt.timedelta(days=7)).isoformat()
            v0, v1 = ([math.log1p(v) for r in kv.get(p, []) if a < (r.get("ngay") or "") <= b and (v := w._view48(r)) is not None] for a, b in ((tr, vao), (vao, den)))
            if len(v0) < 2 or len(v1) < 2: continue
            f = [fl.get(n, {}).get(p) for n in (tr, vao, den)]; n = (dt.date.fromisoformat(den) - dt.date.fromisoformat(vao)).days
            R.append((g == "T", sum(v0) / len(v0), sum(v1) / len(v1), None if None in f or n < 1 else (lg((f[1] - f[0]) / 7), lg((f[2] - f[1]) / n), math.log1p(f[1]))))
    ra = {}
    for k, D in (("view", [([1.0, float(r[0]), r[1]], r[2]) for r in R]), ("fl", [([1.0, float(r[0]), r[1], r[3][0], r[3][2]], r[3][1]) for r in R if r[3]])):
        nT = int(sum(x[1] for x, _ in D)); nC = len(D) - nT
        if min(nT, nC) < 8 or not (q := _hoi_quy([x for x, _ in D], [y for _, y in D])) or q[1] <= 0: continue
        pt = lambda z: round(100 * (math.exp(min(z, 7)) - 1))
        ra[k] = {"pt": pt(q[0]), "thap": pt(q[0] - 1.96 * q[1]), "cao": pt(q[0] + 1.96 * q[1]), "t": round(q[0] / q[1], 2), "nT": nT, "nC": nC}
        if k == "view": ra["can"] = pt(2.8 * q[1])
    return ra or None


def so_chinh(t, w, kv, fl, dang, cb=None) -> dict | None:
    """So theo chi so da hen (khac follow/ngay) → {T, C: so hien, nT, nC: so nick tinh duoc, mT, mC: so bai, t (duong = nhom thu tot hon)}."""
    k = t["chinh"]; o = {}
    den = t["ngay_so"] or "9999"; fl_cat = {n: v for n, v in fl.items() if n <= den}
    if k == "view":
        for g in "TC":
            V = [vs for p in t[g] if (vs := [math.log1p(v) for r in kv.get(p, []) if t["vao"].get(p, t["bat_dau"]) < (r.get("ngay") or "") <= den and (v := w._view48(r)) is not None])]
            o[g] = round(math.expm1(sum(sum(v) / len(v) for v in V) / len(V))) if V else None; o["n" + g] = ((cb or {}).get("view") or {}).get("n" + g, 0); o["m" + g] = sum(map(len, V))
        return {**o, "t": ((cb or {}).get("view") or {}).get("t")}
    for g in "TC":
        gt, tu, mau = [], 0, 0
        for p in t[g]:
            ok, hong = dang.get(p, (0, 0)); vao = t["vao"].get(p, t["bat_dau"])
            if k == "hong": a, b = hong, ok + hong
            elif k == "pt_1k":
                vs = [v for r in kv.get(p, []) if vao < (r.get("ngay") or "") <= den and (v := w._view48(r)) is not None]
                a, b = sum(v >= 1000 for v in vs), len(vs)
            else:
                f, ngay = w._fl_ngay(p, vao, fl_cat), max(fl_cat, default=vao)
                a, b = (None if f is None else f * (dt.date.fromisoformat(ngay) - dt.date.fromisoformat(vao)).days), ok
            if b and a is not None: gt.append(a / b); tu += a; mau += b
        he = 100 if CHINH[k][1] == "%" else 1
        o[g] = round(he * sum(gt) / len(gt), 2) if gt else None; o["n" + g] = len(gt); o["m" + g] = mau
        o["gop"+g] = round(he * tu / mau, 2) if mau else None
        o["_" + g] = [math.copysign(math.log1p(abs(x)), x) for x in gt] if k == "fl_bai" else gt
    _, tt = w._welch(o.pop("_T"), o.pop("_C"))
    return {**o, "t": round(tt * CHINH[k][2], 2) if tt is not None else None}


def thieu_chinh(x, t=None):
    ra = []
    for ten,g in (("nhóm thử","T"), ("đối chứng","C")):
        n, m = x["n"+g], x["m"+g]
        so = len(t[g]) if t else n
        can = max(15, math.ceil(.8 * so))
        if n < can: ra.append(f"{ten} có {n}/{so} nick đủ số, cần {can} (ít nhất 80% và 15 nick)")
        if m < 30: ra.append(f"{ten} có {m} bài, cần 30")
    return ra


def kiem_chung(t, a, b, chinh, lich, kl, con, cheo, lech):
    # Cung mot cong kiem cho moi chi so. Khong cho viec doi nhanh ghi de ly do thieu.
    if t["chinh"] != "fl" and chinh is None: con.append("chưa đọc được chỉ số chính")
    if not lich: con.append("chưa kiểm được lịch")
    for g in "TC":
        if len(t[g]) != len(set(t[g])): con.append("trùng nick trong một nhóm")
        if lich and lich[g] < .8*len(t[g]): con.append(f"nhóm {g} còn dưới 80% nick bật lịch")
    if set(t["T"]) & set(t["C"]): con.append("trùng nick giữa hai nhóm")
    if cheo: con.append("có thử nghiệm khác phân bổ lệch")
    if lech is not None and abs(lech)>=1.96: con.append("hai nhóm lệch từ trước")
    if chinh and t["chinh"] in ("pt_1k","hong","fl_bai"):
        if all(chinh.get(g) is not None for g in ("T","C","gopT","gopC")):
            d=chinh["T"]-chinh["C"]
            if d*(chinh["gopT"]-chinh["gopC"]) < 0:
                con.append("tính theo nick và theo bài cho hai hướng khác nhau")
    if kl in ("thang","thua","som_thang","som_thua"):
        x,y = (chinh["T"],chinh["C"]) if chinh else (a.get("fl_ngay"),b.get("fl_ngay"))
        if x is None or y is None or (x-y)*CHINH[t["chinh"]][2]*(1 if kl.endswith("thang") else -1)<=0:
            con.append("chênh lệch hiển thị không cùng hướng với kết luận")
    return "thieu_so" if con else kl


def con_bat_lich(t, c) -> dict:
    bat = {r[0] for r in c.execute("select profile_id from profile_schedules where enabled=1")}
    return {g: sum(p in bat for p in t[g]) for g in "TC"}


def bang(w=None, c=None) -> dict:
    """Bang cho web. w = module web_do (nguon so do + thong ke)."""
    if w is None: import web_do as w
    kv, fl = w.kho_video(), w.fl_theo_ngay()
    ds, hong = doc()
    hom = dt.date.today(); hn = hom.isoformat(); ra = []
    chay = [t for t in ds if not t["da_chot"]]
    if c is None and chay:
        try:
            import db_app; c = db_app.ket_noi()
        except (Exception, SystemExit): c = None   # app dang sao luu DB: van hien phan con lai
    for t in ds:
        a, b = _nhom(w, t, "T", kv, fl), _nhom(w, t, "C", kv, fl)
        dv, tv = w._welch(a["_log"], b["_log"]); _, tf = w._welch(a["_fl"], b["_fl"])
        du_ngay = bool(t["ngay_so"]) and hn >= t["ngay_so"]
        cb = cong_bang(t, w, kv, fl); cv, cf = ((cb or {}).get(k, {}).get("t") for k in ("view", "fl"))
        kl = w.ket_luan("fl", tv if cv is None else cv, tf if cf is None else cf, du_ngay)   # 30/12: uu tien so da tru muc san co
        T, C = set(t["T"]), set(t["C"])
        if not w.du_mau(a, b, "fl") or any(x["n_fl"] < .8 * x["nick"] for x in (a, b)) or T & C or len(T) != len(t["T"]) or len(C) != len(t["C"]):
            kl = "thieu_so"
        (ta, tb_a), (ca, tb_c) = (_truoc(t[k], t["vao"], t["bat_dau"], fl) for k in ("T", "C"))
        d_truoc, t_truoc = w._welch(ta, ca)
        d_sau, _ = w._welch(a["_fl"], b["_fl"])
        cheo = [] if t["da_chot"] else lech_cheo(t, chay)
        kl = soat_ket_luan(kl, t_truoc, d_sau - d_truoc if None not in (d_sau, d_truoc) else None, cheo)
        con, chinh, lich = [] if t["da_chot"] else con_thieu(a, b), None, None
        if c is not None and not t["da_chot"]:
            lich = con_bat_lich(t, c)
            if t["chinh"] != "fl":
                chinh = so_chinh(t, w, kv, fl, bai_dang(t, c) if t["chinh"] == "hong" or t["chinh"] == "fl_bai" else {}, cb); con = thieu_chinh(chinh,t)
                kl = "thieu_so" if con or T & C else w.ket_luan("fl", None, chinh["t"], du_ngay)
                if t["chinh"] == "fl_bai": kl = soat_ket_luan(kl, t_truoc, None, cheo)
        if not t["da_chot"]:
            if hong: con.append("có tệp thử nghiệm chưa đọc được")
            if t["chinh"] == "fl" and cf is not None and any(cb["fl"]["n"+g] < max(15,.8*len(t[g])) for g in "TC"):
                con.append("mẫu đã điều chỉnh chưa đạt 80% và 15 nick mỗi bên")
            kl = kiem_chung(t,a,b,chinh,lich,kl,con,cheo,t_truoc)
        chot = t["chot"]   # 30/12: nhom nho khong thay khac ≠ cach do vo dung → noi ro de con thu lai
        if chot in ("Không dùng", "Không khác rõ, giữ như cũ") and (min(len(T), len(C)) < 15 or ((cb or {}).get("can") or (100 if min(len(T), len(C)) < 40 else 0)) >= 40) and all(abs((cb or {}).get(k, {}).get("t") or 0) < 1.96 for k in ("view", "fl")):
            chot += " (ít nick, chưa chắc)"
        it_nick = min(len(T), len(C)) < 15   # chia it nick tu dau thi doi bao lau cung khong du
        trung = {} if t["da_chot"] else {o["ma"]: n for o in chay if o["ma"] != t["ma"]
                                         and (n := len((T | C) & (set(o["T"]) | set(o["C"]))))}
        if trung:
            con.append("trùng nick với thử nghiệm khác, chưa tách được tác động")
            kl = "thieu_so"
        ngay_dau = dt.date.fromisoformat(t["bat_dau"])
        tong = (dt.date.fromisoformat(t["ngay_so"]) - ngay_dau).days if t["ngay_so"] else None
        ra.append({k: t[k] for k in ("ma", "ten", "ten_gon", "loai", "bat_dau", "ngay_so", "trang_thai", "nguon", "buoc_ap", "cach_so", "da_chot")} | {"chot": chot}
                  | {"T": {k: v for k, v in a.items() if k[0] != "_"} | {"fl_truoc": tb_a},
                     "C": {k: v for k, v in b.items() if k[0] != "_"} | {"fl_truoc": tb_c},
                     "chenh_view_pt": round(100 * (math.exp(dv) - 1)) if dv is not None else None,
                     "t_view": round(tv, 2) if tv is not None else None, "t_fl": round(tf, 2) if tf is not None else None,
                     "t_truoc": round(t_truoc, 2) if t_truoc is not None else None,
                     "lech_san": t_truoc is not None and abs(t_truoc) >= 1.96, "trung": trung, "lech_cheo": cheo,
                     "con_thieu": con, "it_nick": it_nick, "lich": lich, "chinh": chinh, "ten_chinh": CHINH[t["chinh"]][0], "don_vi": CHINH[t["chinh"]][1],
                     "chi_so_chinh": t["chinh"], "cong_bang": cb, "ket_luan": kl, "den_han": du_ngay and not t["da_chot"],
                     "ngay_qua": (hom - ngay_dau).days, "tong_ngay": tong})
    # dang chay truoc (gan den ngay so nhat len dau), da chot sau (moi nhat len dau)
    ra.sort(key=lambda x: x["ngay_so"] or "", reverse=True)
    ra = sorted((x for x in ra if not x["da_chot"]), key=lambda x: x["ngay_so"] or "9") + [x for x in ra if x["da_chot"]]
    return {"luc": time.strftime("%Y-%m-%d %H:%M"), "ds": ra, "hong": hong, "doi": doi_nghien_cuu()}


def _ds(d, khoa) -> list[dict]:
    """Danh sach muc trong tep: M1 luu {khoa: {ma: muc}}, M2 luu {khoa: [muc]}; AI cung co the ghi thang danh sach."""
    x = d.get(khoa) if isinstance(d, dict) else d
    x = x.values() if isinstance(x, dict) else x if isinstance(x, list) else []
    return [i for i in x if isinstance(i, dict)]


def doi_nghien_cuu() -> dict:
    """Doi nghien cuu chay lan cuoi khi nao, con bao nhieu cau hoi cho (0 luot AI)."""
    tep = [p for p in glob.glob(os.path.join(DA, "data", "tang_truong", "[0-3][0-9][01][0-9].md"))]
    cuoi = max(map(os.path.getmtime, tep), default=None)
    ch = _ds(_json(os.path.join(DA, "data", "nghien_cuu", "cau_hoi.json")), "cau_hoi")
    hang = _ds(_json(os.path.join(DA, "data", "nghien_cuu", "hang_thi_nghiem.json")), "ds")
    return {"sap_thu": [{k: x.get(k, "") for k in ("ma", "ten", "vi_sao", "nhom", "chi_so")} for x in hang
                        if x.get("trang_thai") == "cho_cho"][:3],
            "lan_cuoi": time.strftime("%Y-%m-%d %H:%M", time.localtime(cuoi)) if cuoi else None,
            "cau_hoi_cho": sum(1 for x in ch if x.get("trang_thai") == "cho"),
            "cau_hoi": sorted(({"hoi": x.get("hoi") or x.get("cau_hoi") or "", "ngay": x.get("ngay") or x.get("ngay_tao") or "", "uu_tien": x.get("uu_tien") or 3}
                               for x in ch if x.get("trang_thai") == "cho"), key=lambda x: (x["uu_tien"], x["ngay"]))}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    r = bang()
    for x in r["ds"]:
        print(f"{'CHOT ' if x['da_chot'] else 'CHAY '} {x['ma'][:22]:22} {x['bat_dau']}→{x['ngay_so']} {x['chot'] or x['ket_luan']} | T{x['T']['nick']}/C{x['C']['nick']} "
              f"fl {x['T']['fl_ngay']}/{x['C']['fl_ngay']} t={x['t_fl']} truoc {x['T']['fl_truoc']}/{x['C']['fl_truoc']} t={x['t_truoc']} "
              f"| view {x['T']['view_tv']}/{x['C']['view_tv']} | thieu {x['con_thieu']} | trung {x['trung']}")
    print("khong doc duoc:", r["hong"], "| doi:", r["doi"])
