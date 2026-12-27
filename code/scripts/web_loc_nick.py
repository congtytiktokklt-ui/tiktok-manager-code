"""LOC NICK (27/12) — tab thu 3 cua trang Nick: /nick?nhom=loc. CHI DOC, 0 luot AI.
26/12 nguoi dung phai nhan chat 5 lan cho 1 viec: "tìm 20 kênh trên 100k view mà ít fl" → "tìm ở m1 thôi" → "xuất định dạng tiktok.com/@username" → "tìm từ profile 500 trở về đi"
→ xuat lai. Nay tu loc va chep link ngay tren web.
bang(): so tho 1 may, di kem /app/api/nay de may kia gop. web_nay.phan("loc") moi tra ra (trang khac khong phai tai them).
Nick da ban + nick buff khong co trong danh sach. Khong gui email, mat khau, ten folder."""
from __future__ import annotations

import datetime as dt

FL_CU = 3   # lan quet moi nhat thuong chua xong → lay so follow gan nhat trong ngan nay ngay, cu hon thi coi nhu chua doc


def bang(fl: dict, nick: dict, kv: dict) -> dict:
    """{ngay, chua, ds: [[pid, @, follow | None, tong view, % view cua bai cao nhat]]}. Nick chua do view → chi dem vao `chua`, KHONG ghi 0."""
    moi = {}
    if fl:
        tu = (dt.date.fromisoformat(max(fl)) - dt.timedelta(days=FL_CU - 1)).isoformat()
        for ngay in sorted(n for n in fl if n >= tu): moi.update(fl[ngay])
    ds, chua = [], 0
    for p in sorted(nick):
        if not nick[p]: continue   # profile chua dang nhap
        xem = [x["play"] for x in kv.get(p, []) if x.get("play") is not None and not x.get("da_xoa") and not x.get("rieng_tu")]
        if not xem: chua += 1; continue
        t = sum(xem); ds.append([p, nick[p], moi.get(p), t, round(100 * max(xem) / t) if t and len(xem) > 1 else 0])
    return {"ngay": max(fl) if fl else None, "chua": chua, "ds": ds}


JS = r"""
const LOC0={v:'100000',x:'it',a:'',b:'',n:'20'},LOCV=[[0,'Bao nhiêu cũng được'],[10000,'Từ 10.000'],[50000,'Từ 50.000'],[100000,'Từ 100.000'],[500000,'Từ 500.000'],[1000000,'Từ 1 triệu']],LOCX=[['it','Ít follow trước'],['nhieu','Nhiều follow trước'],['view','Nhiều lượt xem trước']],LOCN=[10,20,50,100];
let L={},loc={...LOC0},locChon=[],locBan=0,locLan=0,locLuc=0,locHong=false;
try{const c=JSON.parse(localStorage.getItem('locNick')||'{}');if(LOCV.some(x=>String(x[0])===c.v))loc.v=c.v;if(LOCX.some(x=>x[0]===c.x))loc.x=c.x;if(LOCN.includes(+c.n))loc.n=c.n;['a','b'].forEach(k=>{if(/^\d{1,6}$/.test(c[k]))loc[k]=c[k]})}catch(x){}
function locNick(L,l,may){const kq=[];let thieu=0;Object.keys(L).filter(m=>!may||m===may).forEach(m=>(L[m]?.loc?.ds||[]).forEach(([pid,at,fl,xem,pt])=>{
  if(xem<+l.v||l.a!==''&&pid<+l.a||l.b!==''&&pid>+l.b)return;if(fl==null){thieu++;return}kq.push({may:m,pid,at,fl,xem,pt})}));
 kq.sort((a,b)=>l.x==='view'?b.xem-a.xem:(l.x==='it'?a.fl-b.fl:b.fl-a.fl)||b.xem-a.xem);return{tong:kq.length,thieu,ds:kq.slice(0,+l.n)}}
function taiLoc(){if(locBan)return;locBan=1;fetch('/app/api/hom-nay?phan=loc',{cache:'no-store',redirect:'manual'}).then(r=>{if(!r.ok)throw r.status;return r.json()}).then(r=>{
  Object.entries(r.may||{}).forEach(([m,d])=>{if(d.loc&&(!L[m]||d.luc>L[m].luc))L[m]=d});locHong=false;if(MA.some(m=>!L[m])&&r.dang&&++locLan<8)setTimeout(taiLoc,3000);else locLan=0}).catch(()=>{locHong=true;locLan=0}).finally(()=>{locBan=0;locLuc=Date.now();if(chon.loai==='loc')veLocKq()})}
function veLocKq(){const M=MA.filter(m=>!chon.may||m===chon.may),co=M.filter(m=>L[m]),mat=M.filter(m=>!L[m]),dangCho=locBan||locLan>0;
 if(!co.length){locChon=[];return dat('#loc-kq',dangCho||!locLuc?'<div class="tai">Đang lấy số…</div>':`<section class="the"><div class="nho">${locHong?'Chưa đọc được số. Kiểm tra mạng, trang sẽ tự thử lại.':'Chưa có số '+mat.join(', ')+'. Trang sẽ tự thử lại.'}</div></section>`)}
 const r=locNick(L,loc,chon.may),ng=co.map(m=>L[m].loc.ngay).filter(Boolean).sort()[0],chua=co.reduce((a,m)=>a+L[m].loc.chua,0);locChon=r.ds;
 dat('#loc-kq',`<section class="the"><h2>${r.tong?f(r.tong)+' nick đạt'+(r.tong>r.ds.length?', lấy '+f(r.ds.length)+' nick đầu':''):'Không có nick nào đạt'}</h2>${r.ds.length?`<button type="button" class="nut chep-loc">Chép ${f(r.ds.length)} link</button><div id="loc-tay"></div>`:'<div class="nho">Hạ mức lượt xem hoặc nới số profile.</div>'}
 ${mat.length?`<div class="luu-loc">${dangCho?'Đang lấy số':'Chưa có số'} ${mat.join(', ')}, danh sách này chưa gồm ${mat.join(', ')}.</div>`:''}
 ${r.ds.map((x,i)=>`<a class="hang" href="/nick?may=${encodeURIComponent(x.may)}&id=${x.pid}"><i>${i+1}</i><span class="g"><b>@${e(x.at)}</b><small>${e(x.may)} #${x.pid}${x.pt>=50?` · 1 bài chiếm ${x.pt}%`:''}</small></span><span class="p"><b>${f(x.fl)} follow</b><small>${f(x.xem)} lượt xem</small></span></a>`).join('')}
 <div class="nho cuoi-loc">Không có nick đã bán và nick buff. Lượt xem là tổng các bài máy đã đo${ng?', follow quét đến '+ngv(ng):''}.${r.thieu?` ${f(r.thieu)} nick đủ lượt xem nhưng chưa đọc được follow nên chưa xếp.`:''}${chua?` ${f(chua)} nick chưa đo được lượt xem.`:''}</div></section>`)}
function veLoc(){const o=(k,ten,ds)=>`<label>${ten}<select id="loc-${k}">${ds.map(([a,b])=>`<option value="${a}">${b}</option>`).join('')}</select></label>`,so=(k,ten,mau)=>`<label>${ten}<input id="loc-${k}" type="text" inputmode="numeric" maxlength="6" autocomplete="off" placeholder="${mau}"></label>`;
 dat('#ds',nutLoai()+(MA.length>1?nut('may',[['','Cả '+MA.length+' máy'],...MA.map(m=>[m,'Chỉ '+m])],'loc-may'):'')+`<section class="the o-loc">${o('v','Tổng lượt xem',LOCV)}${o('x','Xếp theo',LOCX)}${so('a','Từ profile số','đầu')}${so('b','Đến profile số','cuối')}${o('n','Lấy bao nhiêu',LOCN.map(n=>[n,n+' nick']))}</section><div id="loc-kq"></div>`);
 Object.keys(LOC0).forEach(k=>{const x=document.getElementById('loc-'+k);if(x&&x.value!==loc[k])x.value=loc[k]});   // khung ve lai (doi may) thi dien lai dieu kien dang chon
 if(Date.now()-locLuc>(MA.every(m=>L[m])?300000:20000))taiLoc();veLocKq()}
document.addEventListener('input',ev=>{const k=/^loc-([vxabn])$/.exec(ev.target.id||'')?.[1];if(!k)return;
 if(k==='a'||k==='b'){const so=ev.target.value.replace(/\D/g,'');if(so!==ev.target.value)ev.target.value=so}loc[k]=ev.target.value;try{localStorage.setItem('locNick',JSON.stringify(loc))}catch(x){}veLocKq()});
document.addEventListener('click',async ev=>{const b=ev.target.closest('.chep-loc');if(!b)return;const n=locChon.length,chu=locChon.map(x=>'tiktok.com/@'+x.at).join('\n');let ok=false;
 try{if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(chu);ok=true}}catch(x){}
 if(!ok){const a=document.createElement('textarea');a.value=chu;a.readOnly=true;document.body.appendChild(a);a.select();try{ok=document.execCommand('copy')}catch(x){}a.remove()}
 if(ok){const cu=b.textContent;b.textContent=`✅ Đã chép ${f(n)} link`;setTimeout(()=>b.textContent=cu,2500)}
 else document.getElementById('loc-tay').innerHTML=`<div class="nho">Máy không cho chép tự động. Giữ tay vào ô dưới, chọn tất cả rồi chép.</div><textarea readonly rows="6">${e(chu)}</textarea>`});
"""
CSS = """
.o-loc{display:grid;grid-template-columns:1fr 1fr;gap:10px}.o-loc label{font-size:13px;color:#475569;min-width:0}.o-loc label:last-child{grid-column:1/-1}.o-loc select,.o-loc input{display:block;width:100%;min-height:44px;margin-top:4px;padding:0 10px;border:1px solid #cbd5e1;border-radius:10px;background:#fff;color:#0f172a;font:16px system-ui}
.chep-loc{width:100%;min-height:46px;margin:0 0 8px;font-size:16px;cursor:pointer}#loc-kq{min-height:75vh}#loc-tay textarea{width:100%;font:16px/1.5 system-ui;border:1px solid #cbd5e1;border-radius:10px;padding:8px}.luu-loc{font-size:13.5px;color:#92400e;padding:4px 0 8px}.cuoi-loc{border-top:1px solid #f1f5f9;padding-top:10px}
"""
