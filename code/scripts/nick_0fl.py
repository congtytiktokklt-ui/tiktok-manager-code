# -*- coding: utf-8 -*-
"""LUAT NICK 0 FL - toi uu, doi chu de, qua muc thi de xuat bo (23/12/2026).

Nguoi dung 23/12: "muc tieu la nuoi duoc nhieu nick 10k nhat co the thi nick 0k nen toi uu, doi chu de
va neu den 1 muc nhat dinh roi ma van xit thi toi se bo".

Cach lam (khong bo nick ngay):
  1) Nick 0 fl du dieu kien nhu luat doi kenh (>= 7 ngay tu gan kenh, >= 6 video >= 24h, view TV < 300 hoac
     >= 14 ngay chua clip >= 1k, khong dang len, fl < 100) -> doi_kenh_tu_dong doi CHU DE:
     kenh chu de KHAC (uu tien ngach dang manh, khong lap chu de da thu), tinh ca nick id chan (dung A/B giu kenh).
  2) Sau moi lan doi, cho `cho_sau_doi_ngay` (7) ngay xem ket qua.
  30/12 nguoi dung duyet: NGUNG DE XUAT BO (luat "ngung_de_xuat_bo"), nick 0 fl lau ngay con 1 bai/ngay — cho_song.py.
  3) MUC BO (truoc 30/12: de xuat nguoi dung quyet, may KHONG tu tat/xoa):
       - tuoi nick (tu bai dau) >= tuoi_bo_ngay (14) VA da doi kenh >= 1 lan VA >= 7 ngay tu lan doi cuoi, van 0 fl; HOAC
       - tuoi nick >= tuoi_bo_cung (21) (ke ca chua doi duoc vi kho kenh).
       KHONG de xuat (24/12, #24 that 619 fl bi quet doc ra 0 -> tat lich oan):
       - nick trong data/nick_bao_ve.json -> trang_thai "bao_ve"
       - trong `so_lan_quet_0` (3) lan quet gan nhat con lan nao fl > 0 -> trang_thai "nghi_doc_sai"
     -> ghi data/nick_0fl/de_xuat_bo.json + muc "Cần bạn quyết" tren web (cho_duyet ma bo_nick_0fl).
     Nguoi dung duyet bo -> chay tat_lich_ds.py <ids> "<ly do>" --ngung --that (khong xoa, khong chuyen folder).

Nguong sua duoc o data/nick_0fl/luat.json (khong sua code). Lich su doi: data/nick_0fl/lich_su.json
(khoi tao tu ket qua doi_kenh_tu_dong / doi_kenh_het_video da co + kenh_da_dung).

    py -X utf8 scripts/nick_0fl.py             # in tom tat (chi doc)
    py -X utf8 scripts/nick_0fl.py --that      # ghi bao cao + cap nhat cho_duyet
Goi tu doi_kenh_tu_dong.main() sau moi luot (10:40, 14:40).
"""
import datetime as dt
import glob
import json
import os
import sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "nick_0fl")
LUAT_TEP = os.path.join(OUT, "luat.json")
LICH_SU_TEP = os.path.join(OUT, "lich_su.json")
BAO_CAO_TEP = os.path.join(OUT, "bao_cao.json")
BO_TEP = os.path.join(OUT, "de_xuat_bo.json")
MA_CHO_DUYET = "bo_nick_0fl"

LUAT_MAC_DINH = {
    "ghi_chu": "Nguong luat nick 0 fl (23/12/2026). Sua o day, khong sua code.",
    "tuoi_bo_ngay": 14,        # 0 fl tu 14 ngay tuoi, DA doi kenh >= 1 lan, >= 7 ngay tu lan doi cuoi -> de xuat bo
    "tuoi_bo_cung": 21,        # 0 fl tu 21 ngay tuoi -> de xuat bo (ke ca chua doi duoc vi het kenh)
    "so_lan_quet_0": 3,        # 24/12: phai 0 fl o ca 3 lan quet gan nhat moi tin la 0 that
    "ngung_de_xuat_bo": True,  # 30/12 nguoi dung duyet: KHONG de xuat bo nua, nick 0 fl lau ngay con 1 bai/ngay (cho_song.py)
    "cho_sau_doi_ngay": 7,     # sau lan doi kenh gan nhat, cho 7 ngay xem ket qua roi moi tinh tiep
}


def _jl(p, mac=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def _ghi_json(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def doc_luat(tao=False):
    d = _jl(LUAT_TEP, None)
    if not isinstance(d, dict):
        d = dict(LUAT_MAC_DINH)
        if tao: _ghi_json(LUAT_TEP, d)
    for k, v in LUAT_MAC_DINH.items():
        d.setdefault(k, v)
    return d


# ---------- lich su doi kenh / doi chu de ----------
def doc_lich_su():
    d = _jl(LICH_SU_TEP, None)
    return d if isinstance(d, dict) else {}


def _ngay_tu_ten(ten):
    """'2312.json' -> date(2026,12,23) (nam lay tu hom nay; bo qua ten la)."""
    b = os.path.basename(ten)[:4]
    if len(b) == 4 and b.isdigit():
        nay = dt.date.today()
        try:   # 26/12: sang nam moi, tep "2312" la cua nam truoc
            n = dt.date(nay.year, int(b[2:]), int(b[:2])); return n if n <= nay else n.replace(year=n.year - 1)
        except ValueError: return None
    return None


def them_doi(pid, kenh_cu, kenh_moi, chu_de_cu, chu_de_moi, khac_chu_de, ly_do, luc=None, ghi=True):
    """Ghi 1 lan doi kenh vao lich su (goi tu doi_kenh_tu_dong sau khi doi thanh cong)."""
    d = doc_lich_su()
    e = d.setdefault(str(pid), {"doi": [], "chu_de_da_thu": []})
    e.setdefault("doi", []); e.setdefault("chu_de_da_thu", [])
    ev = {"luc": luc or dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "kenh_cu": kenh_cu or "", "kenh_moi": kenh_moi or "",
          "chu_de_cu": chu_de_cu or "", "chu_de_moi": chu_de_moi or "", "khac_chu_de": bool(khac_chu_de),
          "ly_do": ly_do or ""}
    if not ghi: return ev
    e["doi"].append(ev)
    if khac_chu_de and chu_de_cu and chu_de_cu not in e["chu_de_da_thu"]:
        e["chu_de_da_thu"].append(chu_de_cu)
    _ghi_json(LICH_SU_TEP, d)
    return ev


def chu_de_da_thu(pid):
    """Cac chu de nick da tung bi doi di (de khong doi lai)."""
    e = doc_lich_su().get(str(pid)) or {}
    ds = list(e.get("chu_de_da_thu") or [])
    for x in e.get("doi") or []:
        cd = x.get("chu_de_cu")
        if cd and cd not in ds: ds.append(cd)
    return ds


def _luu_lich_su_khoi_tao(that=False):
    """Khoi tao lich su tu ket qua doi kenh da co (neu chua co tep / nick moi) - chi them, khong xoa."""
    d = doc_lich_su(); them = 0
    for mau in ("data/doi_kenh_tu_dong/*.json", "data/doi_kenh_het_video/*.json"):
        for f in sorted(glob.glob(os.path.join(DA, mau))):
            ngay = _ngay_tu_ten(f)
            if not ngay: continue
            x = _jl(f, None)
            if not isinstance(x, dict): continue
            for pid, v in x.items():
                if not isinstance(v, dict) or not v.get("xong") or not str(pid).isdigit(): continue
                gio = v.get("luc") or ""
                luc = f"{ngay.isoformat()} {gio}".strip()
                kenh_moi = v.get("kenh") or ""
                gc = v.get("ghi_chu") or ""
                khac = "khác" in gc
                e = d.setdefault(str(pid), {"doi": [], "chu_de_da_thu": []})
                e.setdefault("doi", []); e.setdefault("chu_de_da_thu", [])
                if any(y.get("luc") == luc and y.get("kenh_moi") == kenh_moi for y in e["doi"]): continue
                e["doi"].append({"luc": luc, "kenh_cu": "", "kenh_moi": kenh_moi, "chu_de_cu": "", "chu_de_moi": "",
                                 "khac_chu_de": khac, "ly_do": gc, "khoi_tao": True})
                them += 1
    if that and them: _ghi_json(LICH_SU_TEP, d)
    return d, them


# ---------- du lieu nick 0 fl ----------
def _doc_quet():
    qs = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
    if not qs: return {}, ""
    fl = {}
    for l in open(qs[-1], encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("code") == 0 and isinstance(r.get("fl"), int): fl[r["pid"]] = r["fl"]
    return fl, os.path.basename(qs[-1])


def _nick_bao_ve():
    """Nick bao ve (nick_bao_ve.json). Khong doc duoc tep -> bao loi, khong coi nhu 'khong co nick nao'."""
    with open(os.path.join(DA, "data", "nick_bao_ve.json"), encoding="utf-8") as f:
        return {int(p) for p in (json.load(f).get("nick") or {})}


def _fl_gan_day(so_lan):
    """{pid: [fl cua `so_lan` lan quet hop le gan nhat, cu -> moi]} (web_do da bo so cua nick cu khi profile tai dung)."""
    import web_do
    theo = web_do.fl_theo_ngay(); ra = {}
    for ngay in sorted(theo):
        for p, v in theo[ngay].items(): ra.setdefault(p, []).append(v)
    return {p: ds[-so_lan:] for p, ds in ra.items()}


def _kenh_da_doi():
    """{pid: [ngay doi (date), ...]} tu kenh_youtube.json 'kenh_da_dung'."""
    k = _jl(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}
    ra = {}
    for x in k.get("kenh_da_dung") or []:
        p = x.get("profile_id")
        if p is None: continue
        try: ngay = dt.date.fromisoformat(str(x.get("ngay_doi"))[:10])
        except ValueError: continue
        ra.setdefault(int(p), []).append(ngay)
    return ra, {e["profile_id"]: e for e in k.get("phan_cong") or [] if e.get("profile_id") is not None}


def tinh(that=False):
    """Tra ve list thong tin cac nick 0 fl dang nuoi + lich bat (moi nick 1 dict)."""
    luat = doc_luat(tao=that)
    fl, quet = _doc_quet()
    bao_ve, gan_day = _nick_bao_ve(), _fl_gan_day(max(1, int(luat["so_lan_quet_0"])))
    lich_su, _ = _luu_lich_su_khoi_tao(that=that)
    kdd_ngay, pc = _kenh_da_doi()
    c = db_app.ket_noi()
    try:
        nuoi = c.execute("select id from folders where name='Acc đang nuôi'").fetchone()[0]
    except TypeError:
        return []
    prof = {p: f for p, f in c.execute("select id, folder_id from profiles where deleted_at is null")}
    bat = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")}
    dau = {}
    for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id"):
        try: dau[p] = dt.datetime.fromisoformat(str(t).replace("Z", "+00:00")).date()
        except ValueError: pass
    hom = dt.date.today()
    ra = []
    for p, v in fl.items():
        if v != 0 or p not in prof or prof[p] != nuoi or p not in bat: continue
        tuoi = (hom - dau[p]).days if p in dau else None
        e = lich_su.get(str(p)) or {}
        doi = e.get("doi") or []
        ngay_doi = list(kdd_ngay.get(p, []))
        for x in doi:
            try: ngay_doi.append(dt.date.fromisoformat(str(x.get("luc"))[:10]))
            except ValueError: pass
        lan_doi = max(len(doi), len(kdd_ngay.get(p, [])))
        ngay_cuoi = max(ngay_doi) if ngay_doi else None
        cho = (hom - ngay_cuoi).days if ngay_cuoi else None
        lan_cd = sum(1 for x in doi if x.get("khac_chu_de"))
        trang_thai = "moi"
        if tuoi is not None:
            bo = False
            if tuoi >= luat["tuoi_bo_cung"]:
                bo = True
            elif tuoi >= luat["tuoi_bo_ngay"] and lan_doi >= 1 and (cho is None or cho >= luat["cho_sau_doi_ngay"]):
                bo = True
            if bo: trang_thai = "de_xuat_bo"
            elif cho is not None and cho < luat["cho_sau_doi_ngay"]: trang_thai = "dang_thu"
            elif tuoi < 7: trang_thai = "moi"
            else: trang_thai = "cho_doi"
        if p in bao_ve: trang_thai = "bao_ve"
        elif any(gan_day.get(p) or []): trang_thai = "nghi_doc_sai"
        ra.append({"pid": p, "fl": v, "tuoi": tuoi, "chu_de": (pc.get(p) or {}).get("chu_de") or "?",
                   "kenh": (pc.get(p) or {}).get("kenh") or "?", "lan_doi": lan_doi, "lan_doi_chu_de": lan_cd,
                   "ngay_doi_cuoi": ngay_cuoi.isoformat() if ngay_cuoi else None, "cho_ngay": cho,
                   "trang_thai": trang_thai})
    ra.sort(key=lambda x: (-(x["tuoi"] or 0), x["pid"]))
    return ra


def ds_de_xuat_bo():
    return {x["pid"] for x in tinh() if x["trang_thai"] == "de_xuat_bo"}


# ---------- bao cao + cho_duyet ----------
def _cap_nhat_cho_duyet(ds_bo, that=True):
    if not that: return
    try:
        import cho_duyet as cd
    except Exception as loi:
        print("[nick_0fl] khong nap duoc cho_duyet:", loi); return
    ma = MA_CHO_DUYET
    with cd.khoa_so():
        d = cd.doc()
        if ds_bo:
            pids = sorted(x["pid"] for x in ds_bo)
            cu = d.get(ma) or {}
            ten = cd.ten_nick(pids)
            ds_ten = ", ".join(f"#{p}" + (f" (@{ten[p]})" if ten.get(p) else "") for p in pids[:10])
            viec = (f"Đề xuất bỏ {len(pids)} nick 0 fl (0 follower) đã quá mức: {ds_ten}" + (" …" if len(pids) > 10 else "") + ".")
            de_xuat = ("Đồng ý bỏ: nhắn/tick duyệt — tôi tắt lịch các nick này (--ngung, KHÔNG xoá, KHÔNG chuyển folder) "
                       "để giải phóng chỗ + kênh. Không đồng ý thì giữ nguyên. Chi tiết data/nick_0fl/de_xuat_bo.json")
            v = {**cu, "viec": viec, "de_xuat": de_xuat, "tu_ngay": cu.get("tu_ngay") or dt.date.today().isoformat(),
                 "loai": "quyet", "pids": pids}
            d[ma] = v
            cd.ghi(d)
        elif ma in d:
            v = d.pop(ma)
            try:
                with open(cd.TEP_XONG, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"ma": ma, "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                        "ket_qua": "Đóng: không còn nick quá mức, hoặc đã ngừng đề xuất bỏ (30/12: giữ 1 bài/ngày)", **v},
                                       ensure_ascii=False) + "\n")
            except OSError:
                pass
            cd.ghi(d)


def cap_nhat(that=False):
    """In tom tat + (that) ghi data/nick_0fl/bao_cao.json, de_xuat_bo.json, cap nhat cho_duyet."""
    luat = doc_luat(tao=that)
    ds = tinh(that=that)
    dem = {}
    for x in ds: dem[x["trang_thai"]] = dem.get(x["trang_thai"], 0) + 1
    bo = [x for x in ds if x["trang_thai"] == "de_xuat_bo"]
    print(f"Nick 0 fl dang nuoi + bat lich: {len(ds)} | " + " | ".join(f"{k}: {dem.get(k, 0)}" for k in
          ("moi", "cho_doi", "dang_thu", "bao_ve", "nghi_doc_sai", "de_xuat_bo")))
    if bo:
        print(f"  Quá mức {len(bo)} nick (giữ 1 bài/ngày): " + ", ".join(
            f"#{x['pid']}({x['tuoi']}ngày,{x['lan_doi']}lần đổi)" for x in bo[:15]) + (" …" if len(bo) > 15 else ""))
    if that:
        os.makedirs(OUT, exist_ok=True)
        bao = {"luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "luat": {k: luat[k] for k in
               ("tuoi_bo_ngay", "tuoi_bo_cung", "cho_sau_doi_ngay", "so_lan_quet_0")}, "dem": dem, "de_xuat_bo": bo,
               "ds": ds}
        _ghi_json(BAO_CAO_TEP, bao)
        _ghi_json(os.path.join(OUT, f"bao_cao_{dt.date.today():%d%m}.json"), bao)
        _ghi_json(BO_TEP, {"luc": bao["luc"], "so": len(bo), "pids": [x["pid"] for x in bo], "ds": bo})
        _cap_nhat_cho_duyet([] if luat["ngung_de_xuat_bo"] else bo, that=True)
    return ds


if __name__ == "__main__":
    that = "--that" in sys.argv
    if "--in" in sys.argv or not that:
        ds = cap_nhat(that=that)
        print("  (ghi file + cho_duyet)" if that else "  THỬ — thêm --that để ghi")
    else:
        cap_nhat(that=True)
