"""DO CHO WEB (12/12/2026) — may tu tinh, KHONG ton luot AI. Chi doc.

Nguoi dung: "view, FL, chu de, doi nghien cuu va thu nghiem toi can theo doi" + "bao cao md khong can, thay bang cai nhe hon".
- thi_nghiem(): moi thi nghiem (so data/thi_nghiem/so_50_50.json + cac tep data/thi_nghiem_*.json co danh sach nick/nhom)
  → so nhom THU vs DOI CHUNG: view 48h/bai, % 0 view, % >=1k, +fl/nick/ngay; ket luan THANG / THUA / NGANG / DANG CHAY.
  Don vi so = NICK (moi nick 1 diem: trung binh log view cac bai cua no) → kiem Welch, |t|>=1.96 ~ tin 95%.
- chu_de(): moi chu de 10 ngay gan nhat: nick, bai, view 48h trung vi, % >=1k, % 0 view, % Trung, +fl/nick/ngay (3 ngay),
  xu huong (tuan nay vs tuan truoc), trong so + ly do (danh_gia_chu_de.json), chu de dang thu (thu_chu_de.json), ngach tot/kem.
- nghien_cuu(): phat hien moi nhat (data/nghien_cuu/fl_don_bay_moi_nhat.json) + danh sach tai lieu nghien cuu chu de.
Nguon: data/kho_video/kho_video.jsonl (kho_video.py ghi moi ngay), data/sheet_tt_us/quet_<ddmm>.jsonl (quet fl moi ngay).
Chay thu: py -X utf8 scripts/web_do.py [thi-nghiem|chu-de|nghien-cuu]
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import functools
import hieu_qua_kenh as hq
import json
import math
import os
import re
import statistics as st
import sys
import threading
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
_nho: dict = {}
_khoa = threading.Lock()
_khoa_moi: dict[str, threading.Lock] = {}
HOM_NAY = lambda: dt.date.today()  # noqa: E731


def _json(p, mac=None):
    try:
        with open(os.path.join(DA, p), encoding="utf-8-sig") as f: return json.load(f)
    except (OSError, ValueError): return mac


CU_TOI_DA = 3600


def _nho_tam(khoa, giay, ham):
    """Nho ket qua `giay` giay (single-flight theo khoa). 23/12: qua han nhung < 1 gio → tra so cu NGAY, tinh lai o nen
    (tinh 9–11 giay, dien thoai chi cho 9 giay → truoc day bao "Chua nhan duoc du lieu")."""
    with _khoa:
        x = _nho.get(khoa)
        lk = _khoa_moi.setdefault(khoa, threading.Lock())
        tuoi = time.time() - x[0] if x else None
    if x and tuoi < giay: return x[1]
    if x and tuoi < CU_TOI_DA:
        if not lk.locked():
            def _nen():
                try: _tinh_moi(khoa, giay, ham, lk)
                except Exception: pass   # giu so cu, lan mo sau thu lai
            threading.Thread(target=_nen, daemon=True).start()
        return x[1]
    return _tinh_moi(khoa, giay, ham, lk)


def _tinh_moi(khoa, giay, ham, lk):
    with lk:
        with _khoa:
            x = _nho.get(khoa)
            if x and time.time() - x[0] < giay: return x[1]
        v = ham()
        with _khoa: _nho[khoa] = (time.time(), v)
        return v


# ---------- nguon du lieu ----------
def kho_video() -> dict[int, list[dict]]:
    """{pid: [bai]} — bai trung aweme lay ban moi nhat (doc tu SQLite kho_du_lieu, nhanh hon JSONL 20MB)."""
    p = os.path.join(DA, "data", "kho_video", "kho_video.jsonl")
    tep = hq.tep_studio()
    try: m = (os.path.getmtime(p), tuple((x.name, x.stat().st_mtime_ns) for x in tep))
    except OSError: return {}
    with _khoa:
        x = _nho.get("kv")
        if x and x[0] == m: return x[1]
    try:
        import kho_du_lieu
        theo = kho_du_lieu.doc_kho_video()
    except Exception:
        d = {}
        with open(p, encoding="utf-8") as f:
            for l in f:
                try: r = json.loads(l)
                except ValueError: continue
                d[(r.get("pid"), r.get("aweme"))] = r
        theo = collections.defaultdict(list)
        for r in d.values(): theo[r["pid"]].append(r)
    hq.ghep(theo, hq.studio(tep))
    with _khoa: _nho["kv"] = (m, theo)
    return theo


def bo_so_0_sai(ra: dict) -> dict:
    """25/12: nick dang co >= 10 fl ma 1–2 lan quet ra 0 = TikTok tra nham (15/15 lan deu tro lai so cu) → coi nhu CHUA DOC.
    Khong bo thi hom sau thanh "+649 trong 1 ngay" (#24, that ra 574 → 649). Tu 3 lan lien tiep = 0 thi giu."""
    truoc, cho = {}, {}
    for ng in sorted(ra):
        for p, v in ra[ng].items():
            if v == 0 and truoc.get(p, 0) >= 10: cho.setdefault(p, []).append(ng); continue
            for n in cho.pop(p, []): ra[n].pop(p, None)   # da co so lai → may lan 0 truoc do la sai
            truoc[p] = v
    for p, ds in cho.items():
        if len(ds) < 3:
            for n in ds: ra[n].pop(p, None)
    return ra


def fl_theo_ngay(ca_buff: bool = False) -> dict[str, dict[int, int]]:
    """{'2026-12-12': {pid: fl}} tu data/sheet_tt_us/quet_<ddmm>.jsonl (21 tep moi nhat).
    26/12: BO nick buff (follow mua, xem nick_buff.py); ca_buff=True chi dung cho trang rieng cua nick do."""
    def lam():
        ra = {}
        from chat_luong_quet import hop_le
        dung_lai = {int(p): x["ngay"][:10] for p, x in (_json("data/tai_dung.json", {}) or {}).items()
                    if str(p).isdigit() and isinstance(x, dict) and x.get("ngay")}
        for p in sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_[0-9][0-9][0-9][0-9].jsonl")), key=os.path.getmtime)[-90:]:
            m = {}
            ngay = None
            tep_ds = os.path.join(os.path.dirname(p), "ds_" + os.path.basename(p)[:-6] + ".json")
            ds = _json(os.path.relpath(tep_ds, DA))
            ten = {int(x["pid"]): str(x["uid"]).casefold() for x in ds
                   if isinstance(x, dict) and str(x.get("pid")).isdigit() and x.get("uid")} if isinstance(ds, list) else {}
            with open(p, encoding="utf-8") as fp:
                for l in fp:
                    try: d = json.loads(l)
                    except ValueError: continue
                    if isinstance(d, dict) and hop_le(d) and str(d.get("pid", "")).isdigit():
                        pid = int(d["pid"])
                        if ten and ten.get(pid) != str(d.get("uid_db") or "").casefold():
                            continue
                        if not ngay and d.get("luc"):
                            try:
                                ngay = dt.datetime.fromisoformat(str(d["luc"]).replace("Z", "+00:00")).astimezone().date().isoformat()
                            except (ValueError, OverflowError, OSError):
                                continue
                        if ngay and ngay >= dung_lai.get(pid, ""):
                            m[pid] = d["fl"]
            if m and ngay: ra[ngay] = m
        return bo_so_0_sai(ra)
    ra = _nho_tam("fl", 600, lam)
    if ca_buff: return ra
    import nick_buff
    b = nick_buff.ds()
    return {ng: nick_buff.bo(m, b) for ng, m in ra.items()}


def _view48(r) -> float | None:
    if (r.get("tuoi_video_h") or 0) < 48: return None
    v = r.get("view_48h")
    return float(v) if isinstance(v, (int, float)) and v >= 0 else None


def _fl_ngay(pid, tu: str, fl) -> float | None:
    """+fl/ngay cua nick tu ngay `tu` toi lan quet moi nhat."""
    ngs = sorted(fl)
    dau = next((n for n in ngs if n >= tu and pid in fl[n]), None)
    cuoi = next((n for n in reversed(ngs) if pid in fl[n]), None)
    if not dau or not cuoi or cuoi <= dau: return None
    so = (dt.date.fromisoformat(cuoi) - dt.date.fromisoformat(dau)).days
    return (fl[cuoi][pid] - fl[dau][pid]) / so if so > 0 else None


# ---------- thong ke ----------
def _welch(a: list[float], b: list[float]):
    """→ (chenh trung binh, t). Can >=3 moi ben."""
    if len(a) < 3 or len(b) < 3: return None, None
    ma, mb = st.mean(a), st.mean(b)
    se = math.sqrt(st.variance(a) / len(a) + st.variance(b) / len(b))
    return ma - mb, ((ma - mb) / se if se > 0 else None)


def ket_luan(chinh, tv, tf, du_ngay):
    # Chi so phu khong duoc tu quyet dinh thang/thua.
    t, phu = (tf, tv) if chinh == "fl" else (tv, tf)
    if t is None:
        return "thieu_so"
    if abs(t) < 1.96:
        return "ngang" if du_ngay else "dang_chay"
    kl = "thang" if t > 0 else "thua"
    if phu is not None and abs(phu) >= 1.96 and t * phu < 0:
        kl = "trai_chieu"
    return kl if du_ngay else "som_" + kl


def _nhom_so(pids, tu: str, den: str | None, kv, fl) -> dict:
    """So lieu 1 nhom nick: bai dang tu ngay `tu` (toi `den`), >=48h tuoi."""
    log_nick, tv_nick, n_bai, n0, n1k, flv = [], [], 0, 0, 0, []
    if den:
        fl = {k: v for k, v in fl.items() if k <= den}
    fin = den if den and den <= HOM_NAY().isoformat() else max(fl, default=None)
    for p in pids:
        vs = [_view48(r) for r in kv.get(p, []) if (r.get("ngay") or "") >= tu and (not den or r["ngay"] <= den)]
        vs = [v for v in vs if v is not None]
        if vs:
            log_nick.append(st.mean(math.log1p(v) for v in vs)); tv_nick.append(st.median(vs))
            n_bai += len(vs); n0 += sum(v < 1 for v in vs); n1k += sum(v >= 1000 for v in vs)
        f = _fl_ngay(p, tu, fl) if p in fl.get(tu, {}) and p in fl.get(fin, {}) else None
        if f is not None and -50 < f < 5000: flv.append(f)
    return {"nick": len(pids), "nick_co_bai": len(log_nick), "bai": n_bai,
            "tang": sum(x > 0 for x in flv), "nhanh": sum(x >= 10 for x in flv),
            "ty_le_tang": round(100*sum(x > 0 for x in flv)/len(flv),1) if flv else None,
            "view_tv": round(st.median(tv_nick)) if tv_nick else None,
            "pt_0view": round(100 * n0 / n_bai, 1) if n_bai else None, "pt_1k": round(100 * n1k / n_bai, 1) if n_bai else None,
            "fl_ngay": round(st.mean(flv), 2) if flv else None, "_log": log_nick, "n_fl": len(flv), "_fl": [math.copysign(math.log1p(abs(x)), x) for x in flv]}


def du_mau(a, b, chinh):
    return all(x["nick_co_bai"] >= 15 and x["bai"] >= 30 and
               (chinh != "fl" or x["n_fl"] >= 15) for x in (a, b))


def thi_nghiem() -> dict:
    """22/12: tinh o so_thi_nghiem.py (mot cho doc chung cho web, goi so AI, soat luat)."""
    def lam():
        import so_thi_nghiem, sys as _s
        return so_thi_nghiem.bang(_s.modules[__name__])
    return _nho_tam("tn", 600, lam)


# ---------- chu de ----------
import chu_de_lon as _cdl  # noqa: E402
_ten_lon_cua_nhan: dict = {}
NHAN_CU_SANG_LON = _cdl.NHAN_CU_SANG_LON


@functools.lru_cache(maxsize=4096)
def _nhan_tieu_de(tieu_de):
    # Phan loai lai chi khi mau 15 tieu de cua kenh doi.
    return _cdl.phan_loai(tieu_de)


def chu_de_that(kv: dict):
    """14/12. {pid: chu de that (ten VN)}, {pid: ngach}, {pid: nhan cu}, {pid: kenh} — theo tieu de YouTube cac bai cua kenh hien tai."""
    import chu_de_lon as C
    cd, ngach, nhan, kenh, chua_ro = {}, {}, {}, {}, []
    theo_nhan = collections.defaultdict(collections.Counter)
    for p, rs in kv.items():
        rs = sorted(rs, key=lambda x: x.get("ngay") or "")
        r_k = next((x for x in reversed(rs) if x.get("kenh")), rs[-1])   # 28/12: bai dung ngay doi kenh khong ro kenh
        k = r_k.get("kenh"); nhan[p] = r_k.get("chu_de"); kenh[p] = k
        lon, nho, _ = _nhan_tieu_de(tuple(x.get("yt_title") for x in rs if x.get("kenh") == k)[-15:])
        if lon == "?": chua_ro.append(p); continue
        cd[p] = C.TEN_VN.get(lon, lon); ngach[p] = nho
        if nhan[p]: theo_nhan[nhan[p]][cd[p]] += 1
    # nhan cu -> chu de that chi khi du chac (>=3 nick phan loai duoc va >=50% cung 1 chu de); khong thi giu nhan cu
    _ten_lon_cua_nhan.clear()
    for n, c in theo_nhan.items():
        lon, so = c.most_common(1)[0]
        if sum(c.values()) >= 3 and so * 2 >= sum(c.values()): _ten_lon_cua_nhan[n] = lon
    for p in chua_ro:
        n = nhan.get(p)
        if not n: continue
        cd[p] = NHAN_CU_SANG_LON.get(n) or _ten_lon_cua_nhan.get(n) or n; ngach[p] = "?"
    return cd, ngach, nhan, kenh


def tang_ba_ngay(fl, den):
    if not den:
        return {}
    tu = (dt.date.fromisoformat(den) - dt.timedelta(days=3)).isoformat()
    a, b = fl.get(tu, {}), fl.get(den, {})
    return {p: (b[p] - a[p]) / 3 for p in a.keys() & b.keys() if -50 < b[p] - a[p] < 20000}


def _tuoi_nick(ngay):
    if not ngay:
        return {}
    from contextlib import closing
    from db_app import ket_noi, luot_dang_thanh_cong
    try:
        with closing(ket_noi()) as c:
            from tinh_hinh_dang_bai import acc_da_ban
            con = {p for p, in c.execute("select id from profiles where deleted_at is null")} - acc_da_ban(c)
            bai = luot_dang_thanh_cong(c)
    except (Exception, SystemExit):
        return {}
    moc = dt.date.fromisoformat(ngay)
    return {p: (moc - dt.datetime.fromisoformat(min(ds)).astimezone().date()).days
            for p, ds in bai.items() if ds and p in con}


def _theo_tuoi(nick, tuoi, fl3):
    ra = []
    for nhan, tu, den in [("3–6", 3, 7), ("7–14", 7, 15), ("15+", 15, float("inf"))]:
        f = [fl3[p] for p in nick if p in fl3 and tu <= tuoi.get(p, -1) < den]
        if f:
            ra.append(dict(nhom=nhan, mau=len(f), tang=sum(x > 0 for x in f),
                           nhanh=sum(x >= 10 for x in f)))
    return ra


TEP_TD = os.path.join(DA, "data", "web_nho", "tieu_de.json")   # tieu de da xep chu de, de web khoi dong lai khong phai tinh lai
_td_da_luu = None


def nap_tieu_de():
    global _td_da_luu
    if _td_da_luu is None: _td_da_luu = _cdl.nap_nho(TEP_TD)


def luu_tieu_de():
    global _td_da_luu
    if len(_cdl._NHO_TD) > (_td_da_luu or 0):
        try: _cdl.luu_nho(TEP_TD); _td_da_luu = len(_cdl._NHO_TD)
        except (OSError, RuntimeError): pass


def chu_de() -> dict:
    def lam():
        nap_tieu_de(); ra = lam_that(); luu_tieu_de()
        return ra

    def lam_that():
        gan = hq.phan_cong()
        kv, fl = hq.loc(kho_video(), gan), fl_theo_ngay()
        hn = HOM_NAY()
        moc10, moc7, moc14 = [(hn - dt.timedelta(days=n)).isoformat() for n in (10, 7, 14)]
        # 14/12 nguoi dung "danh gia sai chu de nhieu, nhat la 681": nhan gan luc chon kenh sai ~1/4 nick (#681 gan 'du lich'
        # nhung that la van/nha nho am cung). Gio chu de = phan loai TIEU DE THAT cac video kenh hien tai (chu_de_lon.phan_loai);
        # khong ro -> chu de da so cua cac nick cung nhan cu; van khong co -> nhan cu.
        cd_nick, ngach_nick, nhan_nick, kenh_nick = chu_de_that(kv)
        ngay_cuoi = max((ng for ng in fl if ng <= hn.isoformat()), default=None)
        fl3 = tang_ba_ngay(fl, ngay_cuoi)
        tuoi = _tuoi_nick(ngay_cuoi)
        import chat_luong_quet, toc_do, lua_chu_de
        q = chat_luong_quet.so()["fl"]
        du = bool(q["can"] and not q["thieu"] and not q["hong"] and q["doc"] >= .95*q["can"]
                  and ngay_cuoi == hn.isoformat() and len(fl[ngay_cuoi]) >= .95*q["can"])
        doi_chieu = toc_do.so_ngach(kv, cd_nick, ngach_nick, kenh_nick, tuoi, fl, ngay_cuoi)
        fl3 = {p:v for p,v in fl3.items() if p in tuoi and p in gan
               and (dt.date.fromisoformat(ngay_cuoi) - gan[p][1].date()).days > 3}
        tong = collections.defaultdict(lambda: {"nick": set(), "v": [], "v_tuan": [], "v_truoc": [], "trung": 0, "bai": 0, "nhan_cu": collections.Counter()})
        for p, rs in kv.items():
            cd = cd_nick.get(p)
            if not cd or p not in tuoi: continue
            o = tong[cd]
            o["nhan_cu"][nhan_nick.get(p) or "?"] += 1
            for r in rs:
                if r.get("kenh") != kenh_nick.get(p): continue
                ng = r.get("ngay") or ""
                v = _view48(r)
                if ng >= moc10:
                    o["nick"].add(p); o["bai"] += 1; o["trung"] += bool(r.get("trung"))
                    if v is not None: o["v"].append(v)
                if v is not None:
                    if ng >= moc7: o["v_tuan"].append(v)
                    elif ng >= moc14: o["v_truoc"].append(v)
        dg = _json("data/danh_gia_chu_de.json", {}) or {}
        thu = (_json("data/thu_chu_de.json", {}) or {}).get("chu_de") or {}
        ntk_p = sorted(glob.glob(os.path.join(DA, "data", "ngach_tot_kem_[0-9]*.json")), key=os.path.getmtime)
        ntk = _json(os.path.relpath(ntk_p[-1], DA), {}) if ntk_p else {}
        _, db_st = hq.bang(kv, cd_nick, ngach_nick, set(tuoi))
        ra_soat = lua_chu_de.doc(fl,kv,gan,tuoi,ngay_cuoi,du)
        ts_map = lua_chu_de.uu_tien(dg.get("trong_so") or {},ra_soat)
        ld_map = dg.get("ly_do") or {}

        def _khoa_ts(cd_vn: str, cd_cu: str) -> str:
            if cd_cu in ts_map: return cd_cu
            lon_key = next((k for k, v in _cdl.TEN_VN.items() if v == cd_vn), None)
            if lon_key and _cdl.LON_SANG_NHAN.get(lon_key) in ts_map:
                return _cdl.LON_SANG_NHAN[lon_key]
            for k_cu, v_vn in NHAN_CU_SANG_LON.items():
                if v_vn == cd_vn and k_cu in ts_map: return k_cu
            return cd_cu

        ra = []
        for cd, o in tong.items():
            if not o["nick"]: continue
            f = [fl3[p] for p in o["nick"] if p in fl3]
            tv_t = st.median(o["v_tuan"]) if o["v_tuan"] else None; tv_c = st.median(o["v_truoc"]) if o["v_truoc"] else None
            cd_cu = o["nhan_cu"].most_common(1)[0][0]
            k_ts = _khoa_ts(cd, cd_cu)
            st_cd = db_st.get(cd) or {}
            nk = ntk.get(k_ts) or ntk.get(cd_cu) or {}
            # ngach nho trong chu de: so nick + fl/ngay; nick manh nhat (de nick no khong bi trung binh lam chim)
            ng = collections.defaultdict(list)
            for p in o["nick"]: ng[ngach_nick.get(p) or "?"].append(fl3.get(p))
            ngach = sorted(({"ngach": k, "nick": len(v), "n_fl": sum(x is not None for x in v), "fl_ngay": round(st.mean([x for x in v if x is not None]), 2) if any(x is not None for x in v) else None}
                            for k, v in ng.items()), key=lambda x: -(x["fl_ngay"] or 0))
            top = sorted(((fl3[p], p) for p in o["nick"] if p in fl3), reverse=True)[:3]
            ra.append({"chu_de": cd, "ngach": ngach, "n_tang": sum(v > 0 for v in f), "n_view": len(o["v"]), "nhan_cu": dict(o["nhan_cu"].most_common(4)),
                       "theo_tuoi": _theo_tuoi(o["nick"], tuoi, fl3),
                       "top_nick": [{"pid": p, "fl_ngay": round(v, 1), "ngach": ngach_nick.get(p), "kenh": kenh_nick.get(p)} for v, p in top],
                       # Gioi han nick tang manh nhat bang nick thu hai khi cham diem.
                       "fl_on_dinh": round(st.mean(sorted(f)[:-1] + [sorted(f)[-2]]), 2) if len(f) >= 5 else None,
                       "fl_trung_vi": round(st.median(f), 2) if f else None, "nick": len(o["nick"]), "bai": o["bai"],
                       "view_tv": round(st.median(o["v"])) if o["v"] else None,
                       "pt_1k": round(100 * sum(v >= 1000 for v in o["v"]) / len(o["v"]), 1) if o["v"] else None,
                       "pt_0view": round(100 * sum(v < 1 for v in o["v"]) / len(o["v"]), 1) if o["v"] else None,
                       "pt_trung": round(100 * o["trung"] / o["bai"], 1) if o["bai"] else None,
                       "fl_ngay": round(st.mean(f), 2) if f else None, "n_fl": len(f),
                       "xu_huong_pt": round(100 * (tv_t / tv_c - 1)) if tv_t and tv_c else None,
                       "xem_het_tv": st_cd.get("xem_het_tv"), "fl_1k_studio": st_cd.get("fl_1k_studio"),
                       "trong_so": ts_map.get(k_ts), "ly_do": ld_map.get(k_ts, ""),
                       "cam": k_ts in (dg.get("cam") or []), "thu": (thu.get(k_ts) or thu.get(cd_cu) or {}).get("trang_thai"),
                       "tot": len(nk.get("tot", [])), "kem": len(nk.get("kem", []))})
        ra.sort(key=lambda x: -(x["fl_ngay"] or 0))
        dang_thu = [{"chu_de": k, **{kk: v.get(kk) for kk in ("trang_thai", "bat_dau", "bat_dau_thu", "ly_do", "so_nick_muc")}}
                    for k, v in thu.items() if isinstance(v, dict)]
        lich = ((_json("data/thu_chu_de.json", {}) or {}).get("lich_su") or [])[-15:][::-1]
        no = [{"pid": p, "fl_ngay": round(v, 1), "chu_de": cd_nick.get(p), "ngach": ngach_nick.get(p), "nhan_cu": nhan_nick.get(p), "kenh": kenh_nick.get(p)}
              for p, v in sorted(fl3.items(), key=lambda x: -x[1])[:12] if v >= 20 and p in cd_nick]
        lech = sum(1 for p in cd_nick if nhan_nick.get(p) and ngach_nick.get(p) != "?" and NHAN_CU_SANG_LON.get(nhan_nick[p]) not in (None, cd_nick[p]))
        return {"luc": time.strftime("%Y-%m-%d %H:%M"), "ngay_quet": ngay_cuoi, "cap_nhat_trong_so": dg.get("cap_nhat"), "ds": ra, "nick_no": no,
                "so_nick": len(cd_nick), "lech_nhan": lech,
                "dang_thu": dang_thu, "lich_su": lich, "du_quet": du, "doi_chieu": doi_chieu,
                "ra_soat": ra_soat,
                "de_xuat": [x for nho in (True, False) for x in toc_do.xep({"may":doi_chieu}, nho)
                            if x["diem"] is not None and x["diem"] >= 2] if du else []}
    return _nho_tam("cd", 600, lam)


# ---------- nick moi theo lo (lo = ngay tao profile) — thay cau hoi "hang moi the nao" ----------
def lo_nick(so_ngay: int = 14) -> dict:
    def lam():
        import db_app
        c = db_app.ket_noi()
        moc = (dt.datetime.now() - dt.timedelta(days=so_ngay)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        try:
            ps = c.execute("select id, created_at, folder_id, coalesce(tiktok_account,''), coalesce(sec_uid,'') from profiles "
                           "where deleted_at is null and created_at >= ?", (moc,)).fetchall()
            from tinh_hinh_dang_bai import acc_da_ban
            ban = acc_da_ban(c)
            bat = {r[0]: r[1] for r in c.execute("select profile_id, enabled from profile_schedules")}
            dang = collections.defaultdict(lambda: [0, 0])
            for pid, kq, n in c.execute("select profile_id, result, count(*) from post_history where posted_at >= ? group by profile_id, result", (moc,)):
                dang[pid][0 if kq == "success" else 1] += n
        finally:
            c.close()
        kv, fl = kho_video(), fl_theo_ngay()
        hien_tai = hq.loc(kv, hq.phan_cong())
        ngs = sorted(fl); fl_moi = fl[ngs[-1]] if ngs else {}
        co_acc = set((_json("data/nick_moi/trang_thai.json", {}) or {}).keys())   # 22/12: profile chua vao + khong co trong so = profile TRONG, khong phai nick cho
        lo = collections.defaultdict(list)
        for pid, tao, folder, tk, su in ps:
            if pid in ban: continue
            ng = dt.datetime.fromisoformat(tao.replace("Z", "+00:00")).astimezone().date().isoformat()
            lo[ng].append((pid, folder, bool(tk or su)))
        ra = []
        for ng, ds in sorted(lo.items(), reverse=True):
            pids = [x[0] for x in ds]
            v = [r.get("play") or 0 for p in pids for r in kv.get(p, [])]
            v24 = [r.get("play") or 0 for p in pids for r in kv.get(p, []) if (r.get("tuoi_video_h") or 0) >= 24]
            tr = [bool(r.get("trung")) for p in pids for r in kv.get(p, [])]
            tang = []   # +fl/ngay: tu lan quet SOM NHAT (trong 4 lan gan nhat) co nick toi lan moi nhat
            for p in pids:
                dau = next((n for n in ngs[-4:-1] if p in fl[n]), None)
                if dau and p in fl_moi:
                    so = (dt.date.fromisoformat(ngs[-1]) - dt.date.fromisoformat(dau)).days
                    if so > 0: tang.append((fl_moi[p] - fl[dau][p]) / so)
            ra.append({"lo": ng, "nick": len(pids), "id": f"{min(pids)}–{max(pids)}",
                       **hq.mau_lo(hien_tai, pids, bat), "so_24h": len(v24),
                       "doc_fl": sum(p in fl_moi for p in pids),
                       "dang_nhap": sum(x[2] for x in ds), "trong": sum(1 for x in ds if not x[2] and str(x[0]) not in co_acc), "bat_lich": sum(1 for p in pids if bat.get(p)),
                       "nuoi": sum(1 for x in ds if x[1] == 2), "tat": sum(1 for x in ds if x[1] == 4),
                       "co_bai": sum(1 for p in pids if dang[p][0]), "bai_ok": sum(dang[p][0] for p in pids), "bai_loi": sum(dang[p][1] for p in pids),
                       "view_tv": round(st.median(v)) if v else None, "pt_0view": round(100 * sum(x < 1 for x in v24) / len(v24), 1) if v24 else None,
                       "pt_trung": round(100 * sum(tr) / len(tr), 1) if tr else None,
                       "co_fl": sum(1 for p in pids if fl_moi.get(p, 0) > 0), "tong_fl": sum(fl_moi.get(p, 0) for p in pids),
                       "fl_ngay": round(sum(tang) / len(tang), 2) if tang else None})
        return {"luc": time.strftime("%Y-%m-%d %H:%M"), "ds": ra}
    return _nho_tam("lo", 300, lam)


# ---------- nghien cuu ----------
def nghien_cuu() -> dict:
    def lam():
        db = _json("data/nghien_cuu/fl_don_bay_moi_nhat.json", {}) or {}
        kv = hq.loc(kho_video(), hq.phan_cong())
        cd, ng, _, _ = chu_de_that(kv)
        bang_st, _ = hq.bang(kv, cd, ng, set(_tuoi_nick(HOM_NAY().isoformat())))
        tl = []
        for thu_muc, nhom in (("data/nghien_cuu_chu_de", "Nghiên cứu chủ đề"), ("data/nghien_cuu", "Nghiên cứu"), ("data/tang_truong", "Tăng trưởng")):
            for p in sorted(glob.glob(os.path.join(DA, thu_muc, "*.md")), key=os.path.getmtime, reverse=True)[:8]:
                try:
                    with open(p, encoding="utf-8") as fp: dau = fp.read(600)
                except OSError: continue
                tieu = next((x.lstrip("# ").strip() for x in dau.splitlines() if x.strip()), os.path.basename(p))
                tl.append({"nhom": nhom, "tieu_de": tieu[:120], "rel": os.path.relpath(p, DA).replace("\\", "/"),
                           "luc": time.strftime("%d/%m %H:%M", time.localtime(os.path.getmtime(p))), "_m": os.path.getmtime(p)})
        tl.sort(key=lambda x: -x.pop("_m"))
        don_bay = {k: db.get(k) for k in ("luc", "n_nick", "tb", "tv", "pt_dung_im", "n_fl_1k", "noi_bat")}
        bang = db.get("bang")
        if isinstance(bang, list): don_bay["bang"] = bang[:12]
        elif isinstance(bang, dict): don_bay["bang"] = dict(list(bang.items())[:12])
        bn = _json("data/nghien_cuu/bung_no_moi_nhat.json", {}) or {}
        sk = _json("data/nghien_cuu/san_kenh_no_moi_nhat.json", {}) or {}
        if sk.get("that") is not True:
            sk = {}
        return {
            "luc": time.strftime("%Y-%m-%d %H:%M"),
            "don_bay": don_bay,
            "studio_ngach": bang_st[:10],
            "ngach_dang_len": (bn.get("ngach_dang_len") or [])[:8],
            "san_kenh_no": {k: sk.get(k) for k in ("luc", "da_cham", "dat", "tu_khoa", "kenh_dat") if k in sk},
            "tai_lieu": tl[:20],
        }
    return _nho_tam("nc", 600, lam)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.time(); viec = (sys.argv[1:] or ["thi-nghiem"])[0]
    r = {"thi-nghiem": thi_nghiem, "chu-de": chu_de, "nghien-cuu": nghien_cuu, "lo": lo_nick}[viec]()
    if viec == "thi-nghiem":
        for x in r["ds"]:
            print(f"{x['ket_luan']:10} {x['ma'][:22]:22} T{x['T']['nick']}/{x['C']['nick']} view {x['T']['view_tv']} vs {x['C']['view_tv']} "
                  f"({x['chenh_view_pt']}%, t={x['t_view']}) fl {x['T']['fl_ngay']} vs {x['C']['fl_ngay']} (t={x['t_fl']}) | {x['ten'][:50]}")
    elif viec == "chu-de":
        for x in r["ds"]:
            print(f"{x['chu_de'][:26]:26} nick{x['nick']:4} bai{x['bai']:5} tv{x['view_tv']} 1k{x['pt_1k']}% fl/ngay {x['fl_ngay']} xu {x['xu_huong_pt']}% ts {x['trong_so']} thu {x['thu']}")
    else: print(json.dumps(r, ensure_ascii=False)[:1500])
    print(f"({time.time() - t0:.1f}s)")
