# -*- coding: utf-8 -*-
"""So chi tiet theo chu de, tach khoi tab Nghien cuu 25/12/2026 (nguoi dung che roi: tab do chi con ket luan).
- /nick?muc=ra-soat      ra soat nick follow thap, goi y doi chu de (chi de xuat, khong doi gi)
- /chi-tiet?muc=chu-de   so tung chu de, tung ngach, chu de dang thu, lich su doi trong so
CHI DOC /app/api/chu-de, /app/api/kiem-soat."""
from __future__ import annotations

JS_DAU = r"""
const f=(n,d=0)=>n==null?'–':Number(n).toLocaleString('vi-VN',{maximumFractionDigits:d}),$=s=>document.querySelector(s),
 e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])),
 ngayGon=s=>/^\d{4}-\d\d-\d\d$/.test(s||'')?s.slice(8)+'/'+s.slice(5,7):s||'',
 phHoa=s=>s?s[0].toUpperCase()+s.slice(1):'',phCuoi=s=>phHoa(vn(s).split(' › ').pop());
/* 1 dong bam mo ra duoc: ten + chu nho ben trai, nhan hoac ngay ben phai */
const hang=(k,ten,nho,phai,than)=>`<details class="hg" data-k="${e(k)}"><summary><span class="g"><b>${ten}</b>${nho?`<small>${nho}</small>`:''}</span>${phai||''}</summary><div class="hg-t">${than}</div></details>`;
"""

JS_CD = r"""
function deXuat(ds){
 return `<section class="the danh-sach"><h2>Tăng đều qua hai kỳ 3 ngày</h2>
 <div class="nho">Tỷ lệ nick tăng cao hơn các nhóm cùng tuổi trên từng máy trong cả hai kỳ. Mỗi kỳ có ít nhất 15 nick giữ nguyên kênh. Cần thử có đối chứng trước khi nhân rộng.</div>
 <div class="ds-cd">${ds.map((d,i)=>{
 const nhom=d?.de_xuat||[];
 return `<div class="goiy"><h2>${e(DS_MAY[i].ma)} <small>${e(ngayGon(d?.ngay_quet))}</small></h2>
 ${!d?.du_quet?'Chưa đủ dữ liệu quét hôm nay':!nhom.length?'Chưa có nhóm đủ điều kiện':nhom.slice(0,5).map(x=>
 `<div class="dong"><b>${e(vn(x.ngach||x.cd))}</b>${x.ngach?' · '+e(vn(x.cd)):''}
 <div class="nho">${f(x.tang)}/${f(x.mau)} nick tăng · ${f(x.nhanh)} tăng từ 10/ngày · ${x.lech>0?'+':''}${f(x.lech,1)} điểm % so với nhóm khác cùng tuổi</div></div>`).join('')}</div>`
 }).join('')}</div>
 <details data-k="tinh"><summary>Cách chọn nhóm</summary><div class="nho">Điểm mỗi kỳ lấy 70% chênh lệch tỷ lệ nick tăng và 30% chênh lệch tỷ lệ tăng từ 30 follow trong 3 ngày. Nhân với số nick chia cho số nick cộng 20 để giảm ảnh hưởng của mẫu nhỏ. Hiện tối đa 5 nhóm có điểm dương cả hai kỳ và bình quân từ 2 điểm, ưu tiên ngách cụ thể.</div></details></section>`
}
let locRaSoat='',raSoatGan=[];
function raSoatHTML(ds){
 raSoatGan=ds;
 const tim=locRaSoat.trim().replace(/^#/,'').toLowerCase();
 const dong=(x)=>`<div class="dong" style="overflow-wrap:anywhere"><b>${nk(x.may,x.pid)} · ${e(x.ten_nho||vn(x.cd)||'Chưa rõ chủ đề')}</b>
  ${x.doi?'<span class="len"> → '+(x.thu?'Thử ':'')+e(vn(x.doi))+'</span>':''}
  <div>${x.tang>0?'+':''}${f(x.tang)} follow/7 ngày · ${f(x.bai)} bài · ${f(x.xem)} lượt xem</div>
  <div class="nho">${e(x.kenh)} · ${f(x.fl)} follow hiện tại · ${e(x.ly_do)}</div>
  ${x.doi?'<div class="nho">'+f(x.so_tang)+'/'+f(x.mau)+' nick ở nhóm đích tăng, trung vị +'+f(x.tv,1)+'/tuần'+(x.goi?'<br>Ngách gợi ý · '+e(x.goi.ten)+' ('+f(x.goi.mau)+' nick, trung vị +'+f(x.goi.tv,1)+')':'')+'</div>':''}</div>`;
 const may=ds.map((d,i)=>{
  const r=d?.ra_soat,ma=DS_MAY[i].ma;
  if(!r||r.loi_doc)return `<div class="the"><b>${e(ma)}</b><div class="nho">Chưa đủ dữ liệu rà soát${r?.loi_doc?' · '+e(r.loi_doc):''}</div></div>`;
  const dsNick=(r.ds||[]).map(x=>({...x,may:ma})), uu=dsNick.filter(x=>x.uu_tien), thu=dsNick.filter(x=>x.thu), theo=dsNick.filter(x=>!x.uu_tien&&!x.thu);
  const khop=x=>!tim||String(x.pid)===tim;
  const hien=(a)=>{const b=a.filter(khop);return b.slice(0,4).map(dong).join('')+(b.length>4?'<details><summary>Xem '+f(b.length-4)+' nick còn lại</summary>'+b.slice(4).map(dong).join('')+'</details>':'')||'<div class="nho">Không có nick phù hợp.</div>'};
  const nhom=(a)=>a.map(x=>`${e(vn(x.cd))} (${f(x.mau)} nick · trung vị ${f(x.tv,1)}/7 ngày)`).join(' · ');
  return `<section class="the danh-sach"><h3>${e(ma)} · ${e(ngayGon(r.tu))} đến ${e(ngayGon(r.den))}</h3>
   <div><b class="xuong">${f(uu.length)} ưu tiên xem đổi</b> · ${f(thu.length)} có hướng thử · ${f(theo.length)} theo dõi</div>
   <div class="nho">${f(r.du)}/${f(r.tong)} nick đủ điều kiện xét · ${f(r.giu)} giữ nguyên · ${f(r.thieu)} mới hoặc thiếu số · ${f(r.loi)} nghi lỗi vận hành</div>
   <details ${uu.length&&(!tim||uu.some(khop))?'open':''}><summary>Ưu tiên xem đổi (${f(uu.length)})</summary>${hien(uu)}</details>
   ${thu.length?`<details ${(!tim&&!uu.length)||(tim&&thu.some(khop))?'open':''}><summary>Có hướng thử (${f(thu.length)})</summary><div class="nho">Chỉ nên thử ít nick, chưa có bằng chứng tăng đều.</div>${hien(thu)}</details>`:''}
   <details ${tim&&theo.some(khop)?'open':''}><summary>Theo dõi thêm (${f(theo.length)})</summary>${hien(theo)}</details>
   <details ${tim&&(r.loi_ids||[]).some(p=>String(p)===tim)?'open':''}><summary>Lỗi vận hành và nhóm chủ đề</summary>
    <div class="nho">Nghi lỗi vận hành · ${(r.loi_ids||[]).filter(p=>!tim||String(p)===tim).map(p=>nk(ma,p)).join(', ')||'chưa có'}</div>
    <div class="nho">Chủ đề mạnh · ${nhom(r.manh||[])||'chưa đủ số'}</div>
    <div class="nho">Chủ đề yếu · ${nhom(r.yeu||[])||'chưa đủ số'}</div>
   </details><details><summary>Cách tính</summary><div class="nho">${e(r.ghi_chu||'')}</div></details></section>`;
 });
 return `<section class="the danh-sach"><h2>Rà soát follow thấp</h2>
  <div class="nho">Chỉ đề xuất, chưa đổi kênh hay lịch. Số liệu từng máy, không dự báo mức tăng.</div>
  <form id="form-ra-soat"><label class="nho">Tra mã nick <input id="tim-ra-soat" inputmode="numeric" placeholder="Ví dụ 369" value="${e(locRaSoat)}" style="display:block;width:100%;max-width:260px;padding:8px;margin:5px 0"></label>
   <button type="submit" class="nut phu">Tra nick</button></form>
  <div class="ds-cd">${may.join('')}</div></section>`;
}
document.addEventListener('input',ev=>{if(ev.target.id==='tim-ra-soat')locRaSoat=ev.target.value});
document.addEventListener('submit',ev=>{if(ev.target.id==='form-ra-soat'){ev.preventDefault();locRaSoat=ev.target.querySelector('input').value;const a=ev.target.closest('section');if(a)a.outerHTML=raSoatHTML(raSoatGan)}});
function veCD(ds){/* gop cac may: cong nick/bai, trung binh co trong so */
 const g=new Map(),ngay=new Set(ds.filter(Boolean).map(d=>d.ngay_quet));
 const coCu=ds.some(d=>d&&!d.ngay_quet);
 if(coCu&&ds.some(d=>d?.ngay_quet)){
  return '<div class="the danh-sach">Chỉ xếp các máy có số mới. Máy còn lại chưa có dữ liệu cùng định dạng.</div>'+veCD(ds.map(d=>d?.ngay_quet?d:null))
 }
 const cungNgay=ngay.size===1&&!ngay.has(undefined);
 ds.forEach((d,i)=>(d?.ds||[]).forEach(x=>{
  if(!g.has(x.chu_de))g.set(x.chu_de,{...x,nick:0,bai:0,_v:0,_1k:0,_fl:0,_nfl:0,_tang:0,_ng:new Map(),_top:[],may:[],chiTiet:[]});
  const o=g.get(x.chu_de),ma=DS_MAY[i].ma;
  o.nick+=x.nick;o.bai+=x.bai;o.may.push(ma);
  if(x.n_view){o._v+=x.n_view;o._1k+=x.pt_1k*x.n_view}
  if(x.fl_ngay!=null&&x.n_fl){o._fl+=x.fl_ngay*x.n_fl;o._nfl+=x.n_fl;o._tang+=x.n_tang??0}
  o.chiTiet.push(`${e(ma)} · ${f(x.n_tang)}/${f(x.n_fl)} nick tăng · Trung vị ${f(x.fl_trung_vi,2)} follow/ngày và ${f(x.view_tv)} lượt xem sau 48 giờ${x.xu_huong_pt==null?'':' · '+(x.xu_huong_pt>0?'+':'')+f(x.xu_huong_pt,1)+'% so với tuần trước'}`);
  if(x.theo_tuoi?.length)o.chiTiet.push('Tuổi từ bài đầu · '+x.theo_tuoi.map(a=>`${e(a.nhom)} ngày · ${f(a.tang)}/${f(a.mau)} tăng, ${f(a.nhanh)} tăng từ 10/ngày`).join('<br>'));
  (x.ngach||[]).forEach(n=>{
    if(!o._ng.has(n.ngach))o._ng.set(n.ngach,{ngach:n.ngach,nick:0,_f:0,_n:0});
    const q=o._ng.get(n.ngach);q.nick+=n.nick;
    if(n.fl_ngay!=null&&n.n_fl){q._f+=n.fl_ngay*n.n_fl;q._n+=n.n_fl}
  });
  o._top.push(...(x.top_nick||[]).map(t=>({...t,may:ma})))
 }));
 const R=Array.from(g.values(),o=>({...o,pt_1k:o._v?o._1k/o._v:null,fl_ngay:cungNgay&&o._nfl?o._fl/o._nfl:null,
    tyLe:cungNgay&&o._nfl?100*o._tang/o._nfl:null})).sort((a,b)=>(b.tyLe??-1)-(a.tyLe??-1)||b._nfl-a._nfl);
 const lon=R.filter(o=>o._nfl>=15),nho=R.filter(o=>o._nfl<15);
 const dong=o=>`<details class="dong"><summary style="color:inherit"><b>${e(vn(o.chu_de))}</b>
 <div class="nho">${o.tyLe==null?'Chưa đủ số so sánh':`<b class="len">${f(o.tyLe,1)}%</b> tăng · ${f(o._tang)}/${f(o._nfl)} nick · TB ${f(o.fl_ngay,2)} follow/ngày`}</div>
 <div class="thanh"><i style="width:${o.tyLe||0}%;background:#0f8a77"></i></div></summary>
 <div class="nho">${o.chiTiet.join('<br>')}<br>${f(o.pt_1k,1)}% bài đạt 1.000 lượt xem sau 48 giờ</div>
 ${o._ng.size?`<div class="nho" style="margin-top:6px">Ngách · ${[...o._ng.values()].sort((a,b)=>b._n-a._n).map(q=>`${e(vn(q.ngach))} <b>${q.nick}</b> nick${q._n&&cungNgay?' · '+f(q._f/q._n,1)+' follow/ngày ('+q._n+' nick có số)':''}`).join(' | ')}</div>`:''}
  ${o._top&&o._top.length?`<div class="nho">Nick mạnh nhất: ${o._top.sort((a,b)=>b.fl_ngay-a.fl_ngay).slice(0,3).map(t=>`${nk(t.may,t.pid)} (${t.may}) +${f(t.fl_ngay,1)}/ngày ${e(t.kenh||'')}`).join(' · ')}</div>`:''}
  ${o.nhan_cu?`<div class="nho">Nhãn cũ lúc gắn kênh: ${Object.entries(o.nhan_cu).map(([k,v])=>e(vn(k))+' '+v).join(', ')}</div>`:''}
  <div class="nho" style="margin-top:6px">Trọng số đăng: <b>${o.trong_so??'–'}</b> · ${o.bai} bài/10 ngày · máy ${[...new Set(o.may)].join(', ')}${o.ly_do?'<br>📝 '+e(o.ly_do):''}</div></details>`;
 const d0=ds.find(x=>x)||{},th=[].concat(...ds.map(d=>d?d.dang_thu||[]:[])),ls=[].concat(...ds.map(d=>d?d.lich_su||[]:[])).slice(0,10);
 const no=[].concat(...ds.map((d,i)=>d?(d.nick_no||[]).map(x=>({...x,may:DS_MAY[i].ma})):[])).sort((a,b)=>b.fl_ngay-a.fl_ngay).slice(0,12);
 const lech=ds.reduce((a,d)=>a+(d?d.lech_nhan||0:0),0),tsn=ds.reduce((a,d)=>a+(d?d.so_nick||0:0),0);
 return deXuat(ds)+`<div class="the danh-sach"><h2>Tỷ lệ nick tăng follow trong 3 ngày</h2>
 <div class="nho">${cungNgay?'Đến '+e(d0.ngay_quet):'Thiếu hoặc lệch ngày quét, xem riêng từng máy'} · ${ds.filter(Boolean).length}/${ds.length} máy. Xếp theo tỷ lệ tăng trong nhóm có từ 15 nick đủ số. Tuổi nick và lịch đăng có thể khác nhau. Chạm để xem từng máy và ngách.</div>
 <div class="ds-cd">${lon.slice(0,8).map(dong).join('')}</div>${lon.length>8?`<details data-k="cd-them"><summary>Xem ${f(lon.length-8)} chủ đề còn lại</summary>${lon.slice(8).map(dong).join('')}</details>`:''}</div>`+
  `<details class="the" data-k="nho"><summary>Chưa đủ 15 nick có số (${nho.length} chủ đề)</summary>${nho.map(dong).join('')}</details>`+
  (no.length?`<details class="the" data-k="noi-bat"><summary>Nick nổi bật trong 3 ngày</summary>${no.map(x=>`<div class="dong"><b>${nk(x.may,x.pid)}</b> ${x.may} · <b>+${f(x.fl_ngay,1)} follow/ngày</b> · ${e(vn(x.chu_de)||'?')} › ${e(vn(x.ngach)||'?')}<br><small>${e(x.kenh||'')}${x.nhan_cu&&x.nhan_cu!==x.chu_de?' · nhãn cũ: '+e(vn(x.nhan_cu)):''}</small></div>`).join('')}</details>`:'')+
  (th.length?`<details class="the"><summary>📋 Danh sách chủ đề thử (${th.length})</summary>${th.map(x=>`<div class="dong"><b>${e(vn(x.chu_de))}</b> <span class="nhan ${x.trang_thai==='bo'?'n-ngang':'n-chay'}">${e(x.trang_thai)}</span><br><small>từ ${e(x.bat_dau_thu||x.bat_dau||'')} · ${e(x.ly_do||'')}</small></div>`).join('')}</details>`:'')+
  (ls.length?`<details class="the"><summary>🕘 Thay đổi chủ đề gần đây</summary>${ls.map(x=>`<div class="dong"><b>${e(vn(x.chu_de))}</b>: ${e(x.tu)} → ${e(x.toi)}<br><small>${e(x.ngay)} · ${e(x.so_lieu||'')}</small></div>`).join('')}</details>`:'')+
  `<div class="nho">Số lúc ${e(d0.luc||'')} · trọng số cập nhật ${e(d0.cap_nhat_trong_so||'?')}</div>`}
"""

JS_NGACH = r"""
const kyNick=a=>a.map(x=>`${nk(x.may,x.pid)} ${x.cu!=null?f(x.cu,1)+' → ':''}<b class="${x.cu!=null&&x.fl<x.cu?'xuong':'len'}">${f(x.fl,1)}</b>`).join(' · ');
function kyNgach(x){const mot=x.mot_nick>=60;
 return `<details class="ky-n" data-k="ks-${e(x.ten)}"><summary><div class="ky-t"><b>${e(phCuoi(x.ten))}</b>${mot?' <span class="nhan n-som">Nhờ 1 nick</span>':''}
 <div class="nho">${f(x.kha)}/${f(x.nick)} nick lên từ 3 follow/ngày, ${f(x.dung)} đứng im.${x.len+x.xuong?` So tuần trước: <span class="len">${f(x.len)} nhanh hơn</span>, <span class="xuong">${f(x.xuong)} chậm lại</span>.`:''}</div></div></summary>
 <div class="nho">${x.view!=null?`Bài thường ${f(x.view)} xem sau 48 giờ, tuần trước ${f(x.view_cu)}. `:''}${mot?`${f(x.mot_nick)}% follow tăng thêm là của 1 nick, nên chưa chắc cả ngách tốt. `:''}Đang dùng ${f(x.kenh)} kênh nguồn.</div>
 ${x.dau.length?`<div class="nho">Lên nhất (follow/ngày): ${kyNick(x.dau)}</div>`:''}${x.roi.length?`<div class="nho">Chậm lại nhiều nhất: ${kyNick(x.roi)}</div>`:''}</details>`}
function kyBang(d){if(!d)return '';
 const muc=(m,t)=>{const a=d.ngach.filter(x=>x.loai===m);return a.length?`<h3>${t} (${a.length})</h3>${a.map(kyNgach).join('')}`:''};
 return `<details class="the" data-k="ks-bang"><summary><b>Số từng ngách</b></summary>${muc('manh','Đang tốt')}${muc('tut','Có dấu hiệu tụt')}${muc('deu','Bình thường')}${muc('yeu','Yếu')}${muc('it_so','Dưới 8 nick, chưa xếp')}
 <h3>Cách xếp</h3><div class="nho">Đang tốt: tỷ lệ nick lên tốt cao hơn mức chung ít nhất 1,4 lần và không đứng im nhiều hơn.<br>Có dấu hiệu tụt: nick chậm lại nhiều hơn nick nhanh hơn, tệ hơn rõ so với ngách khác, lặp ít nhất 2 trong 3 ngày gần nhất.<br>Yếu: tỷ lệ nick lên tốt chỉ bằng nửa mức chung.<br>Máy chỉ báo, không tự đổi kênh theo bảng này.</div></details>`}
"""


def trang_ra_soat(admin: bool, qua_internet: bool) -> bytes:
    import web_app as wa
    js = ("layMay('chu-de',ds=>dat('#noi',ds.some(Boolean)?raSoatHTML(ds):'<div class=\"the\">Chưa nhận được số. Mở lại trang này để thử.</div>'));")
    return wa.khung("Rà soát nick", '<div id="noi"><div class="tai">Đang tính…</div></div>', "nick", admin, qua_internet,
                    js=wa.ten_js() + JS_DAU + JS_CD + js, css_them=wa.CSS_NC)


def trang_so(admin: bool, qua_internet: bool) -> bytes:
    import web_app as wa
    js = r"""
let CD=null,KS=null;
function veSo(){const d=(KS||[]).filter(x=>x?.ngach?.length).sort((a,b)=>Object.keys(b.may).length-Object.keys(a.may).length)[0];
 if(CD)dat('#noi',(CD.some(Boolean)?veCD(CD):'<div class="the">Chưa nhận được số. Mở lại trang này để thử.</div>')+(d?kyBang(d):''))}
layMay('chu-de',ds=>{CD=ds;veSo()});layMay('kiem-soat',ds=>{KS=ds;veSo()},40000);
"""
    return wa.khung("Số từng chủ đề", '<div id="noi"><div class="tai">Đang tính…</div></div>', "them", admin, qua_internet,
                    js=wa.ten_js() + JS_DAU + JS_CD + JS_NGACH + js, css_them=wa.CSS_NC)
