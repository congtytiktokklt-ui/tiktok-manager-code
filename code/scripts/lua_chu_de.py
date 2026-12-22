"""So sanh tren tung may. Chi doc, khong goi lenh doi kenh."""
import datetime as dt
import json
import logging
from collections import defaultdict, Counter
from contextlib import closing
from pathlib import Path
from statistics import median
from urllib.parse import unquote, urlsplit

import chu_de_lon as cdl

DATA = Path(__file__).resolve().parents[1] / "data"
MAU = 8

# Chi uu tien nhom gan noi dung khi so lieu dich cung tot.
GAN = [
    {"xe/máy móc","nhà máy/sản xuất","nhà cửa/xây dựng","mẹo vặt/DIY","satisfying"},
    {"nghệ thuật/thủ công","mẹo vặt/DIY","đồ ăn","satisfying","nội thất/nhà nhỏ ấm cúng"},
    {"sinh tồn/câu cá","thú cưng","thủy sinh","du lịch","thể thao"},
    {"quân sự","lịch sử","xe/máy móc","khoa học/sự thật"},
    {"thể thao","trẻ: gym","hài","trẻ: prank/troll","trẻ: thử thách"},
]


def ten(nhan):
    return cdl.NHAN_CU_SANG_LON.get(nhan, nhan)


def nhom(dong):
    # Tuoi tu bai dau, so bai trong tuan va nen follower dau ky.
    return (dong["tuoi"] >= 15, dong["bai"] >= 10, dong["dau"] >= 10)


def so_sanh(ds, cam):
    """Trung vi cua tung nick so voi nhom tuong duong, khong cong don view."""
    nen, theo = defaultdict(list), defaultdict(list)
    for x in ds:
        nen[nhom(x)].append(x)
        theo[x["cd"]].append(x)
    muc = {k:median(y["tang"] for y in v) for k,v in nen.items() if len(v)>=MAU}
    for x in ds:
        x["nen"] = muc.get(nhom(x))
    bang = {}
    for cd, tap in theo.items():
        if cd in cam or not cd or cd in ("?", "khac"):
            continue
        co = [x for x in tap if x["nen"] is not None]
        if len(co) < MAU:
            continue
        tv = median(x["tang"] for x in co)
        lech = median(x["tang"] - x["nen"] for x in co)
        a = median(x["tang"] - x["cuoi"] for x in co)
        b = median(x["cuoi"] for x in co)
        # Hai nua tuan deu co tang. Co diem ve 0 neu it nick.
        diem = round(lech * len(co)/(len(co)+12), 2)
        manh = tv >= 2 and a > 0 and b > 0 and diem >= .4
        yeu = diem < 0 and (a <= 0 or b <= 0 or lech <= -2)
        bang[cd] = dict(cd=cd, mau=len(co), tv=tv, diem=diem, manh=manh, yeu=yeu)
    return bang


def goi_y(ds, bang):
    manh = sorted((z for z in bang.values() if z["manh"]),
                  key=lambda z: (-z["diem"], -z["tv"], z["cd"]))
    yeu = sorted((z for z in bang.values() if z["yeu"]), key=lambda z:z["diem"])
    ra = []
    for x in ds:
        if x["giu"] or x["tang"] > 4 or x["cuoi"] >= 3:
            continue
        kem = bang.get(x["cd"], {}).get("yeu", False)
        cham = x["nen"] is not None and x["tang"] <= x["nen"]/2
        if x["tang"] > 1 and not (kem or cham):
            continue
        if x["view_tv"] < 300:
            ly = "Ít lượt xem"
        elif x["xem"] >= 3000 and x["tang"]*1000 < x["xem"]:
            ly = "Có lượt xem, ít người theo dõi thêm"
        else:
            ly = "Tăng chậm"
        if kem:
            ly += " · chủ đề dưới mức nhóm tương tự"
        chon = [z for z in manh if z["cd"] != x["cd"] and z["tv"] >= x["tang"] + 2]
        def phu_hop(z):
            gan = any({z["cd"],x["cd"]} <= g for g in GAN)
            return (gan, z["mau"]>=15, z["diem"], z["tv"])
        dich = max(chon,key=phu_hop,default={})
        uu = bool(dich and cham and x["cuoi"] <= 1 and x["tang"] - x["cuoi"] <= 2
                  and x["ro"] and (kem or x["tang"] <= 1) and x["nen"] > x["tang"]
                  and dich["mau"]>=15 and x["bai"]>=7)
        if not x["ro"]:
            ly += " · cần kiểm tra nhãn nguồn"
        if not dich:
            ly += " · chưa đủ căn cứ chọn đích"
        ra.append(dict(x, ly_do=ly, doi=dich.get("cd",""), mau=dich.get("mau",0),
                       tv=dich.get("tv"), uu_tien=uu))
    ra.sort(key=lambda x: (not x["uu_tien"], x["tang"], -x["bai"], x["pid"]))
    return ra, manh, yeu


def kiem_lich(c, tu, den):
    import soi_studio, tinh_hinh_dang_bai
    bo = tinh_hinh_dang_bai.acc_da_ban(c) | soi_studio.acc_beta(c)
    lich = {p: url for p,url in c.execute(
        "select s.profile_id,s.youtube_url from profile_schedules s join profiles p on s.profile_id=p.id "
        "join folders f on f.id=p.folder_id where s.enabled=1 and p.deleted_at is null and f.name='Acc đang nuôi'")
        if p not in bo}
    that = defaultdict(list)
    moc = dt.datetime.fromisoformat(tu).astimezone(dt.timezone.utc).isoformat()[:19]
    for p,k,l in c.execute("select profile_id,result,posted_at from post_history where posted_at>=? "
                            "and result in ('success','failed') order by posted_at desc,id desc",(moc,)):
        if p in lich:
            that[p].append((k,dt.datetime.fromisoformat(l).astimezone().date().isoformat()))
    loi = set()
    for p, ds in that.items():
        # Loi lap lien tiep hoac co ngay that bai khong co bai thanh cong.
        ok = {n for k,n in ds if k=="success"}
        hut = {n for k,n in ds if k=="failed" and n < den} - ok
        if (len(ds)>=2 and all(k=="failed" for k,n in ds[:2])) or len(hut)>=2:
            loi.add(p)
    return lich, loi


def lap(fl, kv, gan, tuoi, den, lich, loi, giu, cam):
    ngay = dt.date.fromisoformat(den)
    tu, giua = [(ngay-dt.timedelta(days=n)).isoformat() for n in (7,3)]
    dem, ds, van_hanh = Counter(), [], []
    for p,url in lich.items():
        if p in loi:
            van_hanh.append(p)
            continue
        a,b,z = [fl.get(n,{}).get(p) for n in (tu,giua,den)]
        kenh, moc = gan.get(p,("",None))
        duong = unquote(urlsplit(url or "").path).lower().split("/")
        if (not kenh or kenh.lower() not in duong or not moc or moc.date().isoformat() > tu
                or tuoi.get(p,-1)<7 or any(type(i)!=int or i<0 for i in (a,b,z))):
            dem["thieu"]+=1
            continue
        bai = sorted((v for v in kv.get(p,[]) if tu <= (v.get("ngay") or "") < den
                      and v.get("kenh")==kenh and type(v.get("play")) in (int,float) and v["play"]>=0),
                     key=lambda v:v["ngay"])
        if len(bai)<6 or len({v["ngay"] for v in bai})<4 or not (bai[0]["ngay"] < giua <= bai[-1]["ngay"]):
            dem["thieu"]+=1
            continue
        view = [v["play"] for v in bai]
        if not sum(view) or sum(v==0 for v in view)*2>=len(view):
            van_hanh.append(p)
            continue
        tieu_de = [v["yt_title"] for v in bai[-15:] if v.get("yt_title")]
        _,cd,ngach = cdl.chuan_hoa_nhan(tieu_de,bai[-1].get("chu_de") or "?")
        bao_ve = p in giu or max(a,z)>=100
        if bao_ve:
            dem["giu"]+=1
        if a>=100:
            continue
        ds.append(dict(pid=p,kenh=kenh,cd=cd,ngach=ngach,tuoi=tuoi[p],dau=a,fl=z,tang=z-a,cuoi=z-b,
                       bai=len(bai),xem=sum(view),view_tv=median(view),giu=bao_ve,
                       ro=ngach!="?" and len(tieu_de)>=4))
    bang = so_sanh(ds,cam)
    ra,manh,yeu = goi_y(ds,bang)
    nho = defaultdict(list)
    for x in ds:
        if x["ro"] and x["nen"] is not None:
            nho[x["cd"],x["ngach"]].append(x["tang"]-x["nen"])
    lech = {cd+"|"+ng:median(v) for (cd,ng),v in nho.items() if len(v)>=5}
    return dict(tu=tu,den=den,tong=len(lich),du=sum(not x["giu"] for x in ds),giu=dem["giu"],lech=lech,
                thieu=dem["thieu"],loi=len(van_hanh),loi_ids=sorted(van_hanh),ds=ra,manh=manh,yeu=yeu,
                ghi_chu="7 ngày, từ 6 bài trên 4 ngày, cùng nguồn. Tăng tối đa 4 và dưới 3 trong 3 ngày cuối. "
                "So theo tuổi, số bài và mức theo dõi ban đầu trên từng máy. Đích có ít nhất 8 nick, "
                "trung vị tăng cả hai giai đoạn. Lượt xem tính trên các bài trong kỳ.")


def doc(fl, kv, gan, tuoi, den, du):
    if not du or not den:
        return {"loi_doc":"Chờ quét đủ số người theo dõi hôm nay."}
    try:
        import db_app, tang_bai, dieu_tiet_bai, kho_kenh
        from tool_profile import bao_ve_kenh
        tu = (dt.date.fromisoformat(den)-dt.timedelta(days=7)).isoformat()
        with closing(db_app.ket_noi()) as c:
            lich,loi = kiem_lich(c,tu,den)
        giu = set(bao_ve_kenh.danh_sach()) | set(tang_bai.tn_dang_chay())
        tt = tang_bai.jl(dieu_tiet_bai.TT,{}) or {}
        loi.update(int(k) for k,v in tt.items() if k.isdecimal() and "141" in (v.get("ly_do") or ""))
        cam = {ten(k) for k in kho_kenh.doc_danh_gia_cd()["cam"]}
        return lap(fl,kv,gan,tuoi,den,lich,loi,giu,cam)
    except (Exception,SystemExit):
        logging.exception("Khong du du lieu ra soat tang truong")
        return {"loi_doc":"Chưa đọc được lịch hoặc số liệu tăng trưởng."}


def so_moi():
    """Tinh tai cho khi lap ke hoach. Khong phu thuoc viec co ai vua mo web."""
    import web_do as w, hieu_qua_kenh as h
    def tinh():
        import chat_luong_quet
        fl = w.fl_theo_ngay()
        den = dt.date.today()
        q = chat_luong_quet.so()["fl"]
        if not q["can"]:
            return {}
        if q["thieu"] or q["hong"] or q["doc"] < .95*q["can"]:
            den -= dt.timedelta(days=1)
        ngay = den.isoformat()
        if len(fl.get(ngay,{})) < .95*q["can"]:
            return {}
        gan = h.phan_cong()
        return doc(fl,h.loc(w.kho_video(),gan),gan,w._tuoi_nick(ngay),ngay,True)
    try:
        return w._nho_tam("luat-chu-de-"+dt.date.today().isoformat(),600,tinh)
    except (Exception,SystemExit):
        logging.exception("Thieu so, dung trong so da cau hinh")
        return {}


def uu_tien(ts, so):
    """Giu cam, nhom tat va mac dinh khi thieu mau. Khong ghi de cau hinh."""
    ra = dict(ts)
    tot = {x["cd"]:x for x in so.get("manh",[])}
    kem = {x["cd"] for x in so.get("yeu",[])}
    for k,v in ts.items():
        if float(v)<=0:
            continue
        cd = ten(k)
        if cd in kem:
            ra[k] = min(.85,float(v)*.6)
        elif cd in tot:
            x = tot[cd]
            san = 1.2 if x["mau"]>=15 and x["diem"]>=1 and x["tv"]>=4 else 0
            ra[k] = round(max(san,min(2.5,float(v)*1.25)),3)
    return ra


def thu_tu(k, so):
    """Do lech cua ngach tren TikTok truoc view YouTube. Khong bo nhom chua co mau."""
    ng = k.get("ngach_nho") or "?"
    cd = k.get("chu_de_lon") or ten(k.get("chu_de",""))
    lech = so.get("lech",{}).get(cd+"|"+ng,0)
    return (bool(k.get("chia_phan")), -lech, (k.get("sub") or 0)>=50_000,
            -(k.get("trung_vi_chung") or k.get("trung_vi") or 0))
