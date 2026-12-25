# -*- coding: utf-8 -*-
"""Muc 'Key' cua trang Nghien cuu. 25/12/2026 lam lai vi nguoi dung che roi: 1 trang tra loi "nen lam video gi, lam the nao"
(cach lam do Gemini xem video that: key_beta.viet_cach), roi key dang lam, ngach nen them/bot (kiem_soat). Moi bang so nam trong muc gap cuoi trang."""

CSS_KEY = """
.ky-d{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.ky-d b:last-child{font-size:20px;font-variant-numeric:tabular-nums}
.ky-n{border-top:1px solid #f1f5f9;padding-bottom:6px}.ky-n summary{padding:8px 0}.ky-c p{margin:0 0 6px;line-height:1.55}.ky-c ol{margin:4px 0 0;padding-left:22px;line-height:1.55}.ky-c li{margin-bottom:6px}.ky-c summary b{font-size:17px}
.ky-t{flex:1;min-width:0}.ky-d{margin-bottom:4px}.ky-t .nho{margin-top:6px}.chon button{flex:1 1 30%}.ky .dong a,.ky .dong{line-height:1.6}
.ky a{color:#1d4ed8}.ky .dong{overflow-wrap:anywhere}.ky summary{min-height:44px;line-height:1.5}.ky h3{font-size:14px;margin:12px 0 2px}
.ky form{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.ky input,.ky select{min-height:44px;border:1px solid #94a3b8;border-radius:10px;padding:8px 10px;font-size:16px;box-sizing:border-box;flex:1 1 150px;min-width:0;background:#fff;color:#0f172a}
.ky .nut{min-height:44px;cursor:pointer}.ky .bo{background:none;border:0;color:#b91c1c;min-height:44px;padding:0 8px;font-size:14px;cursor:pointer}
"""

JS_KEY = r"""
let KYD={};
const kyLoai={tut:['Có dấu hiệu tụt','n-thua'],manh:['Đang tốt','n-thang'],deu:['Bình thường','n-ngang'],yeu:['Yếu','n-som'],it_so:['Ít nick, chưa xếp','n-ngang']};
/* tai them so cho 1 phan roi ve lai; tra null khi chua co */
function kyLay(api){const x=KYD[api];if(x)return x.ds;KYD[api]={ds:null};layMay(api,ds=>{KYD[api]={ds};if(MUC==='key')ve()},40000);return null}
const kyNick=a=>a.map(x=>`${nk(x.may,x.pid)} ${x.cu!=null?f(x.cu,1)+' → ':''}<b class="${x.cu!=null&&x.fl<x.cu?'xuong':'len'}">${f(x.fl,1)}</b>`).join(' · ');
function kyNgach(x){const mot=x.mot_nick>=60;
 return `<details class="ky-n" data-k="ks-${e(x.ten)}"><summary><div class="ky-t"><b>${e(phCuoi(x.ten))}</b>${mot?' <span class="nhan n-som">Nhờ 1 nick</span>':''}
 <div class="nho">${f(x.kha)}/${f(x.nick)} nick lên từ 3 follow/ngày, ${f(x.dung)} đứng im.${x.len+x.xuong?` So tuần trước: <span class="len">${f(x.len)} nhanh hơn</span>, <span class="xuong">${f(x.xuong)} chậm lại</span>.`:''}</div></div></summary>
 <div class="nho">${x.view!=null?`Bài thường ${f(x.view)} xem sau 48 giờ, tuần trước ${f(x.view_cu)}. `:''}${mot?`${f(x.mot_nick)}% follow tăng thêm là của 1 nick, nên chưa chắc cả ngách tốt. `:''}Đang dùng ${f(x.kenh)} kênh nguồn.</div>
 ${x.dau.length?`<div class="nho">Lên nhất (follow/ngày): ${kyNick(x.dau)}</div>`:''}${x.roi.length?`<div class="nho">Chậm lại nhiều nhất: ${kyNick(x.roi)}</div>`:''}</details>`}
/* ngach nick dang chay: 2 dong ket luan + viec can de y, bang so nam o kyBang */
function kySo(){const A=KYD['kiem-soat']?.ds;return A?A.filter(x=>x?.ngach?.length).sort((a,b)=>Object.keys(b.may).length-Object.keys(a.may).length)[0]||0:null}
function kyLam(){kyLay('kiem-soat');const d=kySo();
 if(d===null)return '<h2>Ngách nick đang chạy</h2><div class="tai">Đang tính…</div>';
 if(!d)return '<h2>Ngách nick đang chạy</h2><div class="the">Chưa nhận được số. Chọn lại mục để thử.</div>';
 const thieu=(d.can||[]).filter(m=>!d.may[m]),lay=(m,n)=>d.ngach.filter(x=>x.loai===m&&(m!=='manh'||x.mot_nick<60)).sort((a,b)=>m==='yeu'?a.kha/a.nick-b.kha/b.nick:b.kha/b.nick-a.kha/a.nick).slice(0,n),
  dong=x=>`<div class="dong"><b>${e(phCuoi(x.ten))}</b><div class="nho">${x.loai==='tut'?`${f(x.xuong)} nick đang chậm lại, ${f(x.len)} nick nhanh hơn`:`${f(x.kha)} trong ${f(x.nick)} nick lên tốt`}</div></div>`,
  tot=lay('manh',4),bot=[...lay('tut',2),...lay('yeu',3)].slice(0,4),bt=d.beta||[],bai=bt.reduce((a,b)=>a+b.bai,0),dai=bt.reduce((a,b)=>a+b.dai,0);
 return `<h2>Ngách nick đang chạy</h2>${thieu.length?`<div class="the">Thiếu số ${e(thieu.join(', '))}, dưới đây chỉ tính máy còn lại.</div>`:''}
 ${tot.length?`<div class="the"><b class="len">Nên làm thêm</b>${tot.map(dong).join('')}</div>`:''}${bot.length?`<div class="the"><b class="xuong">Nên bớt</b>${bot.map(dong).join('')}</div>`:''}
 <div class="nho" style="margin:0 2px 12px">Lên tốt là từ 3 follow mỗi ngày. Tính chung cứ 100 nick có ${f(d.kha)} nick lên tốt.</div>
 ${bt.length&&bai>=5&&dai<bai/2?`<div class="the"><b>Cần để ý</b><div class="dong">${f(bt.length)} nick beta (${bt.map(b=>nk(b.may,b.pid)).join(', ')}) tuần này đăng ${f(bai)} bài, ${dai?`chỉ ${f(dai)} bài`:'chưa có bài nào'} dài trên 1 phút.</div></div>`:''}`}
function kyBang(){const d=kySo();if(!d)return '';
 const muc=(m,t)=>{const a=d.ngach.filter(x=>x.loai===m);return a.length?`<h3>${t} (${a.length})</h3>${a.map(kyNgach).join('')}`:''};
 return `<details class="the" data-k="ks-bang"><summary><b>Số từng ngách</b></summary>${muc('manh','Đang tốt')}${muc('tut','Có dấu hiệu tụt')}${muc('deu','Bình thường')}${muc('yeu','Yếu')}${muc('it_so','Dưới 8 nick, chưa xếp')}
 <h3>Cách xếp</h3><div class="nho">Đang tốt: tỷ lệ nick lên tốt cao hơn mức chung ít nhất 1,4 lần và không đứng im nhiều hơn.<br>Có dấu hiệu tụt: nick chậm lại nhiều hơn nick nhanh hơn, tệ hơn rõ so với ngách khác, lặp ít nhất 2 trong 3 ngày gần nhất.<br>Yếu: tỷ lệ nick lên tốt chỉ bằng nửa mức chung.<br>Máy chỉ báo, không tự đổi kênh theo bảng này.</div></details>`}
/* the "nen lam video gi": cach lam lay tu C.cach */
function kyCach(x,c,mo){const v=x.mau[0];
 return `<details class="the ky-c" data-k="kc-${e(x.ma)}" ${mo?'open':''}><summary><div class="ky-t"><b>${e(x.ten)}</b><div style="margin-top:4px">${e(c.mot_cau)}</div>
 <div class="nho">${x.du?`${f(x.khoe)} trong ${f(x.du)} kênh làm loại này có bài dài thường trên 10 nghìn xem.`:''}</div></div></summary>
 <h3>3 giây đầu</h3><p>${e(c.mo_dau)}</p><h3>Làm từng bước</h3><ol>${c.cac_buoc.map(t=>`<li>${e(t)}</li>`).join('')}</ol>
 <h3>Lấy cảnh ở đâu</h3><p>${e(c.lay_canh)}</p>${c.can_tranh?`<h3>Tránh</h3><p>${e(c.can_tranh)}</p>`:''}${c.tieu_de.length?`<h3>Tiêu đề mẫu</h3><p>${c.tieu_de.map(e).join('<br>')}</p>`:''}
 <h3>Xem mẫu</h3>${c.xem.map(y=>`<div class="dong"><a href="https://youtu.be/${encodeURIComponent(y.id)}" target="_blank" rel="noopener">${e(y.ten)}</a><div class="nho">YouTube, ${kyG(y.view)} xem, ${f(y.giay)} giây</div></div>`).join('')}${v?`<div class="dong">${kyU(v.u,v.id)}<div class="nho">TikTok, ${kyG(v.view)} xem, ${f(v.giay)} giây</div></div>`:''}
 ${kyForm(x)}</details>`}
const kyForm=x=>ADMIN?`<h3>Bạn làm loại này?</h3><form data-ma="${e(x.ma)}" onsubmit="kyTest(event)"><select name="may" aria-label="Máy">${DS_MAY.map(m=>`<option>${e(m.ma)}</option>`).join('')}</select><input name="pid" inputmode="numeric" placeholder="Số nick, ví dụ 490" aria-label="Số nick"><button class="nut">Theo dõi giúp tôi</button></form><div class="nho">Đăng đủ 8 bài dài, máy sẽ ghi ở đây nên làm tiếp hay đổi. Không đổi gì trên nick.</div>`:'';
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
 </details>`}
function veKey(ds){const c=ds.filter(x=>x?.key?.length).sort((a,b)=>b.luc.localeCompare(a.luc))[0],T=ds.flatMap((d,i)=>(d?.test||[]).map(x=>({...x,m:DS_MAY[i]}))),C=c?.cach||{},may=x=>c.tai_may.includes(x.ma),
  L=(c?.key||[]).filter(x=>C[x.ma]&&x.khoe>0&&(x.muc==='test'||x.muc==='doi')),tai=L.filter(may).slice(0,3),quay=L.filter(x=>!may(x)).slice(0,4),
  nhom=(m,t)=>{const a=(c?.key||[]).filter(x=>x.muc===m);return a.length?`<h3>${t} (${a.length})</h3>${a.map(kyThe).join('')}`:''};
 return `<div class="ky">${T.length?`<h2>Bạn đang làm</h2><div class="the">${T.map(kyTestThe).join('')}</div>`:''}
 <h2>Nên làm video gì</h2>${tai.length?`<div class="nho" style="margin:0 2px 10px">Làm được trên máy tính, dài 1 đến 3 phút. Bấm vào để xem cách làm.</div>${tai.map((x,i)=>kyCach(x,C[x.ma],i===0)).join('')}`:'<div class="the">Chưa có gợi ý. Máy soi lại lúc 12:30 mỗi ngày.</div>'}
 ${quay.length?`<h2>Nếu bạn quay được cảnh thật</h2>${quay.map(x=>kyCach(x,C[x.ma])).join('')}`:''}
 ${kyLam()}<h2>Số chi tiết</h2>${kyBang()}
 ${c?`<details class="the" data-k="ky-het"><summary><b>Tất cả ${f(c.key.length)} key đã soi</b></summary>${nhom('test','Nên test')}${nhom('doi','Theo dõi thêm')}${nhom('chua','Chưa đủ đối thủ để chấm')}${nhom('bo','Chưa nên làm')}
 <h3>Cách chấm</h3><div class="nho">Tối đa 100 điểm: bài dài thường ngày của đối thủ (40), kênh TikTok nhỏ có bài dài nổ (20), kênh YouTube nhỏ có bài dài nổ (15), nick nhà mình (25). Thiếu phần nào thì chia lại và ghi rõ.<br>Chấm bài bạn làm: đủ 8 bài dài qua 48 giờ. Đạt khi bài thường từ 1.000 xem hoặc có 2 bài từ 10.000. Trượt khi thường dưới 300.<br>Cập nhật ${e(c.luc.slice(11))} ngày ${e(c.luc.slice(8,10)+'/'+c.luc.slice(5,7))}.</div></details>`:''}
 ${ADMIN?`<details class="the" data-k="ky-them"><summary><b>Thêm key của bạn</b></summary><form data-goc="${e(DS_MAY[0].goc)}" onsubmit="kyThem(event)"><input name="ten" style="flex-basis:100%" maxlength="60" placeholder="Tên, ví dụ: Sửa đồng hồ" aria-label="Tên key"><input name="q" style="flex-basis:100%" maxlength="60" placeholder="Từ tiếng Anh: watch repair" aria-label="Từ tìm tiếng Anh"><button class="nut">Thêm</button></form><div class="nho">Máy soi key mới trong lượt 12:30 kế tiếp.</div></details>`:''}</div>`}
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
