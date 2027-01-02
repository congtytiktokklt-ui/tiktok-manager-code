"""Bang dieu phoi chi doc, chi nhung vao trang cua chu."""
HTML = """
<div id="chon-viec"><a href="/can-quyet">Cần quyết</a><a href="/can-quyet?muc=viec">Công việc</a></div>
<div id="doi" hidden>
<div class="the"><div class="cv-dau"><h2>Việc của đội</h2><button class="nut phu" id="cv-tai">Cập nhật</button></div>
<div class="nho" id="cv-luc" role="status">Đang đối chiếu các máy…</div>
<div class="cv-dau"><select id="cv-may" aria-label="Máy"></select><select id="cv-tt" aria-label="Trạng thái"></select></div></div>
<div id="cv-ds"></div></div>
"""
CSS = """
#chon-viec,#doi{max-width:1180px;margin:0 auto 12px;overflow-wrap:anywhere}
#chon-viec,.cv-dau{display:flex;gap:8px;align-items:center;justify-content:space-between}
#chon-viec a,#doi select{flex:1;min-width:0;text-align:center;padding:11px 5px;font:inherit;font-weight:600;color:#154c55;background:#e3f1ef;border:0;border-radius:12px;min-height:44px}
#chon-viec a{text-decoration:none}#doi>div>h2{font-size:16px;margin:16px 3px 9px}#chon-viec a[aria-current]{background:#0b6458;color:white}
#doi select{margin-top:12px;font-size:15px}
#doi .cv-dau h2{margin:0}
#doi .cv-muc{border-left:4px solid #739594}
#doi .cv-gap{border-color:#cb670b}
#doi .cv-muc b{display:block;margin:5px 0}
#doi .cv-muc a,#doi summary{display:block;padding:11px 0;min-height:44px;cursor:pointer;font-weight:600;color:#155c72}
#doi .cv-muc a{display:inline-block;padding-right:15px}
#doi .cv-nguon{background:#f1f5f9;border-radius:10px;padding:10px;margin:8px 0;line-height:1.5}
"""
JS = r"""
;(()=>{
 const viec=new URLSearchParams(location.search).get('muc')==='viec',el=id=>document.getElementById('cv-'+id);
 document.querySelectorAll('#chon-viec a')[+viec].setAttribute('aria-current','page');
 if(!viec)return;
 document.getElementById('noi').hidden=true;document.getElementById('doi').hidden=false;
 document.title=document.querySelector('.dau h1').textContent='Công việc';
 let tat=[],tuan=[],thieu=[];
 function loc(id,ds,ten){
  const o=el(id),cu=o.value;
  o.replaceChildren(new Option(ten,''),...ds.map(v=>new Option(v,v)));
  if(ds.includes(cu))o.value=cu;
 }
 function the(x,i){
  const url=x.tt==='Cần bạn'?'/can-quyet':x.ma==='phan_bien'?'/nghien-cuu?muc=gm':x.ma==='noi_dung'?'/nghien-cuu?muc=lv':x.vai==='Tăng trưởng'&&!x.ban?'/nghien-cuu?muc=tn':'';
  return `<article class="the cv-muc ${x.uu<2?'cv-gap':''}">
  <div class="nho">${e(x.cum||x.m.ma)} · ${e(x.vai)}${x.chu?' · '+e(x.chu):''} · ${e(x.tt)}${x.han?' · '+(x.han<homNayVN()&&x.uu<9?'Quá hạn ':'Hạn ')+e(x.han.split('-').reverse().join('/')):''}</div>
  <b>${i<3&&x.uu<9?(i+1)+'. ':''}${e(x.ten)}</b>
  <div class="cv-nguon">${e(x.bc||'Chưa có bằng chứng')}</div>
  ${e(x.tiep)}${x.ban?`<div class="nho">${e(x.ma)} · Bản ${Number(x.ban)}</div>`:''}${x.dat?`<div class="nho">Điều kiện đạt · ${e(x.dat)}</div>`:''}
  <div>${url?`<a href="${url}">Xem chi tiết →</a>`:''}<a href="${x.m.goc}/chat?nhap=${encodeURIComponent('Cùng xem việc '+x.ma+' trên '+(x.cum||x.m.ma)+' và kiểm lại bằng chứng. ')}">Bàn với AI</a></div></article>`
 }
 function ve(){
  const may=x=>!el('may').value||x.m.ma===el('may').value;
  let ds=tat.filter(x=>may(x)&&(!el('tt').value||x.tt===el('tt').value)),t=tuan.filter(may);
  const tran=ds.filter(x=>x.ma==='tran'&&!x.ban);
  if(tran.length>1){
   const g={...tran[0],cum:tran.map(x=>x.m.ma).join(' + '),bc:tran.map(x=>x.m.ma+' · '+x.bc).join(' / ')};
   ds=ds.flatMap(x=>x===tran[0]?[g]:tran.includes(x)?[]:[x])
  }
  const nhom=ds.filter(x=>x.uu<9),xong=ds.filter(x=>x.uu>=9);
  const so=el('tt').value==='Đã kiểm'?0:Math.min(3,nhom.length);
  dat('#cv-ds',`${so?'<h2>Ưu tiên trước</h2>':ds.length?'':'<div class="the">'+(thieu.length?'Chưa đủ dữ liệu':'Không có việc phù hợp')+'</div>'}
  ${nhom.slice(0,so).map(the).join('')}
  ${nhom.length>so?`<details data-k="cho"><summary>Việc tiếp theo (${nhom.length-so})</summary>${nhom.slice(so).map(x=>the(x,9)).join('')}</details>`:''}
  ${xong.length?`<details data-k="dat" ${nhom.length?'':'open'}><summary>Đã kiểm (${xong.length})</summary>${xong.map(x=>the(x,9)).join('')}</details>`:''}
  <section class="the"><h2>7 ngày qua · Sổ bàn giao</h2>
  ${t.map(x=>`<div class="dong"><b>${e(x.m.ma)} · ${e(x.vai)}</b><br>${x.so} việc · ${x.dat} đạt · ${x.tra} lượt trả lại<div class="nho">${x.thieu?'Chưa đủ chi phí · thiếu '+x.thieu+' lượt':'Chi phí'}${x.phi||!x.thieu?' · đã ghi '+x.phi.toLocaleString('vi-VN')+' ₫':''}</div></div>`).join('')||'<div class="nho">Chưa có lượt bàn giao được ghi nhận.</div>'}</section>`)
 }
 async function taiViec(){
  if(el('tai').disabled)return;
  el('tai').disabled=true;
  try{
   const ds=await Promise.all(DS_MAY.map(async m=>{
    const c=new AbortController(),h=setTimeout(()=>c.abort(),18000);
    try{const r=await fetch(m.goc+'/app/api/cong-viec',{cache:'no-store',signal:c.signal,redirect:'manual'});
     if(r.ok){const d=await r.json();if(d.may===m.ma&&Array.isArray(d.ds))return d}
    }catch(_){}finally{clearTimeout(h)}return null
   }));
   tat=[];tuan=[];thieu=[];
   el('luc').textContent=ds.map((d,i)=>{
    const m=DS_MAY[i];
    if(!d){thieu.push(m.ma);return m.ma+' chưa kết nối'}
    if(d.thieu.length)thieu.push(m.ma);
    tat.push(...d.ds.map(x=>({...x,m})));tuan.push(...d.tuan.map(x=>({...x,m})));
    return m.ma+' '+d.luc.slice(11)+(d.thieu.length?' thiếu '+d.thieu.join(', '):'')
   }).join(' · ');
   tat.sort((a,b)=>a.uu-b.uu||(a.han||'9999').localeCompare(b.han||'9999'));
   loc('may',DS_MAY.map(m=>m.ma),'Tất cả máy');loc('tt',[...new Set(tat.map(x=>x.tt))],'Mọi trạng thái');ve()
  }finally{el('tai').disabled=false}
 }
 el('tt').onchange=el('may').onchange=ve;el('tai').onclick=taiViec;taiViec();
 setInterval(()=>{if(!document.hidden)taiViec()},60000)
})();
"""
