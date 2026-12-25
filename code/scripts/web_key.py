# -*- coding: utf-8 -*-
"""Muc 'Key' cua trang Nghien cuu (25/12/2026). 3 phan: Dang lam (kiem_soat.cho_web: ngach dang chay + nick beta + viec can de y),
Dang test (key_beta test + thi nghiem dang chay, ve bang chayTN cua web_thi_nghiem), Key moi (key_beta.cho_web: doi thu TikTok/YouTube)."""

CSS_KEY = """
.ky-d{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.ky-d b:last-child{font-size:20px;font-variant-numeric:tabular-nums}
.ky-n{border-top:1px solid #f1f5f9;padding-bottom:6px}.ky-n summary{padding:8px 0}.ky-p{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:0 0 12px}.ky-p button{min-height:44px;border:0;border-bottom:3px solid transparent;background:none;font-size:15px;color:#334155;cursor:pointer}.ky-p .on{border-color:#115e59;color:#115e59;font-weight:700}
.ky-t{flex:1;min-width:0}.ky-d{margin-bottom:4px}.ky-t .nho{margin-top:6px}.chon button{flex:1 1 30%}.ky .dong a,.ky .dong{line-height:1.6}
.ky a{color:#1d4ed8}.ky .dong{overflow-wrap:anywhere}.ky summary{min-height:44px;line-height:1.5}.ky h3{font-size:14px;margin:12px 0 2px}
.ky form{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.ky input,.ky select{min-height:44px;border:1px solid #94a3b8;border-radius:10px;padding:8px 10px;font-size:16px;box-sizing:border-box;flex:1 1 150px;min-width:0;background:#fff;color:#0f172a}
.ky .nut{min-height:44px;cursor:pointer}.ky .bo{background:none;border:0;color:#b91c1c;min-height:44px;padding:0 8px;font-size:14px;cursor:pointer}
"""

JS_KEY = r"""
let KYD={},KYP=[new URLSearchParams(location.search).get('phan'),localStorage.ky_phan].find(x=>['lam','test','moi'].includes(x))||'lam';
const kyLoai={tut:['Có dấu hiệu tụt','n-thua'],manh:['Đang tốt','n-thang'],deu:['Bình thường','n-ngang'],yeu:['Yếu','n-som'],it_so:['Ít nick, chưa xếp','n-ngang']};
function kyChon(p){KYP=localStorage.ky_phan=p;$('#noi')._h=null;ve()}
/* tai them so cho 1 phan roi ve lai; tra null khi chua co */
function kyLay(api){const x=KYD[api];if(x)return x.ds;KYD[api]={ds:null};layMay(api,ds=>{KYD[api]={ds};if(MUC==='key'&&KYP!=='moi')ve()},40000);return null}
const kyNick=a=>a.map(x=>`${nk(x.may,x.pid)} ${x.cu!=null?f(x.cu,1)+' → ':''}<b class="${x.cu!=null&&x.fl<x.cu?'xuong':'len'}">${f(x.fl,1)}</b>`).join(' · ');
function kyNgach(x){const mot=x.mot_nick>=60;
 return `<details class="ky-n" data-k="ks-${e(x.ten)}"><summary><div class="ky-t"><b>${e(phCuoi(x.ten))}</b>${mot?' <span class="nhan n-som">Nhờ 1 nick</span>':''}
 <div class="nho">${f(x.kha)}/${f(x.nick)} nick lên từ 3 follow/ngày, ${f(x.dung)} đứng im.${x.len+x.xuong?` So tuần trước: <span class="len">${f(x.len)} nhanh hơn</span>, <span class="xuong">${f(x.xuong)} chậm lại</span>.`:''}</div></div></summary>
 <div class="nho">${x.view!=null?`Bài thường ${f(x.view)} xem sau 48 giờ, tuần trước ${f(x.view_cu)}. `:''}${mot?`${f(x.mot_nick)}% follow tăng thêm là của 1 nick, nên chưa chắc cả ngách tốt. `:''}Đang dùng ${f(x.kenh)} kênh nguồn.</div>
 ${x.dau.length?`<div class="nho">Lên nhất (follow/ngày): ${kyNick(x.dau)}</div>`:''}${x.roi.length?`<div class="nho">Chậm lại nhiều nhất: ${kyNick(x.roi)}</div>`:''}</details>`}
function kyLam(){const A=kyLay('kiem-soat'),B=kyLay('thi-nghiem');
 if(!A)return '<div class="tai">Đang tính…</div>';
 const d=A.filter(x=>x?.ngach?.length).sort((a,b)=>Object.keys(b.may).length-Object.keys(a.may).length)[0];
 if(!d)return '<div class="the">Chưa nhận được số ngách. Chọn lại mục để thử.</div>';
 const thieu=(d.can||[]).filter(m=>!d.may[m]),nhom=m=>d.ngach.filter(x=>x.loai===m),tut=nhom('tut'),bt=d.beta||[],bai=bt.reduce((a,b)=>a+b.bai,0),dai=bt.reduce((a,b)=>a+b.dai,0),
  T=(B||[]).flatMap((x,i)=>(x?.ds||[]).filter(y=>!y.da_chot).map(y=>({...y,may:DS_MAY[i].ma}))),y=[];
 tut.forEach(x=>y.push(`Ngách <b>${e(phCuoi(x.ten))}</b> có dấu hiệu tụt: ${f(x.xuong)} nick chậm lại, ${f(x.len)} nick nhanh hơn.`));
 if(bt.length&&bai>=5&&dai<bai/2)y.push(`${f(bt.length)} nick beta đăng ${f(bai)} bài trong 7 ngày, ${dai?'chỉ '+f(dai):'chưa có'} bài nào trên 1 phút.`.replace('chỉ '+f(dai)+' bài nào','chỉ '+f(dai)+' bài'));
 T.forEach(t=>{const ten=`<b>${e(t.ten_gon||t.ten)}</b> (${e(t.may)})`,con=t.tong_ngay==null?null:t.tong_ngay-t.ngay_qua;
  if(t.den_han)y.push(`Thử nghiệm ${ten} đã đến ngày chốt.`);
  else if(t.ket_luan==='som_thua')y.push(`Thử nghiệm ${ten} đang nghiêng thua${con>0?', còn '+f(con)+' ngày':''}.`);
  else if(t.con_thieu?.some(z=>/nick/.test(z)))y.push(`Thử nghiệm ${ten} có quá ít nick, khó kết luận.`)});
 const muc=(m,t,mo)=>{const a=nhom(m);return a.length?`<details class="the" data-k="ks-n-${m}" ${mo?'open':''}><summary><b>${t} (${a.length})</b></summary>${a.map(kyNgach).join('')}</details>`:''};
 return `${thieu.length?`<div class="the">Thiếu số ${e(thieu.join(', '))}, bảng dưới chỉ tính máy còn lại.</div>`:''}
 <div class="the"><h2>Cần để ý</h2>${y.length?y.map(t=>`<div class="dong">${t}</div>`).join(''):'Không có gì bất thường.'}${B?'':'<div class="nho">Đang tải số thử nghiệm…</div>'}</div>
 ${bt.length?`<div class="the"><h2>Nick beta</h2>${bt.map(b=>`<div class="dong"><b>${nk(b.may,b.pid)} · ${e(phCuoi(b.ngach)||'Chưa rõ ngách')}</b><div class="nho">${b.fl!=null?`${f(b.fl,1)} follow/ngày${b.truoc!=null?', tuần trước '+f(b.truoc,1):''}. `:'Chưa có số follow. '}7 ngày: ${f(b.bai)} bài, ${f(b.dai)} bài trên 1 phút.${b.view!=null?` Bài thường ${f(b.view)} xem.`:''}</div></div>`).join('')}</div>`:''}
 <h2>Ngách đang làm</h2><div class="nho" style="margin:0 2px 10px">${f(d.nick)} nick ở ${e(Object.keys(d.may).join(', '))}. Tính chung có ${f(d.kha)}% nick lên từ 3 follow/ngày, ${f(d.dung)}% đứng im. So tuần này với tuần trước của cùng nick, cùng kênh.</div>
 ${muc('tut','⬇️ Có dấu hiệu tụt',1)}${muc('manh','👍 Đang tốt',1)}${muc('deu','Bình thường')}${muc('yeu','👎 Yếu')}${muc('it_so','Dưới 8 nick, chưa xếp')}
 <details class="the" data-k="ks-cach"><summary><b>Cách xếp</b></summary><div class="nho">Đang tốt: tỷ lệ nick lên từ 3 follow/ngày cao hơn mức chung ít nhất 1,4 lần và không đứng im nhiều hơn.<br>Có dấu hiệu tụt: số nick chậm lại nhiều hơn số nick nhanh hơn, tệ hơn rõ so với các ngách khác, lặp ở ít nhất 2 trong 3 ngày gần nhất.<br>Yếu: tỷ lệ nick lên chỉ bằng nửa mức chung và đứng im nhiều hơn hẳn.<br>Máy chỉ báo, không tự đổi kênh theo bảng này.</div></details>`}
function kyDangTest(T){const B=kyLay('thi-nghiem'),R=(B||[]).flatMap((d,i)=>(d?.ds||[]).filter(x=>!x.da_chot).map(x=>({...x,may:DS_MAY[i].ma}))).sort((a,b)=>(a.ngay_so||'9').localeCompare(b.ngay_so||'9')),
  mat=B?DS_MAY.filter((m,i)=>!B[i]).map(m=>m.ma):[];
 return `<h2>Key bạn đang test (${T.length})</h2>${T.length?`<div class="the">${T.map(kyTestThe).join('')}</div>`:'<div class="the">Chưa có key nào. Vào Key mới, mở một key rồi nhập số nick để theo dõi.</div>'}
 <h2>Thử nghiệm máy đang chạy${B?` (${R.length})`:''}</h2>${mat.length?`<div class="the">Chưa nhận được số từ ${e(mat.join(', '))}.</div>`:''}${B?R.map(chayTN).join('')||'<div class="the">Không có thử nghiệm nào.</div>':'<div class="tai">Đang tải…</div>'}`}
const kyTestThe=x=>`<div class="dong"><b>${nk(x.m.ma,x.pid)} · ${e(x.ten)}</b> <span class="nhan ${kyKL[x.kl][1]}">${kyKL[x.kl][0]}</span>
 <div class="nho">Từ ${e(x.ngay.slice(8)+'/'+x.ngay.slice(5,7))}: ${f(x.dai)} bài dài trên ${f(x.bai)} bài, ${f(x.du)}/8 bài đã qua 48 giờ.${x.tv!=null?` Thường ${kyG(x.tv)} xem, cao nhất ${kyG(x.cao)}.`:''}</div>${ADMIN?`<button class="bo" onclick="kyBo('${e(x.m.goc)}','${e(x.ma)}',${Number(x.pid)})">Bỏ theo dõi</button>`:''}</div>`;
const kyMuc={test:['Nên test','n-thang'],doi:['Theo dõi thêm','n-som'],bo:['Chưa nên làm','n-thua'],chua:['Chưa đủ đối thủ để chấm','n-ngang']},
 kyKL={dang:['Đang gom bài','n-chay'],dat:['✅ Đạt, làm tiếp','n-thang'],truot:['❌ Trượt, đổi key','n-thua'],them:['Lưng chừng, đăng thêm 8 bài','n-som']},
 kyG=n=>n==null?'chưa rõ':n>=1e6?f(n/1e6,1)+' triệu':n>=1e4?f(n/1e3)+' nghìn':f(n),
 kyU=(u,id)=>`<a href="https://www.tiktok.com/@${encodeURIComponent(u)}${id?'/video/'+encodeURIComponent(id):''}" target="_blank" rel="noopener">@${e(u)}</a>`;
function kyGui(goc,d,xong){return fetch(goc+'/app/api/key',{method:'POST',body:new URLSearchParams(d)}).then(r=>r.json()).then(r=>{if(!r.ok)alert(r.tb||'Chưa lưu được.');else{DL.key=null;ve()}}).catch(()=>alert('Mất kết nối, thử lại.'))}
function kyTest(ev){ev.preventDefault();const o=ev.target,m=DS_MAY.find(x=>x.ma===o.may.value),p=o.pid.value.replace(/\D/g,'');if(!p){o.pid.focus();return}
 const k=(DL.key||[]).flatMap(d=>d?.key||[]).find(x=>x.ma===o.dataset.ma);kyGui(m.goc,{viec:'test',ma:o.dataset.ma,ten:k?.ten||'',pid:p})}
function kyThem(ev){ev.preventDefault();const o=ev.target;if(!o.ten.value.trim()||!o.q.value.trim())return;kyGui(o.dataset.goc,{viec:'them',ten:o.ten.value.trim(),q:o.q.value.trim()})}
function kyBo(goc,ma,pid){if(confirm('Bỏ theo dõi test ở nick #'+pid+'?'))kyGui(goc,{viec:'bo',ma,pid})}
function kyThe(x){const d=x.truoc==null?0:x.diem-x.truoc,nho=x.kenh_nho+x.yt_nho;
 return `<details class="the" data-k="ky-${e(x.ma)}"><summary><div class="ky-t"><div class="ky-d"><b>${e(x.ten)}</b><b>${x.muc==='chua'?'–':f(x.diem)}</b></div>
 <span class="nhan ${kyMuc[x.muc][1]}">${kyMuc[x.muc][0]}</span>${d&&x.muc!=='chua'?` <span class="${d>0?'len':'xuong'}">${d>0?'+':''}${f(d)} so với lần trước</span>`:''}
 <div class="nho">${x.du?`${f(x.khoe)}/${f(x.du)} đối thủ có bài dài thường đạt từ 10.000 xem.`:'Chưa thấy đối thủ nào đăng đều bài dài.'}${nho?` ${f(nho)} kênh nhỏ có bài dài trên 100.000 xem.`:''}</div></div></summary>
 <h3>Số để quyết</h3><div class="nho">${x.so_hai?`Bài dài hơn bài ngắn ở ${f(x.dai_hon)}/${f(x.so_hai)} đối thủ đăng cả hai loại. `:''}${x.giay_no?`Bài nổ thường dài ${f(x.giay_no)} giây. `:''}${x.nha>=3?`Nhà mình: ${f(x.nha_dat)}/${f(x.nha)} nick có bài dài thường từ 1.000 xem.`:'Nhà mình chưa đủ nick để so.'}${x.thieu.length?` Thiếu: ${e(x.thieu.join(', '))}, điểm tính trên phần còn lại.`:''}</div>
 ${x.doi_thu.length?`<h3>Đối thủ nên xem</h3>${x.doi_thu.map(k=>`<div class="dong">${kyU(k.u)} · ${kyG(k.fl)} follow<div class="nho">Bài dài thường ${kyG(k.tv_dai)} xem${k.tv_ngan!=null?', bài ngắn '+kyG(k.tv_ngan):''} · ${f(k.tuan,1)} bài/tuần${k.them!=null?` · bài dài +${kyG(k.them)} xem/ngày`:''}</div></div>`).join('')}`:''}
 ${x.mau.length?`<h3>Bài dài nổ trên TikTok</h3>${x.mau.map(v=>`<div class="dong">${kyU(v.u,v.id)} · <b>${kyG(v.view)} xem</b> · ${f(v.giay)} giây · ${f(v.ngay)} ngày trước<div class="nho">${e(v.chu)}</div></div>`).join('')}`:''}
 ${x.mau_yt.length?`<h3>Kênh YouTube nhỏ đang nổ</h3>${x.mau_yt.map(v=>`<div class="dong"><a href="https://youtu.be/${encodeURIComponent(v.id)}" target="_blank" rel="noopener">${e(v.ten)}</a><div class="nho">${e(v.kenh)}, ${kyG(v.sub)} đăng ký · ${kyG(v.view)} xem · ${f(v.giay)} giây</div></div>`).join('')}`:''}
 <h3>Từ để tìm và gắn thẻ</h3><div class="nho">${e(x.q)} · ${[x.tag0,...x.tag].filter((t,i,a)=>t&&a.indexOf(t)===i).map(t=>'#'+e(t)).join(' ')}</div>
 ${ADMIN?`<h3>Test key này</h3><form data-ma="${e(x.ma)}" onsubmit="kyTest(event)"><select name="may" aria-label="Máy">${DS_MAY.map(m=>`<option>${e(m.ma)}</option>`).join('')}</select><input name="pid" inputmode="numeric" placeholder="Số nick, ví dụ 490" aria-label="Số nick"><button class="nut">Theo dõi test</button></form><div class="nho">Chỉ ghi sổ để chấm bài bạn đăng từ hôm nay, không đổi gì trên nick.</div>`:''}</details>`}
function veKey(ds){const c=ds.filter(x=>x?.key?.length).sort((a,b)=>b.luc.localeCompare(a.luc))[0],T=ds.flatMap((d,i)=>(d?.test||[]).map(x=>({...x,m:DS_MAY[i]})));
 const nhom=m=>(c?.key||[]).filter(x=>x.muc===m),the=(m,t,mo)=>{const a=nhom(m);return !a.length?'':mo?`<h2>${t} (${a.length})</h2>${a.map(kyThe).join('')}`:`<details class="the" data-k="ky-n-${m}"><summary><b>${t} (${a.length})</b></summary>${a.map(kyThe).join('')}</details>`};
 const dau=`<div class="ky"><div class="ky-p">${[['lam','Đang làm'],['test','Đang test'],['moi','Key mới']].map(([p,t])=>`<button class="${p===KYP?'on':''}" onclick="kyChon('${p}')">${t}</button>`).join('')}</div>`;
 if(KYP==='lam')return dau+kyLam()+'</div>';if(KYP==='test')return dau+kyDangTest(T)+'</div>';
 return dau+` ${!c?'<div class="the">Chưa có số. Máy đang soi đối thủ, xem lại sau 20 phút.</div>':`<div class="nho" style="margin:4px 2px 10px">Key cho video 1 đến 3 phút, soi từ kênh TikTok và YouTube tiếng Anh. Cập nhật ${e(c.luc.slice(11))} ngày ${e(c.luc.slice(8,10)+'/'+c.luc.slice(5,7))}. Bấm từng key để xem đối thủ.</div>
 ${the('test','Nên test',1)}${the('doi','Theo dõi thêm',1)}${the('chua','Chưa đủ đối thủ để chấm')}${the('bo','Chưa nên làm')}${c.chua_soi.length?`<div class="nho">Chưa soi: ${e(c.chua_soi.join(', '))}.</div>`:''}`}
 ${ADMIN?`<div class="the"><b>Thêm key của bạn</b><form data-goc="${e(DS_MAY[0].goc)}" onsubmit="kyThem(event)"><input name="ten" style="flex-basis:100%" maxlength="60" placeholder="Tên, ví dụ: Sửa đồng hồ" aria-label="Tên key"><input name="q" style="flex-basis:100%" maxlength="60" placeholder="Từ tiếng Anh: watch repair" aria-label="Từ tìm tiếng Anh"><button class="nut">Thêm</button></form><div class="nho">Máy soi key mới trong lượt 12:30 kế tiếp.</div></div>`:''}
 <details class="the" data-k="ky-cach"><summary><b>Cách chấm điểm</b></summary><div class="nho">Điểm tối đa 100: bài dài thường ngày của đối thủ (40), kênh TikTok nhỏ có bài dài nổ (20), kênh YouTube nhỏ có bài dài nổ (15), nick nhà mình (25). Thiếu phần nào thì chia lại và ghi rõ.<br>Nên test: từ 50 điểm, ít nhất 2 đối thủ khỏe. Kênh nhỏ là dưới 100.000 follow.<br>Chấm bài test: đủ 8 bài dài qua 48 giờ. Đạt khi bài thường từ 1.000 xem hoặc có 2 bài từ 10.000. Trượt khi thường dưới 300.<br>TikTok không cho biết nước của kênh, máy chỉ lọc theo ngôn ngữ tài khoản. Điểm giúp chọn key để thử, không bảo đảm có view.</div></details></div>`}
"""


def luu(f: dict) -> dict:
    """Nut tren web: test / bo / them. Chi ghi so cua key_beta, khong dung vao app."""
    import datetime as dt, re, key_beta as k, web_do
    viec = f.get("viec"); ma = re.sub(r"\W", "", f.get("ma", ""))[:40]; so = f.get("pid", "")
    if viec in ("test", "bo"):
        if not ma or not so.isdigit(): return {"ok": False, "tb": "Thiếu key hoặc số nick."}
        import db_app
        c = db_app.ket_noi(); co = c.execute("select 1 from profiles where id=? and deleted_at is null", (int(so),)).fetchone(); c.close()
        if viec == "test" and not co: return {"ok": False, "tb": f"Máy này không có nick #{so}."}
        cu = k.doc(k.TEST, [])
        if viec == "test" and any(x["pid"] == int(so) for x in cu): return {"ok": False, "tb": f"Nick #{so} đang test key khác, bỏ theo dõi key đó trước."}
        ds = [x for x in cu if (x["ma"], x["pid"]) != (ma, int(so))]
        if viec == "test": ds.append({"ma": ma, "ten": f.get("ten", "")[:60], "pid": int(so), "ngay": dt.date.today().isoformat()})
        k.ghi(k.TEST, ds)
    elif viec == "them":
        loi = k.them_key(f.get("ten", ""), f.get("q", ""))
        if loi: return {"ok": False, "tb": loi}
    else: return {"ok": False, "tb": "Lệnh lạ."}
    web_do._nho.pop("key_beta", None)   # hien ngay, khong doi 2 phut
    return {"ok": True}
