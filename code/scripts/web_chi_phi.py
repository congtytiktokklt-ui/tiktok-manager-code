"""Bang tinh thu chi chi chen vao trang cua chu. So ban do chu nhap tren thiet bi."""
HTML = """
<details id="chiphi" class="the">
<summary>Thu chi tháng này · <span id="co-dinh">Đang tính…</span></summary>
<div id="phan-bo" class="nho"></div>
<div class="nho">Mỗi tháng tính 500.000đ/máy, 4.000đ/proxy YouTube, 150.000đ/gói Nord và 600.000đ/tài khoản AI. Mua nick 8.000đ.</div>
<div class="nhap-tien">
<label>Gói Nord cả cụm<input name="nord" value="8"></label>
<label>AI cả cụm<input name="ai" value="3"></label>
<label>Nick đã mua<input name="mua"></label>
<label>Tỷ giá đ/USD<input name="tygia"></label>
<label>Đã bán 1k · 12 USD<input name="mot"></label>
<label>Đã bán 10k · 50 USD<input name="muoi"></label>
<label>Chi khác (đ)<input name="khac" value="0"></label>
</div>
<div id="tinh-tien" role="status"></div>
<div class="nho" id="luu-tien"></div></details>
"""
CSS = """
#chiphi{max-width:1180px;margin:12px auto}
.nhap-tien{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(138px,100%),1fr));gap:12px;margin:14px 0}
.nhap-tien label{font-size:13px;color:#395359}
.nhap-tien input{display:block;width:100%;min-width:0;font:inherit;font-size:16px;padding:10px;border:1px solid #ccd9da;border-radius:9px;margin-top:5px}
#tinh-tien{background:#eff7f5;padding:12px;border-radius:10px;margin-bottom:8px;font-variant-numeric:tabular-nums}
#tinh-tien b{display:block;font-size:19px}
#phan-bo{margin-bottom:8px}
"""
JS = r"""
function tinhTien(x,may,proxy){
 const co=may*500000+proxy*4000+x.nord*150000+x.ai*600000;
 const chi=co+x.mua*8000+x.khac, thu=(12*x.mot+50*x.muoi)*x.tygia;
 return {co,chi,thu,con:thu-chi,mot:Math.ceil(chi/(12*x.tygia)),muoi:Math.ceil(chi/(50*x.tygia))};
}
function taoBangTien(){
 const g=document.getElementById('chiphi'), o=[...g.querySelectorAll('input')];
 const thang=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date()).slice(0,7);
 const khoa='chi-phi-v1-'+thang;
 const ghi=g.querySelector('#luu-tien');
 let bang=[],loi=false;
 try{
   const cu=JSON.parse(localStorage.getItem(khoa)||'{}');
   o.forEach(i=>{if(typeof cu[i.name]==='string')i.value=cu[i.name]});
 }catch(e){loi=true}
 o.forEach(i=>{i.inputMode='numeric';i.maxLength=12;i.placeholder='Chưa nhập';i.autocomplete='off'});
 function veLai(){
   const x={},co=g.querySelector('#co-dinh'),chu=g.querySelector('#phan-bo'),kq=g.querySelector('#tinh-tien');
   for(const i of o)x[i.name]=/^[0-9]{1,12}$/.test(i.value)?Number(i.value):null;
   ghi.textContent=thang+' · '+(loi?'Không lưu được trên thiết bị này.':'Chỉ lưu trên trình duyệt này.')+' Nhập 0 nếu không phát sinh. Thu trừ chi tính theo số mua và bán trong tháng.';
   if(bang.length<2||bang.some(d=>!Number.isInteger(d?.dieu_hanh?.proxy))){
     co.textContent='Chờ đủ hai máy';chu.textContent='';kq.textContent='Chưa cộng chi phí khi thiếu máy.';return;
   }
   const sl=bang.reduce((a,d)=>a+d.dieu_hanh.proxy,0);
   chu.textContent=bang.map((d,i)=>DS_MAY[i].ma+' · '+d.dieu_hanh.proxy+' proxy').join('   /   ')+' · Dùng số proxy đã cấu hình.';
   if(x.nord===null||x.ai===null){co.textContent='Thiếu số gói';kq.textContent='Nhập lại số gói Nord và AI.';return}
   if(Object.values(x).some(n=>n>1000000000)||x.tygia>1000000||x.mot>1000000||x.muoi>1000000){co.textContent='Kiểm tra số đã nhập';kq.textContent='Giá trị quá lớn.';return}
   const t=tinhTien(x,bang.length,sl);
   co.textContent=f(t.co)+'đ cố định';
   if(x.mua===null||x.khac===null||!x.tygia){kq.textContent='Nhập số nick mua, chi khác và tỷ giá để tính điểm hòa vốn.';return}
   const du=x.mot!==null&&x.muoi!==null;
   kq.innerHTML=(du?'<b>Thu trừ chi · '+f(t.con)+'đ</b>Thu '+f(t.thu)+'đ · ':'Nhập số đã bán để tính thu trừ chi.<br>')+'Chi '+f(t.chi)+'đ<div class="nho">Để bù toàn bộ chi phí tháng cần bán '+f(t.mot)+' nick 1k hoặc '+f(t.muoi)+' nick 10k.</div>';
 }
 g.addEventListener('input',()=>{
   try{localStorage.setItem(khoa,JSON.stringify(Object.fromEntries(o.map(i=>[i.name,i.value]))));loi=false}catch(e){loi=true}
   veLai();
 });
 window.capNhatTien=ds=>{bang=ds;veLai()};
}
taoBangTien();
"""
