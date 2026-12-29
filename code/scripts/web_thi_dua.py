# -*- coding: utf-8 -*-
"""TRANG THI DUA (/thi-dua, 29/12/2026): ti so hai may, tung mon, thang tung ngay, nick moi qua 1.000, meo dang thu. So: thi_dua.cho_web(). CHI DOC.
So nhet san vao trang (neu may da tinh) → mo la co ngay; sau do 5 phut hoi lai 1 lan khi dang xem."""
from __future__ import annotations

import json

JS = r"""
const f=(n,k=2)=>n==null?'…':Number(n).toLocaleString('vi-VN',{maximumFractionDigits:k}),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),ngv=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'';
const MAU=['m0','m1','m2','m3'],DV={fl:v=>'+'+f(v),k1:v=>f(v),tien:v=>f(v)+' lần',view:v=>f(v,0),loi:v=>f(v,1)+'%'};
const cachNgay=(a,b)=>Math.round((Date.parse(b)-Date.parse(a))/864e5),homNay=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date());
function ve(d){const M=d.can,mau=m=>MAU[M.indexOf(m)%4],k=d.ky,tong=M.reduce((a,m)=>a+(d.diem[m]||0),0),nay=homNay(),
  xep=[...M].sort((a,b)=>d.diem[b]-d.diem[a]),hon=d.diem[xep[0]]-(d.diem[xep[1]]||0),
  cau=!d.da_cham?'Chưa đủ số để chấm':d.dan?(k.pha==='xong'?`${xep[0]} thắng, hơn ${f(hon)} điểm`:`${xep[0]} đang dẫn ${f(hon)} điểm`):'Đang hoà',
  con=cachNgay(nay,k.pha==='thu'?d.bat_dau:d.chot),
  pha=k.pha==='thu'?`Chạy thử trên 7 ngày qua. Trận thật từ ${ngv(d.bat_dau)} đến ${ngv(d.chot)}${con>0?', còn '+f(con)+' ngày':''}.`:k.pha==='dau'?(d.ngay.length?`Tính từ ${ngv(k.tu)}, chốt ${ngv(d.chot)}${con>0?', còn '+f(con)+' ngày':', chốt hôm nay'}.`:'Trận đã bắt đầu. Có điểm sau lượt quét sáng mai.'):`Đã chốt ngày ${ngv(d.chot)}.`;
 let h=`<section class="the td-dau"><div class="td-so">${M.map((m,i)=>`${i?'<u>–</u>':''}<div class="${mau(m)}"><span>${e(m)}</span><b>${f(d.diem[m])}</b></div>`).join('')}</div>
 <div class="td-thanh">${tong?M.map(m=>`<i class="${mau(m)}" style="width:${100*d.diem[m]/tong}%"></i>`).join(''):''}</div><div class="td-cau">${cau}</div><div class="td-pha">${pha}${d.da_cham&&d.da_cham<100?` Mới chấm được ${f(d.da_cham)}/100 điểm.`:''}</div></section>`;
 if(d.thieu.length)h+=`<section class="the"><b class="xuong">Chưa có số ${e(d.thieu.join(', '))}</b><div class="nho">Máy đó không trả lời, nên chưa chấm môn nào.</div></section>`;
 h+=`<section class="the"><h2>Từng môn</h2>${d.mon.map(x=>{const co=Object.values(x.so).filter(v=>v!=null),mx=Math.max(...co.map(Math.abs),.0001);
  return `<div class="td-mon"><div class="td-ten"><span><b>${e(x.ten)}</b><small>${e(x.nho)}</small></span><em>${f(x.diem)} điểm</em></div>
  ${M.map(m=>{const v=x.so[m],t=x.thang===m;return `<div class="td-hang${t?' t':''}"><span>${e(m)}</span><div><i class="${mau(m)}" style="width:${v==null?0:Math.max(2,100*Math.abs(v)/mx)}%"></i></div><b>${v==null?'chưa có':DV[x.ma](v)}</b><s>${t?'✓':''}</s></div>`}).join('')}${x.thang===''?'<div class="nho">Bằng nhau, chia đôi điểm.</div>':x.thang==null?'<div class="nho">Chưa đủ số nên chưa chấm.</div>':''}</div>`}).join('')}</section>`;
 if(d.lat&&k.pha!=='xong')h+=`<section class="the"><h2>Cơ hội cho ${e(d.lat.may)}</h2>Môn dễ gỡ nhất là <b>${e(d.lat.ten.toLowerCase())}</b>: đang ${DV[d.lat.ma](d.lat.tu)}, cần ${d.lat.ma==='loi'?'xuống dưới':'vượt'} ${DV[d.lat.ma](d.lat.den)}.</section>`;
 if(d.ngay.length){const dem=Object.fromEntries(M.map(m=>[m,d.ngay.filter(x=>x.thang===m).length]));
  h+=`<section class="the"><h2>Thắng từng ngày</h2><div class="nho">Theo follow tăng mỗi nick, cùng nhóm tuổi. ${M.map(m=>`${e(m)} thắng ${f(dem[m])} ngày`).join(', ')}.</div>
  <div class="td-ngay">${d.ngay.slice(-31).map(x=>`<div><i class="${x.thang?mau(x.thang):''}">${x.thang?e(x.thang):x.thang===''?'hoà':'–'}</i><small>${ngv(x.ngay)}</small></div>`).join('')}</div></section>`}
 const q=M.flatMap(m=>(d.qua[m]||[]).map(x=>({m,p:x[0],fl:x[1],cu:x[2],at:x[3]}))).sort((a,b)=>b.fl-a.fl);
 h+=`<section class="the"><h2>Nick mới qua 1.000 follow</h2>${q.length?q.slice(0,5).map(dongQ).join('')+(q.length>5?`<details data-k="q"><summary>Xem thêm ${f(q.length-5)} nick</summary>${q.slice(5).map(dongQ).join('')}</details>`:''):'<div class="nho">Chưa có nick nào trong kỳ này.</div>'}</section>`;
 function dongQ(x){return `<a class="td-q" href="/nick?may=${encodeURIComponent(x.m)}&id=${Number(x.p)}"><i class="${mau(x.m)}">${e(x.m)}</i><span><b>${x.at?'@'+e(x.at):'#'+Number(x.p)}</b><small>đầu kỳ ${f(x.cu)}</small></span><b>${f(x.fl)}</b></a>`}
 const chay=M.flatMap(m=>(d.meo[m]||[]).map(x=>({...x,m}))),dong=x=>`<div class="td-meo"><i class="${mau(x.m)}">${e(x.m)}</i><span><b>${e(x.ten_gon)}</b><small>${x.T!=null&&x.C!=null?`${e(x.ten_chinh)}: thử ${f(x.T)}${e(x.don_vi||'')}, giữ nguyên ${f(x.C)}${e(x.don_vi||'')}`:x.da_chot?'Đã áp dụng':'Chưa đủ số'}${!x.da_chot&&x.ngay_so?' · chốt '+ngv(x.ngay_so):''}</small></span></div>`,
  dang=chay.filter(x=>!x.da_chot),an=chay.filter(x=>x.da_chot);
 h+=`<section class="the"><h2>Mẹo đang thử</h2>${dang.map(dong).join('')||'<div class="nho">Chưa máy nào thử mẹo mới.</div>'}${an.length?`<h3>Mẹo đã thắng, cả hai máy cùng dùng được</h3>${an.map(dong).join('')}`:''}<a class="nut phu" href="/nghien-cuu?muc=tn">Xem thử nghiệm</a></section>`;
 h+=`<section class="the"><details data-k="luat"><summary>Luật và cách chấm</summary><div class="nho td-luat"><p>Máy tự chấm bằng số quét thật, không máy nào nhập tay được. Thắng môn nào lấy trọn điểm môn đó.</p><p>Không tính nick buff và nick đã bán. Nick bị xoá hoặc bị khoá giữa kỳ vẫn tính là không tăng, nên bỏ nick yếu không làm đẹp số.${M.some(m=>d.mat[m])?' Kỳ này: '+M.filter(m=>d.mat[m]).map(m=>e(m)+' '+f(d.mat[m])+' nick').join(', ')+'.':''}</p><p>Tuổi nick tính từ ngày đầu tiên máy thấy nick, đổi kênh không làm nick trẻ lại.</p><p>Được dùng mọi mẹo để tăng view và follow thật. Không hại máy kia, không số giả, mẹo hay phải chia cho nhau.</p>
 ${d.tuoi.length?`<table><tr><th>Follow tăng/nick/ngày</th>${M.map(m=>`<th>${e(m)}</th>`).join('')}</tr>${d.tuoi.map(t=>`<tr><td>${e(t.ten)}</td>${M.map(m=>`<td>${f(t.so[m])}</td>`).join('')}</tr>`).join('')}</table><p>Điểm môn follow là trung bình đều các nhóm tuổi trên. Nhóm nào một máy chưa đủ nick thì chưa đem ra so.</p>`:''}</div></details>
 <div class="nho">Số tính lúc ${Object.entries(d.luc).map(([m,l])=>e(m)+' '+e(l.slice(11))+(l.slice(0,10)===nay?'':' ngày '+ngv(l))).join(', ')}.</div></section>`;
 dat('#td',h)}
let ban=0;function tai(){if(ban||document.visibilityState==='hidden')return;ban=1;const c=new AbortController(),t=setTimeout(()=>c.abort(),30000);
 fetch('/app/api/thi-dua',{cache:'no-store',redirect:'manual',signal:c.signal}).then(r=>{if(!r.ok)throw r.status;return r.json()}).then(ve).catch(()=>{if(!BAN_DAU&&!document.querySelector('#td .td-dau'))dat('#td','<section class="the">Chưa tải được tỉ số. Trang sẽ tự thử lại.</section>')}).finally(()=>{clearTimeout(t);ban=0})}
if(BAN_DAU)ve(BAN_DAU);tai();setInterval(tai,300000);document.addEventListener('visibilitychange',tai);
"""
CSS = """
main>*{max-width:760px;margin-inline:auto}#td{min-height:75vh}
.m0{--c:#0f766e;--s:#5eead4}.m1{--c:#c2410c;--s:#fdba74}.m2{--c:#4338ca;--s:#a5b4fc}.m3{--c:#a16207;--s:#fde047}
.td-dau{background:#0f2f36;color:#fff;text-align:center;padding:18px 14px}.td-so{display:flex;justify-content:center;align-items:flex-end;gap:18px}.td-so div{min-width:92px}
.td-so span{display:block;font-size:15px;font-weight:600;color:var(--s)}.td-so b{font-size:52px;line-height:1.05;font-variant-numeric:tabular-nums}.td-so u{text-decoration:none;font-size:34px;color:#8fb0b5;padding-bottom:8px}
.td-thanh{display:flex;gap:3px;height:10px;margin:12px 0 10px;border-radius:5px;overflow:hidden;background:#ffffff22}.td-thanh i{display:block;background:var(--s)}.td-cau{font-size:18px;font-weight:700}.td-pha{font-size:13.5px;color:#cfe3e4;margin-top:4px}
.td-mon{padding:11px 0;border-top:1px solid #f1f5f9}h2+.td-mon{border-top:0;padding-top:2px}.td-ten{display:flex;justify-content:space-between;gap:10px;margin-bottom:5px}.td-ten b{font-size:15.5px}.td-ten small{display:block;color:#64748b;font-size:13px}.td-ten em{font-style:normal;font-size:13px;color:#475569;white-space:nowrap;padding-top:2px}
.td-hang{display:grid;grid-template-columns:28px 1fr minmax(72px,auto) 16px;gap:8px;align-items:center;min-height:28px;font-size:14.5px;color:#475569}.td-hang div{height:12px}.td-hang div i{display:block;height:100%;border-radius:6px;background:var(--c);opacity:.38}.td-hang.t{color:#0f172a;font-weight:700}.td-hang.t div i{opacity:1}
.td-hang b{text-align:right;font-weight:inherit;white-space:nowrap;font-variant-numeric:tabular-nums}.td-hang s{text-decoration:none;color:#15803d}
.td-ngay{display:grid;grid-template-columns:repeat(7,1fr);gap:8px 6px;margin-top:10px;text-align:center}.td-ngay i{display:block;font-style:normal;font-weight:700;font-size:14px;line-height:34px;border-radius:9px;color:#fff;background:var(--c,#94a3b8)}.td-ngay small{font-size:12.5px;color:#64748b}
.td-q,.td-meo{display:grid;grid-template-columns:38px minmax(0,1fr) auto;gap:10px;align-items:center;min-height:52px;padding:7px 0;border-top:1px solid #f1f5f9;color:inherit;text-decoration:none}h2+.td-q,h2+.td-meo,h3+.td-meo{border-top:0}
.td-q>i,.td-meo>i{font-style:normal;font-weight:700;font-size:13px;line-height:26px;text-align:center;border-radius:8px;color:#fff;background:var(--c)}.td-q span b,.td-meo span b{display:block;font-size:15px;font-weight:600;overflow-wrap:anywhere}.td-q small,.td-meo small{display:block;color:#64748b;font-size:13px}.td-q>b{font-variant-numeric:tabular-nums}
.the h3{font-size:14px;margin:12px 0 0;color:#475569}#td .nut{display:inline-flex;align-items:center;min-height:44px}#td summary{min-height:44px}.td-luat{line-height:1.55}.td-luat p{margin:0 0 8px}.td-luat table{width:100%;border-collapse:collapse;font-size:14px;margin:4px 0 8px}.td-luat th,.td-luat td{text-align:right;padding:7px 4px;border-top:1px solid #f1f5f9}.td-luat th:first-child,.td-luat td:first-child{text-align:left}
"""


def trang(admin: bool, qua_internet: bool) -> bytes:
    import web_app, web_do
    x = web_do._nho.get("thi_dua")   # chi dung so da tinh san: khong bat dien thoai cho may tinh / hoi may kia
    bd = json.dumps(x[1] if x else None, ensure_ascii=False).replace("<", "\\u003c")
    return web_app.khung("Thi đua", '<div id="td"><div class="tai">Đang tính tỉ số…</div></div>', "them", admin, qua_internet, js=f"const BAN_DAU={bd};" + JS, css_them=CSS)
