# -*- coding: utf-8 -*-
"""Muc 'Lam video' cua trang Nghien cuu (25/12/2026 toi, truoc la 'Key'): bai ban dang test → nen lam video gi, lam the nao
(cach lam do Gemini xem video that: key_beta.viet_cach) → key da soi + them key (gap). Ngach nen them/bot nam o muc Ket luan."""

CSS_KEY = """
.ky-d{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.ky-d b:last-child{font-size:20px;font-variant-numeric:tabular-nums}
.ky-n{border-top:1px solid #f1f5f9;padding-bottom:6px}.ky-n summary{padding:8px 0}.ky-c p{margin:0 0 6px;line-height:1.55}.ky-c ol{margin:4px 0 0;padding-left:22px;line-height:1.55}.ky-c li{margin-bottom:6px}.ky-c summary b{font-size:17px}
.ky-t{flex:1;min-width:0}.ky-d{margin-bottom:4px}.ky-t .nho{margin-top:6px}.ky .dong a,.ky .dong{line-height:1.6}
@media(max-width:899px),(pointer:coarse){.ky a.nk{display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;vertical-align:middle}}
.ky a{color:#1d4ed8}.ky .dong{overflow-wrap:anywhere}.ky summary{min-height:44px;line-height:1.5}.ky h3{font-size:14px;margin:12px 0 2px}
@media(min-width:900px){main:has(#noi[data-muc="lv"]){scrollbar-gutter:stable}}
/* 31/12: moi the 1 o rieng; cho nhan "Dang cap nhat" luon duoc chua san nen hien/an nhan khong lam the doi cao */
.ky details[data-nhap]>summary .g>b::after{content:'Có nháp';display:inline-block;font-size:12px;color:#115e59;background:#ccfbf1;border-radius:6px;padding:1px 6px;margin-left:6px;vertical-align:middle}
.ky-o{position:relative;min-width:0;display:grid;grid-template-columns:minmax(0,1fr)}.ky-o:empty{display:none}.ky-o h2{padding-right:86px}
.ky-o[data-tt]::after{content:attr(data-tt);position:absolute;top:16px;right:14px;font-size:12px;font-weight:600;color:#854d0e}
.ky-o[data-khoa] form .nut,.ky[data-gui] form .nut,.ky[data-gui] .bo{opacity:.5}
.ky-m+.ky-m>.dong:first-child{border-top:1px solid #f1f5f9}.ky-che{position:relative}.ky-che>*,.ky-o.che .the>:not(h2){visibility:hidden}
.ky-che::after,.ky-o.che .the::after{content:attr(data-che);position:absolute;left:0;top:10px;right:0;font-size:14px;line-height:1.5;color:#334155}.ky-o.che .the::after{content:'Đang lấy lại số…';left:14px;top:44px}
.ky form{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.ky input,.ky select{min-height:44px;border:1px solid #94a3b8;border-radius:10px;padding:8px 10px;font-size:16px;box-sizing:border-box;flex:1 1 150px;min-width:0;background:#fff;color:#0f172a}
.ky .nut{min-height:44px;cursor:pointer}.ky .tl-n{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.ky .tl-n .nut{color:#fff;padding:10px 14px}.ky .tl-n .bo{padding:0 10px}.ky .tl-d{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:4px 0 8px;text-align:center}.ky .tl-d div{background:#f0fdfa;border-radius:10px;padding:8px 4px}.ky .tl-d b{display:block;font-size:19px}.ky .tl-d span{display:block;font-size:12px;line-height:1.3;color:#475569}.ky .tl-l{margin:6px 0;padding-left:10px;border-left:3px solid #ccfbf1;line-height:1.5}.ky .tl-n .phu{color:#0f172a}.ky .bo{background:none;border:0;color:#b91c1c;min-height:44px;padding:0 8px;font-size:14px;cursor:pointer}
"""

JS_KEY = r"""
/* 31/12: moi the 1 o rieng de the tai cham khong day the khac. KYS = luot tai hien tai: xong[i]&&ds[i] = so VUA NHAN tu may i.
   Vua nhan khong co nghia la vua tinh: may chu duoc phep tra so da tinh toi 1 gio truoc (web_do._nho_tam).
   Chua nhan lai duoc: the so lieu bi che (giu nguyen cho), the huong dan ghi nhan, va khong cho gui. */
let KYS={luc:0,ds:null,xong:[]},KYL=0;
const kyQuaHan=d=>d?.tuoi_giay!=null&&(!Number.isFinite(d.tuoi_giay)||d.tuoi_giay>=120||d.tuoi_giay<0),
 kyMoi=i=>!!(KYS.xong[i]&&KYS.ds[i])&&!kyQuaHan(KYS.ds[i])&&Date.now()-KYS.luc<660000,
 kyDo=o=>[...o.querySelectorAll('form input,form select')].some(x=>x===document.activeElement||(x.tagName==='SELECT'?x.selectedIndex>0:x.value)),
 kyCu=i=>{try{return JSON.parse(localStorage.getItem('v1|'+DS_MAY[i].goc+'|key')||'null')}catch(x){return null}};
/* du lieu sai dang (thieu o, ve bi loi) → coi nhu may do chua tra loi, khong keo hong may kia. Thu ve rieng tung may */
function kySach(d,i){if(!d)return null;try{if(!Array.isArray(d.test)||d.test.some(x=>!Number.isSafeInteger(x?.pid)||x.pid<=0||typeof x.ma!=='string'||!/^\w+$/.test(x.ma))||d.key!=null&&!Array.isArray(d.key)||d.key?.length&&typeof d.luc!=='string'||d.key?.some(x=>!x?.ma||!Object.hasOwn(kyMuc,x.muc)))throw Error('sai dang');kyCacThe(DS_MAY.map((m,j)=>j===i?d:null));return d}catch(x){console.warn('Lam video: bo so sai dang tu '+DS_MAY[i].ma,x);return null}}
function kySachBeta(B){if(!B.ds||B.ds===B.sach)return;const D=B.ds;B.sach=B.ds=D.map((d,i)=>{if(!d)return null;B.ds=D.map((x,j)=>j===i?x:null);try{if(d.soi?.nick?.some(x=>!x?.pid||!x.muc||!Array.isArray(x.y)))throw Error('sai dang');kyBeta();return d}catch(x){console.warn('Nick beta: bo so sai dang tu '+DS_MAY[i].ma,x);return null}})}
function kyTai(lan=0){const noi=$('#noi'),l=++KYL;KYS={luc:Date.now(),lan,ds:KYS.ds,xong:DS_MAY.map(()=>0)};
 if(noi.dataset.muc!=='lv'){noi.dataset.muc='lv';noi._h=null;noi.innerHTML='<div class="tai">Đang tính…</div>';KYS.ds=null}
 try{kyVe()}catch(x){console.warn(x)}   // ve hong cung phai hoi lai so
 layMay('key',(ds,xong)=>{if(l!==KYL)return;ds=ds.map(kySach);KYS.ds=ds;KYS.xong=xong;if(xong.every(Boolean)){
   if(ds.some(kyQuaHan)){
    DL.lv=null;if(!lan)setTimeout(()=>{if(l===KYL&&MUC==='lv')kyTai(1)},3500)
   }else if(ds.every(Boolean))DL.lv=ds
  }if(MUC==='lv')kyVe()})}
function kyO(){const noi=$('#noi');let w=noi.querySelector(':scope>.ky');if(w?._o)return w._o;
 noi.dataset.muc='lv';noi._h=null;noi.innerHTML='<div class="ky"></div>';w=noi.firstChild;
 return w._o=[0,1,2,3,4,5].map(()=>{const o=w.appendChild(document.createElement('div'));o.className='ky-o';o.addEventListener('focusout',()=>setTimeout(()=>{if(MUC==='lv'&&o._cho)kyVe()},600));return o})}
/* dang go do ma co ban moi → khoan ve lai the do, chi ghi nhan; go xong hoac xoa trong thi doi */
function kyDat(o,h,tt){o._cho=o._h!==h&&kyDo(o);if(!o._cho){dat(o,h);kyKhoiPhuc(o)}const n=o._cho&&!tt?'Có bản khác':tt;if(n)o.dataset.tt=n;else delete o.dataset.tt}
function kyVe(){const D=KYS.ds;if(!D)return;
 const X=KYS.xong,K=D.map((d,i)=>d||(X[i]?kySach(kyCu(i),i):null)),cho=DS_MAY.some((m,i)=>!X[i]),hong=DS_MAY.filter((m,i)=>X[i]&&!D[i]).map(m=>m.ma),
  nhan=cho||(!KYS.lan&&D.some(kyQuaHan))?'Đang cập nhật':hong.length?'Thiếu '+hong.join(', '):'',noi=$('#noi');
 if(!K.some(Boolean)){const o=noi.querySelector(':scope>.ky')?._o;if(o?.some(kyDo)){o.forEach(x=>{x.dataset.tt='Số cũ';x.dataset.khoa=1});return}
  noi._h=null;dat(noi,'<div class="the">Chưa nhận được dữ liệu. Chọn lại mục để thử.</div>');return}
 kyLay('kiem-soat');kySachBeta(KYD['kiem-soat']);const O=kyO(),H=kyCacThe(K),m=$('main'),mr=m.getBoundingClientRect(),giua=mr.top+mr.height/2,R=x=>x.getBoundingClientRect(),
  neo=O.find(o=>o.contains(document.activeElement))||O.find(o=>o._h&&R(o).top<=giua&&R(o).bottom>giua),tr=neo&&R(neo).top,
  c=K.map((d,i)=>[d,i]).filter(x=>x[0]?.key?.length).sort((a,b)=>b[0].luc.localeCompare(a[0].luc))[0],cu=!cho&&c&&!D[c[1]]?'Số cũ':nhan;
 const w=O[0].offsetWidth;if(O[0]._h)O[0].style.minHeight=O[0]._w===w?O[0].getBoundingClientRect().height+'px':'';O[0]._w=w;   // khong co lai giua chung → nut ben duoi dung yen
 H.forEach((h,i)=>{kyDat(O[i],h,i?cu:nhan);if(DS_MAY.some((x,j)=>kyMoi(j)))delete O[i].dataset.khoa;else O[i].dataset.khoa=1});
 const tl=O[5];
 let phim='';try{phim=cho?(tl._h||''):kyTuLam(D)}catch(x){phim='<div class="the">Chưa đọc được danh sách video tự làm.</div>'}
 dat(tl,phim);tl.inert=cho;if(nhan)tl.dataset.tt=nhan;else delete tl.dataset.tt;
 const B=KYD['kiem-soat'],bx=B.xong||[],bc=DS_MAY.some((x,i)=>!bx[i]),bh=DS_MAY.filter((x,i)=>bx[i]&&!B.ds[i]).map(x=>x.ma);
 dat(O[4],kyBeta()||(bh.length?`<div class="the"><h2>Chăm sóc nick beta</h2><div class="nho">Chưa lấy được số nick beta từ ${e(bh.join(', '))}.</div></div>`:''));
 O[4].classList.toggle('che',!!(bc&&B.ds));const bn=bc?'Đang cập nhật':bh.length?'Thiếu '+bh.join(', '):'';if(bn)O[4].dataset.tt=bn;else delete O[4].dataset.tt;
 kyBan();if(neo){const d=R(neo).top-tr;if(d)m.scrollTop+=d}}
/* chi gui khi vua nhan duoc so cua may do; khong tu gui lai, so dang go van con */
function kyDuoc(i,ma){if(kyMoi(i)&&(!ma||KYS.ds.some((d,j)=>kyMoi(j)&&d.key?.some(x=>x.ma===ma))))return true;
 if(kyQuaHan(KYS.ds[i])){alert('Số liệu của máy này đã cũ. Trang sẽ lấy lại số, nháp của bạn vẫn còn.');kyTai();return false}
 const dang=KYS.xong.some(x=>!x);alert(kyMoi(i)?'Loại video này không còn trong danh sách vừa nhận, chưa gửi. Số bạn gõ vẫn còn.':dang?`Đang lấy lại số từ ${DS_MAY[i].ma}, chưa gửi. Chờ vài giây rồi bấm lại.`:`Chưa lấy lại được số từ ${DS_MAY[i].ma}, chưa gửi. Máy đang lấy lại, chờ vài giây rồi bấm lại.`);
 if(!dang&&!kyMoi(i)){DL={};KYD={};ve()}return false}
/* 01/01: video tu lam cho nick beta: xem ngay ban chua dang, bai nao da len, nick nao chua co video (video_tu_lam.py).
   Nut Dang / Sua / Bo (duyet_video.py): chi dang khi nguoi dung bam, may chu kiem lai dung ban dang nhin roi moi ghi */
const tlVS={trung:'Phim gốc này đã dùng cho nick khác, đăng nữa dễ bị đánh trùng. Bấm Bỏ, hoặc Sửa để nhắn máy chọn phim khác.',cam:'TikTok đang cấm nick này đăng bài, chưa đăng được.',loi:'Chưa có tên bài và mô tả nên chưa đăng được. Bấm Sửa để nhắn máy viết.',tep:'Chưa thấy bản đủ nét nên chưa đăng được. Bấm Sửa để nhắn máy kiểm.',khac:'Bản để đăng không khớp bản xem. Bấm Sửa để nhắn máy kiểm.'};
function tlBam(viec,ma){const i=DS_MAY.findIndex((m,j)=>KYS.ds?.[j]?.tu_lam),d=KYS.ds?.[i]?.tu_lam;if(i<0||!kyDuoc(i))return;
 const x=(viec==='vd_huy'?d.hen:viec==='vd_lay'?d.cu:d.cho).find(x=>x.ma===ma);if(!x)return;
 const loi=()=>(x.gan?`\n\nLưu ý: nick này đã có bài lúc ${tlLuc(x.gan)}.`:'')+`\n\nTên bài: ${x.loi.title}\n\nMô tả: ${x.loi.caption}\n\n${x.loi.hashtags}`,hoi={vd_ngay:()=>`Đăng NGAY video này lên #${x.nick}? Gửi rồi không huỷ được.`+loi(),vd_dang:()=>`Hẹn đăng video này lên #${x.nick} lúc ${tlLuc(x.gio)}?`+loi(),vd_bo:()=>`Bỏ video này của #${x.nick}? Tệp vẫn còn, lấy lại được.`,vd_huy:()=>`Huỷ hẹn đăng bài "${x.ten}" của #${x.nick}?`}[viec];
 if(hoi&&!confirm(hoi()))return;
 kyGui(DS_MAY[i].goc,{viec,ma,luc:Math.floor(x.luc||0)},r=>alert(r.tb))}
/* 01/01: bai da len so voi muc thuong cua chinh nick do, cham sau 24 gio (ket_qua_tu_lam.py) */
const tlSo=(k,tre,sau)=>!k?tre?(" · thiếu mốc 24 giờ"+(sau?" · "+f(sau.xem)+" xem ở "+f(sau.gio,1)+" giờ":"")):' · chấm sau 24 giờ':k.ti==null?' · nick chưa đủ bài cũ để so':` · chấm lúc ${f(k.gio||24,1)} giờ: ${f(k.xem??0)} xem · mức thường ${f(k.thuong,1)} <span class="nhan ${k.ti>1?'n-thang':k.ti>=.7?'n-ngang':'n-thua'}">${k.ti>1?'Hơn':k.ti>=.7?'Gần bằng':'Kém'}</span>`;
function tlKQ(k){if(!k)return '';const o=(v,t)=>`<div><b>${v}</b><span>${t}</span></div>`,g=(t,x)=>x.n?`${t}: ${f(x.hon)}/${f(x.n)} bài hơn${x.n<30||x.nick<15?' (còn ít bài, chưa kết luận)':''}. `:'';
 const cu=k.luc&&Date.now()-new Date(k.luc.replace(' ','T')+':00+07:00')>12*36e5;
 return `${cu?'<div><span class="nhan n-thua">Số cũ, máy chưa đo lại</span></div>':''}<div class="tl-d">${o(f(k.doi),'bài chờ đo')}${o(f(k.n),'bài đúng mốc')}${o(k.n?f(k.hon)+'/'+f(k.n):'–','bài hơn mức thường của nick')}</div><div class="nho">So từ 24 đến trước 27 giờ. ${f(k.tre||0)} bài thiếu mốc · ${f(k.thieu||0)} bài thiếu mức thường. Chưa thể kết luận do độ dài.</div>${k.n?`<div class="nho">Bài đứng giữa đạt ${f(Math.round(k.giua*100))}% mức thường. ${g('Từ 2 phút',k.dai)}${g('Dưới 2 phút',k.ngan)}AI dựng video đọc bảng này trước khi chọn phim mới.</div>`:''}`}
const tlLuc=t=>{if(!t)return 'chưa rõ giờ';const d=new Date(t*1000+7*36e5).toISOString();return d.slice(11,16)+' ngày '+d.slice(8,10)+'/'+d.slice(5,7)},
 tlDai=g=>!g?'':g<60?f(g)+' giây':f(Math.floor(g/60))+' phút'+(g%60?' '+f(g%60)+' giây':''),
 tlTT={hen:['Đã hẹn giờ','n-chay'],cho:['Chưa được duyệt','n-som'],lo:['Lỡ giờ, chưa đăng','n-thua'],hong:['Gửi bị lỗi','n-thua'],chua_thay:['Đã gửi, chưa thấy trên nick','n-thua'],len:['Đã lên','n-thang'],mat:['Không còn công khai','n-thua']};
function kyTuLam(ds){const co=ds.findIndex(d=>d?.tu_lam),d=ds[co]?.tu_lam,m=DS_MAY[co],the=x=>`<div class="the"><h2>Video tự làm</h2>${x}</div>`;
 if(!d){const mat=DS_MAY.filter((_,i)=>!ds[i]).map(x=>x.ma);return mat.length?the(`<div class="nho">Chưa nhận được số của ${e(mat.join(', '))}. Kiểm tra mạng rồi mở lại trang.</div>`):''}
 if(d.loi)return the('<div class="nho">Chưa đọc được sổ đăng nên không biết video nào đã lên. Máy tự đọc lại sau 2 phút.</div>');
 const C=d.cho,H=d.hen,cu=d.cu||[],ten=x=>x.phan?'Phần '+f(x.phan):'',
  nut=(x,v,t,k='nut')=>`<button class="${k}" onclick="tlBam('${v}','${e(x.ma)}')">${t}</button>`,xem=x=>`<a class="nut" href="${m.goc}/xem-video?ma=${e(x.ma)}">▶ Xem</a>`,
  cho=(x,i,L)=>`<div class="dong"><b>${nk(m.ma,x.nick)}${ten(x)?' · '+ten(x):''}</b>${x.ten?`<div>${e(x.ten)}</div>`:''}<div class="nho">${x.giay?'Dài '+tlDai(x.giay)+', dựng':'Dựng'} lúc ${tlLuc(x.luc)}${x.goc&&L[i-1]?.goc?.link!==x.goc.link?`<br>Phim gốc: <a href="${e(x.goc.link)}" target="_blank" rel="noopener">${e(x.goc.ten||'mở YouTube')}</a>`:''}</div>
  ${x.loi?`<div class="tl-l"><b>${e(x.loi.title)}</b><div class="nho">${e(x.loi.caption)}<br>${e(x.loi.hashtags)}</div></div>`:''}${x.kt?`<div class="nho">${tlVS[x.kt]||'Chưa đăng được.'}</div>`:''}
  ${ADMIN?`<div class="tl-n">${xem(x)}${x.gio?nut(x,'vd_ngay','✅ Đăng ngay')+nut(x,'vd_dang','🕒 Hẹn '+tlLuc(x.gio).slice(0,5),'nut phu'):''}<a class="nut phu" href="${m.goc}/chat?nhap=${encodeURIComponent(`Sửa video tự làm #${x.nick}${ten(x)?' '+ten(x).toLowerCase():''} (${x.tep}): `)}">✏️ Sửa</a>${nut(x,'vd_bo','Bỏ','bo')}</div>`:''}</div>`,
  boRoi=x=>`<div class="dong"><b>${nk(m.ma,x.nick)}${ten(x)?' · '+ten(x):''}</b> <span class="nhan n-ngang">${x.bo?'Đã bỏ':'Có bản mới hơn'}</span><div class="nho">${x.giay?'Dài '+tlDai(x.giay)+', dựng':'Dựng'} lúc ${tlLuc(x.luc)}</div>${ADMIN?`<div class="tl-n">${xem(x)}${x.bo?nut(x,'vd_lay','Lấy lại','bo'):''}</div>`:''}</div>`,
  hen=x=>`<div class="dong"><b>${nk(m.ma,x.nick)}</b> <span class="nhan ${tlTT[x.tt][1]}">${tlTT[x.tt][0]}</span>${x.trung?' <span class="nhan n-thua">TikTok coi là trùng</span>':''}<div>${x.bai&&x.at&&x.tt==='len'?`<a href="https://www.tiktok.com/@${encodeURIComponent(x.at)}/video/${encodeURIComponent(x.bai)}" target="_blank" rel="noopener">${e(x.ten)}</a>`:e(x.ten)}</div><div class="nho">${tlLuc(x.luc)}${x.tt==='len'?x.xem==null?' · chưa đo lượt xem':` · ${f(x.xem)} xem`:''}${x.giay?' · '+tlDai(x.giay):''}${x.tt==='len'?tlSo(x.kq,x.mat_moc,x.kq48):''}</div>${ADMIN&&x.tt==='hen'?nut(x,'vd_huy','Huỷ hẹn','bo'):''}</div>`,
  n=C.length>5?4:C.length,len=H.filter(x=>x.tt==='len').length,kt=H.filter(x=>['lo','hong','chua_thay','mat'].includes(x.tt)).length,doi=H.filter(x=>x.tt==='hen'||x.tt==='cho').length;
 return the(`${tlKQ(d.kq)}<div><b>${C.length?f(C.length)+' video chờ bạn xem':'Không có video nào chờ bạn'}</b></div>${C.length?'<div class="nho">Chỉ đăng khi bạn bấm. Hẹn giờ thì huỷ được trước giờ đăng.</div>':''}${C.slice(0,n).map(cho).join('')}${C.length>n?hang('tl-c',`Xem thêm ${f(C.length-n)} video chờ bạn`,'#'+[...new Set(C.slice(n).map(x=>x.nick))].join(', #'),'',C.slice(n).map(cho).join('')):''}
 ${H.length?hang('tl-h',`${f(len)} bài đã lên${doi?`, ${f(doi)} bài chờ tới giờ`:''}`,kt?f(kt)+' bài có vấn đề':'','',H.map(hen).join('')+((d.kq?.luc||d.soi)?(s=>`<div class="nho">Lượt xem đo lúc ${e(s.slice(11)+' ngày '+s.slice(8,10)+'/'+s.slice(5,7))}. Muốn số mới, bấm vào số nick.</div>`)(d.kq?.luc||d.soi):'')):''}
 ${cu.length?hang('tl-b',`${f(cu.length)} bản cũ hoặc đã bỏ`,'Không đăng, giữ lại để xem','',cu.map(boRoi).join('')):''}
 ${d.thieu==null?'<div class="nho">Chưa kiểm được nick nào còn thiếu video.</div>':d.thieu.length?hang('tl-t',`${f(d.thieu.length)} nick chưa có video tiếp theo`,'Đã tắt lịch tự động, không có video chưa đăng hay hẹn giờ','',`<div class="dong">${d.thieu.map(p=>nk(m.ma,p)).join(' &nbsp; ')}</div>`):''}`)}
/* 29/12: bang cham soc rieng nick beta, so do canh_beta.py soi moi sang */
function kyBeta(){const KS0=kyLay('kiem-soat'),d=(KS0||[]).map(x=>x?.soi).filter(x=>x?.nick?.length).sort((a,b)=>b.luc.localeCompare(a.luc))[0];
 if(!d)return KS0&&KS0.some(Boolean)?'':`<div class="the"><h2>Chăm sóc nick beta</h2><div class="nho">${KS0?'Chưa lấy được số nick beta. Kiểm tra mạng rồi mở lại trang.':'Đang lấy số nick beta…'}</div></div>`;
 const N=d.nick,co=N.filter(x=>x.tien!=null),tien=co.reduce((a,x)=>a+x.tien,0),loai=N.reduce((a,x)=>a+(x.loai||0),0),
  [ng,gio]=d.luc.split(' '),nhom=m=>N.filter(x=>x.muc===m),cu=Date.now()-new Date(ng+'T'+gio+':00+07:00')>36*36e5,
  dong=x=>`<div class="dong"><b>${nk(d.may,x.pid)}</b>${x.tien?` <span class="nhan n-thang">$${x.tien.toFixed(2)}</span>`:''}${x.bat?'':' <span class="nhan n-ngang">Lịch tắt</span>'}
  ${x.y.map(y=>`<div>${e(y[1])}</div>`).join('')}<div class="nho">${x.y.some(y=>y[0]==='tut')?'':x.view!=null?`Bài thường ${kyG(x.view)} xem${x.truoc!=null?`, đợt trước ${kyG(x.truoc)}`:''}. `:'Chưa đủ bài để tính view. '}${x.bai7!=null?`7 ngày: ${f(x.dai7)} bài dài trên ${f(x.bai7)} bài.`:''}${x.thieu.length?` Chưa đọc được: ${e(x.thieu.join(', '))}.`:''}</div></div>`,
  D=nhom('do'),V=nhom('vang'),X=nhom('xanh'),K=d.kenh||[],
  kM={cao:['Hay trùng, nên tránh','n-thua'],vua:['Thỉnh thoảng trùng','n-som'],chua:['Chưa đủ 5 bài','n-ngang'],thap:['Ít trùng','n-thang']},
  kD=x=>`<div class="dong"><b>${e(x.kenh)}</b> <span class="nhan ${kM[x.muc][1]}">${kM[x.muc][0]}</span><div class="nho">${nk(d.may,x.pid)}${x.dang?'':' (kênh cũ)'} · trùng ${f(x.trung)}/${f(x.bai)} bài${x.dai?`, bài dài ${f(x.dai_trung)}/${f(x.dai)}`:''}</div></div>`;
 return `<div class="the"><h2>Chăm sóc nick beta</h2>${cu?'<div><span class="nhan n-thua">Số cũ, máy chưa soi lại</span></div>':''}
 <div><b>$${tien.toFixed(2)}</b> tháng này${co.length<N.length?` (mới đọc được ${f(co.length)}/${f(N.length)} nick)`:''} · ${f(loai)} bài bị loại vì không nguyên gốc</div>
 ${kyDai(d)}
 ${D.length?`<h3>Cần xử lý (${D.length})</h3>${D.map(dong).join('')}`:''}${V.length?hang('kb-v',`Cần để ý (${V.length})`,'','',V.map(dong).join('')):''}${X.length?hang('kb-x',`Ổn (${X.length})`,'','',X.map(dong).join('')):''}
 ${K.length?hang('kb-k',`Kênh nguồn: ${f(K.filter(x=>x.muc==='cao').length)} kênh hay trùng`,'Trùng là TikTok thấy video này đã có người đăng trước','',K.map(kD).join('')+'<div class="nho">Kênh mới gán: đợi 5 bài đầu rồi xem ở đây. Từ 2 bài trùng là dấu hiệu xấu, bài dài dễ không được tính tiền.</div>'):''}
 <div class="nho">Soi lúc ${e(gio)} ngày ${e(ng.slice(8)+'/'+ng.slice(5,7))}. Máy chỉ xem, không tự đổi gì.</div></div>`}
/* 30/12: nick nao con dang bai duoi 1 phut, theo viec DANG lam (khong theo 7 ngay qua, vi nick vua doi kenh bai cu van ngan) */
function kyDai(d){const L=d.dai||[];if(!L.length)return '';
 const n=k=>L.filter(x=>x.kieu===k),A=n('ngan'),B=n('dai'),T=n('tat'),C=n('chua'),
  dong=x=>`<div class="dong"><b>${nk(d.may,x.pid)}</b> ${e(x.kenh||'chưa gắn kênh')}<div class="nho">${x.giay.length?`${f(x.giay.length)} bài gần nhất dài ${x.giay.map(g=>f(g)).join(', ')} giây.`:'Chưa đọc được bài đã đăng.'}${x.kieu==='tat'?'':x.cho?` Còn ${f(x.cho)} bài chờ${x.cho_giay?`, ngắn nhất ${f(x.cho_giay)} giây`:''}.`:' Hết bài chờ.'}</div></div>`;
 return `<h3>Độ dài bài đang đăng</h3>${A.length?hang('kb-n',`${f(A.length)} nick còn đăng bài dưới 1 phút`,'Bài dưới 1 phút không được tính tiền','',A.map(dong).join('')):'<div class="dong">Không còn nick nào đăng bài dưới 1 phút.</div>'}${
  B.length?hang('kb-d',`${f(B.length)} nick đăng bài trên 1 phút`,'Nick vừa chuyển có thể còn vài bài cũ ngắn','',B.map(dong).join('')):''}${
  T.length?hang('kb-t',`${f(T.length)} nick tắt lịch tự động`,'','',T.map(dong).join('')):''}${C.length?hang('kb-c',`${f(C.length)} nick chưa đọc được bài`,'','',C.map(dong).join('')):''}`}
/* the "nen lam video gi": cach lam lay tu C.cach */
function kyCach(x,c){const v=x.mau[0];
 return hang('kc-'+x.ma,e(x.ten),e(c.mot_cau),'',`<div class="ky-c">${x.du?`<div class="nho">${f(x.khoe)} trong ${f(x.du)} kênh làm loại này có bài dài thường trên 10 nghìn xem.</div>`:''}
 <h3>3 giây đầu</h3><p>${e(c.mo_dau)}</p><h3>Làm từng bước</h3><ol>${c.cac_buoc.map(t=>`<li>${e(t)}</li>`).join('')}</ol>
 <h3>Lấy cảnh ở đâu</h3><p>${e(c.lay_canh)}</p>${c.can_tranh?`<h3>Tránh</h3><p>${e(c.can_tranh)}</p>`:''}${c.tieu_de.length?`<h3>Tiêu đề mẫu</h3><p>${c.tieu_de.map(e).join('<br>')}</p>`:''}
 <h3>Xem mẫu</h3>${c.xem.map(y=>`<div class="dong"><a href="https://youtu.be/${encodeURIComponent(y.id)}" target="_blank" rel="noopener">${e(y.ten)}</a><div class="nho">YouTube, ${kyG(y.view)} xem, ${f(y.giay)} giây</div></div>`).join('')}${v?`<div class="dong">${kyU(v.u,v.id)}<div class="nho">TikTok, ${kyG(v.view)} xem, ${f(v.giay)} giây</div></div>`:''}
 ${kyForm(x)}</div>`)}
const kyForm=x=>ADMIN?`<h3>Bạn làm loại này?</h3><form data-ma="${e(x.ma)}" onsubmit="kyTest(event)"><select name="may" aria-label="Máy">${DS_MAY.map(m=>`<option>${e(m.ma)}</option>`).join('')}</select><input name="pid" required pattern="(?=[0-9]*[1-9])[0-9]{1,10}" title="Nhập số nick bằng chữ số" inputmode="numeric" placeholder="Số nick, ví dụ 490" aria-label="Số nick"><button class="nut">Theo dõi giúp tôi</button></form><div class="nho">Đăng đủ 8 bài dài, máy sẽ ghi ở đây nên làm tiếp hay đổi. Không đổi gì trên nick.</div>`:'';
const kyTestThe=x=>`<div class="dong"><b>${nk(x.m.ma,x.pid)} · ${e(x.ten)}</b> <span class="nhan ${kyKL[x.kl][1]}">${kyKL[x.kl][0]}</span>
 <div class="nho">Từ ${e(x.ngay.slice(8)+'/'+x.ngay.slice(5,7))}: ${f(x.dai)} bài dài trên ${f(x.bai)} bài, ${f(x.du)}/8 bài đã qua 48 giờ.${x.tv!=null?` Thường ${kyG(x.tv)} xem, cao nhất ${kyG(x.cao)}.`:''}</div>${ADMIN?`<button class="bo" onclick="kyBo('${e(x.m.goc)}','${e(x.ma)}',${Number(x.pid)})">Bỏ theo dõi</button>`:''}</div>`;
const kyMuc={test:['Nên test','n-thang'],doi:['Theo dõi thêm','n-som'],bo:['Chưa nên làm','n-thua'],chua:['Chưa đủ đối thủ để chấm','n-ngang']},
 kyKL={dang:['Đang gom bài','n-chay'],dat:['✅ Đạt, làm tiếp','n-thang'],truot:['❌ Trượt, đổi loại khác','n-thua'],them:['Lưng chừng, đăng thêm 8 bài','n-som']},
 kyG=n=>n==null?'chưa rõ':n>=1e6?f(n/1e6,1)+' triệu':n>=1e4?f(n/1e3)+' nghìn':f(n),
 kyU=(u,id)=>`<a href="https://www.tiktok.com/@${encodeURIComponent(u)}${id?'/video/'+encodeURIComponent(id):''}" target="_blank" rel="noopener">@${e(u)}</a>`;
/* KYG = lenh dang gui. Chi chan bam lap TREN TRANG NAY; trang khac, may khac van gui duoc, may chu tu lo chong trung */
let KYG='';
// Nho nhap trong tab, tach theo may va loai video. Khong tu gui.
function kyDauNhap(o,co){
 const the=o.closest('details');if(!the)return;
 the.toggleAttribute('data-nhap',co)
}
const kyNhaps=new Map(),kyId=o=>'lv1|'+DS_MAY.map(m=>m.ma+'@'+m.goc).join(',')+'|'+(o.dataset.ma?'test:'+o.dataset.ma:'them');
function kyNho(o,v){
 const k=kyId(o);kyNhaps.set(k,v);
 try{if(v)sessionStorage.setItem(k,v);else sessionStorage.removeItem(k)}catch(x){}
}
function kyDoc(o){
 const k=kyId(o);if(kyNhaps.has(k))return kyNhaps.get(k);
 try{return sessionStorage.getItem(k)}catch(x){return null}
}
function kyLuu(o){
 if(!o?.matches('.ky form'))return;
 const co=[...o.elements].some(x=>x.name&&(x.tagName==='SELECT'?x.selectedIndex>0:x.value));
 kyNho(o,co?kyNhap(o):null);kyDauNhap(o,co)
}
function kyKhoiPhuc(o){
 if(!ADMIN)return;
 for(const f of o.querySelectorAll('form')){
  if(f._daDoc)continue;f._daDoc=true;
  const v=kyDoc(f);if(!v)continue;
  const d=new URLSearchParams(v);
  if(f.elements.may&&!DS_MAY.some(m=>m.ma===d.get('may')))continue;
  for(const x of f.elements)if(x.name&&d.has(x.name))x.value=d.get(x.name);
  kyDauNhap(f,true);
  const the=f.closest('details');if(the)the.open=true;
 }
}
if(typeof document!=='undefined'){
 for(const t of ['input','change'])document.addEventListener(t,ev=>kyLuu(ev.target.form));
}
const kyBan=()=>$('#noi>.ky')?.toggleAttribute('data-gui',!!KYG),kyNhap=o=>new URLSearchParams(new FormData(o)).toString(),
 kyXoa=(o,cu)=>{
  if(kyDoc(o)===cu)kyNho(o,null);
  for(const f of new Set([o,...document.querySelectorAll('#noi .ky form')]))
   if(kyId(f)===kyId(o)&&kyNhap(f)===cu){f.reset();kyDauNhap(f,false)}
 };   // da go tiep trong luc cho → giu nguyen
function kyGui(goc,d,xong){const k=goc+'|'+new URLSearchParams(d);
 if(KYG){if(KYG!==k)alert('Đang gửi lệnh trước, chưa gửi lệnh này. Chờ vài giây rồi bấm lại.');return}
 KYG=k;kyBan();const ac=new AbortController(),h=setTimeout(()=>ac.abort(),30000),
  lai=()=>{DL.lv=null;const o=$('#noi>.ky')?._o;if(o)o[0]._w=0;if(MUC==='lv')ve()};   // _w=0: cho the dau co lai, kyVe bu cuon
 return fetch(goc+'/app/api/key',{method:'POST',signal:ac.signal,body:new URLSearchParams(d)}).then(r=>r.json()).then(r=>{KYG='';if(!r.ok)alert(r.tb||'Chưa lưu được.');else{xong&&xong(r);lai()}})
  .catch(()=>{KYG='';alert('Mất kết nối, chưa rõ máy chủ đã nhận chưa. Trang sẽ lấy lại số, xem lại rồi hãy gửi lần nữa.');lai()}).finally(()=>{clearTimeout(h);KYG='';kyBan()})}
function kyTest(ev){ev.preventDefault();const o=ev.target,m=DS_MAY.find(x=>x.ma===o.may.value),p=o.pid.value.trim();if(!m||!/^\d{1,10}$/.test(p)||!Number(p)){o.pid.focus();return}
 if(!kyDuoc(DS_MAY.indexOf(m),o.dataset.ma))return;const cu=kyNhap(o),k=KYS.ds.flatMap((d,i)=>kyMoi(i)?d.key||[]:[]).find(x=>x.ma===o.dataset.ma);kyGui(m.goc,{viec:'test',ma:o.dataset.ma,ten:k?.ten||'',pid:p},()=>kyXoa(o,cu))}
function kyThem(ev){ev.preventDefault();const o=ev.target;if(!o.ten.value.trim()||!o.q.value.trim()||!kyDuoc(DS_MAY.findIndex(x=>x.goc===o.dataset.goc)))return;const cu=kyNhap(o);kyGui(o.dataset.goc,{viec:'them',ten:o.ten.value.trim(),q:o.q.value.trim()},()=>kyXoa(o,cu))}
function kyBo(goc,ma,pid){const i=DS_MAY.findIndex(x=>x.goc===goc);if(i>=0&&kyDuoc(i)&&KYS.ds[i].test.some(x=>x.ma===ma&&x.pid===pid)&&confirm('Bỏ theo dõi test ở nick #'+pid+'?'))kyGui(goc,{viec:'bo',ma,pid})}
function kyThe(x){const d=x.truoc==null?0:x.diem-x.truoc,nho=x.kenh_nho+x.yt_nho;
 return `<details class="the" data-k="ky-${e(x.ma)}"><summary><div class="ky-t"><div class="ky-d"><b>${e(x.ten)}</b><b>${x.muc==='chua'?'–':f(x.diem)}</b></div>
 <span class="nhan ${kyMuc[x.muc][1]}">${kyMuc[x.muc][0]}</span>${d&&x.muc!=='chua'?` <span class="${d>0?'len':'xuong'}">${d>0?'+':''}${f(d)} so với lần trước</span>`:''}
 <div class="nho">${x.du?`${f(x.khoe)}/${f(x.du)} đối thủ có bài dài thường đạt từ 10.000 xem.`:'Chưa thấy đối thủ nào đăng đều bài dài.'}${nho?` ${f(nho)} kênh nhỏ có bài dài trên 100.000 xem.`:''}</div></div></summary>
 <h3>Số để quyết</h3><div class="nho">${x.so_hai?`Bài dài hơn bài ngắn ở ${f(x.dai_hon)}/${f(x.so_hai)} đối thủ đăng cả hai loại. `:''}${x.giay_no?`Bài nổ thường dài ${f(x.giay_no)} giây. `:''}${x.nha>=3?`Nhà mình: ${f(x.nha_dat)}/${f(x.nha)} nick có bài dài thường từ 1.000 xem.`:'Nhà mình chưa đủ nick để so.'}${x.thieu.length?` Thiếu: ${e(x.thieu.join(', '))}, điểm tính trên phần còn lại.`:''}</div>
 ${x.doi_thu.length?`<h3>Đối thủ nên xem</h3>${x.doi_thu.map(k=>`<div class="dong">${kyU(k.u)} · ${kyG(k.fl)} follow<div class="nho">Bài dài thường ${kyG(k.tv_dai)} xem${k.tv_ngan!=null?', bài ngắn '+kyG(k.tv_ngan):''} · ${f(k.tuan,1)} bài/tuần${k.them!=null?` · bài dài +${kyG(k.them)} xem/ngày`:''}</div></div>`).join('')}`:''}
 ${x.mau.length?`<h3>Bài dài nổ trên TikTok</h3>${x.mau.map(v=>`<div class="dong">${kyU(v.u,v.id)} · <b>${kyG(v.view)} xem</b> · ${f(v.giay)} giây · ${f(v.ngay)} ngày trước<div class="nho">${e(v.chu)}</div></div>`).join('')}`:''}
 ${x.mau_yt.length?`<h3>Kênh YouTube nhỏ đang nổ</h3>${x.mau_yt.map(v=>`<div class="dong"><a href="https://youtu.be/${encodeURIComponent(v.id)}" target="_blank" rel="noopener">${e(v.ten)}</a><div class="nho">${e(v.kenh)}, ${kyG(v.sub)} đăng ký · ${kyG(v.view)} xem · ${f(v.giay)} giây</div></div>`).join('')}`:''}
 <h3>Từ để tìm và gắn thẻ</h3><div class="nho">${e(x.q)} · ${[x.tag0,...x.tag].filter((t,i,a)=>t&&a.indexOf(t)===i).map(t=>'#'+e(t)).join(' ')}</div>
 </details>`}
function veKey(ds){return [...kyCacThe(ds),kyTuLam(ds),kyBeta()].join('')}
function kyCacThe(ds){const c=ds.filter(x=>x?.key?.length).sort((a,b)=>b.luc.localeCompare(a.luc))[0],T=DS_MAY.map((m,i)=>{const moi=kyMoi(i),r=(ds[i]?.test||[]).map(x=>kyTestThe({...x,m})).join(''),cho=!KYS.xong[i]||(!KYS.lan&&kyQuaHan(ds[i]));
   return r?`<div class="ky-m${moi?'':' ky-che'}" data-che="${cho?'Đang lấy lại số':'Chưa lấy lại được số'} từ ${e(m.ma)}">${r}</div>`:moi?'':`<div class="nho">${cho?'Đang lấy số':'Chưa lấy được số'} từ ${e(m.ma)}.</div>`}).join(''),C=c?.cach||{},may=x=>c.tai_may.includes(x.ma),
  L=(c?.key||[]).filter(x=>C[x.ma]&&x.khoe>0&&(x.muc==='test'||x.muc==='doi')),tai=L.filter(may).slice(0,3),quay=L.filter(x=>!may(x)).slice(0,4),
  nhom=(m,t)=>{const a=(c?.key||[]).filter(x=>x.muc===m);return a.length?`<h3>${t} (${a.length})</h3>${a.map(kyThe).join('')}`:''};
 return [`<div class="the"><h2>Bạn đang làm</h2><div class="nho">${ds.map((d,i)=>d?e(DS_MAY[i].ma)+' · '+(Number.isFinite(d.tinh_luc)?'tổng hợp lúc '+tlLuc(d.tinh_luc):'chưa rõ giờ tổng hợp')+(kyQuaHan(d)&&KYS.lan&&KYS.xong[i]?' (số cũ, bấm Làm video để thử lại)':''):'').filter(Boolean).join('<br>')}</div>${T||'<div class="nho">Chưa theo dõi nick nào.</div>'}</div>`,
 `<div class="the"><h2>Làm được trên máy tính</h2>${tai.length?`<div class="nho">Dài 1 đến 3 phút, dành cho nick beta. Bấm vào để xem cách làm từng bước.</div>${tai.map(x=>kyCach(x,C[x.ma])).join('')}`:'<div class="nho">Chưa có gợi ý. Máy soi lại lúc 12:30 mỗi ngày.</div>'}</div>`,
 quay.length?`<div class="the"><h2>Nếu bạn quay được cảnh thật</h2>${quay.map(x=>kyCach(x,C[x.ma])).join('')}</div>`:'',
 `<div class="the"><h2>Thêm</h2>${c?hang('ky-het',`Tất cả ${f(c.key.length)} loại video đã soi`,'','',`${nhom('test','Nên test')}${nhom('doi','Theo dõi thêm')}${nhom('chua','Chưa đủ đối thủ để chấm')}${nhom('bo','Chưa nên làm')}
 <h3>Cách chấm</h3><div class="nho">Tối đa 100 điểm: bài dài thường ngày của đối thủ (40), kênh TikTok nhỏ có bài dài nổ (20), kênh YouTube nhỏ có bài dài nổ (15), nick nhà mình (25). Thiếu phần nào thì chia lại và ghi rõ.<br>Chấm bài bạn làm: đủ 8 bài dài qua 48 giờ. Đạt khi bài thường từ 1.000 xem hoặc có 2 bài từ 10.000. Trượt khi thường dưới 300.<br>Cập nhật ${e(c.luc.slice(11))} ngày ${e(c.luc.slice(8,10)+'/'+c.luc.slice(5,7))}.</div>`):''}
 ${ADMIN?hang('ky-them','Thêm loại video của bạn','Máy tự đi soi đối thủ','',`<form data-goc="${e(DS_MAY[0].goc)}" onsubmit="kyThem(event)"><input name="ten" required pattern=".*\\S.*" style="flex-basis:100%" maxlength="60" placeholder="Tên, ví dụ: Sửa đồng hồ" aria-label="Tên loại video"><input name="q" required pattern=".*\\S.*" style="flex-basis:100%" maxlength="60" placeholder="Từ tiếng Anh: watch repair" aria-label="Từ tìm tiếng Anh"><button class="nut">Thêm</button></form><div class="nho">Máy soi trong lượt 12:30 kế tiếp.</div>`):''}</div>`]}
"""


def luu(f: dict) -> dict:
    """Chi ghi so theo doi. Kiem tra lai ngay trong khoa de tranh hai tab ghi de nhau."""
    import re, key_beta as k, web_do
    viec = f.get("viec")
    try:
        if viec in ("vd_ngay", "vd_dang", "vd_bo", "vd_lay", "vd_huy"):   # 01/01: nut o video tu lam
            import duyet_video
            r = duyet_video.lam(f)
            with web_do._khoa: web_do._nho.pop("key_beta", None)
            return r
        if viec in ("test", "bo"):
            ma, so = f.get("ma", ""), f.get("pid", "")
            if not re.fullmatch(r"\w{1,40}", ma) or not re.fullmatch(r"[0-9]{1,10}", so) or not int(so):
                return {"ok": False, "tb": "Kiểm tra lại loại video và số nick."}
            if viec == "test":
                import db_app
                from contextlib import closing
                with closing(db_app.ket_noi()) as c:
                    co = c.execute("select 1 from profiles where id=? and deleted_at is null", (int(so),)).fetchone()
                if not co: return {"ok": False, "tb": f"Máy này không có nick #{so}."}
            loi = k.sua_test(ma, int(so), viec == "test", f.get("ten", "")[:60])
        elif viec == "them":
            loi = k.them_key(f.get("ten", ""), f.get("q", ""))
        else:
            return {"ok": False, "tb": "Lệnh lạ."}
    except (OSError, ValueError):
        return {"ok": False, "tb": "Chưa ghi được sổ. Hãy kiểm tra sổ rồi thử lại."}
    if loi: return {"ok": False, "tb": loi}
    with web_do._khoa:
        web_do._nho.pop("key_beta", None)
    return {"ok": True}
