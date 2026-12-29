"""Tinh tu so dang va so quet. Khong mo profile, khong thay lich."""
import datetime as dt
import json
import os
import statistics
from collections import Counter, defaultdict
from contextlib import closing

import db_app
from tinh_hinh_dang_bai import acc_da_ban, gio, nhom_loi


def quy_tac():
    # Chi doi chieu cac quy tac chung. Khong gui cau hinh ca may sang web.
    import hashlib
    import cum
    from pathlib import Path
    goc = Path(__file__).resolve().parents[1]/"data"
    try:
        ch = json.loads((goc/"cau_hinh.json").read_text(encoding="utf-8-sig"))
        m = cum.may_nay()
        def dau(v):
            return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()[:16]
        def nhom(ds):
            return dau([ch[k] for k in ds])
        return {
            "thi_truong":dau([ch["nuoc_khan_gia"],sorted(m.get("quoc_gia_chi") or []),sorted(m.get("quoc_gia_loai") or [])]),
            "chu_de":dau([ch["chon_chu_de"],m.get("muc_tieu"),bool(m.get("chu_de_rieng"))]),
            "nick_moi":nhom(["nick_moi_cho_ngay","nick_moi_bai_ngay","nuoi_profile_moi","tu_bat_lich_nick_moi","ho_so_nick_moi"]),
            "van_hanh":nhom(["so_bai_ngay","tu_xoa_video_bi_go","muc_kho_profile","toi_da_profile_moi_acc_nord"])}
    except (KeyError,OSError,ValueError,TypeError):
        return None


def nguon_da_doi():
    """Chi nhan doi nguon khi co ca ID cu, ID moi va gio gan."""
    try:
        with open(os.path.join(os.path.dirname(__file__), "..", "data", "kenh_youtube.json"), encoding="utf-8-sig") as f:
            k = json.load(f)
        cu = {(x.get("profile_id"), x.get("channel_id")) for x in k.get("kenh_da_dung", []) if x.get("channel_id")}
        ra = {}
        for x in k.get("phan_cong", []):
            p, moi, luc = x.get("profile_id"), x.get("channel_id"), x.get("ngay_gan")
            if p is not None and moi and luc and any(q == p and cid != moi for q, cid in cu):
                try:
                    ra[p] = dt.datetime.fromisoformat(luc).astimezone()
                except (ValueError, TypeError):
                    pass
        return ra
    except (OSError, ValueError, TypeError):
        return {}


def tai_lap(so_loi, cuoi, loi_luc=None, nguon=None):
    """Thong ke loi tai lap lai, tach nick da dang lai duoc khoi nick con ket."""
    ds = [(pid, so) for pid, so in so_loi.most_common() if so >= 3]
    loi_luc, nguon = loi_luc or {}, nguon or {}
    nhom = {"da_dang": [], "doi_nguon": [], "con_loi": [], "chua_ro": []}
    for pid, so in ds:
        if cuoi.get(pid) == "":
            loai = "da_dang"
        elif pid in nguon and pid in loi_luc and nguon[pid] > loi_luc[pid]:
            loai = "doi_nguon"
        elif pid not in cuoi:
            loai = "chua_ro"
        else:
            loai = "con_loi"
        nhom[loai].append(dict(pid=pid, so=so, da_dang=loai == "da_dang"))
    return dict(so=len(ds), luot=sum(so for _, so in ds),
                nhom={k: dict(so=len(v), mau=v[:8]) for k, v in nhom.items()},
                mau=sorted((x for v in nhom.values() for x in v), key=lambda x: -x["so"])[:8])   # web ghi 'nhieu loi nhat': truoc day xep theo nhom nen nick da dang lai che nick con ket


def tin_hieu_tai():
    tep = os.path.join(os.environ.get("APPDATA", ""), "TiktokManager", "logs", "app.log")
    try:
        with open(tep, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 400000))
            doan = f.read()
        return {k: doan.count(k.encode()) for k in ("DAILY_LIMIT", "SESSION_NOT_READY", "not a bot")}
    except OSError:
        return {}


def nhom_dung(day, bai, xem):
    if not bai:
        return "chua_dang"
    if any(type(n) is not int or n < 0 for n in day):
        return "thieu"
    if len(set(day)) != 1:
        return "bien_dong"
    if len(xem) < 3:
        return "thieu_view"
    return "it_view" if statistics.median(xem) < 300 else "co_view"


def so_khung(raw):
    try:
        ds = json.loads(raw)
        if isinstance(ds, list):
            return len({x for x in ds if isinstance(x, str) and dt.time.fromisoformat(x)})
    except (ValueError, TypeError):
        pass
    return 0


def thieu_bai(c, ban, da_bu, nay):
    """26/12: web truoc day chi noi phan DA dang bu nen ngay thieu 827 bai trong van gan on.
    → {bai, nick, chua_bu: nick chua duoc thu bu}. Chi nick co bai loi hom nay va con it bai len hon so khung da qua."""
    dau = nay.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(dt.timezone.utc).isoformat()[:19]
    ok, loi = Counter(), Counter()
    for p, kq in c.execute("select profile_id,result from post_history where posted_at>=? and (result='success' or (result='failed' and source='scheduler'))", (dau,)):
        (ok if kq == "success" else loi)[p] += 1
    ra = dict(bai=0, nick=0, chua_bu=0); gio_nay = nay.strftime("%H:%M")
    for p, raw in c.execute("select s.profile_id,s.time_slots from profile_schedules s join profiles p on s.profile_id=p.id where s.enabled=1 and p.deleted_at is null"):
        if p in ban or not loi[p]: continue
        try: qua = len({x for x in json.loads(raw or "[]") if isinstance(x, str) and x <= gio_nay})
        except (ValueError, TypeError): continue
        n = min(qua - ok[p], loi[p])
        if n > 0: ra["bai"] += n; ra["nick"] += 1; ra["chua_bu"] += str(p) not in da_bu
    return ra


def ngay_so_lieu(fl, hom):
    """26/12: tu nua dem toi luc quet xong (~8 gio) chua co so hom nay → dung so hom qua, khong hien 0 nick. Hom qua cung thieu thi giu hom nay."""
    qua = hom - dt.timedelta(days=1); a, b = len(fl.get(hom.isoformat()) or {}), len(fl.get(qua.isoformat()) or {})
    return qua if b and a < b / 2 else hom


def tinh(c, fl, kv, nay, can_soi=None):
    ngay = ngay_so_lieu(fl, nay.date())
    ban = acc_da_ban(c)
    lich = {p: so_khung(raw) for p, raw in c.execute(
        "select s.profile_id,s.time_slots from profile_schedules s join profiles p on s.profile_id=p.id "
        "where s.enabled=1 and p.deleted_at is null") if p not in ban}
    kho = dict(c.execute("select profile_id,count(*) from channel_videos where status='pending' group by profile_id"))
    can = sorted((p for p, n in lich.items() if n and kho.get(p, 0) < n * 3),
                 key=lambda p: (kho.get(p, 0) / lich[p], p))
    moc = [(ngay-dt.timedelta(days=i)).isoformat() for i in range(4)]
    tu, den = (ngay-dt.timedelta(days=9)).isoformat(), moc[3]
    luot = db_app.luot_dang_thanh_cong(c)
    nhom = defaultdict(list)
    mot = Counter()
    loi = Counter()
    loi_tai = Counter()
    loi_luc = {}
    cuoi = {}
    dem = 0
    dau = nay - dt.timedelta(days=1)
    for p, luc, kq, e in c.execute(
            "select profile_id,posted_at,result,error from post_history where posted_at>=? order by posted_at,id",
            (dau.astimezone(dt.timezone.utc).isoformat()[:19],)):
        if p in ban or kq not in ("success","failed") or not dau <= gio(luc) <= nay:
            continue
        dem += 1
        ten = nhom_loi(e).split(" (")[0] if kq == "failed" else ""
        if ten.startswith("Khác"):
            ten = "Khác"
        if ten:
            loi[ten] += 1
        if p in lich:
            cuoi[p] = ten
            if ten == "Lỗi tải video":
                loi_tai[p] += 1
                loi_luc[p] = gio(luc)
    ket = [p for p, ten in cuoi.items() if ten == "Lỗi tải video"]
    for p in sorted(lich):
        ngay_dang = [gio(t).date().isoformat() for t in luot.get(p, [])]
        if lich[p] == 1:
            loai = "chua" if not ngay_dang else ("moi" if min(ngay_dang) > (ngay-dt.timedelta(days=7)).isoformat() else "cu")
            mot[loai] += 1
        if not ngay_dang or min(ngay_dang) > (ngay-dt.timedelta(days=7)).isoformat():
            nhom["non"].append(p)
            continue
        day = [fl.get(k, {}).get(p) for k in moc]
        xem = [r["view_48h"] for r in kv.get(p, []) if tu <= (r.get("ngay") or "") <= den
               and type(r.get("view_48h")) in (int,float) and r["view_48h"] >= 0]
        nhan = nhom_dung(day, any(moc[3] <= n < moc[0] for n in ngay_dang), xem)
        nhom[nhan].append(p)
        if can_soi is not None and nhan == "co_view" and not any(
                tu <= (r.get("ngay") or "") <= den and r.get("st_view") and r.get("st_follow_moi") is not None
                for r in kv.get(p, [])):
            can_soi[p] = statistics.median(xem)
    def gon(ds):
        return dict(so=len(ds), mau=ds[:8])
    hom = fl.get(moc[0], {})
    gia = [hom[p] for p in lich if p in hom]
    ds = c.execute("select value from config where key='ytextract_proxy_list'").fetchone()
    proxy = sum(bool(x.strip()) for x in ds[0].splitlines()) if ds and ds[0] else None
    nord = c.execute("select count(*) from nord_accounts").fetchone()[0]
    import muc_10k
    try:
        import nick_buff
        chon = nick_buff.bo(lich, nick_buff.tu_db(c))
        dich = muc_10k.tong_hop(chon,fl,ngay,kho,cuoi,luot,kv)
        dich["con"] = (muc_10k.HAN - nay.date()).days
        dich["thu"] = muc_10k.giao_nhau(lich)
    except (Exception, SystemExit) as loi_do:
        dich = {"loi":type(loi_do).__name__}
    try:
        import mo_bai
        dich["mo_bai"]=mo_bai.theo_doi(c,lich,kv)
    except (ValueError,TypeError,KeyError,OSError):
        dich["mo_bai"]=None
    try:
        _, tt = muc_10k.doc_ngay(nay.date())
        muc_10k.doi_chieu(c,tt)
        bu = dict(muc_10k.tinh_bu({p:x for p,x in tt.items() if int(p) not in ban}), thieu=thieu_bai(c, ban, tt, nay))
    except (ValueError, OSError, KeyError):
        bu = None
    return dict(dich=dich, bu=bu, ngay=moc[0], bat=len(lich), da_do=len(gia), tu_1k=sum(1000<=x<10000 for x in gia),
                proxy=proxy, nord=nord, mot=dict(mot),
                tu_10k=sum(x>=10000 for x in gia), khung=sum(lich.values()), thieu_gio=list(lich.values()).count(0),
                sap_het=gon(can), het=sum(kho.get(p,0)==0 for p in can),
                nhom={k:gon(v) for k,v in nhom.items()}, luot=dem, loi=sum(loi.values()),
                top=loi.most_common(3), ket=gon(ket), tai_lap=tai_lap(loi_tai, cuoi, loi_luc, nguon_da_doi()), tin_hieu=tin_hieu_tai())


def doc():
    import web_do, hieu_qua_kenh as hq, su_co_dang
    kv = hq.loc(web_do.kho_video(), hq.phan_cong())
    with closing(db_app.ket_noi()) as c:
        nay = dt.datetime.now().astimezone()
        d = tinh(c, web_do.fl_theo_ngay(), kv, nay)
        suc = su_co_dang.doc(c, nay)
        d["su_co"] = dict(suc, han=su_co_dang.han_muc(suc))
        d["quy_tac"] = quy_tac()
        try:
            import nick_nam_im
            d["nam_im"] = nick_nam_im.dem_web()
        except (Exception, SystemExit): d["nam_im"] = None
        try:
            import gon_may
            d["kho_may"] = gon_may.hien_tai()
        except OSError:
            d["kho_may"] = None
        return d


if __name__ == "__main__":
    print(json.dumps(doc(),ensure_ascii=False))
