"""Dem nick, khong cong follow cua nick lon de bu cho nick khac."""
import datetime as dt
import math
import json
from pathlib import Path
from collections import Counter

MOC = 10000


def do(ds, ngay, chon):
    def lan(n):
        return {p: v for p, v in ds.get((ngay-dt.timedelta(days=n)).isoformat(), {}).items()
                if p in chon and type(v) is int and 0 <= v < 1000000}
    nay, qua, ba, bay = map(lan, (0, 1, 3, 7))
    ra = {}
    for p, fl in nay.items():
        if fl >= MOC:
            continue
        tang = fl-ba[p] if p in ba else None
        # Yeu cau ca hai khoang deu tang, khong keo dai mot lan tang dot bien.
        nhip = min(tang/3, (ba[p]-bay[p])/4) if p in ba and p in bay else None
        ra[p] = dict(pid=p, fl=fl, tang=tang,
                     nhip=math.floor(nhip) if nhip is not None else None)
    chung = nay.keys() & qua.keys()
    return dict(ngay=ngay.isoformat(), 
                doc=len(nay), dat=len(nay)-len(ra), mau=len(chung),
                moi=sum(qua[p] < MOC <= nay[p] for p in chung) if chung else None,
                moc=[sum(a <= v < b for v in nay.values()) for a,b in
                     ((100,1000),(1000,5000),(5000,MOC))],
                du=sum(x["nhip"] is not None for x in ra.values())), ra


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
        nhanh = sorted(hang, key=lambda x: (-diem(bang.get(x["pid"]))/max(1,x["lan"]), x["lan"]))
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
    du = [x for x in bang.values() if x["tang"] is not None]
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
    return dict(mau=len(du),
                nhom=nhom, sau=sau, studio=mau, manh=manh,
                kem=sorted(kem,key=lambda x:-x["xem"]))


def goi_dau(lich, fl, ngay, tuoi, kho, cuoi, kv, kem):
    """Moi nick dang chay co mot viec chinh. Khong thay doi app."""
    import bisect
    moc = (100, 1000, 5000, MOC)
    def muc(v):
        return type(v) is int and 0 <= v < 1000000
    def lay(so):
        return fl.get((ngay-dt.timedelta(days=so)).isoformat(), {})
    nay, ba, sau = lay(0), lay(3), lay(6)
    # Lan dau quan sat vuot moc trong lich su. Phai thay tu duoi moc, khong dem lai khi tut.
    duoi, da, qua = {}, set(), [[], [], [], []]
    for ng in sorted(n for n in fl if n <= ngay.isoformat()):
        ngay_do = dt.date.fromisoformat(ng)
        cach = (ngay-ngay_do).days
        for p,v in fl[ng].items():
            if p not in lich or not muc(v) or p not in tuoi or tuoi[p] < cach: continue
            for j,h in enumerate(moc):
                if v < h: break
                if (p,j) in da: continue
                da.add((p,j))
                if cach < 7 and p in duoi and duoi[p] < h:
                    qua[j].append(tuoi[p]-cach)
            duoi[p] = v
    ds = []
    for p in sorted(lich):
        v = nay.get(p)
        if not muc(v): v = None
        lop = bisect.bisect_right(moc,v) if v is not None else 5
        tuoi_p = tuoi.get(p)
        tang = v-ba[p] if v is not None and muc(ba.get(p)) else None
        truoc = ba[p]-sau[p] if tang is not None and muc(sau.get(p)) else None
        loi, thieu = bool(cuoi.get(p)), kho.get(p,0) < 3*lich[p]
        bai = [b for b in kv.get(p,[]) if b.get("bai_thu") in (1,2,3)]
        mau = [b["view_48h"] for b in bai if type(b.get("view_48h")) in (float,int) and b["view_48h"]>=0]
        du_ba = len(bai)==len(mau)==3 and {b["bai_thu"] for b in bai} == {1,2,3}
        if loi: viec = "loi"
        elif thieu: viec = "kho"
        elif v is None: viec = "do"
        elif lop == 4: viec = "dat"
        elif tuoi_p is None or tuoi_p < 3: viec = "moi"
        elif p in kem: viec = "doi"
        elif tang is None: viec = "do"
        elif tang > 0 and (truoc is None or tang >= truoc): viec = "giu"
        elif du_ba and max(mau)<1000 and tuoi_p<=14: viec = "mo"
        else: viec = "so"
        ds.append([p, lop, v, tuoi_p, tang, truoc, viec])
    return dict(ds=ds, qua=qua)


VIEC = {"loi":"Kiểm lượt đăng lỗi", "kho":"Kiểm kho dưới 3 ngày", "do":"Bổ sung số thiếu",
        "moi":"Theo dõi ba bài đầu", "doi":"Xem nhiều, ít theo dõi", "mo":"Thử cách mở đầu",
        "giu":"Phân tích bài đang tăng", "so":"So với nick cùng tuổi", "dat":"Giữ kết quả 10K"}
LOP = ["Dưới 100", "100–999", "1.000–4.999", "5.000–9.999", "Đã đạt 10K", "Thiếu số"]


def tong_hop(lich, fl, ngay, kho, cuoi, luot, kv):
    kq, bang = do(fl, ngay, lich)
    kq["bat"] = len(lich)
    for p, x in bang.items():
        x["loi"] = bool(cuoi.get(p))
        x["thieu"] = kho.get(p,0) < 3*lich[p]
    ds = sorted(bang.values(), key=lambda x: (-diem(x), -x["fl"], x["pid"]))
    kq["dau"] = ds[:8]
    kq["vuong"] = [x for x in ds if (x["loi"] or x["thieu"]) and diem(x)>0][:8]
    # Chi so voi nick cung tuoi va cung may. Khong gan ket qua truoc luc doi nguon.
    import toc_do
    from tinh_hinh_dang_bai import gio
    tuoi = {p:(ngay-gio(min(luot[p])).date()).days for p in lich if luot.get(p)}
    kq["phan"] = phan_tich(bang,tuoi,kv,ngay)
    kq["goi_dau"] = goi_dau(lich,fl,ngay,tuoi,kho,cuoi,kv,{x["pid"] for x in kq["phan"]["kem"]})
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


def chia_viec(may, can_may, hom, luc):
    import statistics
    ds, thieu, qua = [], [], [[],[],[],[]]
    for ma in sorted(can_may):
        m = may.get(ma) or {}
        d = m.get("nhip") or {}
        g = m.get("goi_dau") or {}
        if (d.get("ngay") != hom.isoformat() or not -90 <= luc-m.get("luc",0) <= 1500
                or len(g.get("ds",[])) != d.get("bat") or len(g.get("qua",[]))!=4):
            thieu.append(ma)
            continue
        ds.extend([ma,*x] for x in g["ds"])
        for j,l in enumerate(g["qua"]): qua[j].extend(l)
    if not ds: return {"cho":"Chờ số của các máy hôm nay."}
    return dict(ngay=hom.isoformat(), thieu=thieu, ds=ds, viec=VIEC, lop=LOP,
                qua=[dict(so=len(l),ngay=statistics.median(l) if l else None) for l in qua])


def xem_nhom():
    """Cung so voi web. --viec=loi, --may=M1, --tat-ca."""
    import time, urllib.request, sys
    for _ in range(5):
        with urllib.request.urlopen("http://127.0.0.1:8686/app/api/hom-nay?phan=goi",timeout=15) as r:
            d=json.load(r)
        if not d.get("dang"): break
        time.sleep(2)
    k=d.get("goi_dau") or {}
    if k.get("ngay")!=dt.date.today().isoformat():
        print(k.get("cho") or "Chưa có số gối đầu hôm nay.")
        return
    print("Mốc 100, 1k, 5k, 10k lần đầu ghi nhận trong 7 ngày và trung vị ngày từ bài đầu", k["qua"])
    if k["thieu"]: print("Thiếu máy",k["thieu"])
    for ma in sorted(set(x[0] for x in k["ds"])):
        if any(a.startswith("--may=") and a!="--may="+ma for a in sys.argv): continue
        ds=[x for x in k["ds"] if x[0]==ma]
        for j,ten in enumerate(LOP):
            l=[x for x in ds if x[2]==j]
            print(ma,ten,len(l),dict(Counter(x[7] for x in l)))
        for a,ten in VIEC.items():
            l=[x for x in ds if x[7]==a]
            if not l: continue
            tat="--tat-ca" in sys.argv or "--viec="+a in sys.argv
            print(ma, a,ten,len(l),"ID" if tat else "mẫu ID",[x[1] for x in (l if tat else l[:4])])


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
