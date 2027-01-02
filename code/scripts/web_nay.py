"""TRANG HOM NAY GON (25/12, nguoi dung: "hom nay nhieu cai khong can thiet phai xuat hien dau" + hay xem video nhieu view nhat, nick tang fl nhieu nhat).
/app = so chinh + tinh hinh + bieu do 14 ngay + 2 bang top; /nick (nick + video theo nhom) cung lay so o day. May chay ra sao: /chi-tiet (web_may.py).
25/12 10h (nguoi dung "cu the nao y, kho chiu"): ban dau dien thoai tu goi 8 yeu cau roi ve lai ca trang → 7 giay toan dau "–", noi dung tut xuong.
Nay MAY CHU gop san so cac may (nho + dia), nhet thang vao trang → mo la du so; sau do moi o tu cap nhat rieng, khong chen gi len dau.
/app/api/nay: so cua MAY NAY · /app/api/hom-nay: so da gop cua ca cum. CHI DOC, 0 luot AI."""
from __future__ import annotations

import datetime as dt
import heapq
import json
import os
import threading
import time
from contextlib import closing

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(DA, "data", "web_nho", "hom_nay.json")
SO, MOI, DS, DS_VD = 10, 45, 40, 30   # MOI: so cu hon ngan nay giay thi tinh lai o nen
_nho = {}; _khoa = threading.Lock()


def _nick() -> dict:
    """{pid: @} nick con dung, chua ban."""
    import db_app
    from web_nick import AT, _da_ban
    with closing(db_app.ket_noi()) as c:
        return {p: at or "" for p, at, tm in c.execute(f"select p.id, {AT}, f.name from profiles p left join folders f on f.id=p.folder_id where p.deleted_at is null")
                if not _da_ban(tm)}


def tang_fl(fl: dict, nick: dict, so_ngay: int, so: int = SO) -> list[dict]:
    """Nick tang nhieu nhat giua lan quet cuoi va dung `so_ngay` ngay truoc. Nick thieu 1 trong 2 moc → khong xep, khong doan."""
    if not fl: return []
    cuoi = max(fl); truoc = (dt.date.fromisoformat(cuoi) - dt.timedelta(days=so_ngay)).isoformat()
    a, b = fl.get(truoc) or {}, fl[cuoi]
    ds = heapq.nlargest(so, ((v - a[p], p) for p, v in b.items() if p in a and p in nick and v > a[p]))
    return [{"pid": p, "at": nick[p], "tang": t, "fl": b[p]} for t, p in ds]


def dem_len(fl: dict, nick: dict, so_bai: dict) -> tuple[dict, dict]:
    """26/12 (nguoi dung: "tổng nick và nick lên nick không lên fl"): ({ky: {tong, len, khong, giam, chua}}, {kl1, kl7: nick khong len, dang nhieu truoc}).
    Thieu 1 trong 2 moc quet → "chua do duoc", khong tinh la khong len."""
    if not fl: return {}, {}
    cuoi = max(fl); b = fl[cuoi]; dem, ds = {}, {}
    for ky in (1, 7):
        a = fl.get((dt.date.fromisoformat(cuoi) - dt.timedelta(days=ky)).isoformat()) or {}
        do = {p: b[p] - a[p] for p in nick if p in a and p in b}; khong = [p for p, t in do.items() if t <= 0]
        dem[str(ky)] = {"tong": len(nick), "len": len(do) - len(khong), "khong": len(khong), "giam": sum(t < 0 for t in do.values()), "chua": len(nick) - len(do)}
        ds[f"kl{ky}"] = [{"pid": p, "at": nick[p], "fl": b[p], "tang": do[p], "bai": so_bai.get(p, 0), "ghi": f"đã đăng {so_bai.get(p, 0)} bài"}
                         for p in sorted(khong, key=lambda p: -so_bai.get(p, 0))[:DS]]
    return dem, ds


KIEU_BETA = {"ngan": "còn đăng bài dưới 1 phút", "dai": "đăng bài trên 1 phút", "tat": "tắt lịch tự động"}


def xep_buff(fl: dict, nick: dict, buff, so_bai: dict, can: dict, kieu: dict | None = None) -> list[dict]:
    """26/12: nick buff (follow mua) dung rieng 1 nhom, khong lan vao top / tong. Co loi dang thi ghi loi, khong thi ghi do dai bai (30/12, kieu tu canh_beta.tom)."""
    def ghi(p): return can.get(p) or KIEU_BETA.get((kieu or {}).get(str(p))) or f"đã đăng {so_bai.get(p, 0)} bài"
    if not fl: return [{"pid": p, "at": nick[p], "fl": None, "tang": None, "ghi": ghi(p)} for p in sorted(buff) if p in nick]
    cuoi = max(fl); b = fl[cuoi]
    return [{"pid": p, "at": nick[p], "fl": b.get(p), "tang": None, "ghi": ghi(p)}
            for p in sorted((p for p in buff if p in nick), key=lambda p: (-(b.get(p) or 0), p))]


def _dang_bai() -> tuple[set, dict, dict]:
    """(nick bat lich, {pid: so bai da len}, {pid: ly do can xu ly}) tu DB app."""
    import db_app, web_tong_quan as wt
    with closing(db_app.ket_noi()) as c:
        bat = {p for p, in c.execute("select profile_id from profile_schedules where enabled=1")}
        cho = {p for p, in c.execute("select distinct profile_id from channel_videos where status='pending'")}
        so_bai = dict(c.execute("select profile_id, count(*) from post_history where result='success' group by profile_id"))
        moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=4)).strftime("%Y-%m-%dT%H:%M")
        lien, xong = {}, set()
        for p, kq, loi in c.execute("select profile_id, result, error from post_history where posted_at>=? order by posted_at desc", (moc,)):
            if p in xong: continue
            if kq == "success": xong.add(p); continue
            x = lien.setdefault(p, [0, loi]); x[0] += 1
    can = {p: f"{n} bài gần nhất đều lỗi: {wt.gom_loi([(loi or '', 1)])[0][0].partition(' (')[0]}" for p, (n, loi) in lien.items() if n >= 3 and p in bat}
    can.update({p: "Hết video chờ đăng" for p in bat - cho if p not in can})
    return bat, so_bai, can


def xep_nick(fl: dict, nick: dict, bat: set, so_bai: dict, can: dict) -> tuple[dict, dict]:
    """(danh sach tung nhom, so nick tung nhom) cho trang Nick. Danh sach cat o DS nick, so dem la du."""
    if not fl: return {}, {}
    cuoi = max(fl); b = fl[cuoi]; t7 = fl.get((dt.date.fromisoformat(cuoi) - dt.timedelta(days=7)).isoformat()) or {}
    def d(p, **k): return {"pid": p, "at": nick[p], "fl": b.get(p), "tang": b[p] - t7[p] if p in b and p in t7 else None, **k}
    co = [p for p in b if p in nick]
    nhom = {"nhieu": sorted((p for p in co if b[p] > 0), key=lambda p: -b[p]), "sap": sorted((p for p in co if 300 <= b[p] < 1000), key=lambda p: -b[p]),
            "dung": sorted((p for p in co if p in bat and p in t7 and b[p] <= t7[p] and so_bai.get(p, 0) >= 15), key=lambda p: -so_bai[p]),
            "can": sorted((p for p in can if p in nick), key=lambda p: -(b.get(p) or 0))}
    ra = {k: [d(p) for p in v[:DS]] for k, v in nhom.items()}
    for x in ra["dung"]: x.update(bai=so_bai[x["pid"]], ghi=f"đã đăng {so_bai[x['pid']]} bài")
    for x in ra["can"]: x["ghi"] = can[x["pid"]]
    return ra, {k: len(v) for k, v in nhom.items()}


def _phu() -> dict:
    """Bieu do 14 ngay, nick moi dang nhap toi dau, thi nghiem dang chay. Loi 1 phan thi bo trong phan do."""
    import web_app, web_do as w
    ra = {}
    try: ra["ngay14"] = [[x["ngay"], x.get("tang_fl_1n"), x.get("view_tang"), x.get("ok24")] for x in web_app.chuoi_do(14)]
    except Exception: pass
    try:
        lo = w.lo_nick()["ds"]; a = sum(x["dang_nhap"] for x in lo)
        ra["vao"] = [a, sum(x["nick"] - x["trong"] for x in lo)]
    except Exception: pass
    try: ra["tn"] = [[x["ma"], x["ten_gon"], x["ngay_so"]] for x in w.thi_nghiem()["ds"] if not x.get("da_chot")]
    except Exception: pass
    try:
        import thi_dua; ra["td"] = thi_dua.tom()   # 29/12: ti so hai may, kem luon giu san so cho trang /thi-dua
    except (Exception, SystemExit): pass
    return ra


def _tinh() -> dict:
    import nick_buff, view_ngay, web_do as w, web_loc_nick
    from web_nick import _chu_de
    moi_nick, buff, fl, kv = _nick(), nick_buff.ds(), w.fl_theo_ngay(), w.kho_video(); nick = nick_buff.bo(moi_nick, buff)
    ngach = {}
    def nh(p):
        if p not in ngach:
            lon, nho = _chu_de(sorted(kv.get(p, []), key=lambda x: x["tao"])); ngach[p] = nho or lon or ""
        return ngach[p]
    f1, f7 = tang_fl(fl, nick, 1, DS), tang_fl(fl, nick, 7, DS)
    bat, so_bai, can = set(), {}, {}
    try:
        bat, so_bai, can = _dang_bai(); ds, dem = xep_nick(fl, nick, bat, so_bai, can)
    except Exception as loi: ds, dem = {}, {}; print('web_nay dem nick:', type(loi).__name__, loi)   # thieu khoa can/dung → web ghi "chưa kiểm", khong ve 0
    dem_fl, kl = dem_len(fl, nick, so_bai); ds.update(kl)
    try:
        import canh_beta; beta = canh_beta.tom() or {}   # 30/12: tinh hinh nick beta ngay trang Hom nay
    except Exception: beta = {}
    ds["buff"] = xep_buff(w.fl_theo_ngay(ca_buff=True), moi_nick, buff, so_bai, can, beta.pop("kieu", None)); dem["buff"] = len(ds["buff"])
    vt = view_ngay.doc(); cuoi = vt.get(max(vt)) if vt else {}; xem = cuoi.get("theo_nick") or {}
    for x in f1 + f7 + [x for l in ds.values() for x in l]: x.update(cd=nh(x["pid"]), xem=xem.get(str(x["pid"]), 0) if xem else None)
    def bai(p, ma, xem, tao, chu, tang=None):
        return {"pid": p, "at": nick[p], "ma": str(ma), "xem": xem, "tao": tao, "chu": (chu or "")[:80], "tang": tang}
    hop = [x for p, l in kv.items() if p in nick for x in l if not x.get("da_xoa") and not x.get("rieng_tu")]
    def top(l): return [bai(x["pid"], x["aweme"], x["play"], x["ngay"], x.get("yt_title")) for x in heapq.nlargest(DS_VD, l, key=lambda x: x.get("play") or 0)]
    tu3 = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    theo = {str(x["aweme"]): x for x in hop}
    no = []
    for p, ma, tang, xem, tao, chu in cuoi.get("top") or []:
        if p in nick and str(ma) in theo: no.append(bai(p, ma, xem, dt.date.fromtimestamp(tao or 0).isoformat(), theo[str(ma)].get("yt_title") or chu, tang))
    return {"ngay_fl": max(fl) if fl else None, "fl1": f1, "fl7": f7, **ds, "dem": dem, "dem_fl": dem_fl, "ngay_xem": max(vt) if vt else None, "xem_tang": cuoi.get("tang"), "gio": cuoi.get("gio"),
            "no": no[:DS_VD], "tong": top(hop), "moi": top([x for x in hop if x["ngay"] >= tu3]), "loc": web_loc_nick.bang(fl, nick, kv), "beta": beta, **_phu()}


def du_lieu() -> dict:
    """Xep hang may nay. Giu 5 phut: nguon chi doi khi co lan quet moi."""
    with _khoa:
        x = _nho.get("nay")
        if x and time.time() - x[0] < 300: return x[1]
        d = _tinh(); _nho["nay"] = (time.time(), d)
        return d


def rut_gon(live: dict) -> dict:
    """Chi giu so trang Hom nay can, tu /app/api/live. Quet do dang → bo so follow, khong hien tong gia."""
    q, k = (live.get("quet") or {}).get("fl") or {}, live.get("moc_1k") or {}
    dh = live.get("dieu_hanh") or {}; dich, sc = dh.get("dich") or {}, dh.get("su_co") or {}
    if q.get("co_tep") and q.get("can") and q.get("doc", 0) < .95 * q["can"]: k = {}
    b = k.get("bien_dong") or {}; n = sc.get("ngan") or {}
    n = n if (n.get("tong") or 0) >= 10 else sc.get("gan") or n   # mau 30 phut qua nho → xem 60 phut
    dn = live.get("dang_nay") or {}
    return {"ngay_quet": k.get("ngay_quet"), "fl": b.get("rong"), "len": b.get("tang"), "k1": k["tren"] + k["dung"] if k else None,
            "k10": dich.get("dat") if dich.get("doc") else None,
            "nhip": {a: dich.get(a) for a in ("doc", "bat", "ngay", "thu")},
            "goi_dau": dich.get("goi_dau"),
            "thieu_bai": (dh.get("bu") or {}).get("thieu"),
            "ok": dn.get("ok"), "loi": dn.get("loi"), "gan_ok": n.get("ok"), "gan": n.get("tong"), "cho": sc.get("cho"), "loi_top": (dh.get("top") or [None])[0],
            "quyet": sum(isinstance(v, dict) and v.get("loai") == "quyet" for v in (live.get("cho_duyet") or {}).values())}


def may_nay() -> dict:
    import cum, nhat_ky_song, web_app
    try:
        import gpt_chu_dong
        hq = gpt_chu_dong.hieu_qua()
    except Exception: hq = {}
    return {"ma": cum.may_nay()["ma_may"], "luc": time.time(), **(r := rut_gon(web_app.live())), **(d := bai_hom_nay(du_lieu(), r["ok"])), "fl": fl_hom_nay(r, d), "nk": nhat_ky_song.du_lieu(), "hq": hq}


def fl_hom_nay(r: dict, d: dict):
    """31/12: so dau trang = cot cung ngay cua bieu do (da quy ve 24 gio). Chua co cot do → so vua quet."""
    cot = {x[0]: x[1] for x in d.get("ngay14") or []}.get(r["ngay_quet"])
    return r["fl"] if r["fl"] is None or cot is None else cot


def bai_hom_nay(d: dict, ok) -> dict:
    """30/12: cot hom nay cua bieu do = so bai tu 0 gio, nhu dong Dang bai (chi_so ghi 24 gio gan nhat → 1.704 canh 1.261)."""
    nay = f"{dt.date.today()}"
    return {**d, "ngay14": [[*x[:3], ok] if x[0] == nay else x for x in d["ngay14"]]} if d.get("ngay14") else d


def _hoi(m: dict) -> dict | None:
    try:
        from duong_noi import lay
        d = json.loads(lay(m["dia_chi"], "/app/api/nay", 15)[0])
        if "ma" not in d or "nhip" not in d:   # may kia chua nhan ban moi → lay so tu /live
            try:
                v = json.loads(lay(m["dia_chi"], "/app/api/live", 15)[0])
                if (v.get("may") or {}).get("ma_may") != m["ma"]: return None
                d = {"ma": m["ma"], **rut_gon(v), **d}
            except Exception:
                if "ma" not in d: return None
        return {**d, "luc": time.time()} if d["ma"] == m["ma"] else None
    except Exception: return None


_dang = threading.Lock()


def lam_moi() -> None:
    """Tinh may nay + hoi may kia, ghi nho + dia. May kia khong tra loi → GIU so cu kem gio cu, trang se noi ro."""
    if not _dang.acquire(blocking=False): return
    try:
        import cum
        from concurrent.futures import ThreadPoolExecutor
        kia = [m for m in cum.ds_may() if m.get("dia_chi")]
        with ThreadPoolExecutor(4) as x:
            ds = [x.submit(may_nay)] + [x.submit(_hoi, m) for m in kia]
            for t in ds:
                try: d = t.result()
                except (Exception, SystemExit): d = None
                if d:
                    with _khoa: _nho.setdefault("gop", _doc_dia())[d["ma"]] = d
        with _khoa: chu = json.dumps(_nho.get("gop") or {}, ensure_ascii=False)
        try:
            os.makedirs(os.path.dirname(TEP), exist_ok=True)
            with open(TEP + ".tam", "w", encoding="utf-8") as f: f.write(chu)
            os.replace(TEP + ".tam", TEP)
        except OSError: pass
    finally:
        _nho["xong"] = time.time(); _dang.release()


def _doc_dia() -> dict:
    try:
        with open(TEP, encoding="utf-8") as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}


def phan(ten: str = "") -> dict:
    """So cho 1 trang: "nick" = du; "" (Hom nay) = chi 10 dong dau moi bang → trang nhe; "loc" = bang moi nick, chi tai khi mo tab Loc nick."""
    d = gop()
    if ten == "loc": return {**d, "may": {ma: {k: m[k] for k in ("ma", "luc", "loc") if k in m} for ma, m in d["may"].items()}}
    if ten != "nick":
        import cum, muc_10k
        k = muc_10k.chia_viec(d["may"], {m["ma"] for m in cum.ds_may(ca_may_nay=True)}, dt.date.today(), time.time())
        if ten == "goi": return {"goi_dau":k, "dang":d["dang"]}
        d = {**d, "goi_dau":k}
    d = {**d, "may": {ma: {k: v for k, v in m.items() if k not in ("loc", "uu_tien", "goi_dau")} for ma, m in d["may"].items()}}
    if ten == "nick": return d
    return {**d, "may": {ma: {k: v[:SO] if k in ("fl1", "fl7", "no", "tong") else v for k, v in m.items() if k not in ("nhieu", "sap", "dung", "can", "moi", "kl1", "kl7", "buff")} for ma, m in d["may"].items()}}


def gop() -> dict:
    """{"may": {ma: so}, "dang": con dang tinh so moi?}. Tra NGAY so dang co; cu thi tinh lai o nen."""
    with _khoa: d = dict(_nho.setdefault("gop", _doc_dia()))
    if time.time() - _nho.get("xong", 0) > MOI and not _dang.locked(): threading.Thread(target=lam_moi, daemon=True).start(); return {"may": d, "dang": True}
    return {"may": d, "dang": _dang.locked()}


# ---------- giao dien: 3 trang (Hom nay / Nick / Video) dung chung JS_CH ----------
JS_CH = r"""
const f=n=>n==null?'…':Number(n).toLocaleString('vi-VN'),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const gon=n=>n==null?'…':n>=1e6?(n/1e6).toLocaleString('vi-VN',{maximumFractionDigits:1})+' tr':n>=1e4?f(Math.round(n/1e3))+'k':f(n),cong=n=>n==null?'…':(n>0?'+':'')+(n>=1e6?gon(n):f(n)),ngv=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'';
const homNay=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date()),gio=t=>new Date(t*1000).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'});
let D={...BAN_DAU.may},chon={fl:'fl1',vd:'no',bd:'1',bm:'',may:'',loai:'nick',nk:'fl1',ky:'1',vx:'no'},mo={};
const HOP={fl:['fl1','fl7'],vd:['no','tong'],bd:['1','2','3'],loai:['nick','video','loc'],nk:['fl1','fl7','kl1','kl7','sap','nhieu','dung','can','buff'],ky:['1','7'],vx:['no','moi','tong']};
const MA=DS_MAY.map(m=>m.ma),ds=()=>MA.map(m=>D[m]);
try{const c=JSON.parse(localStorage.getItem('chonNay')||'{}');Object.keys(HOP).forEach(k=>{if(HOP[k].includes(c[k]))chon[k]=c[k]});['may','bm'].forEach(k=>{if(MA.includes(c[k]))chon[k]=c[k]})}catch(x){}
// 2 may thay nhau tra trang, so lech nhau vai phut → giu ban moi nhat da thay, so khong nhay lui
const nhoSo=()=>{try{const K='v1|nay|'+PHAN,c=JSON.parse(localStorage.getItem(K)||'{}'),nay=Date.now()/1000+90;MA.forEach(m=>{const x=c[m];if(x?.luc<nay&&x.ma===m&&(!D[m]||x.luc>D[m].luc))D[m]=x});localStorage.setItem(K,JSON.stringify(D))}catch(x){}};nhoSo();
const tong=k=>{const c=MA.filter(m=>Number.isFinite(D[m]?.[k]));return{v:c.length?c.reduce((a,m)=>a+D[m][k],0):null,rieng:c.length&&c.length<MA.length?' (chỉ '+c.join(', ')+')':''}};
const gopTop=(k,s,n=10,may='')=>MA.filter(m=>!may||m===may).flatMap(m=>(D[m]?.[k]||[]).map(x=>({...x,may:m}))).sort((a,b)=>(b[s]??-1)-(a[s]??-1)).slice(0,n);
const nut=(nhom,l,lop='')=>`<div class="chon ${lop}">${l.map(([k,t])=>`<button data-n="${nhom}" data-k="${k}" aria-pressed="${chon[nhom]===k}">${t}</button>`).join('')}</div>`;
const rong='<div class="nho rong">Chưa có số.</div>';
const hNick=(x,i,phai,ghi)=>`<a class="hang" href="/nick?may=${x.may}&id=${x.pid}"><i>${i+1}</i><span class="g"><b>${x.at?'@'+e(x.at):'#'+x.pid}</b><small>${x.may} #${x.pid}${x.cd?' · '+e(x.cd):''}</small>${x.xem?`<small>+${gon(x.xem)} lượt xem trong ngày</small>`:''}${ghi?`<small class="canh">${e(ghi)}</small>`:''}</span><span class="p">${phai}</span></a>`;
const hVid=(x,i,no)=>`<a class="hang" ${x.at?`href="https://www.tiktok.com/@${encodeURIComponent(x.at)}/video/${e(x.ma)}" target="_blank" rel="noopener"`:''}><i>${i+1}</i><span class="g"><b>${e((x.chu||'').replace(/#\S+/g,'').trim()||'Không rõ tiêu đề')}</b><small>${x.may} #${x.pid}${x.at?' · @'+e(x.at):''}</small></span><span class="p"><b>${gon(x.xem)}</b><small class="${no?'len':''}">${no?'+'+gon(x.tang):ngv(x.tao)}</small></span></a>`;
// bieu do cot 14 ngay, cong cac may. Ngay thieu 1 may (may do truoc do da co so) → cot nhat, khong gia vo la tong.
let cotChon=null;
function cot(vt,may=''){const LM=MA.filter(m=>!may||m===may),n=new Map();MA.forEach(m=>(D[m]?.ngay14||[]).forEach(r=>{if(!n.has(r[0]))n.set(r[0],{});if(r[vt]!=null)n.get(r[0])[m]=r[vt]}));
 const N=[...n.keys()].sort().slice(-14),dau={};LM.forEach(m=>dau[m]=N.find(d=>n.get(d)[m]!=null));
 return N.map(d=>{const v=n.get(d),k=LM.filter(m=>v[m]!=null);return{d,rieng:v,v:k.length?k.reduce((a,m)=>a+v[m],0):null,thieu:LM.filter(m=>!D[m]?.ngay14||dau[m]&&d>=dau[m]&&v[m]==null)}})}
function bieuDo(vt,ten,may=''){const so=v=>v==null?'chưa có số':cong(v).replace(/^\+/,vt===3?'':'+'),c=cot(vt,may),mx=Math.max(1,...c.map(x=>x.v||0)),W=336,H=112,b=W/Math.max(c.length,1),i=cotChon!=null&&c[cotChon]?cotChon:c.length-1,x=c[i];
 if(!c.some(x=>x.v))return rong;
 return `<div class="docso"><b>${x.v==null?'Không đo được':so(x.v)}</b> ${ten}${may?' '+may:''} · ${x.d===homNay()?'hôm nay':'ngày '+ngv(x.d)}${x.thieu.length?' · thiếu '+x.thieu.join(', '):''}${!may&&MA.length>1?`<div class="tach">${MA.map(m=>`<span>${m} <b>${so(x.rieng[m])}</b></span>`).join('')}</div>`:''}</div>
 <svg viewBox="0 0 ${W} ${H+16}" role="img" aria-label="${ten} ${c.length} ngày gần nhất">${c.map((y,k)=>{const h=y.v?Math.max(3,y.v/mx*H):0;return `<g data-cot="${k}"><rect x="${k*b}" y="0" width="${b}" height="${H+16}" fill="transparent"/><rect x="${k*b+2}" y="${H-h}" width="${b-4}" height="${h}" rx="4" fill="${k===i?'#0b6b5c':'#8ccabd'}" opacity="${y.thieu.length?.45:1}"/>${k%3===(c.length-1)%3?`<text x="${k===c.length-1?W-1:k*b+b/2}" y="${H+13}" text-anchor="${k===c.length-1?'end':'middle'}" font-size="11" fill="#64748b">${ngv(y.d)}</text>`:''}</g>`}).join('')}</svg>`}
document.addEventListener('click',ev=>{const g=ev.target.closest('[data-cot]');if(g){cotChon=+g.dataset.cot;return veNay()}
 const b=ev.target.closest('.chon button,.them');if(!b)return;
 if(b.dataset.mo)mo[b.dataset.mo]=!mo[b.dataset.mo];else{if(b.dataset.n!=='bd')mo={};chon[b.dataset.n]=b.dataset.k;try{localStorage.setItem('chonNay',JSON.stringify(chon))}catch(x){}}veNay()});
function demQuyet(){const q=ds().reduce((a,d)=>a+(d?.quyet||0),0),b=document.getElementById('so-quyet');if(b){b.hidden=!q;b.textContent=q}return q}
let ban=0,hen=0,dem=0;
function tai(){clearTimeout(hen);if(ban||document.visibilityState==='hidden')return;ban=1;let nhanh=false;
 fetch('/app/api/hom-nay?phan='+PHAN,{cache:'no-store',redirect:'manual'}).then(r=>{if(!r.ok)throw r.status;return r.json()}).then(r=>{
  BAN_DAU.goi_dau=r.goi_dau;
  Object.entries(r.may||{}).forEach(([m,d])=>{if(!D[m]||d.luc>D[m].luc)D[m]=d});nhanh=r.dang&&++dem<6;if(!r.dang)dem=0;nhoSo();veNay()}).catch(()=>{})
 .finally(()=>{ban=0;hen=setTimeout(tai,nhanh?3000:60000)})}
"""
JS_CHAY = "\nveNay();tai();document.addEventListener('visibilitychange',tai);\n"

JS = JS_CH + r"""
const soVoi=vt=>{const c=cot(vt),a=c[c.length-1],b=c[c.length-2];if(!a||!b||!a.v||!b.v||a.thieu.length||b.thieu.length||a.d!==homNay())return '';const p=Math.round(100*(a.v/b.v-1));return Math.abs(p)<1?'<em>bằng hôm qua</em>':`<em${p<0?' class="giam"':''}>${p>0?'▲':'▼'} ${f(Math.abs(p))}% so với hôm qua</em>`};
let lopGoi='',viecGoi='',soGoi=10;
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-goi]');if(!b)return;
 if(b.dataset.goi==='them')soGoi+=20;
 else{soGoi=10;if(b.dataset.goi==='lop')lopGoi=b.dataset.v;else viecGoi=b.dataset.v}
 veNay()
});
function chamLai(k){
 return k&&k.ngay===homNay()&&!k.cho?(k.ds||[]).filter(x=>x[2]===3&&x[6]>0&&x[5]!=null&&x[5]<x[6]).sort((a,b)=>(b[6]-b[5])-(a[6]-a[5])):[]}
function uuTien(){
 const l=[],q=ds().reduce((a,d)=>a+(d?.quyet||0),0),cham=chamLai(BAN_DAU.goi_dau),toi=typeof ADMIN!=='undefined'&&ADMIN;
 const them=(t,u)=>l.push(`<a class="hang" href="${u}"><i>${l.length+1}</i><span class="g">${e(t)}</span><span>→</span></a>`);
 const mat=MA.filter(m=>!D[m]||Date.now()/1000-D[m].luc>1500),doLoi=MA.filter(m=>{const d=D[m];return d&&!mat.includes(m)&&(d.cho||(d.gan&&d.gan_ok<=.7*d.gan))});
 if(mat.length)them('Kiểm tra kết nối '+mat.join(', '),'/chi-tiet');
 if(doLoi.length)them('Kiểm tra lỗi đăng trên '+doLoi.join(', '),'/chi-tiet');
 if(q)them(f(q)+' việc cần quyết','/can-quyet');
 const thu=ds().filter(x=>x?.nhip?.thu?.trung>0||x?.nhip?.thu?.so>2);
 if(thu.length)them('Rà nhóm thử trùng hoặc vượt trần trên '+thu.map(x=>x.ma).join(', '),'/nghien-cuu?muc=tn');
 if(cham.length)them('Xem '+f(cham.length)+' nick gần 10.000 đang chậm lại','#cham-lai');
 return l.length||toi?`<section class="the"><div style="display:flex;justify-content:space-between;align-items:center"><b>Ưu tiên hôm nay</b>${toi?'<a style="padding:12px 0;color:#0b6b5c;text-decoration:none;font-weight:600" href="/can-quyet?muc=viec">Công việc →</a>':''}</div>${l.slice(0,3).join('')||'<div class="nho">Theo dõi các mốc tăng trưởng bên dưới.</div>'}</section>`:''}
function goiDau(){
 const k=BAN_DAU.goi_dau;
 if(!k||k.cho||k.ngay!==homNay())return `<div class="nho">${e(k?.cho||'Chờ số quét hôm nay')}</div>`;
 const l=k.ds.filter(x=>lopGoi===''||String(x[2])===lopGoi),ds=l.filter(x=>!viecGoi||x[7]===viecGoi);
 const btn=(a,b,chu,on)=>`<button class="nut phu" style="min-height:44px;${on?'background:#0b6b5c;color:white':''}" aria-pressed="${on}" data-goi="${a}" data-v="${e(b)}">${e(chu)}</button>`;
 const nut=(a,o,chon,dem)=>`<div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0">${btn(a,'','Tất cả',!chon)}${Object.entries(o).map(([i,t])=>btn(a,i,t+' · '+f(dem(i)),i===chon)).join('')}</div>`;
 const cham=chamLai(k);
 return `<h3>Qua mốc trong 7 ngày</h3>
 ${k.thieu.length?`<p class="canh">Chưa tính ${e(k.thieu.join(', '))}</p>`:''}
 <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">${k.qua.map((x,i)=>`<div><b>${['100','1.000','5.000','10.000'][i]} · ${f(x.so)} nick</b><div class="nho">${x.ngay==null?'Chưa có thời gian':f(x.ngay)+' ngày từ bài đầu'}</div></div>`).join('')}</div>
 <p class="nho">Tính lần đầu quan sát được từ dưới mốc lên, trên nick đang chạy. Thời gian là trung vị. Một nick có thể qua nhiều mốc.</p>
 ${cham.length?`<details id="cham-lai" data-k="cham-lai" style="scroll-margin-top:70px"><summary style="padding:13px 0">${f(cham.length)} nick từ 5.000 đến dưới 10.000 tăng chậm lại</summary><div class="nho">Follow tăng trong 3 ngày trước → 3 ngày gần nhất. Xếp theo mức giảm tốc.</div>${cham.map(([ma,p,j,v,a,t,q])=>`<a class="hang hai-cot" href="/nick?may=${encodeURIComponent(ma)}&id=${Number(p)}"><b>${e(ma)} #${Number(p)}</b><span>${cong(q)} → ${cong(t)}</span></a>`).join('')}</details>`:''}
 <button class="them" data-mo="goi" aria-expanded="${!!mo.goi}">${mo.goi?'Thu gọn':'Việc cần làm cho '+f(k.ds.length)+' nick'}</button>
 ${mo.goi?`<h3>Chọn mức follow hiện tại</h3>${nut('lop',k.lop,lopGoi,i=>k.ds.filter(x=>String(x[2])===i).length)}
 <h3>Việc chính trong nhóm</h3>${nut('viec',k.viec,viecGoi,i=>l.filter(x=>x[7]===i).length)}
 <div class="nho">${f(ds.length)} nick · Biến động follow trong 3 ngày. Thiếu số hiển thị dấu …</div>
 ${ds.slice(0,soGoi).map(([ma,p,j,v,tuoi,t,q,a])=>`<a class="hang hai-cot" href="/nick?may=${encodeURIComponent(ma)}&id=${p}"><span class="g"><b>${e(ma)} #${p} · ${f(v)} follow</b><small>${e(k.viec[a])}</small></span><span class="p">${cong(t)}<small>${tuoi==null?'Chưa rõ tuổi':f(tuoi)+' ngày'}</small></span></a>`).join('')}
 ${ds.length>soGoi?btn('them','','Xem thêm',false):''}`:''}`}
function hieuQua(){
 const co=ds().filter(x=>x?.nhip?.doc>0&&Date.now()/1000-x.luc<1500),ng=co.map(x=>x.nhip.ngay).sort().pop();
 const may=co.filter(x=>x.nhip.ngay===ng),sum=k=>may.reduce((a,x)=>a+x.nhip[k],0);
 const phamvi=may.length===MA.length?'':(' · chỉ '+may.map(x=>e(x.ma)).join(', '));
 const tim=may.find(x=>x.ma==='M1'&&x.hq?.tim)||may.find(x=>x.hq?.tim),t=tim?.hq.tim;
 const roi=may.filter(x=>x.nhip.thu?.trung>0),thieu=may.filter(x=>x.nhip.thu?.thieu>0);
 if(!may.length)return '';
 return `<section class="the"><h2>Tiến độ tới 10.000 follow</h2>
 <div class="nho">Ngày ${ngv(ng)} · Đọc được ${f(sum('doc'))}/${f(sum('bat'))} nick đang chạy${phamvi}, bỏ nhóm buff.</div>
 ${goiDau()}
 ${may.filter(x=>x.nhip.thu?.so>2).map(x=>`<p class="canh">${e(x.ma)} có ${f(x.nhip.thu.so)} thử nghiệm, trần là 2. Tạm dừng mở thêm.</p>`).join('')}
 ${roi.map(x=>`<p class="canh">${e(x.ma)} có ${f(x.nhip.thu.so)} thử nghiệm, ${f(x.nhip.thu.trung)} nick trùng nhóm. Cần tách nhóm trước khi kết luận.</p>`).join('')}
 ${thieu.map(x=>`<p class="canh">${e(x.ma)} chưa đọc được ${f(x.nhip.thu.thieu)} tệp thử nghiệm. Chưa kiểm tra đủ các nhóm.</p>`).join('')}
 <button class="them" data-mo="hieuqua" aria-expanded="${!!mo.hieuqua}">${mo.hieuqua?'Thu gọn':'Xem hiệu quả từng việc và cách điều hành'}</button>
 ${mo.hieuqua?`<div style="line-height:1.55">
 <h3>Vận hành · 12:00</h3>
 ${may.map(x=>{const b=x.thieu_bai;return `<p><b>${e(x.ma)}</b> · ${b?f(b.bai)+' bài còn thiếu trên '+f(b.nick)+' nick có lỗi hôm nay. '+f(b.chua_bu)+' nick chưa thử bù.':'Chưa đo được số bài còn thiếu.'}</p>`}).join('')}
 <p>Ưu tiên nguyên nhân làm thiếu nhiều bài nhất. Đối chiếu lại sau lần đăng kế tiếp. Một bài thử lại ba lần vẫn chỉ có thể thiếu một bài. <a href="/chi-tiet">Xem máy</a></p>
 <h3>Tìm kênh · 7 ngày kể cả hôm nay</h3>
 ${t?`<p>Sổ tìm trên ${e(tim.ma)} có <b>${f(t.ra)}/${f(t.luot)} lượt ra đề xuất</b>, ${f(t.kenh)} kênh khác nhau. Claude đã phản biện ${f(t.phan_bien)} lượt. ${t.da_dem?f(t.chua_do)+' lần chưa đo được kênh trong '+f(t.da_dem)+' lượt có ghi lỗi đo.':'Chưa có thống kê lỗi đo.'}</p>
 <p>${t.gpt?'Đề ChatGPT có '+f(t.gpt_ra)+'/'+f(t.gpt)+' lượt ra kênh.':'Chưa có lượt hoàn tất từ đề ChatGPT.'} Chỉ tính lượt đã xong có thống kê.</p>`:rong}
 <p>22:30 ChatGPT chọn ngách và từ khóa khi sẵn sàng. Gemini kiểm video. 15:30 Claude tìm lý do bác bỏ dựa trên nhiều kênh khác nhau. Sau khi bạn chọn, xem số nick tăng follow trong 7 ngày. Chỉ so tác động khi có nhóm cùng tuổi, chủ đề và thời điểm. <a href="/nghien-cuu?muc=gm">Xem kênh</a></p>
 <h3>Sửa lỗi và nâng cấp · 7 ngày</h3>
 ${may.map(x=>{const s=x.hq?.sua,n=x.hq?.nang;return `<p><b>${e(x.ma)}</b> · ${s?f(s.goi)+' việc đã giao, '+f(s.bao)+' báo đã sửa, '+f(s.het)+' hết cảnh báo khi đo lại.':'Chưa có sổ sửa lỗi.'} ${n?'Bản soạn trong kỳ có '+f(n.ap)+' đã áp dụng, '+f(n.cho)+' chờ duyệt, '+f(n.hong)+' không qua kiểm và '+f(n.lui)+' đã quay lại bản cũ.':'Chưa có sổ nâng cấp.'}</p>`}).join('')}
 <p>ChatGPT viết mã và bài thử khi đủ căn cứ. Claude kiểm tình huống ngược lại. Bản nâng cấp lúc 01:10 phải qua kiểm và chờ bạn duyệt. Khi đánh giá, thử cùng một việc trên điện thoại trước và sau, đếm lần bấm, thời gian và lỗi. <a href="/can-quyet">Cần quyết</a></p>
 <h3>Ba bài học từ cách Elon Musk làm việc</h3>
 <p><b>Ai cần bước này?</b> Ở <a href="https://www.elonmuskarchive.org/video/starbase-tour-with-everyday-astronaut-part-1-202" target="_blank" rel="noopener noreferrer">Starbase</a>, Musk yêu cầu truy từng yêu cầu về một người cụ thể. Với mỗi việc ở đây, người phụ trách cần chỉ ra quyết định nào sẽ đổi khi có kết quả. Bỏ bước thừa, làm gọn, rút ngắn thời gian kiểm, cuối cùng mới tự động hóa.</p>
 <p><b>Gỡ chỗ kẹt.</b> Khi sản xuất <a href="https://www.cbsnews.com/losangeles/news/how-and-why-elon-musk-replaced-robots-with-people/" target="_blank" rel="noopener noreferrer">Model 3</a>, Tesla tháo hệ thống băng chuyền quá phức tạp. Nếu tìm ra hàng trăm kênh mà ít kênh tới bước xem video, hãy xem chúng rơi ở bước nào trước khi tăng lượt tìm.</p>
 <p><b>Định nghĩa rõ thành công.</b> Sau nhiều lần thất bại, <a href="https://nssdc.gsfc.nasa.gov/spacewarn/spx659.html" target="_blank" rel="noopener noreferrer">Falcon 1</a> vào quỹ đạo ngày 28/9/2008. Tải thử vẫn không tách khỏi tầng hai. Tương tự, ở đây cần tách ba kết quả riêng — tác vụ chạy xong, bài đăng lên và nick tăng follow.</p>
 <p>Đánh giá nhân viên theo kết quả họ có thể tác động và cách họ phát hiện sai. Ghi một người chịu trách nhiệm, số ban đầu, ngày đo lại và điều kiện dừng. Chưa đủ mẫu hoặc trùng nhóm thì chưa nhân rộng.</p>
 </div>`:''}</section>`}
const giamLien=()=>{const c=cot(1);let n=0;for(let i=c.length-1;i>0;i--){const a=c[i],b=c[i-1];if(a.v==null||b.v==null||a.thieu.length||b.thieu.length||a.v>=b.v)break;n++}return n};   // 31/12
function s1(){const gl=giamLien();const o=(k,ten,t,ss='')=>{const x=tong(k);return `<div><b>${t(x.v)}</b><span>${ten}${x.rieng}</span>${ss}</div>`},ng=ds().map(x=>x?.ngay_quet).filter(Boolean).sort()[0],l=tong('len').v;
 return `<section class="the tong"><div class="kpi2">${o('fl','follow tăng trong ngày',cong,soVoi(1))}${o('xem_tang','lượt xem trong 24 giờ',cong,soVoi(2))}${o('k1','nick đạt 1.000 follow',f)}${o('k10','nick đạt 10.000 follow',f)}</div>
 <div class="ghi">${!ng?'Đang chờ số quét sáng nay':(ng===homNay()?'Quét sáng nay':'Quét ngày '+ngv(ng))+(l==null?'':' · '+f(l)+' nick tăng')}${gl>=3?`<br><b style="color:#92400e">Follow giảm ${gl} ngày liền</b>`:''}</div></section>`}
// 30/12: nick beta len trang dau. So soi cu qua 36 gio thi noi ro, khong gia vo la so hom nay.
function dongBeta(){const L=ds().map(d=>d?.beta).filter(b=>b?.nick);if(!L.length)return '';const s=k=>L.reduce((a,b)=>a+(b[k]||0),0),soi=L.map(b=>b.luc).filter(Boolean).sort()[0],
  cu=soi&&Date.now()-new Date(soi.replace(' ','T')+':00+07:00')>36*36e5,xau=s('do'),ngan=s('ngan');
 return dongTT(xau||ngan||s('chua')||cu||!soi?'vang':'xanh','Nick beta',ngan?f(ngan)+' nick dưới 1 phút':f(s('nick'))+' nick',
  [s('dai')?f(s('dai'))+' nick đăng bài trên 1 phút':'',s('tat')?f(s('tat'))+' nick tắt lịch':'',s('chua')?f(s('chua'))+' nick chưa đọc được bài':''].filter(Boolean).join(', ')+(s('xem')?'. '+f(s('xem'))+' video tự làm chưa đăng':'')+(L.find(b=>b.kq)?'. '+(k=>f(k.hon)+'/'+f(k.n)+' video tự làm hơn mức thường')(L.find(b=>b.kq).kq):'')+(!soi?'. Máy chưa soi lỗi':(xau?'. '+f(xau)+' nick cần xử lý':'')+(cu?'. Số soi cũ từ '+ngv(soi):'')),'/nghien-cuu?muc=lv')}
const dongTT=(mau,ten,chu,nho,href)=>`<a class="tt" href="${href}"><i class="den ${mau}"></i><span class="g"><b>${ten}</b>${nho?`<small>${nho}</small>`:''}</span><span class="p">${chu}</span><u>›</u></a>`;
// 25/12 nhat ky song: dang ket gi, dang lam gi, hom nay da tu lam gi. Cung 1 viec o nhieu may → 1 dong.
function s6(){const q=demQuyet(),vang=q?`<a class="viec1" href="/can-quyet"><b>${f(q)} việc cần bạn quyết</b><span>Mở ›</span></a>`:'';
 const lay=k=>MA.flatMap(m=>(Date.now()/1000-(D[m]?.luc||0)>1500?[]:D[m]?.nk?.[k]||[]).map(x=>({...x,m})));if(!ds().some(d=>d?.nk))return vang;
 const goc=m=>DS_MAY.find(x=>x.ma===m)?.goc||'',xem=x=>ADMIN&&x.chat?` <a href="${goc(x.m)}/chat?c=${encodeURIComponent(x.chat)}">Xem</a>`:'';
 const gopM=(l,k)=>{const n=new Map();l.forEach(x=>{const y=x.chu+'|'+(k?x[k]:'');n.has(y)?n.get(y).push(x):n.set(y,[x])});return [...n.values()]},ten=l=>l.map(x=>x.m).join(', ');
 const kt=gopM(lay('ket'),'nho').map(l=>`<div class="nkd kt"><i></i><span><b>${e(l[0].chu)}</b><small>${l.map(x=>x.m+' '+e(x.ct)).join(' · ')}</small><small>${e(l[0].nho)}</small></span></div>`).join('');
 const dl=gopM(lay('dang')).map(l=>`<div class="nkd${l.some(x=>x.xau)?' kt':''}"><i></i><span><b>${e(l[0].chu)}</b><small>${l.some(x=>x.nho)?l.map(x=>x.m+(x.nho?' · '+e(x.nho.replace('Bài gần nhất lên lúc','bài gần nhất')):'')).join('<br>'):ten(l)}${xem(l[0])}</small></span></div>`).join('');
 const x=lay('xong').sort((a,b)=>b.gio.localeCompare(a.gio)),n=mo.nk?x.length:3;
 const xl=x.slice(0,n).map(x=>`<div class="nkd"><u>${e(x.gio)}</u><span><b>${e(x.chu)}</b><small>${x.m}${x.nho?' · '+e(x.nho):''}${xem(x)}</small></span></div>`).join('');
 return vang+`<section class="the"><h2>Máy đang tự làm gì</h2>${kt?'<h3>Đang kẹt</h3>'+kt:''}${dl?'<h3>Đang làm</h3>'+dl:''}<h3>Hôm nay đã tự làm</h3>${xl||rong}${x.length>3?`<button class="them" data-mo="nk">${mo.nk?'Thu gọn':'Xem thêm '+f(x.length-3)}</button>`:''}</section>`}
function s2(){
 const dang=MA.map(m=>{const d=D[m];if(!d)return dongTT('vang','Đăng bài '+m,'chưa có số','','/chi-tiet');
  const cu=Date.now()/1000-d.luc>1500,te=d.gan?(d.gan-d.gan_ok)/d.gan:0;
  const [mau,chu]=cu?['do','Mất kết nối, số lúc '+gio(d.luc)]:d.cho?['do',d.cho==='ky'?'Lỗi ký web, máy tự đợi rồi đăng lại':'Nhiều nick không tải được video, máy tự thử lại']:d.gan&&!d.gan_ok?['do','Một giờ qua chưa lên bài nào']:te>=.3?['vang','Một giờ qua lỗi nhiều ('+Math.round(te*100)+'%)']:['xanh',''];
  return dongTT(mau,'Đăng bài '+m,`${f(d.ok)} lên · <span class="${d.loi?'xuong':''}">${f(d.loi)} lỗi</span>`,chu||(d.loi_top?`Hay gặp nhất: ${e(d.loi_top[0].toLowerCase())}`:''),'/chi-tiet')}).join('');
 const coDem=MA.filter(m=>D[m]?.dem?.can!=null),du=coDem.length===MA.length,chi=du?'':' (chỉ '+coDem.join(', ')+')',can=coDem.reduce((a,m)=>a+D[m].dem.can,0),dung=coDem.reduce((a,m)=>a+(D[m].dem.dung||0),0),vao=ds().filter(d=>d?.vao),a=vao.reduce((s,d)=>s+d.vao[0],0),b=vao.reduce((s,d)=>s+d.vao[1],0);
 const td=ds().filter(d=>d?.td).sort((a,b)=>b.luc-a.luc)[0]?.td,tdM=td?Object.keys(td.diem).sort():[];
 const tn=new Map(ds().flatMap(d=>d?.tn||[]).map(x=>[x[0],x])),gan=[...tn.values()].filter(x=>x[2]).sort((x,y)=>x[2].localeCompare(y[2]))[0];
 return `<section class="the"><h2>Tình hình</h2>${dang}
 ${td?dongTT(td.da_cham?'xanh':'vang','Thi đua hai máy',td.da_cham?tdM.map(m=>m+' '+f(td.diem[m])).join(' – '):'chưa đủ số',td.pha==='thu'?'Chạy thử, trận thật từ '+ngv(td.bat_dau):td.pha==='dau'?'Chốt ngày '+ngv(td.chot):'Đã chốt','/thi-dua'):''}
 ${coDem.length?dongTT(can||!du?'vang':'xanh','Nick cần xử lý',f(can)+' nick'+chi,can?'Hết video hoặc lỗi 3 bài liền':'','/nick?nhom=can')+dongBeta()+dongTT(dung||!du?'vang':'xanh','Nick đứng im',f(dung)+' nick'+chi,'Đăng từ 15 bài, 7 ngày không thêm follow','/nick?nhom=dung'):dongTT('vang','Nick cần xử lý','chưa kiểm','Chưa đọc được số nick','/nick?nhom=can')+dongBeta()}
 ${vao.length?dongTT(a<b?'vang':'xanh','Nick mới đăng nhập',f(a)+'/'+f(b),'Các lô trong 14 ngày'+(a<b?', còn '+f(b-a)+' nick chưa vào':''),'/chi-tiet'):''}
 ${tn.size?dongTT('xanh','Thí nghiệm',f(tn.size)+' đang chạy',gan?'Gần nhất chốt ngày '+ngv(gan[2]):'','/nghien-cuu?muc=tn'):''}</section>`}
function s5(){const T={1:'follow',2:'lượt xem',3:'bài lên'};return `<section class="the"><h2>14 ngày gần đây</h2>${nut('bd',[['1','Follow'],['2','Lượt xem'],['3','Bài đăng']])}${MA.length>1?nut('bm',[['','Cả '+MA.length+' máy'],...MA.map(m=>[m,'Chỉ '+m])],'loc-may'):''}${bieuDo(+chon.bd,T[chon.bd],chon.bm)}</section>`}
function s3(){const l=gopTop(chon.fl,'tang');
 return `<section class="the"><h2>Nick tăng follow nhiều nhất</h2>${nut('fl',[['fl1','1 ngày'],['fl7','7 ngày']])}<div>
 ${l.slice(0,5).map((x,i)=>hNick(x,i,`<b class="len">+${f(x.tang)}</b><small>${f(x.fl)} follow</small>`)).join('')||rong}</div><a class="them" href="/nick?nhom=${chon.fl}">Xem tất cả nick</a></section>`}
function s4(){const no=chon.vd==='no',l=gopTop(chon.vd,no?'tang':'xem');
 return `<section class="the"><h2>Video nhiều lượt xem nhất</h2>${nut('vd',[['no','Đang lên'],['tong','Từ trước tới nay']])}<div>
 ${l.slice(0,5).map((x,i)=>hVid(x,i,no)).join('')||rong}</div><a class="them" href="/nick?nhom=${chon.vd}">Xem tất cả video</a></section>`}
function veNay(){const t=ds().map(d=>d?.luc).filter(Boolean);if(!t.length)return;
 dat('#s1',uuTien()+hieuQua()+s1());dat('#s6',s6());dat('#s2',s2());dat('#s5',s5());dat('#s3',s3());dat('#s4',s4());document.getElementById('luc').textContent=gio(Math.max(...t))}
"""

JS_NICK = JS_CH + r"""
const NHOM={fl1:['Lên','Tăng follow nhiều nhất so với lần quét hôm trước'],fl7:['Lên','Tăng follow nhiều nhất trong 7 ngày'],kl1:['Không lên','Không thêm follow so với lần quét hôm trước. Đăng nhiều xếp trước'],kl7:['Không lên','7 ngày không thêm follow. Đăng nhiều xếp trước'],nhieu:['Nhiều follow','Tổng follow cao nhất'],sap:['Sắp 1.000','Đang có 300 đến 999 follow'],dung:['Đứng im','Đã đăng từ 15 bài, 7 ngày không thêm follow. Đăng nhiều xếp trước'],can:['Cần xử lý','Đang bật lịch nhưng hết video, hoặc 3 bài gần nhất đều lỗi'],buff:['Nick buff','Follow mua, để riêng. Không tính vào tổng follow, top tăng hay mốc 10.000']};
const NHV={no:['Đang nổ','Tăng lượt xem nhiều nhất giữa hai lần đo gần nhất'],moi:['Mới đăng','Đăng trong 3 ngày qua, nhiều lượt xem nhất'],tong:['Xem nhiều nhất','Nhiều lượt xem nhất từ trước tới nay']};
{const q=new URLSearchParams(location.search).get('nhom');if(NHOM[q]){chon.loai='nick';chon.nk=q}else if(NHV[q]){chon.loai='video';chon.vx=q}else if(q==='loc')chon.loai='loc'
 const k=/^(?:fl|kl)([17])$/.exec(chon.nk);if(k)chon.ky=k[1]}
// 26/12 o tong: bao nhieu nick, len, khong len. Bam o nao xem danh sach o do; doi ky (1 / 7 ngay) thi giu nguyen o dang xem.
function oTong(){const LM=MA.filter(m=>(!chon.may||m===chon.may)&&D[m]?.dem_fl?.[chon.ky]),x=(m,k)=>D[m].dem_fl[chon.ky][k],so=k=>LM.length?LM.reduce((a,m)=>a+x(m,k),0):null,thieu=MA.filter(m=>(!chon.may||m===chon.may)&&!LM.includes(m));
 const do_=so('len')+so('khong'),pt=v=>do_?Math.round(100*v/do_)+'%':'',o=(k,ten,v,nho,lop='')=>`<button data-n="nk" data-k="${k}" aria-pressed="${chon.nk===k}"><b class="${lop}">${f(v)}</b>${ten}<small>${nho||'&nbsp;'}</small></button>`;
 return `<section class="the">${nut('ky',[['1','1 ngày'],['7','7 ngày']])}<div class="chon so3">${o('nhieu','Tổng nick',so('tong'),so('chua')?f(so('chua'))+' chưa đo':'')}${o('fl'+chon.ky,'Lên follow',so('len'),pt(so('len')),'len')}${o('kl'+chon.ky,'Không lên',so('khong'),pt(so('khong')),'xuong')}</div>
 ${LM.length>1?`<div class="nho">${LM.map(m=>`${m}: ${f(x(m,'tong'))} nick, ${f(x(m,'len'))} lên, ${f(x(m,'khong'))} không lên`).join('<br>')}</div>`:''}${thieu.length?`<div class="nho">Chưa có số ${thieu.join(', ')}</div>`:''}</section>`}
const nutLoai=()=>nut('loai',[['nick','Nick'],['video','Video'],['loc','Lọc nick']]);
function veNay(){if(chon.loai==='loc'){demQuyet();return veLoc()}if(/^[fk]l\d$/.test(chon.nk))chon.nk=chon.nk.slice(0,2)+chon.ky;const vd=chon.loai==='video',k=vd?chon.vx:chon.nk,tang=k==='fl1'||k==='fl7'||k==='no',NH=vd?NHV:NHOM,so=x=>MA.filter(m=>!chon.may||m===chon.may).reduce((a,m)=>a+(D[m]?.dem?.[x]||0),0);demQuyet();
 const l=gopTop(k,tang?'tang':vd?'xem':k==='dung'||k[0]==='k'?'bai':'fl',80,chon.may),n=mo.ds?l.length:Math.min(15,l.length),thieu=MA.filter(m=>!D[m]?.[k]);
 const tg=x=>k==='buff'?'follow buff':x.tang==null?'chưa đủ 7 ngày':(x.tang>0?'+':'')+f(x.tang)+(k==='kl1'?' /1 ngày':' /7 ngày');
 const hang=(x,i)=>vd?hVid(x,i,k==='no'):hNick(x,i,tang?`<b class="len">+${f(x.tang)}</b><small>${f(x.fl)} follow</small>`:`<b>${f(x.fl)}</b><small class="${x.tang>0?'len':''}">${tg(x)}</small>`,x.ghi);
 dat('#ds',nutLoai()+(vd?'':oTong())+nut(vd?'vx':'nk',Object.entries(NH).filter(([a])=>vd||['sap','dung','can','buff'].includes(a)).map(([a,b])=>[a,b[0]+(!vd&&['sap','dung','can','buff'].includes(a)&&so(a)?` <s>${f(so(a))}</s>`:'')]),vd?'ba':'ba hai')+(MA.length>1?nut('may',[['','Cả '+MA.length+' máy'],...MA.map(m=>[m,'Chỉ '+m])],'loc-may'):'')+
 `<section class="the"><div class="nho">${NH[k][1]}${thieu.length?' · chưa có số '+thieu.join(', '):''}</div>${l.slice(0,n).map(hang).join('')||'<div class="nho rong">Không có gì ở nhóm này.</div>'}${k==='buff'&&l.length?'<a class="them" href="/nghien-cuu?muc=lv">Xem chăm sóc nick beta</a>':''}${l.length>15?`<button class="them" data-mo="ds">${mo.ds?'Thu gọn':'Xem thêm '+f(l.length-n)}</button>`:''}</section>`)}
"""
CSS = """
.nkd{display:grid;grid-template-columns:42px minmax(0,1fr);align-items:start;padding:7px 0}.nkd i{width:10px;height:10px;border-radius:50%;margin:6px 0 0 4px;background:#16a34a}.nkd.kt i{background:#dc2626}.nkd u{text-decoration:none;font-size:13px;color:#64748b;line-height:21px;font-variant-numeric:tabular-nums}.nkd b{display:block;font-size:15px;font-weight:600;line-height:21px}.nkd small{display:block;font-size:13px;color:#64748b;line-height:1.4;overflow-wrap:anywhere}#s6 h3{font-size:13px;font-weight:600;color:#475569;margin:10px 0 0}#s6 h2+h3{margin-top:2px}
#noi,#ds,#bd{max-width:1180px;margin:auto}#s6,#s1,#s2,#s3,#s4,#s5{min-height:120px}
.tong{background:#103c40;color:#fff}.kpi2{display:grid;grid-template-columns:1fr 1fr;gap:16px 12px}
.kpi2 b{display:block;font-size:27px;line-height:1.2;font-variant-numeric:tabular-nums}.kpi2 div:first-child b{color:#86efcd}.kpi2 span,.ghi{font-size:13px;color:#d5ebe8}.kpi2 em{display:block;font:600 13px/1.5 system-ui;color:#86efcd}
.kpi2 em.giam{color:#fca5a5}
.ghi{margin-top:14px;border-top:1px solid #ffffff30;padding-top:10px}
.tt{display:flex;align-items:center;gap:10px;min-height:52px;padding:7px 0;border-top:1px solid #f1f5f9;color:inherit;text-decoration:none}h2+.tt{border-top:0}
.tt .g{flex:1;min-width:0}.tt .g b{display:block;font-size:15px;font-weight:600}.tt small{display:block;font-size:13px;color:#64748b;line-height:1.35}.tt .p{font-size:14.5px;font-weight:600;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.tt u{text-decoration:none;color:#94a3b8;font-size:20px}
.tt .den{flex:none}.tt:active,.hang:active{background:#f1f5f9}
.viec1{display:flex;justify-content:space-between;align-items:center;min-height:50px;margin-bottom:12px;padding:0 14px;border-radius:14px;background:#ffe9b8;color:#6b3b00;text-decoration:none;font-size:16px}.viec1 span{font-weight:600;font-size:14px}
.chon{display:flex;gap:4px;padding:3px;border-radius:12px;background:#e6ecf0;margin:0 0 8px}
.chon button{flex:1;background:none;min-height:42px;border:0;font:600 14px system-ui;color:#41566d;border-radius:9px;cursor:pointer;padding:0 4px}.chon button[aria-pressed=true]{background:#fff;color:#06584c;box-shadow:0 1px 3px #16363a26}
.chon.ba{display:grid;grid-template-columns:repeat(3,1fr)}.chon.hai{grid-template-columns:repeat(2,1fr)}.chon s{text-decoration:none;font-size:12px;color:#92400e;background:#fdeecb;border-radius:8px;padding:1px 6px;margin-left:2px}.chon.so3{display:grid;grid-template-columns:repeat(3,1fr);margin:0}.chon.so3 button{padding:8px 4px;font-size:13px;line-height:1.35}.chon.so3 b{display:block;font-size:22px;line-height:1.25;color:#0f172a;font-variant-numeric:tabular-nums}.chon.so3 b.len{color:#15803d}.chon.so3 b.xuong{color:#b91c1c}.chon.so3 small{display:block;font-weight:500;font-size:12.5px;color:#64748b}.chon.so3+.nho{margin-top:8px}.chon.loc-may button{min-height:36px;font-size:13.5px}
.hang{display:grid;grid-template-columns:18px minmax(0,1fr) auto;gap:0 10px;align-items:center;min-height:58px;padding:8px 0;border-top:1px solid #f1f5f9;color:inherit;text-decoration:none}.hang.hai-cot{grid-template-columns:minmax(0,1fr) auto}.hang:first-child{border-top:0}
.hang i{font-style:normal;color:#94a3b8;font-size:14px;text-align:center}.hang small{color:#64748b;font-size:13px;display:block}.hang .g{min-width:0}
.hang .g>*{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hang .g b{display:block;font-size:15px;font-weight:600}.hang .g .canh{white-space:normal;color:#92400e}.hang .p{text-align:right;font-variant-numeric:tabular-nums}.hang .p b{font-size:16px}.hang small.len{color:#16a34a}
.them{display:flex;align-items:center;justify-content:center;width:100%;min-height:46px;border:0;border-top:1px solid #f1f5f9;background:none;color:#125d55;font:600 14px system-ui;cursor:pointer;text-decoration:none}.rong{padding:14px 0}
.docso{font-size:14px;color:#475569;margin:6px 0 8px}.docso b{font-size:20px;color:#0f172a;font-variant-numeric:tabular-nums}.docso .tach{display:flex;gap:18px;margin-top:2px}.docso .tach b{font-size:14.5px}svg{width:100%;height:auto;display:block;touch-action:manipulation}[data-cot]{cursor:pointer}
.doi{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:0 16px;align-items:start}
@media(min-width:800px){.kpi2{grid-template-columns:repeat(4,1fr)}}
"""


def nhung(phan_: str) -> str:
    """So + ten phan nhung san vao trang."""
    return f"const PHAN={json.dumps(phan_)},BAN_DAU={json.dumps(phan(phan_), ensure_ascii=False)};".replace("<", "\\u003c")


def trang(admin: bool, qua_internet: bool) -> bytes:
    import web_app
    than = '<div id="noi"><div id="s1"></div><div class="doi"><div id="s6"></div><div id="s2"></div><div id="s5"></div><div id="s3"></div><div id="s4"></div></div></div>'
    return web_app.khung("Hôm nay", than, "app", admin, qua_internet, js=nhung("") + JS + JS_CHAY, css_them=CSS, dau_phai='<span class="phu" id="luc"></span>')
