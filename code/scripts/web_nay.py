"""TRANG HOM NAY GON (25/12, nguoi dung: "hom nay nhieu cai khong can thiet phai xuat hien dau" + hay xem video nhieu view nhat, nick tang fl nhieu nhat).
/app = so chinh + viec can quyet + dang bai + 2 bang xep hang. Moi thu cu nam o /chi-tiet (web_app.trang_chi_tiet), khong bo tinh nang nao.
/app/api/nay: xep hang cua MAY NAY (web gop cac may). CHI DOC, 0 luot AI."""
from __future__ import annotations

import datetime as dt
import heapq
import threading
import time
from contextlib import closing

SO = 10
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


def _tinh() -> dict:
    import view_ngay, web_do as w
    from web_nick import _chu_de
    nick, fl, kv = _nick(), w.fl_theo_ngay(), w.kho_video()
    ngach = {}
    def nh(p):
        if p not in ngach:
            lon, nho = _chu_de(sorted(kv.get(p, []), key=lambda x: x["tao"])); ngach[p] = nho or lon or ""
        return ngach[p]
    f1, f7 = tang_fl(fl, nick, 1), tang_fl(fl, nick, 7)
    for x in f1 + f7: x["cd"] = nh(x["pid"])
    def bai(p, ma, xem, tao, chu, tang=None):
        return {"pid": p, "at": nick[p], "ma": str(ma), "xem": xem, "tao": tao, "chu": (chu or "")[:80], "tang": tang}
    hop = [x for p, ds in kv.items() if p in nick for x in ds if not x.get("da_xoa") and not x.get("rieng_tu")]
    tong = [bai(x["pid"], x["aweme"], x["play"], x["ngay"], x.get("yt_title")) for x in heapq.nlargest(SO, hop, key=lambda x: x.get("play") or 0)]
    theo = {str(x["aweme"]): x for x in hop}
    vt = view_ngay.doc(); cuoi = vt.get(max(vt)) if vt else {}
    no = []
    for p, ma, tang, xem, tao, chu in cuoi.get("top") or []:
        if p in nick and str(ma) in theo: no.append(bai(p, ma, xem, dt.date.fromtimestamp(tao or 0).isoformat(), theo[str(ma)].get("yt_title") or chu, tang))
    return {"ngay_fl": max(fl) if fl else None, "fl1": f1, "fl7": f7, "ngay_xem": max(vt) if vt else None, "xem_tang": cuoi.get("tang"), "gio": cuoi.get("gio"),
            "no": no[:SO], "tong": tong}


def du_lieu() -> dict:
    """Giu 5 phut: nguon chi doi khi co lan quet moi."""
    with _khoa:
        x = _nho.get("nay")
        if x and time.time() - x[0] < 300: return x[1]
        d = _tinh(); _nho["nay"] = (time.time(), d)
        return d


JS = r"""
const f=n=>n==null?'–':Number(n).toLocaleString('vi-VN'),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const gon=n=>n==null?'–':n>=1e6?(n/1e6).toLocaleString('vi-VN',{maximumFractionDigits:1})+' tr':n>=1e4?f(Math.round(n/1e3))+'k':f(n),cong=n=>n==null?'–':(n>0?'+':'')+gon(n),ngv=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'';
const homNay=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date());
let LIVE=[],LX=[],NAY=[],NX=[],LO=[],HM=[],chon={fl:'fl1',vd:'no'};
try{Object.assign(chon,JSON.parse(localStorage.getItem('chonNay')||'{}'))}catch(x){}
const gopTop=(k,s)=>NAY.flatMap((d,i)=>((d&&d[k])||[]).map(x=>({...x,may:DS_MAY[i].ma}))).sort((a,b)=>b[s]-a[s]).slice(0,10);
const nut=(nhom,ds)=>`<div class="chon">${ds.map(([k,t])=>`<button data-n="${nhom}" data-k="${k}" aria-pressed="${chon[nhom]===k}">${t}</button>`).join('')}</div>`;
const thieuMay=(ds,x)=>{const t=DS_MAY.filter((m,i)=>!ds[i]&&x[i]).map(m=>m.ma);return t.length?`<div class="nho">Chưa có số ${t.join(', ')}.</div>`:''};
function tongQuan(){
 const cong2=lay=>{const v=LIVE.map(d=>d?lay(d):null);return v.length&&v.every(Number.isFinite)?v.reduce((a,b)=>a+b,0):null};
 const moc=LIVE.map(d=>d?.quet?.fl?.co_tep&&d.quet.fl.can&&d.quet.fl.doc<.95*d.quet.fl.can?null:d?.moc_1k),ngay=moc.map(k=>k?.ngay_quet).filter(Boolean).sort()[0];
 const m2=lay=>moc.length&&moc.every(k=>k&&Number.isFinite(lay(k)))?moc.reduce((a,k)=>a+lay(k),0):null;
 const fl=m2(k=>k.bien_dong?.rong),len=m2(k=>k.bien_dong?.tang),k1=m2(k=>k.tren+k.dung),dich=LIVE.map(d=>d?.dieu_hanh?.dich),d10=dich.length&&dich.every(k=>k&&k.doc>0)?dich.reduce((a,k)=>a+k.dat,0):null;
 const cx=NAY.map((d,i)=>({v:d?.xem_tang,ma:DS_MAY[i].ma})).filter(x=>Number.isFinite(x.v)),xem=cx.length?cx.reduce((a,x)=>a+x.v,0):null,riengXem=cx.length&&cx.length<DS_MAY.length?' · chỉ '+cx.map(x=>x.ma).join(' + '):'';
 return `<section class="the tong"><div class="kpi2"><div><b>${cong(fl)}</b><span>follow trong 1 ngày</span></div><div><b>${cong(xem)}</b><span>lượt xem mỗi 24 giờ${riengXem}</span></div>
 <div><b>${f(k1)}</b><span>nick đạt 1.000</span></div><div><b>${f(d10)}${dich[0]?.dich?'/'+f(dich[0].dich):''}</b><span>nick đạt 10.000${dich[0]?.con>=0?' · còn '+f(dich[0].con)+' ngày':''}</span></div></div>
 <div class="ghi">${ngay?(ngay===homNay()?'Số quét sáng nay':'Số quét '+ngv(ngay)+', hôm nay chưa có'):'Đang chờ số quét'}${len==null?'':' · '+f(len)+' nick tăng follow'}</div></section>`}
function dangBai(){
 const h=LIVE.map((d,i)=>{const ma=DS_MAY[i].ma;if(!d)return `<div class="may1"><b>${ma}</b><span>${LX[i]?'⚠️ chưa kết nối được':'đang tải'}</span></div>`;
  const s=d.dieu_hanh?.su_co,n=s?.ngan?.tong>=10?s.ngan:s?.gan||s?.ngan,dn=d.dang_nay||{},te=n?.tong?(n.tong-n.ok)/n.tong:0;
  const tt=s?.cho?['do',s.cho==='ky'?'Lỗi ký web, đang chờ dịch vụ':'Nhiều nick lỗi tải video']:!n?['vang','Chưa có số']:n.tong&&!n.ok?['do','Gần đây chưa lên bài nào']:te>=.1?['vang','Đang đăng, '+Math.round(te*100)+'% lượt lỗi']:['xanh',n.tong?'Đăng ổn':'Chưa tới giờ đăng'];
  return `<div class="may1"><b><i class="den ${tt[0]}"></i> ${ma} · ${tt[1]}</b><span>hôm nay ${f(dn.ok)} bài, ${f(dn.loi)} lỗi</span></div>`}).join('');
 return `<a class="the dang1" href="/chi-tiet">${h}</a>`}
function nhac(){let h='';const q=LIVE.reduce((a,d)=>a+Object.values(d?.cho_duyet||{}).filter(v=>v.loai==='quyet').length,0);
 if(q)h+=`<a class="the nhac1" href="/can-quyet"><b>${f(q)} việc cần bạn quyết</b><span>›</span></a>`;
 LO.forEach((d,i)=>{const c=(d?.ds||[]).map(x=>({v:x.dang_nhap,n:x.nick-(x.trong||0)})).filter(x=>x.v<x.n);if(c.length)h+=`<a class="the nhac1 nhe" href="/chi-tiet"><span>${DS_MAY[i].ma} còn ${f(c.reduce((a,x)=>a+x.n-x.v,0))} nick mới chưa đăng nhập xong</span><span>›</span></a>`});
 HM.forEach((d,i)=>(d?.muc||[]).filter(x=>x.dung>=80&&!(x.mo_lai&&Date.now()/1000>=x.mo_lai)).forEach(x=>{h+=`<div class="the nhac1 nhe"><span>Lượt Claude ${DS_MAY[i].ma} ${x.ma==='tuan'?'tuần này':'5 giờ'} đã dùng ${Math.round(x.dung)}%${x.mo_lai_chu?', mở lại '+e(x.mo_lai_chu):''}</span></div>`}));
 return h}
function bangFL(){const k=chon.fl,ds=gopTop(k,'tang'),n=NAY.map(d=>d?.ngay_fl).filter(Boolean).sort()[0];
 return `<section class="the"><h2>🚀 Nick tăng follow nhiều nhất</h2>${nut('fl',[['fl1','1 ngày'],['fl7','7 ngày']])}
 ${ds.map((x,i)=>`<a class="hang" href="/nick?may=${x.may}&id=${x.pid}"><i>${i+1}</i><span class="g"><b>${x.at?'@'+e(x.at):'#'+x.pid}</b><small>${x.may} #${x.pid}${x.cd?' · '+e(x.cd):''}</small></span><span class="p"><b class="len">+${f(x.tang)}</b><small>${f(x.fl)} FL</small></span></a>`).join('')||'<div class="nho">Chưa có số để xếp.</div>'}
 <div class="nho">${n?'Theo lần quét '+ngv(n)+'. ':''}Bấm vào nick để xem chi tiết.</div>${thieuMay(NAY,NX)}</section>`}
function bangVD(){const k=chon.vd,no=k==='no',ds=gopTop(k,no?'tang':'xem'),n=NAY.map(d=>d?.ngay_xem).filter(Boolean).sort()[0];
 return `<section class="the"><h2>🎬 Video nhiều lượt xem nhất</h2>${nut('vd',[['no','Đang lên'],['tong','Từ trước tới nay']])}
 ${ds.map((x,i)=>`<div class="hang"><i>${i+1}</i><a class="g" ${x.at?`href="https://www.tiktok.com/@${encodeURIComponent(x.at)}/video/${e(x.ma)}" target="_blank" rel="noopener"`:''}><b class="ten">${e(x.chu||'Không rõ tiêu đề')}</b></a><span class="p"><b>${gon(x.xem)}</b>${no?`<small class="tg">+${gon(x.tang)}</small>`:''}</span><small class="d">${nk(x.may,x.pid)} ${x.may}${x.at?' · @'+e(x.at):''} · đăng ${ngv(x.tao)}</small></div>`).join('')||'<div class="nho">Chưa có số để xếp.</div>'}
 <div class="nho">${no?'Xếp theo lượt xem tăng thêm từ lần đo trước. ':'Lượt xem ở lần đo cuối của từng video. '}${n?'Đo sáng '+ngv(n)+'. ':''}Bấm tiêu đề để mở TikTok.</div>${thieuMay(no?NAY.map(d=>d?.no?.length?d:null):NAY,NX)}</section>`}
function veNay(){if(!LIVE.some(Boolean)&&!NAY.some(Boolean)&&!LX.every(Boolean))return;
 dat('#noi',nhac()+tongQuan()+dangBai()+'<div class="doi">'+bangFL()+bangVD()+'</div><a class="the nhac1 nhe" href="/chi-tiet"><span>Biểu đồ và chi tiết vận hành</span><span>›</span></a>')}
document.addEventListener('click',ev=>{const b=ev.target.closest('.chon button');if(!b)return;chon[b.dataset.n]=b.dataset.k;try{localStorage.setItem('chonNay',JSON.stringify(chon))}catch(x){}veNay()});
let ban=0;const thay=()=>document.visibilityState==='visible';
function taiLive(){if(ban||!thay()&&LIVE.some(Boolean))return;ban=1;layMay('live',(d,x)=>{LIVE=d;LX=x;soQuyet(d);veNay()}).finally(()=>ban=0)}
function taiNay(){layMay('nay',(d,x)=>{NAY=d;NX=x;veNay()},25000)}
function taiPhu(){layMay('lo',d=>{LO=d;veNay()},15000);if(ADMIN)layMay('han-muc',d=>{HM=d;veNay()},15000)}
taiLive();taiNay();taiPhu();setInterval(taiLive,30000);setInterval(()=>{if(thay()){taiNay();taiPhu()}},300000);document.addEventListener('visibilitychange',taiLive);
"""
CSS = """
#noi{max-width:1180px;margin:auto}.tong{background:#103c40;color:#fff}.kpi2{display:grid;grid-template-columns:1fr 1fr;gap:14px 12px}
.kpi2 b{display:block;font-size:26px;line-height:1.2;font-variant-numeric:tabular-nums}.kpi2 div:first-child b{color:#86efcd}.kpi2 span,.ghi{font-size:13px;color:#d5ebe8}
.ghi{margin-top:12px;border-top:1px solid #ffffff30;padding-top:9px}
.dang1,.nhac1{display:block;color:inherit;text-decoration:none}.may1{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 10px;font-size:14px;padding:3px 0}.may1 span{color:#64748b}
.nhac1{display:flex;justify-content:space-between;gap:10px;background:#fff3d6;color:#7a4300;padding:12px 14px}.nhac1.nhe{background:#fff;color:#334155;font-size:14px}
.chon{display:flex;gap:4px;padding:3px;border-radius:12px;background:#edf2f5;margin:0 0 6px}
.chon button{flex:1;background:none;min-height:38px;border:0;font:600 14px system-ui;color:#41566d;border-radius:9px;cursor:pointer}.chon button[aria-pressed=true]{background:#fff;color:#06584c;box-shadow:0 1px 3px #16363a26}
.hang{display:grid;grid-template-columns:20px minmax(0,1fr) auto;gap:0 8px;align-items:center;padding:9px 0;border-top:1px solid #f1f5f9;color:inherit;text-decoration:none}
.hang i{font-style:normal;color:#94a3b8;font-size:13px}.hang small{color:#64748b;font-size:12.5px;display:block}.hang .g{min-width:0;color:inherit;text-decoration:none}.hang .g>*{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hang .g b{display:block;font-size:15px}.hang .p{text-align:right;font-variant-numeric:tabular-nums}.hang .d{grid-column:2/-1}.hang .tg{color:#16a34a}
.hang .ten{font-weight:600}.doi{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:0 16px;align-items:start}
@media(min-width:800px){.kpi2{grid-template-columns:repeat(4,1fr)}}
"""


def trang(admin: bool, qua_internet: bool) -> bytes:
    import web_app
    return web_app.khung("Hôm nay", '<div id="noi"><div class="tai">Đang tải…</div></div>', "app", admin, qua_internet, js=JS, css_them=CSS)
