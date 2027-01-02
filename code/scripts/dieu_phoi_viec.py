"""So ban giao noi bo tren tung may. Khong ghi app. May khac doc qua web chu.
python -X utf8 scripts/dieu_phoi_viec.py [xem | giao | tiep | cho | kiem | tra] [ma] --help
Lenh ghi mac dinh thu. Moi thay doi can dung phien ban, 1 chu viec, nguoi kiem khac.
"""
import argparse, datetime as dt, json, os, re, time
from pathlib import Path

DATA = Path(__file__).resolve().parents[1]/"data"
VAI = ("Vận hành","Tăng trưởng","Nội dung","Kỹ thuật","Điều phối")
TRANG = {"chuyen":"Đã bàn giao","giao":"Đang làm","tiep":"Đang làm","cho":"Chờ kiểm","kiem":"Đã kiểm","tra":"Làm lại"}


def doc(p, mac_dinh=None):
    if not p.exists(): return mac_dinh
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sua(so, a):
    ma, ai, buoc = a.ma, a.ai, a.buoc
    if not re.fullmatch("[a-zA-Z0-9_-]{2,72}",ma) or not ai.strip(): raise ValueError("Thiếu mã việc hoặc tên người làm")
    cu = so.get(ma,{})
    if a.ban != cu.get("ban",0): raise ValueError("Sổ đã đổi, đọc lại trước khi làm")
    if buoc=="giao":
        a.tep=",".join(sorted({x.strip().replace(chr(92),"/").casefold() for x in a.tep.split(",") if x.strip()}))
        if cu or not all((a.ten,a.vai,a.dat,a.han,a.tep)): raise ValueError("Cần việc mới, vai trò, hạn, phạm vi và điều kiện đạt")
        if dt.date.fromisoformat(a.han)<dt.date.today(): raise ValueError("Hạn đã qua")
        if any(set(v["tep"].lower().replace(chr(92),"/").split(",")) & set(a.tep.lower().replace(chr(92),"/").split(",")) and v["buoc"]!="kiem" for v in so.values()):
            raise ValueError("Phạm vi đang được giữ, tiếp tục việc cũ")
        cu=dict(ma=ma,chu=ai,vai=a.vai,ten=a.ten,dat=a.dat,han=a.han,tep=a.tep)
    elif not cu or cu["buoc"]=="kiem": raise ValueError("Không có việc đang mở")
    elif buoc=="chuyen":
        if cu["chu"]!=ai or not a.cho_ai.strip() or cu["buoc"]=="cho": raise ValueError("Cần đúng người giao và tên người nhận")
        cu={**cu,"chu":a.cho_ai.strip()}
    elif buoc in ("tra","kiem"):
        if cu["buoc"]!="cho" or ai.strip().casefold() in {e["ai"].strip().casefold() for e in cu["su_kien"] if e["buoc"]!="tra"}:
            raise ValueError("Cần người khác kiểm lại bản đã giao")
        if a.bang_chung.strip().casefold()==cu["bang_chung"].strip().casefold():
            raise ValueError("Cần bằng chứng độc lập")
    elif cu["chu"]!=ai or cu["buoc"]=="cho": raise ValueError("Sai người phụ trách hoặc đang chờ kiểm")
    if not a.tiep.strip() or not a.bang_chung.strip(): raise ValueError("Thiếu bằng chứng hoặc bước tiếp")
    if a.phi is not None and a.phi<0: raise ValueError("Chi phí không hợp lệ")
    su_kien=dict(ban=a.ban+1,ai=ai,buoc=buoc,tiep=a.tiep,bang_chung=a.bang_chung,
                 luc=dt.datetime.now().isoformat(timespec="seconds"),phi=a.phi)
    so[ma]={**cu,**su_kien,"su_kien":cu.get("su_kien",[])+[su_kien]}
    return so[ma]


def ghi(a):
    import msvcrt
    from ghi_ben import ghi_json
    p=DATA/"dieu_phoi/so.json"
    if not a.that: return sua(doc(p,{}),a)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.with_suffix(".lock").open("a+b") as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        try:
            so=doc(p,{})
            v=sua(so,a)
            ghi_json(str(p),so,30)
            if doc(p).get(a.ma)!=v: raise ValueError("Ghi chưa xác nhận")
            return v
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)


def kiem_task(v,d):
    # Khong suy tu viec bien mat trong danh sach loi. Lan chay phai SAU luc sua.
    for t in d.get("nhan_vien") or []:
        if "Task|"+str(t.get("ten"))!=v["khoa"]: continue
        try: luc=dt.datetime.fromisoformat(t["lan_cuoi"]).timestamp()
        except (ValueError,TypeError,KeyError): continue
        if v.get("moc_do") or luc<=v["xong"] or luc>time.time()+60: continue
        k=str(t.get("ket_qua"))
        if k=="OK" or k.startswith(("LỖI","dừng giữa chừng")):
            v.update(do_lai="ok" if k=="OK" else "loi",moc_do=t["lan_cuoi"])
        return


def bang(loc=str):
    import cho_duyet,so_thi_nghiem,mo_rong
    nay=dt.date.today(); hom=nay.isoformat()
    ds=[]; thieu=[]; thong_ke=[]; so={}
    def them(ma,ten,vai,tt,bc,tiep,han="",uu=3,dat="",chu="",ban=None):
        def gon(x): return loc(str(x or ""))[:320]
        ds.append(dict(ma=gon(ma),ten=gon(ten),vai=gon(vai),tt=tt,bc=gon(bc),tiep=gon(tiep),
                       han=gon(han),uu=uu,dat=gon(dat),chu=gon(chu),ban=ban))
    try:
        so=doc(DATA/"dieu_phoi/so.json",{})
        for x in so.values():
            tt=TRANG[x["buoc"]]
            them(x["ma"],x["ten"],x["vai"],tt,x["bang_chung"],x["tiep"],x["han"],
                 9 if tt=="Đã kiểm" else 1 if x["han"]<=hom or tt=="Làm lại" else 2,
                 x["dat"],x["chu"],x["ban"])
        tu=(nay-dt.timedelta(days=6)).isoformat()
        for vai in VAI:
            vs=[(v,e) for v in so.values() if v["vai"]==vai for e in v["su_kien"] if tu<=e["luc"][:10]<=hom]
            if not vs: continue
            thong_ke.append(dict(vai=vai,so=len({v["ma"] for v,e in vs}),dat=sum(e["buoc"]=="kiem" for v,e in vs),
                                 tra=sum(e["buoc"]=="tra" for v,e in vs),thieu=sum(e["phi"] is None for v,e in vs),
                                 phi=sum(e["phi"] or 0 for v,e in vs)))
    except Exception: thieu.append("bàn giao")
    try:
        viec=doc(DATA/"cho_duyet.json",{})
        q,t=cho_duyet.chia(viec)
        for ma,x in {**q,**t}.items():
            if cho_duyet.loai(x)=="quyet" and ma not in q: continue
            han=x.get("han") or ""
            if not han and ma in t and x.get("tu_ngay"):
                han=(dt.date.fromisoformat(x["tu_ngay"])+dt.timedelta(days=cho_duyet.NGAY_THEO_DOI)).isoformat()
            vai=x.get("phu_trach") or ("Kỹ thuật" if x.get("nc") else "Tăng trưởng" if ma.startswith(("thu_","goidau")) else "Vận hành")
            them(ma,x.get("viec"),vai,"Cần bạn" if ma in q else "Theo dõi",x.get("bang_chung") or ("Đề xuất · "+str(x.get("de_xuat") or "Chưa ghi")),
                 x.get("buoc_tiep") or ("Xem đề xuất trong Cần quyết" if ma in q else "Đọc lại nguồn và ghi kết quả khi đến hạn"),han,
                 1 if ma in q or (han and han<=hom) else 4,x.get("dieu_kien"))
    except Exception: thieu.append("duyệt")
    try:
        ls=doc(DATA/"tu_xu_ly/so.json",{}).get("viec",[])
        task=doc(DATA/"cong_ty/so_lieu.json",{})
        seen=set()
        for v in reversed(ls):
            if v["khoa"] in seen: continue
            seen.add(v["khoa"])
            if v["tt"]=="da_sua" and v["khoa"].startswith("Task|"): kiem_task(v,task)
            do=v.get("do_lai")
            tt={"da_sua":{"ok":"Đã kiểm","loi":"Tái diễn"}.get(do,"Chờ kiểm"),"can_ban":"Đã trình","chua_duoc":"Còn vướng","dang":"Đang làm"}[v["tt"]]
            if tt=="Đã trình": continue
            moc = dt.datetime.fromtimestamp(v["luc"]).strftime("%d/%m %H:%M")
            if tt=="Còn vướng" and time.time()-v["luc"]>86400: tt="Cần kiểm lại"
            them(v["ma"],v["ten"],"Vận hành",tt,("Lần đo "+str(v.get("moc_do") or moc)+" · " if do else moc+" · ")+str(v.get("ket") or v.get("ct") or ""),
                 "Theo dõi tái diễn" if tt=="Đã kiểm" else "Đối chiếu lần chạy mới với lỗi gốc",uu=9 if tt=="Đã kiểm" else 0 if tt=="Tái diễn" else 5 if tt=="Cần kiểm lại" else 2)
    except Exception: thieu.append("sự cố")
    try:
        tn,loi=so_thi_nghiem.doc()
        chay=[t for t in tn if not t["da_chot"]]
        if loi: thieu.append("nhóm thử")
        if len(chay)>2:
            them("tran","Vượt trần thử nghiệm","Tăng trưởng","Tạm ngưng mở",f"{len(chay)} đang chạy, trần 2","Chờ kết quả, không tự hủy nhóm đang chạy",uu=1)
        for t in chay:
            han=t["ngay_so"]
            them(t["ma"],t.get("ten_gon") or t["ten"],"Tăng trưởng","Đến hạn" if han and han<=hom else "Đang đo",
                 f'{len(t["T"])} nick thử · {len(t["C"])} đối chứng',"Đối chiếu hai nhóm và số bài thực sự áp dụng",han,1 if han and han<=hom else 4,
                 "Mỗi bên ≥15 nick, ≥30 bài, ≥80% đủ số. Thiếu thì chưa kết luận.")
    except Exception: thieu.append("thử nghiệm")
    try:
        if (DATA/"nang_cap/so.json").exists() or (DATA/"gemini_youtube").exists():
            hang=mo_rong.cho_phan_bien()
            if hang:
                them("phan_bien","Kết quả nghiên cứu chờ phản biện","Tăng trưởng","Chờ kiểm",f'{len(hang)} lượt · cũ nhất {hang[0].get("xong_luc","")[:10]}',
                     "Xét lượt cũ trước. Thiếu bằng chứng thì ghi chưa rõ.",uu=2)
            for x in doc(DATA/"nang_cap/so.json",{}).get("ds",[]):
                if x["tt"]!="ap" or not x.get("do_lai") or "nc_"+x["ma"] in so: continue
                han=(dt.date.fromtimestamp(x["ap_luc"])+dt.timedelta(days=1)).isoformat()
                them("nc_"+x["ma"],x["ten"],"Kỹ thuật","Chờ kiểm",x.get("thu_nghiem"),x["do_lai"],han,1 if han<=hom else 4)
    except Exception: thieu.append("nâng cấp và nghiên cứu")
    try:
        if (DATA/"ket_qua_tu_lam/do.json").exists():
            import ket_qua_tu_lam as k,video_tu_lam as v
            h=v.da_hen(v._so_dang(),time.time()); r=k.them_kq(h)
            them("noi_dung","Chất lượng mẫu video tự làm","Nội dung","Đang đo",f'{r["n"]} bài so được · {r["tre"]} thiếu mốc · {r["thieu"]} thiếu mức thường · {r["doi"]} chờ đo',
                 "So cùng tuổi bài. Ghi nguồn, quyền dùng và phiên bản kịch bản trước khi rút kinh nghiệm.",uu=3)
    except Exception: thieu.append("nội dung")
    ds.sort(key=lambda x:(x["uu"],x["han"] or "9999",x["ma"]))
    import cum
    return dict(may=cum.may_nay()["ma_may"],luc=dt.datetime.now().isoformat(timespec="minutes"),ds=ds,thieu=thieu,tuan=thong_ke)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("buoc",choices=["xem",*TRANG],nargs="?",default="xem")
    p.add_argument("ma",nargs="?",default="")
    for k in ("ai","cho-ai","ten","dat","han","tep","tiep","bang-chung"): p.add_argument("--"+k,default="")
    p.add_argument("--vai",choices=VAI);p.add_argument("--ban",type=int,default=0)
    p.add_argument("--phi",type=int);p.add_argument("--that",action="store_true")
    a=p.parse_args()
    if a.buoc=="xem":
        v=bang()
        if a.ma:
            v=doc(DATA/"dieu_phoi/so.json",{}).get(a.ma) or [x for x in v["ds"] if x["ma"]==a.ma]
    else: v=ghi(a)
    print(json.dumps(v,ensure_ascii=False,indent=1))

if __name__=="__main__": main()
