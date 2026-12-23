"""Xep cac bai dau trong cung kenh. Mac dinh chi tinh, --that moi ghi qua mcp."""
import argparse
import datetime as dt
import json
import os
import re
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]/"data"/"mo_bai"
BO = set("this that what which from with when more they your into here shorts short youtube viral video funny trending trend reels watch follow subscribe amazing wait part full shortsfeed like share cute best ever about just only have will challenge".split())
CU_THE = re.compile(r"\b(how|why|make|making|build|building|restore|repair|fix|fold|before|after|turns?|create|learn|draw|trick|step|steps|test|mistake|explained|tutorial|tips?|difference|versus|vs|transform|transformation|easy|secret|hidden|result|try|guess|solve|spot|choose|compare)\b",re.I)
LE = re.compile(r"\b(part|episode|ep|pt)\s*[.\-#:]?\s*0*([2-9]|[1-9]\d+)\b|wait for it|watch till|follow me|full video|subscribe",re.I)
BO.update("pls please don you his her she was has why all its don’t for and are the but they him one day from their his more your how that them did not mom our who said cute".split())


def chu(s):
    return re.sub(r"https?://\S+|[#@]\S+"," ",s or "").strip().lower()


def tu(s):
    return set(re.findall(r"[a-z]{3,}",chu(s)))-BO


def trung_y(a,b):
    # Loai hai tieu de gan nhu giong het nhau, ke ca khac duoi tu.
    def goc(s):
        return {t[:4] for t in tu(s)-{"oddly","very","really","most"}}
    x,y=goc(a),goc(b)
    return bool(x and y) and len(x&y)>=.8*len(x|y)


def tin_hieu(ds):
    # Dung bai da do cua chinh kenh, khong suy tu luot xem goc.
    dem=Counter()
    for v in ds:
        xem,fl=v.get("st_view"),v.get("st_follow_moi")
        if xem is None or fl is None or xem<1000 or not 0<=fl<=xem:
            continue
        for t in tu(v.get("yt_title")):
            dem[t] += 1 if fl>=3 and fl*1000>=xem else -1 if fl*2000<xem else 0
    return dem


def diem(tieu_de, cu=(), tin=None):
    # Mot bai tu dung duoc. Ba bai cung chu de nhung khac ket qua.
    vet=[tu(s) for s in cu if tu(s)]
    ds=[]
    for s in tieu_de:
        t=tu(s)
        if not t:
            ds.append(-5)
            continue
        lap=max((len(t&v)/len(t|v) for v in vet),default=0)
        d=min(4,len(t)) + 2*bool(CU_THE.search(chu(s))) - 5*bool(LE.search(chu(s)))
        if lap>=.75: d-=6
        elif lap>=.15: d+=1
        if tin:
            d+=max(-3,min(3,sum(tin.get(k,0) for k in t)))
        ds.append(d)
        vet.append(t)
    lap_chu=Counter(t for s in tieu_de for t in tu(s))
    return sum(ds)+min(4,sum(n for n in lap_chu.values() if n>=2))


def mau_kenh(k):
    a=k.get("mau") or []
    if not isinstance(a,list) or len(a)<3 or not all(isinstance(x,str) for x in a[:3]):
        return 0
    return diem(a[:3])


def chon(q,n,cu,tin):
    # id, video_id, title, published_at, view_count, sort_seq
    if not 1<=n<=3 or len(q)<max(6,n) or len({v[1] for v in q})!=len(q):
        return
    def tinh(a):
        return diem([v[2] for v in a[:n]],cu,tin)
    goc=tinh(q)
    def khoa(v):
        return (v[3] or "",v[0])
    khac=[]
    for ten,nguoc in (("newest",True),("oldest",False)):
        a=sorted(q,key=khoa,reverse=nguoc)[:n]
        if a[0][1]==q[0][1] or any(len(tu(v[2]))<2 or LE.search(chu(v[2])) for v in a): continue
        if n==1 and not (CU_THE.search(chu(a[0][2])) or any(tu(a[0][2]) & tu(s) for s in cu)):continue
        if n>1 and not any(tu(v[2])&tu(u[2]) for i,v in enumerate(a) for u in a[:i]):continue
        if any(v[4] and q[i][4] and v[4]*5<q[i][4] for i,v in enumerate(a)):continue
        if any(trung_y(v[2],u[2]) for i,v in enumerate(a) for u in a[:i]):continue
        d=tinh(a)
        if d>=3*n and d-goc>=max(3,n+1):
            khac.append((d,ten,[v[1] for v in a]))
    if khac:
        d,ten,ids=max(khac)
        return dict(che_do=ten,ids=ids,diem=d,cu=goc)


def hang(c,p):
    return c.execute("select id,video_id,title,published_at,view_count,sort_seq from channel_videos "
                     "where profile_id=? and auto=0 and status='pending' and source='youtube' "
                     "order by sort_seq,published_at,id",(p,)).fetchall()


def nen(c):
    import nhom_thu,soi_studio as ss
    from tinh_hinh_dang_bai import acc_da_ban
    cam=acc_da_ban(c)|ss.acc_beta(c)|nhom_thu.tn_dang_chay()
    ds=c.execute("select s.profile_id,s.youtube_url,s.time_slots from profile_schedules s "
                 "join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id "
                 "where s.enabled=1 and p.deleted_at is null and f.name='Acc đang nuôi' "
                 "and s.video_source='youtube' and s.content_type='short' and s.post_order='popular' "
                 "and lower(s.youtube_url) like '%/shorts' and not exists "
                 "(select 1 from channel_videos v where v.profile_id=s.profile_id and v.status='posting')")
    return {p:(url,json.loads(ts)) for p,url,ts in ds if p not in cam and ts and json.loads(ts)}


def luu(tep,d):
    tep.parent.mkdir(parents=True,exist_ok=True)
    tam=tep.with_suffix(".tmp")
    tam.write_text(json.dumps(d,ensure_ascii=False),encoding="utf8")
    os.replace(tam,tep)


def doc_so():
    return [json.loads(f.read_text(encoding="utf8")) for f in (GOC/"so").glob("*.json")]


def theo_doi(c,lich,kv):
    # Hay nham giua doi thu tu va da dang. Chi dem khi ma video khop lich su.
    ds=[]
    for x in doc_so():
        p=x["pid"]
        if p not in lich:continue
        url=c.execute("select youtube_url from profile_schedules where profile_id=? and enabled=1",(p,)).fetchone()
        if not url or url[0]!=x["url"]:continue
        luc=x.get("luc_xep") or x.get("luc")
        moc=dt.datetime.fromisoformat(luc).astimezone(dt.timezone.utc).isoformat()[:19]
        bai={r[0] for r in c.execute("select video_id from post_history where profile_id=? and "
             "posted_at>=? and result='success' and source='scheduler'",(p,moc))}&set(x["ids"])
        do=[v for v in kv.get(p,[]) if v.get("yt_id") in bai and not v.get("rieng_tu") and not v.get("da_xoa")]
        w=[v["view_48h"] for v in do if v.get("view_48h") is not None]
        st=[v for v in do if v.get("st_view") and v.get("st_follow_moi") is not None and 0<=v["st_follow_moi"]<=v["st_view"]]
        xem=sum(v["st_view"] for v in st)
        fl=sum(v["st_follow_moi"] for v in st)
        nen_cu=x.get("nen") or {}
        ty_le=1000*nen_cu["tang"]/nen_cu["xem"] if nen_cu.get("xem") else None
        ds.append(dict(pid=p,nhom=x["nhom"],tt=x["tt"],so=x["so"],dang=len(bai),do=len(w),truoc=ty_le,
                       dat=sum(v>=1000 for v in w),fl=fl if xem else None,xem=xem,stu=len(st)))
    return ds


def tinh_lai(x,url,sl):
    # Chi tinh lai mot lan voi cac video moi nhap, sau khi da xac nhan tra thu tu.
    return (x["tt"]=="khac_du_kien" and not x.get("tinh_lai")
            and x["url"]==url and sl==x["bat_dau"])


def ke_hoach(c):
    import db_app,dieu_hanh,web_do,hieu_qua_kenh as h,soi_studio as ss,khoa_viec
    lich=nen(c)
    luot=db_app.luot_dang_thanh_cong(c)
    kem={x["pid"]:x for x in dieu_hanh.doc()["dich"]["phan"]["kem"]}
    kv=h.loc(web_do.kho_video(),h.phan_cong())
    da={x["pid"]:x for x in doc_so()}
    moi=[]
    sau=[]
    for p,(url,ts) in lich.items():
        sl=len(luot.get(p,[]))
        if ss.sat_gio_dang(ts,25) or khoa_viec.ai_giu(nick=[p]):continue
        lai=p in da and tinh_lai(da[p],url,sl)
        if p in da and not lai:
            x=da[p]
            if x["url"]==url and x["tt"]=="da_xep" and sl>=x["bat_dau"]+x["so"]:
                sau.append(dict(x,che_do="popular",tra=True))
            continue
        if sl>=3 and p not in kem: continue
        q=hang(c,p)
        if not q:continue
        if lai and q[0][1]!=da[p]["dau"]:continue
        n=3-sl if sl<3 else 3
        bai=kv.get(p,[])
        cu=[v.get("yt_title") for v in sorted(bai,key=lambda x:x.get("ngay") or "")[-6:]]
        tin=tin_hieu(bai)
        for n in range(n,0,-1):
            loi=chon(q,n,cu,tin)
            if loi:break
        if not loi:continue
        if lai and loi["ids"]==da[p]["ids"]:continue
        da_dang={r[0] for r in c.execute("select video_id from post_history where profile_id=? and result='success'",(p,))}
        if da_dang.intersection(loi["ids"]):continue
        moi.append(dict(loi,pid=p,url=url,so=n,bat_dau=sl,nhom="dau" if sl<3 else "kem",
                        dau=q[0][1],nen=kem.get(p),tra=False,tinh_lai=lai))
    moi.sort(key=lambda x:(-(x["diem"]-x["cu"]),x["pid"]))
    # Xen ke hai nhom de nhom it nick van duoc xu ly.
    a=[x for x in moi if x["nhom"]=="dau"]
    b=[x for x in moi if x["nhom"]=="kem"]
    return sau+[g[i] for i in range(max(len(a),len(b))) for g in (a,b) if i<len(g)]


def lam(c,x):
    import db_app,khoa_viec,soi_studio as ss,nap_dung as nd
    from mcp import may
    from tool_profile import dieu_phoi as dp
    p=x["pid"]
    if dp._doc_nghi(dp.khoa_cua(p))>time.time():return
    tep=GOC/"so"/f"{p}.json"
    if tep.exists()!=bool(x["tra"] or x.get("tinh_lai")):return
    if tep.exists():
        cu=json.loads(tep.read_text(encoding="utf8"))
        if x["tra"]:
            if cu["tt"]!="da_xep" or cu["sau"]!=x["sau"]:return
        elif not tinh_lai(cu,x["url"],x["bat_dau"]):return
    lich=nen(c)
    if p not in lich or lich[p][0]!=x["url"] or ss.sat_gio_dang(lich[p][1],25):return
    a=nd.cau_hinh(p)
    q=hang(c,p)
    if not q or not a["enabled"] or a["youtubeUrl"]!=x["url"] or a["timeSlots"]!=lich[p][1] or a["postOrder"]!="popular":return
    if not x["tra"] and (q[0][1]!=x["dau"] or len(db_app.luot_dang_thanh_cong(c).get(p,[]))!=x["bat_dau"]):return
    if x["tra"]:
        dang={v[0] for v in c.execute("select video_id from post_history where profile_id=? and result='success'",(p,))}
        tiep=next((v for v in x["sau"] if v not in dang),None)
        if q[0][1]!=tiep:
            x["tt"]="da_doi";luu(tep,x);return
    sao=GOC/"sao"/f"{p}_{time.time_ns()}.json"
    luu(sao,dict(cfg=a,cho=q,so_cu=cu if tep.exists() else None))
    ban=json.loads(sao.read_text(encoding="utf8"))
    if ban["cfg"]!=a or ban["cho"]!=[list(v) for v in q]: raise ValueError("sao luu")
    def dat(che):
        may.json_tool("schedule_save",{"profile":p,**{k:a[k] for k in nd.NHAN if k in a},"postOrder":che})
        if nd.cau_hinh(p)!=dict(a,postOrder=che): raise ValueError("lech cau hinh")
    def goi(ten,tham_so,timeout):
        try:
            r=may.json_tool(ten,tham_so,timeout=timeout)
        except Exception as e:
            if dp.la_loi_407(str(e)):dp.bao_407(p)
            raise
        if dp.la_loi_407(str(r.get("error") or r.get("message") or "")):
            dp.bao_407(p)
            raise ValueError("nghi proxy")
        return r
    def nap():
        r=goi("schedule_import_channel",{"profile":p,"contentType":"short"},120)
        job=r.get("jobId") or r.get("id")
        if job:
            for _ in range(6):
                r=goi("get_job",{"jobId":job,"wait_seconds":25},45)
                if r.get("status") not in ("running","queued","pending"):break
            else:raise TimeoutError("chua ro")
        if r.get("error") or r.get("status") in ("failed","error"):raise ValueError("nap")
    if nd.cau_hinh(p)!=a or hang(c,p)!=q or ss.sat_gio_dang(a["timeSlots"],25):return
    if x["tra"]:x["luc_xep"]=x.get("luc_xep") or x["luc"]
    x.update(tt="dang_xep",luc=dt.datetime.now().isoformat(timespec="seconds"),sao=sao.name)
    luu(tep,x)
    try:
        if not x["tra"]:dat(x["che_do"])
        nap()
    finally:
        if not x["tra"]:
            sau=nd.cau_hinh(p)
            if sau.get("postOrder")==x["che_do"] and all(sau.get(k)==a.get(k) for k in nd.NHAN if k!="postOrder"):
                dat("popular")
    z=hang(c,p)
    if nd.cau_hinh(p)!=a or not {v[1] for v in q}<={v[1] for v in z}:raise ValueError("kiem lai hang")
    x["sau"]=[v[1] for v in z[:30]]
    if x["tra"]:
        x["tt"]="da_tra"
    elif x["sau"][:x["so"]]==x["ids"]:
        x["tt"]="da_xep"
        x["luc_xep"]=x["luc"]
    else:
        # Neu app vua nhap them video moi va sap khac du kien, tra thu tu thuong.
        if z[0][1]!=x["dau"]:
            nap()
            if nd.cau_hinh(p)!=a or not {v[1] for v in q}<={v[1] for v in hang(c,p)}:raise ValueError("tra thu tu")
        x["tt"]="khac_du_kien"
    luu(tep,x)
    print(p,x["tt"],flush=True)


def main():
    import db_app,khoa_viec,su_co_dang
    ap=argparse.ArgumentParser()
    ap.add_argument("--that",action="store_true")
    ap.add_argument("--so",type=int,default=4)
    ap.add_argument("--nick")
    a=ap.parse_args()
    chi=set(map(int,a.nick.split(","))) if a.nick else None
    bat_dau=time.monotonic()
    with closing(db_app.ket_noi()) as c:
        if su_co_dang.doc(c)["cho"]:
            print("Su co dang bai, cho luot sau");return
        ds=[x for x in ke_hoach(c) if chi is None or x["pid"] in chi]
        print("Cho",Counter((x["nhom"],x["tra"]) for x in ds),flush=True)
        for x in ds[:max(0,a.so)]:
            if time.monotonic()-bat_dau>270:break
            p=x["pid"]
            print("THU",p,x["nhom"],x["che_do"],x["cu"],x["diem"],flush=True)
            if not a.that:continue
            ten=f"mo-bai-{os.getpid()}"
            if not khoa_viec.giu(ten,"xep",nick=[p],gio=.5):continue
            try:
                lam(c,x)
            finally:khoa_viec.tha(ten)


if __name__=="__main__":
    main()
