"""TRANG VAN HANH (/chi-tiet, 25/12 viet lai ngan): may chay ra sao, loi dang vi dau, nick moi vao toi dau, luot Claude, thu chi.
Thay trang cu 4,5 man hinh lap so voi Hom nay / Nick / Nghien cuu. CHI DOC /app/api/live, /lo, /han-muc cua tung may."""
from __future__ import annotations

JS = r"""
const f=n=>n==null?'…':Number(n).toLocaleString('vi-VN',{maximumFractionDigits:1}),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),ngv=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'';
const dg=(ten,so,nho='',mau='')=>`<div class="d2"><span>${ten}${nho?`<small>${nho}</small>`:''}</span><b class="${mau}">${so}</b></div>`;
const doi=(o,h)=>dat(o,h);
function veMay(ds,xong){if(!ds.some(Boolean)&&!xong.every(Boolean))return;soQuyet(ds);
 doi('#may',ds.map((d,i)=>{const ma=DS_MAY[i].ma;if(!d)return `<section class="the" ${xong[i]?'':'style="min-height:520px"'}><h2><i class="den ${xong[i]?'do':'vang'}"></i>${ma}</h2><div class="nho">${xong[i]?'Không kết nối được. Kiểm tra máy có bật không.':'Đang tải…'}</div></section>`;
  const c=d.may?.chi_so||{},h=d.dieu_hanh||{},n=d.dang_nay||{},s=h.su_co?.gan||{},t=(n.ok||0)+(n.loi||0),k=d.kiem||{},hong=[...(k.loi||[]),...(k.thieu||[])],xau=s.tong>=10&&s.ok/s.tong<.7;
  return `<section class="the"><h2><i class="den ${xau||hong.length?'vang':'xanh'}"></i>${ma}</h2>
  ${dg('Bài hôm nay',f(n.ok)+' lên · <span class="xuong">'+f(n.loi)+' lỗi</span>',t?'Lỗi '+f(100*n.loi/t)+'%'+(h.bu?.tong?', đã đăng bù được '+f(h.bu.ok)+'/'+f(h.bu.tong)+' bài':''):'')}
  ${h.bu?.thieu?.bai?dg('Bài còn thiếu hôm nay',f(h.bu.thieu.bai),f(h.bu.thieu.nick)+' nick lỗi chưa có bài thay'+(h.bu.thieu.chua_bu?', '+f(h.bu.thieu.chua_bu)+' nick chưa tới lượt đăng bù':''),'xuong'):''}
  ${s.tong?dg('60 phút gần nhất',f(s.ok)+'/'+f(s.tong)+' bài lên','',xau?'xuong':''):''}
  ${dg('Nick đang bật lịch',f(h.bat),f(c.nick_doc)+' nick đọc được follow')}
  ${h.nam_im?.so?dg('Nick đã vào nhưng chưa đăng bài nào',f(h.nam_im.so),'Lịch đang tắt. '+h.nam_im.vi.map(x=>f(x[1])+' nick '+e(x[0])).join(', '),'xuong'):''}
  ${dg('Proxy YouTube',f(h.proxy))}
  ${dg('Ổ đĩa còn trống',f(c.o_trong_gb)+' GB','RAM đang dùng '+f(c.ram_pct)+'%',c.o_trong_gb<30?'xuong':'')}
  ${dg('Việc tự động',hong.length?f(hong.length)+' việc trục trặc':'Đều ổn',hong.map(e).join(', '),hong.length?'xuong':'len')}
  ${(h.top||[]).length?`<h3>Lỗi đăng 24 giờ qua</h3>${h.top.map(x=>dg(e(x[0]),f(x[1])+' lần')).join('')}`:''}
  <a class="nut phu" href="${DS_MAY[i].goc}/muc/lich">Lịch tự động ${ma}</a></section>`}).join(''));
 const co=ds.map(d=>d?.dieu_hanh?.dich).filter(Boolean),g=co[0];if(g){const M=(j)=>co.reduce((a,x)=>a+(x.moc?.[j]||0),0);
  doi('#dich',`<section class="the"><h2>Đích ${f(g.dich)} nick 10.000 follow</h2>${dg('Đã đạt',f(co.reduce((a,x)=>a+(x.dat||0),0))+'/'+f(g.dich),'Hạn '+ngv(g.han)+', còn '+f(g.con)+' ngày'+(co.length<DS_MAY.length?' · chưa đủ số các máy':''))}${dg('5.000 đến 9.999',f(M(2))+' nick')}${dg('1.000 đến 4.999',f(M(1))+' nick')}${dg('100 đến 999',f(M(0))+' nick')}</section>`)}
 if(xong.every(Boolean))document.getElementById('duoi').hidden=false;
 if(window.capNhatTien)capNhatTien(ds)}
function veLo(ds,xong){if(!xong.every(Boolean))return;const R=ds.flatMap((d,i)=>(d?.ds||[]).map(x=>({...x,m:DS_MAY[i].ma,can:x.nick-(x.trong||0)}))).filter(x=>x.can>0).sort((a,b)=>b.lo.localeCompare(a.lo)||a.m.localeCompare(b.m)),con=R.filter(x=>x.dang_nhap<x.can);
 const h=x=>dg('Lô '+ngv(x.lo)+' · '+x.m,f(x.dang_nhap)+'/'+f(x.can)+' đã vào',(x.bat_lich?f(x.bat_lich)+' nick đang đăng':'chưa đăng')+(x.co_fl?' · '+f(x.co_fl)+' nick có follow':''),x.dang_nhap<x.can?'xuong':'');
 doi('#lo',R.length?`<section class="the"><h2>Nick mới trong 14 ngày</h2>${con.length?con.map(h).join(''):'<div class="nho">Mọi nick đã đăng nhập.</div>'}<details data-k="lo"><summary>Xem đủ ${f(R.length)} lô</summary>${R.map(h).join('')}</details></section>`:'')}
function veHM(ds){const h=ds.map((d,i)=>{const L=(d?.muc||[]),g=(ma,ten)=>{const x=L.find(y=>y.ma===ma);return x?dg(DS_MAY[i].ma+' · '+ten,Math.round(x.dung)+'% đã dùng',x.mo_lai_chu?'Mở lại '+e(x.mo_lai_chu):'',x.dung>=90?'xuong':''):''};return g('phien','5 giờ')+g('tuan','tuần')}).join('');
 doi('#hm',h?`<section class="the"><h2>Lượt Claude</h2>${h}</section>`:'')}
const thay=()=>document.visibilityState==='visible',taiMay=()=>thay()&&layMay('live',veMay),taiCham=()=>{if(!thay())return;layMay('lo',veLo,15000);if(ADMIN)layMay('han-muc',veHM,15000)};
taiMay();taiCham();setInterval(taiMay,30000);setInterval(taiCham,180000);document.addEventListener('visibilitychange',taiMay);
"""
CSS = """
main>*{max-width:1180px;margin-inline:auto}#may,.doi2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:0 16px;align-items:start}
.d2{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:44px;padding:6px 0;border-top:1px solid #f1f5f9;font-size:15px}h2+.d2,h3+.d2{border-top:0}
.d2 small{display:block;color:#64748b;font-size:13px;line-height:1.35}.d2 b{text-align:right;font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}.the h3{font-size:14px;margin:12px 0 0;color:#475569}details summary{min-height:44px}.so-cd{display:block;color:inherit;text-decoration:none}.so-cd small{display:block;color:#64748b;font-size:13px}
"""


def trang(admin: bool, qua_internet: bool) -> bytes:
    import web_app, web_chi_phi as tien
    than = '<div id="may"><div class="tai">Đang tải…</div></div><div id="duoi" hidden><div class="doi2"><div id="dich"></div><div id="lo"></div><div id="hm"></div></div><a class="the so-cd" href="/chi-tiet?muc=chu-de"><b>Số từng chủ đề</b><small>Tỷ lệ nick tăng, ngách, chủ đề đang thử, lịch sử thay đổi</small></a>' + (tien.HTML if admin else "") + "</div>"
    return web_app.khung("Vận hành", than, "them", admin, qua_internet, js=JS + (tien.JS if admin else ""), css_them=(tien.CSS if admin else "") + CSS)
