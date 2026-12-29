"""Dem nick, khong cong follow cua nick lon de bu cho nick khac."""
import datetime as dt
import math
import json
from pathlib import Path
from collections import Counter

MOC = 10000
DICH = 50
HAN = dt.date(2027, 1, 23)


def do(ds, ngay, chon):
    def lan(n):
        return {p: v for p, v in ds.get((ngay-dt.timedelta(days=n)).isoformat(), {}).items()
                if p in chon and type(v) is int and 0 <= v < 1000000}
    nay, qua, ba, bay = map(lan, (0, 1, 3, 7))
    con = (HAN-ngay).days
    ra = {}
    for p, fl in nay.items():
        if fl >= MOC:
            continue
        can = math.ceil((MOC-fl)/con) if con > 0 else None
        tang = fl-ba[p] if p in ba else None
        # Yeu cau ca hai khoang deu tang, khong keo dai mot lan tang dot bien.
        nhip = min(tang/3, (ba[p]-bay[p])/4) if p in ba and p in bay else None
        # So follow con thieu neu giu nhip cham hon. Dung don vi 1/12 de khong lam tron tung ngay.
        thieu = (max(0, (MOC-fl)*12 - min(4*tang, 3*(ba[p]-bay[p]))*con)
                 if nhip is not None and con > 0 else None)
        ra[p] = dict(pid=p, fl=fl, can=can, tang=tang, hut12=thieu,
                     nhip=math.floor(nhip) if nhip is not None else None,
                     kip=nhip is not None and can is not None and nhip*con >= MOC-fl)
    chung = nay.keys() & qua.keys()
    return dict(ngay=ngay.isoformat(), dich=DICH, han=HAN.isoformat(), con=con,
                doc=len(nay), dat=len(nay)-len(ra), mau=len(chung),
                moi=sum(qua[p] < MOC <= nay[p] for p in chung) if chung else None,
                moc=[sum(a <= v < b for v in nay.values()) for a,b in
                     ((100,1000),(1000,5000),(5000,MOC))],
                du=sum(x["nhip"] is not None for x in ra.values()),
                kip=sum(x["kip"] for x in ra.values())), ra


def diem(x):
    if not x:
        return 0
    # Xep theo phan nhip can thiet da dat, van giu co hoi cho nick moi.
    tang = max(0, x["tang"] or 0)/3
    deu = max(0, x["nhip"] or 0)
    return (deu + tang) / (2*(MOC-x["fl"]))


def thu_tu(ds, bang):
    # Giu thu tu loi cu nhat cho it nhat 1/3 so cho, khong de nick it so doi mai.
    def tron(nhom):
        hang = sorted(nhom, key=lambda x: x["loi_id"])
        nhanh = sorted(hang, key=lambda x: (not bang.get(x["pid"],{}).get("kip"),
                                           x["lan"], -diem(bang.get(x["pid"]))))
        da = set()
        for i in range(len(hang)):
            nguon = hang if i%3 == 2 else nhanh
            while nguon[0]["pid"] in da:
                nguon.pop(0)
            x = nguon.pop(0)
            da.add(x["pid"])
            yield x
    return [x for proxy in (False,True) for x in tron([v for v in ds if v["proxy"] == proxy])]


def phan_tich(bang, tuoi, kv, ngay):
    # Chi dua vao kich ban khi co du hai moc quet. Giu hang thu 50 cua tung may de gop.
    con = (HAN-ngay).days
    du = [x for x in bang.values() if x["tang"] is not None]
    nhanh = []
    for x in du:
        if x["tang"]>0 and con>0:
            nhanh.append(dict(pid=x["pid"], fl=x["fl"], tang=x["tang"],
                              he=3*(MOC-x["fl"])/(con*x["tang"])))
    nhanh.sort(key=lambda x:(x["he"],x["pid"]))
    tu = (ngay-dt.timedelta(days=14)).isoformat()
    den = ngay.isoformat()
    # Studio la mau da soi. Dau vao da loc theo lan gan kenh va video con cong khai.
    kem, mau, manh = [], 0, 0
    nhom = [dict(mau=0, dat=0),dict(mau=0,dat=0)]
    sau = [dict(mau=0,dat=0),dict(mau=0,dat=0)]
    for p, x in bang.items():
        if tuoi.get(p,-1)<7:
            continue
        bai = kv.get(p,[])
        studio = [v for v in bai if tu <= (v.get("ngay") or "") < den
                  and type(v.get("st_view")) in (int,float) and v["st_view"]>0
                  and type(v.get("st_follow_moi")) in (int,float) and 0<=v["st_follow_moi"]<=v["st_view"]]
        xem = sum(v["st_view"] for v in studio)
        if len(studio)>=3 and xem>=10000:
            mau += 1
            tang = sum(v["st_follow_moi"] for v in studio)
            if tang*2000 < xem:
                kem.append(dict(pid=p,xem=xem,tang=tang,bai=len(studio)))
            if tang*1000 >= xem:
                manh += 1
        # Cung so bai va cung tuoi. Khong suy dien clip bi thieu bang 0 view.
        if not (7<=tuoi[p]<=10 or 13<=tuoi[p]<=16): continue
        xem48 = {}
        for v in bai:
            i,w = v.get("bai_thu"),v.get("view_48h")
            if type(i) is int and 1<=i<=6 and type(w) in (int,float) and w>=0:
                xem48[i] = w if i not in xem48 else None
        if not all(xem48.get(i) is not None for i in (1,2,3)): continue
        dat = any(xem48[i]>=1000 for i in (1,2,3))
        g = nhom[int(tuoi[p]>=13)]
        g["mau"] += 1
        g["dat"] += int(dat)
        if tuoi[p]<=10 and all(xem48.get(i) is not None for i in (4,5,6)):
            g = sau[int(dat)]
            g["mau"] += 1
            g["dat"] += int(any(xem48[i]>=1000 for i in (4,5,6)))
    return dict(mau=len(du), kip=sum(x["he"]<=1 for x in nhanh), nhanh=nhanh[:DICH],
                nhom=nhom, sau=sau, studio=mau, manh=manh,
                kem=sorted(kem,key=lambda x:-x["xem"]))


def doi_nhip(fl, ngay, lich, bang):
    # Cung tap nick dang chay va co du hai ky o ca hai ngay. Vuot moc tinh rieng.
    _, qua = do(fl, ngay-dt.timedelta(days=1), lich)
    nay = fl.get(ngay.isoformat(), {})
    ra = dict(mau=0, giu=0, vao=0, tut=0, dat=0)
    for p, cu in qua.items():
        if cu["nhip"] is None: continue
        if p not in bang:
            v = nay.get(p)
            if type(v) is int and MOC <= v < 1000000:
                ra["dat"] += 1
                ra["mau"] += 1
            continue
        x = bang[p]
        if x["nhip"] is None: continue
        ra["mau"] += 1
        if cu["kip"]: ra["giu" if x["kip"] else "tut"] += 1
        elif x["kip"]: ra["vao"] += 1
    return ra


def tong_hop(lich, fl, ngay, kho, cuoi, luot, kv):
    kq, bang = do(fl, ngay, lich)
    kq["doi_nhip"] = doi_nhip(fl, ngay, lich, bang)
    kq["bat"] = len(lich)
    for p, x in bang.items():
        x["loi"] = bool(cuoi.get(p))
        x["thieu"] = kho.get(p,0) < 3*lich[p]
    ds = sorted(bang.values(), key=lambda x: (-x["kip"], -diem(x), -x["fl"], x["pid"]))
    kq["dau"] = ds[:8]
    kq["uu_tien"] = sorted((x for x in ds if x["hut12"] is not None), key=thu_tu_dich)[:DICH]
    kq["vuong"] = [x for x in ds if (x["loi"] or x["thieu"]) and diem(x)>0][:8]
    # Chi so voi nick cung tuoi va cung may. Khong gan ket qua truoc luc doi nguon.
    import toc_do
    from tinh_hinh_dang_bai import gio
    tuoi = {p:(ngay-gio(min(luot[p])).date()).days for p in bang if luot.get(p)}
    kq["phan"] = phan_tich(bang,tuoi,kv,ngay)
    tap = {p:rs for p,rs in kv.items() if p in tuoi and rs and tuoi[p]>=6}
    import chu_de_lon
    cd, kenh = {}, {}
    for p, bai in tap.items():
        moi = max(bai,key=lambda r:r.get("ngay") or "")
        nhan = moi.get("chu_de")
        if nhan and nhan not in ("?","khac"):
            cd[p] = chu_de_lon.NHAN_CU_SANG_LON.get(nhan,nhan)
            kenh[p] = moi.get("kenh")
    so = toc_do.so_ngach(tap,cd,{},kenh,tuoi,fl,ngay.isoformat())
    kq["goi_y"] = [x for x in toc_do.xep({"may":so}) if (x["diem"] or 0)>0][:3]
    return kq


def thu_tu_dich(x):
    return x["hut12"], -x["fl"], x.get("may", ""), x["pid"]


def chia_viec(may, can_may, hom, luc):
    """Danh sach theo doi, khong chi phoi dang bu, lich, nguon hay nhom thu nghiem."""
    con = (HAN-hom).days
    if con <= 0: return {"cho": "Đã tới hạn, kiểm số thực đạt."}
    if not can_may: return {"cho": "Chưa xác định các máy."}
    ds, dat = [], 0
    for ma in sorted(can_may):
        m = may.get(ma) or {}
        d = m.get("nhip") or {}
        if (d.get("ngay") != hom.isoformat() or not d.get("doc") or d.get("han") != HAN.isoformat()
                or not -90 <= luc-m.get("luc", 0) <= 1500 or not isinstance(m.get("k10"), int)
                or not isinstance(m.get("uu_tien"), list)):
            return {"cho": f"Chờ số hôm nay của {ma} để xếp chung."}
        dat += m["k10"]
        ds.extend(dict(x, may=ma) for x in m["uu_tien"])
    can = max(0, DICH-dat)
    nhom = sorted(ds, key=thu_tu_dich)[:can]
    for x in nhom:
        x["them"] = math.ceil(x.pop("hut12")/(12*con))
        x["viec"] = ("Kiểm lượt đăng lỗi" if x["loi"] else "Kiểm kho dưới 3 ngày" if x["thieu"] else
                     "Giữ nhịp" if x["kip"] else "Phân tích nội dung")
    kip = sum(x["kip"] for x in nhom)
    doi = [may[ma]["nhip"].get("doi_nhip") for ma in can_may]
    chung = ({a:sum(d[a] for d in doi) for a in ("mau","giu","tut","vao","dat")}
             if all(d and d.get("mau") for d in doi) else None)
    return dict(ngay=hom.isoformat(), dat=dat, can=can, kip=kip, thieu=can-kip, ds=nhom, doi=chung,
                vuong=sum(x["loi"] or x["thieu"] for x in nhom),
                can_moi_ngay=math.ceil(sum(MOC-x["fl"] for x in nhom)/con))


def xem_nhom():
    """Doc cung bang voi trang Hom nay. Chi in phan can hanh dong."""
    import time, urllib.request
    for _ in range(5):
        with urllib.request.urlopen("http://127.0.0.1:8686/app/api/hom-nay?phan=", timeout=15) as r:
            d = json.load(r)
        if not d.get("dang"): break
        time.sleep(2)
    k = d.get("nhom_10k") or {}
    if k.get("ngay") != dt.date.today().isoformat():
        print(k.get("cho") or "Chưa kiểm được nhóm 10k hôm nay.")
        return
    print("Đích", k["dat"], "/", DICH, "đủ nhịp", k["kip"], "cần thêm", k["thieu"],
          "đã xếp", len(k["ds"]), "/", k["can"], "vướng", k["vuong"])
    print("Cùng mẫu với hôm qua", k.get("doi") or "chưa đủ số")
    for x in k["ds"]:
        print(x["may"], "#"+str(x["pid"]), x["fl"], "follow, cần/ngày", x["can"],
              "tăng thêm/ngày", x["them"], "·", x["viec"])


def tinh_bu(tt):
    dem = Counter(x["ket_qua"] for x in tt.values())
    return dict(tong=len(tt), ok=dem["success"], hong=dem["failed"],
                cho=len(tt)-dem["success"]-dem["failed"])


def doc_ngay(ngay, thu=None):
    thu = Path(thu) if thu else Path(__file__).resolve().parents[1]/"data"/"dang_bu"
    tep = thu/ngay.strftime("%d%m.json")
    if not tep.exists() or dt.date.fromtimestamp(tep.stat().st_mtime) != ngay:
        return str(tep), {}
    tt = json.loads(tep.read_text(encoding="utf8"))
    if not isinstance(tt, dict) or any(not isinstance(x,dict) or "ket_qua" not in x for x in tt.values()):
        raise ValueError("Sổ đăng bù hỏng, dừng để tránh đăng trùng")
    return str(tep), tt


def doi_chieu(c, tt):
    # Chi nhan mot ket qua trong cua so cua lenh da gui, khong nhan bai lich sau.
    doi = False
    for p, x in tt.items():
        if x.get("ket_qua") not in ("cho_xac_nhan","chua_ro") or not x.get("gui"):
            continue
        den = dt.datetime.fromisoformat(x["gui"]) + dt.timedelta(minutes=16)
        ds = c.execute("select result,coalesce(error,'') from post_history where profile_id=? "
                       "and source='scheduler' and id>? and posted_at>=? and posted_at<=? "
                       "and result in ('success','failed') limit 2",
                       (int(p), x["sau"], x["gui"], den.isoformat(timespec="milliseconds"))).fetchall()
        if len(ds)==1:
            x.update(ket_qua=ds[0][0], loi_bu=ds[0][1][:200])
            doi = True
    return doi


def giao_nhau(bat):
    import so_thi_nghiem
    ds, thieu = so_thi_nghiem.doc()
    nhom = [set(map(int,t["T"]+t["C"])) for t in ds if not t["da_chot"]]
    dem = Counter(p for g in nhom for p in g)
    return dict(so=len(nhom), trung=sum(n>1 for n in dem.values()),
                ngoai=len(set(dem)-set(bat)), thieu=len(thieu))


if __name__ == "__main__":
    xem_nhom()
