"""So sanh tu du lieu san co cua tung may. Khong mo them profile."""
JS = r"""
function tomTatDang(ds,xong){
 const cac=ds.map(d=>d?.dieu_hanh?.su_co);
 const nhan=ds.map((d,i)=>{
   const s=cac[i], ma=DS_MAY[i].ma;
   if(!s)return ma+' · '+(xong[i]?'chưa có số':'đang tải');
   const n=s.ngan||s.gan;
   return ma+' · '+(n.tong?f(n.ok)+' được, '+f(n.tong-n.ok)+' lỗi':'chưa có lượt')+(s.ngan?'':' (60 phút)');
 });
 const cho=cac.filter(s=>s?.cho);
 const cung=cho.length===ds.length && cho.every(s=>s.cho===cho[0].cho);
 const lyDo=cung?(cho[0].cho==='ky'?'Lỗi ký web 400':'Lỗi tải video'):'Đang giữ lượt bù';
 const loi=s=>{const n=s.ngan||s.gan;return n.tong?(n.tong-n.ok)/n.tong:0};
 const nhieu=cac.some(s=>s&&loi(s)>=.1), thieu=cac.some(s=>!s);
 const ten=cho.length?lyDo+' · tạm giữ đăng bù':nhieu?'Đang có lỗi đăng':thieu?'Chưa đủ số các máy':'Đang đăng ổn';
 const nguy=cho.length?'ngat':nhieu||thieu?'chu-y':'';
 return `<details class="the rut ${nguy}" data-k="dang-chung">
 <summary><span class="nhan-gio">30 phút gần nhất</span><b>${ten}</b>
 <span class="cap-dang">${nhan.map(t=>'<span>'+t+'</span>').join('')}</span></summary>
 ${tinhHinh(ds)}</details>`;
}

function hieuQua(ds,homNay){
 const ten=DS_MAY.map(m=>m.ma), kt=ds.map(d=>d?.kiem);
 const canh=[];
 const luot=ds.map((d,i)=>{
   const x=kt[i],ma=ten[i];
   if(!d){canh.push(ma+' thiếu dữ liệu');return ''}
   if(!x?.doc||x.cu)canh.push(ma+(x?.cu?' cần kiểm tra giờ báo cáo':' chưa kiểm tác vụ'));
   else if(x.loi.length+x.thieu.length+x.dung)canh.push(ma+' có '+f(x.loi.length+x.thieu.length+x.dung)+' việc lỗi, thiếu hoặc tạm tắt');
   if(!d.dieu_hanh?.su_co)canh.push(ma+' chưa có số đăng bài');
   if(d.loi_so && Object.keys(d.loi_so).length)canh.push(ma+' thiếu chỉ số');
   return ma+' · '+(x?.doc?f(x.doc)+' tác vụ'+(x.nhuong?.length?' ('+f(x.nhuong.length)+' đã nhường)':''):'chưa kiểm');
 });
 const ban=ds.map(d=>d?.may?.phien_ban_code);
 if(ban.every(Boolean)&&new Set(ban).size>1)canh.push('Các máy khác phiên bản');
 const qt=ds.map(d=>d?.dieu_hanh?.quy_tac);
 const nhom=['thi_truong','chu_de','nick_moi','van_hanh'];
 const du=qt.every(q=>nhom.every(k=>q?.[k]));
 if(ds.every(Boolean)&&(!du||!ban.every(Boolean)))canh.push('Chưa đủ số kiểm tra đồng bộ');
 if(du&&nhom.some(k=>qt.some(q=>q[k]!==qt[0][k])))canh.push('Lệch quy tắc vận hành');
 const muc=canh.length?canh.join(' · '):luot.join('   ·   ');
 const dau=`<div class="canh-tac ${canh.length?'chu-y':''}">${muc}</div>`;
 if(ds.length<2)return dau;
 const k=ds.map(d=>d?.moc_1k);
 if(!k.every(m=>m?.ngay_quet===homNay && m.tuoi?.length))
   return dau+'<div class="the nho">Chờ số quét hôm nay của đủ các máy để so theo tuổi nick.</div>';
 const bang=['0–2','3–6','7–14','15+'].map(t=>({t,ds:k.map(m=>m.tuoi.find(n=>n.tuoi===t))}));
 const dong=bang.filter(a=>a.ds.some(n=>n?.mau));
 const cot=(n,loai)=>{
   if(!n?.mau||!Number.isFinite(n[loai]))return '<td>—</td>';
   const tyle=n[loai]*100/n.mau;
   return `<td class="${n.mau<30?'it':''}"><b>${f(Math.round(tyle*10)/10)}%</b> <small>${f(n[loai])}/${f(n.mau)}</small>
   <div class="vach"><i style="width:${Math.min(100,tyle)}%"></i></div></td>`;
 };
 const bangSo=loai=>`<div class="bang-cuon" data-loai="${loai}" ${loai===mucTang?'':'hidden'}><table><thead><tr><th>Ngày</th>${ten.map(ma=>'<th>'+ma+'</th>').join('')}</tr></thead>
 <tbody>${dong.map(a=>'<tr><th>'+a.t+'</th>'+a.ds.map(n=>cot(n,loai)).join('')+'</tr>').join('')}</tbody></table></div>`;
 return `${canh.length?dau:''}<section class="the cung-tuoi"><h2>Nick tăng follow theo tuổi</h2>
 <div class="chon-muc" role="group" aria-label="Mức tăng follow từ hôm qua">
 <button data-muc="tang" aria-pressed="${mucTang==='tang'}">Có tăng</button>
 <button data-muc="nhanh" aria-pressed="${mucTang==='nhanh'}">Tăng từ 10</button></div>
 ${bangSo('tang')}${bangSo('nhanh')}
 <div class="nho">Tuổi từ bài đầu tiên · Số nick tăng so với hôm qua / số đo đủ hai ngày. Màu xám khi dưới 30 nick.</div>
 </section>${canh.length?'':dau}`;
}
let mucTang='tang';
document.addEventListener('click',e=>{
 const nut=e.target.closest('.chon-muc button');
 if(!nut)return;
 mucTang=nut.dataset.muc;
 document.querySelectorAll('.chon-muc button').forEach(b=>b.setAttribute('aria-pressed',String(b===nut)));
 document.querySelectorAll('.cung-tuoi [data-loai]').forEach(b=>b.hidden=b.dataset.loai!==mucTang);
});
"""
CSS = """
#noi .rut{background:#e2f5ef;color:#12574d;border:1px solid #b4e1d6;padding:0;overflow:hidden}
#noi .ngat{background:#fff1ec;color:#872f17;border-color:#f5c7b6}
#noi .chu-y{background:#fff5df;color:#834800;border-color:#f1d493}
#noi .rut>summary{display:block;padding:12px 14px;line-height:1.55;color:inherit}
#noi .rut>summary::before{margin-right:4px;color:inherit}
.rut>summary b{font-size:14px}.rut .nhan-gio{font-size:12px;float:right;font-weight:500}
.rut .cap-dang{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 10px;font-size:13px;margin-top:4px}
#noi .rut .the{margin:0;border-radius:0;color:#132d39}
.canh-tac{padding:8px 12px;background:#e3efef;color:#305659;border-radius:10px;font-size:13px;margin-bottom:12px}
.cung-tuoi .bang-cuon{overflow:auto}.cung-tuoi table{width:100%;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}
.cung-tuoi th{text-align:left;font-size:13px;color:#496075}.cung-tuoi th:first-child{width:16%}
.cung-tuoi td{min-width:95px;width:42%;padding:6px 7px;white-space:nowrap;color:#105f56}
.cung-tuoi thead th{padding:0 7px}.cung-tuoi th:first-child{padding-left:0}
.cung-tuoi small{color:#506470}.vach{height:5px;border-radius:3px;background:#e6edef;overflow:hidden;margin-top:4px}
.vach i{display:block;height:100%;background:#078475}.cung-tuoi td:nth-child(3){color:#2653aa}
td:nth-child(3) .vach i{background:#436fc0}.cung-tuoi td.it{color:#64748b}.it .vach i{background:#94a3b8}
.chon-muc{display:flex;gap:4px;padding:3px;border-radius:12px;background:#edf2f5;margin:9px 0}
.chon-muc button{flex:1;background:none;min-height:38px;border:none;font:600 14px system-ui;color:#41566d;border-radius:9px;cursor:pointer}
.chon-muc button[aria-pressed=true]{background:white;color:#06584c;box-shadow:0 1px 3px #16363a26}
.cung-tuoi .nho{margin-top:6px;line-height:1.5}
@media(max-width:365px){.cung-tuoi small{display:block}.rut .nhan-gio{float:none;display:block}}
@media(min-width:800px){.rut .cap-dang{justify-content:flex-start;gap:40px}.cung-tuoi small{margin-left:10px}}
"""
