# -*- coding: utf-8 -*-
"""Muc 'Phat hien' cua trang Nghien cuu (25/12/2026, xay lai). So: phat_hien.cho_web() (da gop ca cum). web_app noi JS_PH sau JS_NC.
Bo cuc: ket luan (the ngan, viec lam duoc ngay) → xem thanh follow → bang moi ngach (gap) → da xet, cach tinh (gap)."""

CSS_PH = """
.ph h3{margin:6px 0 2px;font-size:17px;line-height:1.35}.ph .lan{font-size:15px;font-weight:600;margin:2px 0 8px}
.ph-s{display:grid;grid-template-columns:minmax(0,118px) 1fr auto;gap:5px 8px;align-items:center;font-size:13.5px;margin:8px 0}
.ph-s i{display:block;height:10px;border-radius:5px;background:#cbd5e1;min-width:3px}.ph-s i.t{background:#16a34a}.ph-s i.x{background:#dc2626}.ph-s b{font-variant-numeric:tabular-nums;text-align:right}
.ph-v{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 6px}.ph-v a{display:flex;flex-direction:column;justify-content:center;min-height:44px;padding:4px 10px;border-radius:10px;background:#f1f5f9;color:#0f172a;text-decoration:none;font-size:13px}
.ph .nut{display:inline-flex;align-items:center;justify-content:center;min-height:44px;cursor:pointer}.ph details.the summary{min-height:44px}
.ph-d{border-top:1px solid #f1f5f9;padding:4px 0}.ph-d summary{min-height:52px;color:#0f172a;font-size:15px;line-height:1.45}.ph-d[open]{padding-bottom:12px}
.ph-b{display:flex;justify-content:space-between;gap:10px;padding:10px 0;border-top:1px solid #f1f5f9;font-size:14px}.ph-b span:last-child{text-align:right;white-space:nowrap}
"""

JS_PH = r"""
const phMuc={nhanh:['lên từ 10 follow/ngày','lên nhanh'],kha:['lên từ 3 follow/ngày','tăng khá'],dung:['gần như đứng im','đứng im']};
const phHoa=s=>s?s[0].toUpperCase()+s.slice(1):'',phCuoi=s=>phHoa(vn(s).split(' › ').pop());
const phThanh=(a,b,tot)=>{const m=Math.max(a[1],b[1],1);return `<div class="ph-s">${[a,b].map(([t,v],i)=>`<span>${e(t)}</span><i class="${i?'':tot>0?'t':'x'}" style="width:${Math.max(1,100*v/m)}%"></i><b>${f(v)}%</b>`).join('')}</div>`};
const phNhan=x=>`<span class="nhan ${x.muc==='ro'?'n-thang':'n-som'}">${x.muc==='ro'?'Khá chắc':'Mới có dấu hiệu'}</span>`;
const phMay=x=>{const m=Object.keys(x.may||{}),k=x.chua_thay||[],r=m.filter(y=>!k.includes(y));return m.length<2?'':!k.length?' Cả '+m.join(' và ')+' đều thấy.':r.length?` Chỉ thấy ở ${r.join(', ')}, ${k.join(', ')} chưa thấy.`:''};
const phThe=(x,ten,cau,than)=>x.muc==='ro'?`<div class="the">${phNhan(x)}<h3>${ten}</h3><div class="lan">${cau}</div>${than}</div>`:`<details class="ph-d" data-k="ph-${e(x.ten||x.nhom)}"><summary><span><b>${ten}</b><br>${cau}</span></summary>${than}</details>`;
function phChat(t){return `${DS_MAY[0].goc}/chat?nhap=${encodeURIComponent(t)}`}
function timGiong(t){chon('gm');const o=$('#gm_in');if(!o)return;o.value=t;o.scrollIntoView({block:'center'});o.focus({preventScroll:true})}
function phNgach(x){const [dai,gon]=phMuc[x.do],ten=phCuoi(x.ten),dung=x.do==='dung',
  cau=dung?(x.tot>0?'Ít nick đứng im hơn':'Nhiều nick đứng im hơn'):x.lan>=1.5?`Dễ ${gon} gấp ${f(x.lan,1)} lần`:x.tot>0?`Dễ ${gon} hơn`:`Khó ${gon} hơn`;
 return phThe(x,(x.tot>0?'👍 ':'👎 ')+e(ten),`<span class="${x.tot>0?'len':'xuong'}">${cau}</span>`,`<div class="nho">Tỷ lệ nick ${dai}:</div>${phThanh(['Ngách này',x.pt],['Nick tương đương',x.nen],x.tot)}
 <div class="nho">${f(x.k)}/${f(x.so)} nick, từ ${f(x.kenh)} kênh khác nhau.${x.cung?' Tuần trước cũng vậy.':''}${phMay(x)}</div>
 ${x.tot>0&&x.vi_du?.length?`<div class="nho" style="margin-top:6px">Đang lên nhất:</div><div class="ph-v">${x.vi_du.map(v=>`<a href="/nick?may=${encodeURIComponent(v.may)}&id=${Number(v.pid)}">${e(v.may)} #${Number(v.pid)}<b class="len">+${f(v.fl)}/ngày</b></a>`).join('')}</div>`:''}
 ${ADMIN?`<div class="gm-nut">${x.tot>0?`<button class="nut" onclick="timGiong(this.dataset.t)" data-t="${e(ten.toLowerCase())}">Tìm thêm kênh</button>`:''}<a class="nut phu" href="${phChat(`Về phát hiện "${ten}" (${f(x.pt)}% nick ${dai}, nick tương đương ${f(x.nen)}%): `)}">💬 Bàn</a></div>`:''}`)}
function phDacDiem(x){const [dai]=phMuc[x.do],tot=x.ds.filter(y=>y.muc&&y.tot>0).map(y=>y.ten),kem=x.ds.filter(y=>y.muc&&y.tot<0).map(y=>y.ten),m=Math.max(...x.ds.map(y=>y.lan||0),1),
  cau=[tot.length?'nên chọn '+tot.join(', '):'',kem.length?'nên bớt '+kem.join(', '):''].filter(Boolean).join('; ');
 const ro=[...x.ds].sort((a,b)=>(b.lan||0)*(x.do==='dung'?-1:1)-(a.lan||0)*(x.do==='dung'?-1:1));
 return phThe(x,'🎬 '+e(x.nhom),e(phHoa(cau)),`<div class="nho">Khả năng ${dai} so với nick cùng chủ đề (1 là ngang nhau):</div>
 <div class="ph-s">${ro.map(y=>`<span>${e(phHoa(y.ten))}</span><i class="${!y.muc?'':y.tot>0?'t':'x'}" style="width:${Math.max(1,100*(y.lan||0)/m)}%"></i><b>${f(y.lan,1)}</b>`).join('')}</div>
 <div class="nho">${ro.map(y=>f(y.so)).join(' / ')} nick.${x.ds.filter(y=>y.muc).every(y=>y.cung)?' Tuần trước cũng vậy.':''}${phMay([...x.ds].filter(y=>y.muc).sort((a,b)=>b.z-a.z)[0]||{})}</div>
 ${ADMIN?`<a class="nut phu" href="${phChat(`Về phát hiện "${x.nhom}": ${cau}. Đề xuất cách thử có đối chứng (ngắn): `)}">💬 Bàn cách thử</a>`:''}`)}
/* 25/12: hashtag + dip lon (hashtag_do.py) */
const phPt=x=>`${x.pt>0?'cao hơn':'thấp hơn'} ${f(Math.abs(x.pt))}%`;
function phHashtag(h){if(!h||!h.bai)return '';
 const co=[...h.so_tag,...h.loai].filter(x=>x.muc).sort((a,b)=>b.pt-a.pt),dong=x=>`<div class="ph-b"><span><b>${e(x.ten)}</b><br><small class="nho">${f(x.bai)} bài, ${f(x.nick)} nick${x.muc==='ro'?'':x.muc?', mới có dấu hiệu':', chưa rõ'}</small></span><span class="${!x.muc?'nho':x.pt>0?'len':'xuong'}">${x.muc?phPt(x):`từ ${f(x.thap)}% đến ${x.cao>0?'+':''}${f(x.cao)}%`}</span></div>`,
  toi=h.sap_toi.filter(x=>x.nick),tr=h.trai_mua;
 return `<div class="the"><h2>#️⃣ Hashtag và dịp lớn</h2><div class="nho">Lượt xem của bài có tag so với bài khác của chính nick đó, đăng gần ngày nhau. ${f(h.bai)} bài trong 28 ngày.</div>
 ${co.map(dong).join('')||'<div>Chưa có khác biệt nào đủ chắc.</div>'}
 ${h.dip.length?`<h3>Dịp lớn</h3>${h.dip.map(dong).join('')}`:''}
 ${toi.length?`<h3>Sắp tới</h3>${toi.map(x=>`<div class="ph-b"><span><b>${e(x.ten)}</b><br><small class="nho">nên đăng từ ${ngayGon(x.tu)}</small></span><span>${ngayGon(x.ngay)}<br><small class="nho">${f(x.nick)} nick có sẵn video</small></span></div>`).join('')}`:''}
 ${tr.length?`<div style="margin-top:8px">⚠️ 7 ngày tới có ${f(tr.reduce((a,b)=>a+b.bai,0))} video trái mùa sẽ lên: ${tr.slice(0,3).map(x=>`${e(x.ten)} ${f(x.bai)}`).join(', ')}.</div>`:''}
 ${h.tot.length||h.kem.length?`<details data-k="ph-tag"><summary>Từng hashtag đáng chú ý (${f(h.tot.length+h.kem.length)})</summary>${[...h.tot,...h.kem].map(dong).join('')}<div class="nho">Đã xét ${f(h.da_xet)} hashtag, chỉ hiện cái lệch rõ.</div></details>`:''}
 <div class="nho" style="margin-top:8px">Bài gắn tag Noel cũng là video Noel, nên chưa tách được công của tag. Lần chia nhóm thử 5–14/12 (19 nick thêm tag, 18 nick không) không thấy khác.</div></div>`}
function vePH(ds){const d=ds.filter(x=>x?.may).sort((a,b)=>Object.keys(b.may).length-Object.keys(a.may).length||String(b.luc).localeCompare(a.luc))[0];
 if(!d||!d.nick)return '<div class="the">Chưa có số hôm nay. Máy tính lại mỗi sáng, khoảng 7 đến 9 giờ.</div>';
 const co=Object.keys(d.may),thieu=(d.can||[]).filter(m=>!co.includes(m)),ph=[...d.ngach.map(x=>[x,phNgach]),...d.dac_diem.map(x=>[x,phDacDiem])].sort((a,b)=>(b[0].muc==='ro')-(a[0].muc==='ro')||b[0].z-a[0].z),
  ro=ph.filter(([x])=>x.muc==='ro'),dh=ph.filter(([x])=>x.muc!=='ro'),mS=Math.max(...d.studio.map(x=>x.fl_1k),.1);
 return `<div class="the"><h2>Điều gì đi cùng nick lên nhanh</h2><div><b>${f(d.nhanh)}</b>/${f(d.nick)} nick đang lên từ 10 follow/ngày · <b>${f(d.dung)}</b> nick gần như đứng im</div>
 <div class="nho">Số 7 ngày, tính đến ${co.map(m=>e(m)+' '+ngayGon(d.may[m])).join(', ')}.${thieu.length?` <b class="xuong">Thiếu ${e(thieu.join(', '))}.</b>`:''} Đây là gợi ý để thử, chưa chắc là nguyên nhân.</div></div>`+
 (ro.map(([x,h])=>h(x)).join('')||'<div class="the">Hôm nay chưa có khác biệt nào đủ chắc.</div>')+
 (dh.length?`<div class="the"><h2>Mới có dấu hiệu (${dh.length})</h2><div class="nho">Nên thử ít nick trước. Chạm để xem số.</div>${dh.map(([x,h])=>h(x)).join('')}</div>`:'')+
 (d.studio.length?`<div class="the"><h2>Xem xong có bấm theo dõi không?</h2><div class="nho">Follow có được trên mỗi 1.000 lượt xem, đo trong TikTok Studio.</div><div class="ph-s">${d.studio.slice(0,6).map(x=>`<span>${e(phCuoi(x.ten))}</span><i class="t" style="width:${Math.max(1,100*x.fl_1k/mS)}%"></i><b>${f(x.fl_1k,2)}</b>`).join('')}</div><div class="nho">Mỗi ngách mới đo ${f(Math.min(...d.studio.slice(0,6).map(x=>x.nick)))}–${f(Math.max(...d.studio.slice(0,6).map(x=>x.nick)))} nick, nên chỉ để tham khảo.</div></div>`:'')+
 phHashtag(d.hashtag)+
 `<details class="the" data-k="ph-bang"><summary><b>Mọi ngách (${d.bang.length})</b></summary><div class="nho">Ngách có từ 15 nick. Tỷ lệ thô, chưa trừ tuổi nick.</div>${d.bang.map(x=>`<div class="ph-b"><span><b>${e(phCuoi(x.ten))}</b><br><small class="nho">${e(vn(x.ten.split(' › ')[0]))} · ${f(x.nick)} nick</small></span><span>${f(x.nhanh)} lên nhanh<br><small class="nho">${f(100*x.dung/x.nick)}% đứng im</small></span></div>`).join('')}</details>`+
 `<details class="the" data-k="ph-cach"><summary><b>Cách tính</b></summary><div class="nho" style="line-height:1.6">Mỗi nhóm chỉ so với nick cùng máy, cùng nhóm tuổi và cùng nhịp đăng. Đếm số nick lên được, không lấy trung bình, nên một nick nổ không kéo cả nhóm.<br>"Khá chắc": chênh lệch lớn, tuần trước cũng vậy và máy nào cũng thấy. "Mới có dấu hiệu": chênh lệch vừa phải, có thể do may rủi.${d.khong.length?`<br>Đã xét mà chưa thấy khác biệt: ${e(d.khong.join(', ').toLowerCase().replace('youtube','YouTube').replace('chrome','Chrome'))}.`:''}</div></details>`}
"""
