# -*- coding: utf-8 -*-
"""Muc 'Ket luan' cua trang Nghien cuu (25/12/2026 toi, thay muc Phat hien + Chu de). So: phat_hien.cho_web() (da gop ca cum).
MOT thuoc cham ngach duy nhat: so nick cung may, cung tuoi, cung nhip dang. Bo cuc: cho ban chon → ngach nen them / nen bot
→ chon video → dip sap toi → so chi tiet (gap). Moi dong bam vao moi hien so. web_app noi JS_PH truoc JS_NC."""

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
const phThanh=(a,b,tot)=>{const m=Math.max(a[1],b[1],1);return `<div class="ph-s">${[a,b].map(([t,v],i)=>`<span>${e(t)}</span><i class="${i?'':tot>0?'t':'x'}" style="width:${Math.max(1,100*v/m)}%"></i><b>${f(v)}%</b>`).join('')}</div>`};
const phNhan=x=>`<span class="nhan ${x.muc==='ro'?'n-thang':'n-som'}">${x.muc==='ro'?'Khá chắc':'Có dấu hiệu'}</span>`;
const phMay=x=>{const m=Object.keys(x.may||{}),k=x.chua_thay||[],r=m.filter(y=>!k.includes(y));return m.length<2?'':!k.length?' Cả '+m.join(' và ')+' đều thấy.':r.length?` Chỉ thấy ở ${r.join(', ')}, ${k.join(', ')} chưa thấy.`:''};
const phThe=(x,ten,cau,than)=>hang('ph-'+(x.ten||x.nhom),ten,cau,phNhan(x),than);
function phChat(t){return `${DS_MAY[0].goc}/chat?nhap=${encodeURIComponent(t)}`}
function timGiong(t){chon('gm');const o=$('#gm_in');if(!o)return;o.value=t;o.scrollIntoView({block:'center'});o.focus({preventScroll:true})}
function phNgach(x){const [dai,gon]=phMuc[x.do],ten=phCuoi(x.ten),dung=x.do==='dung',
  cau=dung?(x.tot>0?'Ít nick đứng im hơn':'Nhiều nick đứng im hơn'):x.lan>=1.5?`Dễ ${gon} gấp ${f(x.lan,1)} lần`:x.tot>0?`Dễ ${gon} hơn`:`Khó ${gon} hơn`;
 return phThe(x,e(ten),`${cau}. ${f(x.k)} trong ${f(x.so)} nick ${gon==='lên nhanh'?'lên nhanh':gon}`,`<div class="nho">Tỷ lệ nick ${dai}:</div>${phThanh(['Ngách này',x.pt],['Nick tương đương',x.nen],x.tot)}
 <div class="nho">Lấy từ ${f(x.kenh)} kênh khác nhau.${x.cung?' Tuần trước cũng vậy.':''}${phMay(x)}</div>
 ${x.tot>0&&x.vi_du?.length?`<div class="nho" style="margin-top:6px">Đang lên nhất:</div><div class="ph-v">${x.vi_du.map(v=>`<a href="/nick?may=${encodeURIComponent(v.may)}&id=${Number(v.pid)}">${e(v.may)} #${Number(v.pid)}<b class="len">+${f(v.fl)}/ngày</b></a>`).join('')}</div>`:''}
 ${ADMIN?`<div class="gm-nut">${x.tot>0?`<button class="nut" onclick="timGiong(this.dataset.t)" data-t="${e(ten.toLowerCase())}">Tìm thêm kênh</button>`:''}<a class="nut phu" href="${phChat(`Về phát hiện "${ten}" (${f(x.pt)}% nick ${dai}, nick tương đương ${f(x.nen)}%): `)}">💬 Bàn</a></div>`:''}`)}
function phDacDiem(x){const [dai]=phMuc[x.do],tot=x.ds.filter(y=>y.muc&&y.tot>0).map(y=>y.ten),kem=x.ds.filter(y=>y.muc&&y.tot<0).map(y=>y.ten),m=Math.max(...x.ds.map(y=>y.lan||0),1),
  cau=[tot.length?'nên chọn '+tot.join(', '):'',kem.length?'nên bớt '+kem.join(', '):''].filter(Boolean).join('; ');
 const ro=[...x.ds].sort((a,b)=>(b.lan||0)*(x.do==='dung'?-1:1)-(a.lan||0)*(x.do==='dung'?-1:1));
 return phThe(x,e(x.nhom),e(phHoa(cau)),`<div class="nho">Khả năng ${dai} so với nick cùng chủ đề (1 là ngang nhau):</div>
 <div class="ph-s">${ro.map(y=>`<span>${e(phHoa(y.ten))}</span><i class="${!y.muc?'':y.tot>0?'t':'x'}" style="width:${Math.max(1,100*(y.lan||0)/m)}%"></i><b>${f(y.lan,1)}</b>`).join('')}</div>
 <div class="nho">${ro.map(y=>f(y.so)).join(' / ')} nick.${x.ds.filter(y=>y.muc).every(y=>y.cung)?' Tuần trước cũng vậy.':''}${phMay([...x.ds].filter(y=>y.muc).sort((a,b)=>b.z-a.z)[0]||{})}</div>
 ${ADMIN?`<a class="nut phu" href="${phChat(`Về phát hiện "${x.nhom}": ${cau}. Đề xuất cách thử có đối chứng (ngắn): `)}">💬 Bàn cách thử</a>`:''}`)}
/* 25/12: hashtag + dip lon (hashtag_do.py) */
const phPt=x=>`${x.pt>0?'cao hơn':'thấp hơn'} ${f(Math.abs(x.pt))}%`;
function phHashtag(h){if(!h||!h.bai)return '';
 const co=[...h.so_tag,...h.loai].filter(x=>x.muc).sort((a,b)=>b.pt-a.pt),dong=x=>`<div class="ph-b"><span><b>${e(x.ten)}</b><br><small class="nho">${f(x.bai)} bài, ${f(x.nick)} nick${x.muc==='ro'?'':x.muc?', mới có dấu hiệu':', chưa rõ'}</small></span><span class="${!x.muc?'nho':x.pt>0?'len':'xuong'}">${x.muc?phPt(x):`từ ${f(x.thap)}% đến ${x.cao>0?'+':''}${f(x.cao)}%`}</span></div>`;
 return `<div class="nho">Lượt xem của bài có tag so với bài khác của chính nick đó, đăng gần ngày nhau. ${f(h.bai)} bài trong 28 ngày.</div>
 ${co.map(dong).join('')||'<div>Chưa có khác biệt nào đủ chắc.</div>'}
 ${h.dip.length?`<h3>Video theo dịp</h3>${h.dip.map(dong).join('')}`:''}
 ${h.tot.length||h.kem.length?`<details data-k="ph-tag"><summary>Từng hashtag đáng chú ý (${f(h.tot.length+h.kem.length)})</summary>${[...h.tot,...h.kem].map(dong).join('')}<div class="nho">Đã xét ${f(h.da_xet)} hashtag, chỉ hiện cái lệch rõ.</div></details>`:''}
 <div class="nho" style="margin-top:8px">Bài gắn tag Noel cũng là video Noel, nên chưa tách được công của tag. Lần chia nhóm thử 5–14/12 (19 nick thêm tag, 18 nick không) không thấy khác.</div>`}
/* dip sap toi: 2 dip gan nhat con phia truoc + canh bao video trai mua */
function phDip(h){if(!h)return '';const nay=new Date().toLocaleDateString('sv'),toi=(h.sap_toi||[]).filter(x=>x.nick&&x.ngay>nay).slice(0,2),tr=h.trai_mua||[];if(!toi.length&&!tr.length)return '';
 return `<div class="the"><h2>Dịp sắp tới</h2>${toi.map(x=>`<div class="ph-b"><span><b>${e(x.ten)} ${ngayGon(x.ngay)}</b><br><small class="nho">${f(x.nick)} nick có sẵn video</small></span><span class="nho">nên đăng từ ${ngayGon(x.tu)}</span></div>`).join('')}
 ${tr.length?`<div class="ph-b"><span style="text-align:left;white-space:normal">⚠️ ${f(tr.reduce((a,b)=>a+b.bai,0))} video trái mùa sẽ lên trong 7 ngày tới<br><small class="nho">${tr.slice(0,3).map(x=>`${e(x.ten)} ${f(x.bai)}`).join(', ')}</small></span></div>`:''}</div>`}
/* viec can nguoi dung bam trong tab nay. O nay luon co cho san de trang khong nhay khi so ve sau */
function klCho(){if(!ADMIN)return '';const g=kyLay('gemini'),t=kyLay('thi-nghiem'),nut=(m,ten,nho)=>`<button type="button" class="hang-nut" onclick="chon('${m}')"><span class="g"><b>${ten}</b><br><small class="nho">${nho}</small></span><u>›</u></button>`;
 const k=g&&g.some(Boolean)?[...gmGop(g).values()].filter(gmCho).length:0,h=t?tnGop(t).filter(tnHan).length:0,thieu=(g&&g.some(x=>!x))||(t&&t.some(x=>!x)),
  ra=(k?nut('gm',f(k)+' kênh Gemini tìm được','Chọn dùng hoặc bỏ'):'')+(h?nut('tn',f(h)+' thử nghiệm đến ngày chốt','Xem số rồi chốt'):'');
 return `<div class="the" style="min-height:104px"><h2>Chờ bạn chọn</h2>${ra||`<div class="nho">${!g||!t?'Đang xem…':thieu?'Chưa hỏi được đủ các máy.':'Không có việc nào chờ.'}</div>`}</div>`}
function veKL(ds){const d=ds.filter(x=>x?.may).sort((a,b)=>Object.keys(b.may).length-Object.keys(a.may).length||String(b.luc).localeCompare(a.luc))[0];
 if(!d||!d.nick)return klCho()+'<div class="the">Chưa có số hôm nay. Máy tính lại mỗi sáng, khoảng 7 đến 9 giờ.</div>';
 const co=Object.keys(d.may),thieu=(d.can||[]).filter(m=>!co.includes(m)),xep=a=>[...a].sort((x,y)=>(y.muc==='ro')-(x.muc==='ro')||y.z-x.z),
  them=xep(d.ngach.filter(x=>x.tot>0)),bot=xep(d.ngach.filter(x=>x.tot<0)),dd=xep(d.dac_diem),st=d.studio.slice(0,6),mS=Math.max(...st.map(x=>x.fl_1k),.1),tag=phHashtag(d.hashtag);
 return klCho()+`<div class="the"><h2>Ngách nên làm thêm</h2>${them.map(phNgach).join('')||'<div class="nho">Hôm nay chưa có ngách nào đủ chắc.</div>'}
 <div class="nho" style="margin-top:6px">${f(d.nhanh)} trong ${f(d.nick)} nick đang lên từ 10 follow mỗi ngày. Số 7 ngày đến ${co.map(m=>e(m)+' '+ngayGon(d.may[m])).join(', ')}.${thieu.length?` <b class="xuong">Thiếu ${e(thieu.join(', '))}.</b>`:''}</div></div>`+
 `<div class="the"><h2>Ngách nên bớt</h2>${bot.map(phNgach).join('')||'<div class="nho">Hôm nay chưa có ngách nào đủ chắc.</div>'}</div>`+
 (dd.length?`<div class="the"><h2>Chọn video và kênh</h2>${dd.map(phDacDiem).join('')}</div>`:'')+phDip(d.hashtag)+
 `<div class="the"><h2>Số chi tiết</h2>`+
 hang('ph-bang',`Tất cả ngách (${d.bang.length})`,'','',`<div class="nho">Ngách có từ 15 nick. Tỷ lệ thô, chưa trừ tuổi nick.</div>${d.bang.map(x=>`<div class="ph-b"><span><b>${e(phCuoi(x.ten))}</b><br><small class="nho">${e(vn(x.ten.split(' › ')[0]))} · ${f(x.nick)} nick</small></span><span>${f(x.nhanh)} lên nhanh<br><small class="nho">${f(100*x.dung/x.nick)}% đứng im</small></span></div>`).join('')}<a class="nut phu" href="/chi-tiet?muc=chu-de">Số từng chủ đề, từng máy</a>`)+
 (tag?hang('ph-ht','Hashtag','','',tag):'')+
 (st.length?hang('ph-fl','Xem xong có bấm theo dõi không','','',`<div class="nho">Follow có được trên mỗi 1.000 lượt xem, đo trong TikTok Studio.</div><div class="ph-s">${st.map(x=>`<span>${e(phCuoi(x.ten))}</span><i class="t" style="width:${Math.max(1,100*x.fl_1k/mS)}%"></i><b>${f(x.fl_1k,2)}</b>`).join('')}</div><div class="nho">Mỗi ngách mới đo ${f(Math.min(...st.map(x=>x.nick)))}–${f(Math.max(...st.map(x=>x.nick)))} nick, nên chỉ để tham khảo.</div>`):'')+
 hang('ph-cach','Cách tính','','',`<div class="nho" style="line-height:1.6">Mỗi nhóm chỉ so với nick cùng máy, cùng nhóm tuổi và cùng nhịp đăng. Đếm số nick lên được, không lấy trung bình, nên một nick nổ không kéo cả nhóm. Đây là gợi ý để thử, chưa chắc là nguyên nhân.<br>"Khá chắc": chênh lệch lớn, tuần trước cũng vậy và máy nào cũng thấy. "Có dấu hiệu": chênh lệch vừa phải, có thể do may rủi, nên thử ít nick trước.${d.khong.length?`<br>Đã xét mà chưa thấy khác biệt: ${e(d.khong.join(', ').toLowerCase().replace('youtube','YouTube').replace('chrome','Chrome'))}.`:''}</div>`)+'</div>'}
"""
