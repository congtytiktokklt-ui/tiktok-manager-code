"""Doi chieu so follow thuc theo lan gan kenh va video. Khong mo profile."""
import datetime as dt
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

DU_LIEU = Path(__file__).resolve().parents[1] / "data"


def phan_cong():
    try:
        d = json.loads((DU_LIEU / "kenh_youtube.json").read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}
    ra = {}
    for x in d.get("phan_cong") or []:
        try:
            moc = dt.datetime.fromisoformat(x["ngay_gan"]).astimezone()
            if x.get("kenh"):
                ra[int(x["profile_id"])] = (x["kenh"], moc)
        except (TypeError, KeyError, ValueError):
            continue
    return ra


def hien_tai(r, gan):
    if not gan or r.get("kenh") != gan[0] or r.get("da_xoa") or r.get("rieng_tu"):
        return False
    try:
        return dt.datetime.fromisoformat(r["tao"]).astimezone() >= gan[1]
    except (KeyError, TypeError, ValueError):
        return False


def loc(kv, gan):
    ra = {}
    for p, ds in kv.items():
        bai = [r for r in ds if hien_tai(r, gan.get(p))]
        if bai:
            ra[p] = bai
    return ra


def du_so(d):
    return ("loi" not in d and type(d.get("view_studio")) in (int, float)
            and type(d.get("follow_moi")) in (int, float)
            and d["view_studio"] > 0 and 0 <= d["follow_moi"] <= d["view_studio"])


def tep_studio():
    return sorted((DU_LIEU / "kho_video").glob("studio_[0-9][0-9][0-9][0-9].jsonl"))


def studio(teps=None):
    ra = {}
    for tep in tep_studio() if teps is None else teps:
        with tep.open(encoding="utf8") as f:
            for l in f:
                try:
                    d = json.loads(l)
                    if not isinstance(d, dict) or not du_so(d) or not d.get("aweme"):
                        continue
                    ma = int(d["pid"]), str(d["aweme"])
                    if d["luc"] >= ra.get(ma, {}).get("luc", ""):
                        ra[ma] = d
                except (TypeError, KeyError, ValueError):
                    continue
    return ra


def ghep(kv, so):
    for p, ds in kv.items():
        for r in ds:
            d = so.get((p, str(r["aweme"])))
            # Chi ghep hai so cua cung lan doc, ke ca khi kho sang co so cu.
            r["st_follow_moi"] = d["follow_moi"] if d else None
            r["st_view"] = d["view_studio"] if d else None
            if d:
                r.update(st_luc=d["luc"], st_xem_tb=d.get("xem_tb_giay"),
                         st_xem_het=d.get("xem_het"), st_fy=(d.get("nguon") or {}).get("fy"))


def tong(ds):
    xem = sum(r["st_view"] for r in ds)
    fl = sum(r["st_follow_moi"] for r in ds)
    nick = defaultdict(lambda: [0, 0])
    for r in ds:
        nick[r["pid"]][0] += r["st_view"]
        nick[r["pid"]][1] += r["st_follow_moi"]
    def giua(k, he_so=1):
        v = [r[k] for r in ds if type(r.get(k)) in (int, float)]
        return round(he_so * st.median(v), 2) if v else None
    ty_le = [1000 * f / v for v, f in nick.values() if v >= 1000]
    return dict(so_video=len(ds), so_nick=len(nick), so_du=len(ty_le),
                co_follow=sum(x > 0 for x in ty_le), fl_moi_tong=fl, view_studio_tong=xem,
                fl_1k_studio=round(1000*fl/xem, 2) if xem >= 1000 else None,
                fl_1k_tv=round(st.median(ty_le), 2) if ty_le else None,
                xem_het_tv=giua("st_xem_het", 100), xem_tb_giay_tv=giua("st_xem_tb"),
                ty_le_fy=giua("st_fy", 100))


def bang(kv, cd, ngach, con):
    lon, nho = defaultdict(list), defaultdict(list)
    for p in cd.keys() & con:
        for r in kv.get(p, []):
            if r.get("st_view") and r.get("st_follow_moi") is not None:
                lon[cd[p]].append(r)
                if ngach.get(p) not in (None, "", "?"):
                    nho[cd[p], ngach[p]].append(r)
    ds = []
    for (ten, ng), rs in nho.items():
        k = tong(rs)
        if k["so_du"] >= 3:
            ds.append(dict(chu_de=ten, ngach=ng, **k))
    ds.sort(key=lambda x: (-x["fl_1k_tv"], -x["so_du"], x["chu_de"], x["ngach"]))
    return ds, {ten: tong(rs) for ten, rs in lon.items()}


def pt_trung(ds):
    """% bai bi Trung tren so bai DOC DUOC co. None = khong bai nao doc duoc co (30/12: truoc day tinh la sach → so M1 thap gia)."""
    t = [bool(r["trung"]) for r in ds if r.get("trung") is not None]
    return round(100 * sum(t) / len(t), 1) if t else None


def mau_lo(kv, pids, bat):
    ds = [(p, r) for p in pids if bat.get(p) for r in kv.get(p, [])
          if (r.get("tuoi_video_h") or 0) >= 24 and type(r.get("play")) in (int, float)
          and r["play"] >= 0]
    return dict(nick_do=len({p for p, _ in ds}), bai_do=len(ds),
                khong_xem=sum(r["play"] == 0 for _, r in ds),
                han_che=sum(bool(r.get("trung")) for _, r in ds),
                han_che_do=sum(r.get("trung") is not None for _, r in ds))   # so bai doc duoc co


def sau_cai_to(ds, moc, con, goc=dt.date(2026, 12, 17)):
    # Cung tap qua hai ky, tach rieng nick moi chua co ky truoc.
    if not 0 <= (moc-goc).days <= 30:
        return []
    b = ds.get(goc.isoformat(), {})
    ra = []
    for n in (3, 7, 15):
        den = goc + dt.timedelta(days=n)
        a = ds.get((goc-dt.timedelta(days=n)).isoformat(), {})
        c = ds.get(den.isoformat(), {}) if den <= moc else {}
        nen = b.keys() & con
        tap = nen & c.keys() & a.keys()
        moi = (nen & c.keys()) - a.keys()
        ra.append(dict(ngay=den.strftime("%d/%m"), ky=n, cho=den > moc, goc=len(nen),
                       thieu=len(nen-c.keys()) if den <= moc else None, mau=len(tap),
                       truoc=sum(b[p]>a[p] for p in tap), tang=sum(c[p]>b[p] for p in tap),
                       nhanh=sum(c[p]-b[p]>=10*n for p in tap),
                       dat=sum(b[p]<1000<=c[p] for p in nen & c.keys()),
                       moi=len(moi), moi_tang=sum(c[p]>b[p] for p in moi)))
    return ra


def lan_doi(moc):
    # Chi lay lan doi thanh cong moi nhat cua moi nick trong 30 ngay.
    doi = {}
    for i in range(30):
        ngay = moc - dt.timedelta(days=i)
        tep = DU_LIEU / "doi_kenh_tu_dong" / f"{ngay:%d%m}.json"
        try:
            if dt.date.fromtimestamp(tep.stat().st_mtime).year != ngay.year:
                continue
            d = json.loads(tep.read_text(encoding="utf8"))
        except (OSError, ValueError):
            continue
        for p, x in d.items():
            if x.get("xong") and x.get("bat") and str(p).isdigit():
                doi.setdefault(int(p), ngay)
    return doi


def sau_doi(ds, moc, doi, con, gan):
    ra = []
    for n in (3, 7):
        truoc, sau, thieu, khac = [], [], 0, 0
        for p, ngay in doi.items():
            if p not in con or (moc - ngay).days < n:
                continue
            if p not in gan or gan[p][1].date() != ngay:
                khac += 1
                continue
            a, b, c = [ds.get((ngay + dt.timedelta(days=i)).isoformat(), {}).get(p)
                       for i in (-n, 0, n)]
            if None in (a, b, c):
                thieu += 1
                continue
            truoc.append(b-a)
            sau.append(c-b)
        if sau or thieu or khac:
            ra.append(dict(ngay=n, mau=len(sau), thieu=thieu, khac=khac,
                           truoc=sum(x > 0 for x in truoc), tang=sum(x > 0 for x in sau),
                           nhanh=sum(x >= 10 for x in sau), rong=sum(sau),
                           tv=st.median(sau) if sau else None))
    return ra
