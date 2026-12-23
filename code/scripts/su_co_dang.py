"""Chi doc ket qua dang. Giam thu lai khi loi chung, khong sua lich chinh."""
import datetime as dt
import re
import json
from pathlib import Path
from collections import Counter
from tinh_hinh_dang_bai import gio, acc_da_ban

KY = re.compile(r"service ký web.*?400.*?missing\s+['\"]?url", re.I)
TAI = re.compile(r"không thể tải video|dlsrv|yt-dlp", re.I)


def ma_loi(kq, e):
    if kq == "success":
        return "ok"
    if KY.search(e or ""):
        return "ky"
    return "tai" if TAI.search(e or "") else "khac"


def tinh(ds, nay):
    # Theo thu tu thoi gian, giu nguyen cac luot loi xen ke.
    gio_dau = nay - dt.timedelta(hours=1)
    gan = Counter()
    ngan = Counter()   # 22/12: 30 phut gan nhat, de phan biet dang loi hay loi da qua
    truoc = Counter()
    sau_ok = []
    cuoi = None
    for luc, p, loai in ds:
        if luc > nay:
            continue
        if luc >= nay-dt.timedelta(minutes=30):
            ngan[loai] += 1
        if luc >= gio_dau:
            gan[loai] += 1
        elif luc >= gio_dau-dt.timedelta(hours=1):
            truoc[loai] += 1
        if loai == "ok":
            cuoi = luc
            sau_ok.clear()
        else:
            sau_ok.append((luc, p, loai))
    # Khong de mot nick loi hoac mot vai loi le lam dung ca luot.
    chuoi = [(p,k) for t,p,k in sau_ok if t >= nay-dt.timedelta(hours=3)]
    ky = len({p for p,k in chuoi if k=="ky"})
    tai = len({p for p,k in chuoi if k=="tai"})
    ly_do = "ky" if ky>=3 else "tai" if tai>=5 and len(chuoi)>=8 else ""
    def tom_tat(c):
        return dict(tong=sum(c.values()),ok=c["ok"],ky=c["ky"],tai=c["tai"],khac=c["khac"])
    return dict(ngan=tom_tat(ngan), gan=tom_tat(gan), truoc=tom_tat(truoc), cho=ly_do, lien=len(sau_ok),
                cuoi=cuoi.strftime("%d/%m %H:%M") if cuoi else None, so_ky=ky, so_tai=tai)


def hoc_bu(ngay, goc=None):
    # Moi ngay moi nick chi tinh ket qua cuoi. Khong lay loi ky web lam loi tai.
    goc = goc or Path(__file__).resolve().parents[1]/"data"/"dang_bu"
    hom, nen = Counter(), Counter()
    for cach in range(8):
        moc = ngay-dt.timedelta(days=cach)
        tep = goc / moc.strftime("%d%m.json")
        try:
            if dt.date.fromtimestamp(tep.stat().st_mtime) != moc:
                continue
            ds = json.loads(tep.read_text(encoding="utf8"))
        except (ValueError,OSError):
            continue
        if not isinstance(ds,dict):
            continue
        for x in ds.values():
            if not isinstance(x,dict) or not TAI.search(str(x.get("loi",""))):
                continue
            k = x.get("ket_qua")
            if k == "success" or (k == "failed" and TAI.search(str(x.get("loi_bu","")))):
                (nen if cach else hom)[k] += 1
    a, b = sum(hom.values()), sum(nen.values())
    giam = (a>=10 and b>=30 and hom["success"]/a<0.5 and
            nen["success"]/b-hom["success"]/a>=0.2)
    return dict(ok=hom["success"],mau=a,ok_cu=nen["success"],mau_cu=b,giam=giam)


def doc(c, nay=None, gio_xem=24):
    nay = nay or dt.datetime.now().astimezone()
    dau = (nay-dt.timedelta(hours=gio_xem)).astimezone(dt.timezone.utc).isoformat()[:19]
    ban = acc_da_ban(c)
    # Bai dang rieng bang Chrome khong chung minh dich vu ky cua lich da phuc hoi.
    dong = c.execute("select posted_at,profile_id,result,error from post_history "
                     "where posted_at>=? and source='scheduler' and result in ('success','failed') order by posted_at,id", (dau,))
    tt = tinh(((gio(t), p, ma_loi(kq,e)) for t,p,kq,e in dong if p not in ban), nay)
    tt["hoc"] = hoc_bu(nay.date())
    return tt


def han_muc(tt):
    # Hoc tu hai gio gan nhat. Khi du mau va ty le tai loi tang, giam so lan bu.
    a, b = tt["gan"], tt["truoc"]
    if tt["cho"]:
        return 0
    if a["tong"] < 10:
        return 3 if tt.get("hoc",{}).get("giam") else None
    ty_le = a["tai"]/a["tong"]
    if ty_le >= .50:
        return 1
    if tt.get("hoc",{}).get("giam"):
        return 3
    if ty_le >= .20 and b["tong"] >= 10 and ty_le >= b["tai"]/b["tong"]+.10:
        # Khi nua gio moi da hoi, cho 3 nhom 3 nick, kiem ket qua tung nhom.
        ngan, hoc = tt.get("ngan", {}), tt.get("hoc", {})
        if (ngan.get("tong", 0) >= 10 and ngan["ok"] >= .8*ngan["tong"]
                and hoc.get("mau",0) >= 10 and hoc["ok"] >= .8*hoc["mau"]):
            return 9
        return 3
    return None


def bao(tt):
    if tt["cho"] == "ky":
        return "Dịch vụ ký web trả lỗi 400 thiếu url trên nhiều nick"
    if tt["cho"] == "tai":
        return "Nhiều nick cùng lỗi tải video, chưa có bài thành công tiếp theo"
    return ""


if __name__=="__main__":
    import db_app
    from contextlib import closing
    with closing(db_app.ket_noi()) as ket:
        print(doc(ket))
