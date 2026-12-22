# -*- coding: utf-8 -*-
"""Muc 'Thu nghiem' cua trang Nghien cuu (22/12/2026). web_app.trang_nghien_cuu noi JS_TN sau JS_NC.

Bo cuc: doi nghien cuu (1 the) → dang chay (gan den ngay chot nhat len dau) → sap thu → da chot (gap lai).
So lieu: so_thi_nghiem.bang(). Dung lai f, e, NHAN, DS_MAY, ADMIN cua web_app.
"""

JS_TN = r"""
const nTN=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'?';
function soTN(x){const T=x.T,C=x.C,t=v=>v==null||Math.abs(v)<1.96?'':` <span class="${v>0?'len':'xuong'}">●</span>`,p=v=>v==null?'–':f(v,1)+'%';
 return `<div class="ss"><span></span><span>Nhóm thử</span><span>Đối chứng</span>
 <span>Số nick</span><b>${T.nick}</b><b>${C.nick}</b>
 <span>Follow/nick/ngày, trước khi thử</span><b>${f(T.fl_truoc,2)}</b><b>${f(C.fl_truoc,2)}</b>
 <span>Follow/nick/ngày, từ khi thử</span><b>${f(T.fl_ngay,2)}${t(x.t_fl)}</b><b>${f(C.fl_ngay,2)}</b>
 <span>Tỷ lệ nick tăng</span><b>${p(T.ty_le_tang)}</b><b>${p(C.ty_le_tang)}</b>
 <span>Từ +10 follow/ngày</span><b>${T.n_fl?f(T.nhanh):'–'}</b><b>${C.n_fl?f(C.nhanh):'–'}</b>
 <span>Bài đủ 48 giờ</span><b>${f(T.bai)}</b><b>${f(C.bai)}</b>
 <span>Lượt xem sau 48 giờ</span><b>${f(T.view_tv)}${t(x.t_view)}</b><b>${f(C.view_tv)}</b>
 <span>Bài từ 1.000 xem</span><b>${p(T.pt_1k)}</b><b>${p(C.pt_1k)}</b></div>`}
function chayTN(x){const con=x.tong_ngay==null?null:x.tong_ngay-x.ngay_qua,pt=x.tong_ngay?Math.min(100,Math.max(3,100*x.ngay_qua/x.tong_ngay)):0,
  thieu=x.con_thieu||[],trung=Object.values(x.trung||{}).reduce((a,b)=>a+b,0),du=x.ket_luan!=='thieu_so';
 const [nh,cl]=con!=null&&con<=0?(du?(NHAN[x.ket_luan]||[x.ket_luan,'n-ngang']):['Đến hạn, chưa đủ số','n-som']):['Đang chạy','n-chay'];
 const luuY=[];if(x.lech_san)luuY.push('Hai nhóm đã lệch nhau từ trước khi thử, cần xét kỹ khi chốt.');
 if(trung)luuY.push('Có nick cũng nằm trong thử nghiệm khác, kết quả có thể bị nhiễu.');
 return `<div class="the"><div class="nho">${e(x.may)} · bắt đầu ${nTN(x.bat_dau)} · ${con==null?'chưa có ngày chốt':con>0?'chốt '+nTN(x.ngay_so)+', còn '+con+' ngày':'hẹn chốt '+nTN(x.ngay_so)}</div>
 <div style="margin:4px 0"><b>${e(x.ten_gon||x.ten)}</b></div><span class="nhan ${cl}">${nh}</span>
 ${x.tong_ngay?`<div class="thanh"><i style="width:${pt}%"></i></div>`:''}
 ${thieu.length?`<div class="nho" style="margin-top:6px">Chưa kết luận được: ${e(thieu.join(', '))}.</div>`:''}
 ${luuY.map(t=>`<div class="nho" style="margin-top:4px">⚠️ ${t}</div>`).join('')}
 <details data-k="tn-${e(x.may+x.ma)}"><summary>Xem số hai nhóm</summary>${soTN(x)}<div class="nho">Chấm theo follow mỗi ngày. Dấu ● là chênh lệch khá rõ, ít khả năng do may rủi.</div></details>
 ${ADMIN&&con!=null&&con<=0&&du?`<a class="nut" href="${DS_MAY.find(m=>m.ma===x.may).goc}/chat?nhap=${encodeURIComponent('Thí nghiệm "'+x.ma+'" đã đến ngày chốt, web báo '+nh+'. Xem số rồi đề xuất áp hay bỏ (ngắn): ')}">💬 Chốt với Claude</a>`:''}</div>`}
function veTN(ds){const R=[];ds.forEach((d,i)=>(d&&d.ds||[]).forEach(x=>R.push({...x,may:DS_MAY[i].ma})));
 const chay=R.filter(x=>!x.da_chot).sort((a,b)=>(a.ngay_so||'9').localeCompare(b.ngay_so||'9')),chot=R.filter(x=>x.da_chot),
  D=ds.filter(d=>d&&d.doi&&d.doi.lan_cuoi).map(d=>d.doi).sort((a,b)=>b.lan_cuoi.localeCompare(a.lan_cuoi))[0],
  hong=ds.flatMap((d,i)=>(d&&d.hong||[]).map(x=>DS_MAY[i].ma+' '+x)),sap=D&&D.sap_thu||[],ma=new Set(chay.map(x=>x.ma)).size;
 return `<div class="the"><h2>🔬 Đội nghiên cứu</h2><div>${ma} thử nghiệm đang chạy · ${chot.length} đã chốt${sap.length?` · ${sap.length} sắp thử`:''}</div>
 <div class="nho">${D?`Làm việc lần cuối ${e(D.lan_cuoi.slice(11))} ngày ${nTN(D.lan_cuoi)}, mỗi ngày một lần lúc 15:30.${D.cau_hoi_cho?` Còn ${D.cau_hoi_cho} câu hỏi chờ tra cứu.`:''}`:'Chưa đọc được lần làm việc gần nhất.'}</div></div>`+
 (hong.length?`<div class="the">⚠️ Không đọc được nhóm nick của: ${e(hong.join(', '))}</div>`:'')+
 (chay.map(chayTN).join('')||'<div class="the">Không có thử nghiệm nào đang chạy.</div>')+
 (sap.length?`<details class="the" data-k="tn-sap" open><summary><b>Sắp thử (${sap.length})</b></summary>${sap.map(x=>`<div class="dong"><b>${e(x.ten)}</b><br><small>${e(x.vi_sao||'')} ${e(x.nhom||'')}</small></div>`).join('')}<div class="nho">Có chỗ trống mới mở và sẽ hỏi bạn trước.</div></details>`:'')+
 (chot.length?`<details class="the" data-k="tn-chot"><summary><b>Đã chốt (${chot.length})</b></summary>${chot.map(x=>`<div class="dong"><b>${e(x.ten_gon||x.ten)}</b><br><span class="nhan ${/^Thắng/.test(x.chot)?'n-thang':'n-ngang'}">${e(x.chot)}</span> <small>${e(x.may)} · ${nTN(x.bat_dau)}–${nTN(x.ngay_so)}</small><details data-k="tn-${e(x.may+x.ma)}"><summary>Xem số</summary>${soTN(x)}</details></div>`).join('')}</details>`:'')}
"""
