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
/* 25/12: moi the noi thang "den gio ra sao" theo chi so da hen tu dau; canh bao chi khi that su lam sai ket qua */
const KQ_TN={som_thang:['Nhóm thử đang hơn','n-thang'],som_thua:['Nhóm thử đang kém','n-thua'],dang_chay:['Chưa thấy khác','n-ngang'],ngang:['Không khác rõ','n-ngang'],
 trai_chieu:['Số trái chiều','n-ngang'],som_trai_chieu:['Số trái chiều','n-ngang'],lech_san:['Hai nhóm lệch sẵn từ trước','n-som'],dinh_cheo:['Dính thử nghiệm khác','n-som'],thieu_so:['Chưa đủ số','n-som']};
const kqTN=x=>x.it_nick?['Quá ít nick, chỉ tham khảo','n-som']:x.ket_luan==='thang'||x.ket_luan==='thua'?NHAN[x.ket_luan]:KQ_TN[x.ket_luan]||[x.ket_luan,'n-ngang'];
function soChinh(x){const c=x.chinh,T=c?c.T:x.T.fl_ngay,C=c?c.C:x.C.fl_ngay,s=v=>v==null?'chưa có':f(v,x.don_vi==='%'?0:1)+x.don_vi;
 return `<div style="margin-top:8px">${e(x.ten_chinh)}: nhóm thử <b>${s(T)}</b>, đối chứng <b>${s(C)}</b></div>${c||x.T.ty_le_tang==null||x.C.ty_le_tang==null?'':`<div>Nick có tăng follow: nhóm thử <b>${f(x.T.ty_le_tang)}%</b>, đối chứng <b>${f(x.C.ty_le_tang)}%</b></div>`}${
  !c&&x.ket_luan==='dang_chay'&&Math.max(T,C)>1.5*Math.min(T,C)&&Math.min(T,C)>0?'<div class="nho">Số trung bình lệch nhưng chưa chắc, vài nick nổ có thể kéo cả nhóm.</div>':''}`}
const hangTN=x=>x.it_nick?3:/thang|thua/.test(x.ket_luan)?0:x.ket_luan==='thieu_so'?2:1;
function chayTN(x){const con=x.tong_ngay==null?null:x.tong_ngay-x.ngay_qua,pt=x.tong_ngay?Math.min(100,Math.max(3,100*x.ngay_qua/x.tong_ngay)):0,
  du=x.ket_luan!=='thieu_so',[nh,cl]=kqTN(x),luuY=[],tat=x.lich&&['T','C'].filter(g=>x.lich[g]<.8*x[g].nick);
 if(!x.it_nick&&x.con_thieu?.length)luuY.push('Còn thiếu: '+e(x.con_thieu.join(', '))+'.');
 if(tat?.length)luuY.push(`Nhiều nick đã tắt lịch, chỉ còn đăng ${f(x.lich.T)}/${f(x.T.nick)} nick nhóm thử và ${f(x.lich.C)}/${f(x.C.nick)} nick đối chứng.`);
 if(x.lech_san&&x.ket_luan!=='lech_san'&&x.chi_so_chinh!=='hong')luuY.push('Hai nhóm đã lệch nhau từ trước khi thử.');
 if(x.lech_cheo?.length&&x.chi_so_chinh!=='hong'&&x.ket_luan!=='dinh_cheo')luuY.push('Một nhóm dính thử nghiệm khác nhiều hơn nhóm kia.');
 return `<div class="the"><div style="margin-bottom:6px"><b>${e(x.ten_gon||x.ten)}</b></div><span class="nhan ${cl}">${nh}</span>
 ${soChinh(x)}<div class="nho" style="margin-top:6px">${e(x.may)} · ${con==null?'chưa có ngày chốt':con>0?'chốt '+nTN(x.ngay_so)+', còn '+f(con)+' ngày':'hẹn chốt '+nTN(x.ngay_so)+(con<0?', trễ '+f(-con)+' ngày':', là hôm nay')}</div>
 ${x.tong_ngay?`<div class="thanh"><i style="width:${pt}%"></i></div>`:''}
 ${luuY.map(t=>`<div class="nho" style="margin-top:4px">⚠️ ${t}</div>`).join('')}
 <details data-k="tn-${e(x.may+x.ma)}"><summary>Xem số hai nhóm</summary>${soTN(x)}<div class="nho">Bắt đầu ${nTN(x.bat_dau)}. Chấm theo: ${e(x.ten_chinh.toLowerCase())}. Dấu ● là chênh lệch khá rõ, ít khả năng do may rủi.</div></details>
 ${ADMIN&&con!=null&&con<=0&&du?`<a class="nut" href="${DS_MAY.find(m=>m.ma===x.may).goc}/chat?nhap=${encodeURIComponent('Thí nghiệm "'+x.ma+'" đã đến ngày chốt, web báo '+nh+'. Xem số rồi đề xuất áp hay bỏ (ngắn): ')}">💬 Chốt với Claude</a>`:''}</div>`}
function veTN(ds){const R=[];ds.forEach((d,i)=>(d&&d.ds||[]).forEach(x=>R.push({ten_chinh:'Follow mỗi nick mỗi ngày',don_vi:'',...x,may:DS_MAY[i].ma})));
 const chay=R.filter(x=>!x.da_chot).sort((a,b)=>hangTN(a)-hangTN(b)||(a.ngay_so||'9').localeCompare(b.ngay_so||'9')),chot=R.filter(x=>x.da_chot),
  D=ds.filter(d=>d&&d.doi&&d.doi.lan_cuoi).map(d=>d.doi).sort((a,b)=>b.lan_cuoi.localeCompare(a.lan_cuoi))[0],
  hong=ds.flatMap((d,i)=>(d&&d.hong||[]).map(x=>DS_MAY[i].ma+' '+x)),sap=D&&D.sap_thu||[],ma=new Set(chay.map(x=>x.ma)).size;
 return `<div class="the"><h2>🔬 Đội nghiên cứu</h2><div>${ma} thử nghiệm đang chạy · ${chot.length} đã chốt${sap.length?` · ${sap.length} sắp thử`:''}</div>
 <div class="nho">${D?`Làm việc lần cuối ${e(D.lan_cuoi.slice(11))} ngày ${nTN(D.lan_cuoi)}, mỗi ngày một lần lúc 15:30.`:'Chưa đọc được lần làm việc gần nhất.'}</div></div>`+
 (hong.length?`<div class="the">⚠️ Không đọc được nhóm nick của: ${e(hong.join(', '))}</div>`:'')+
 (chay.map(chayTN).join('')||'<div class="the">Không có thử nghiệm nào đang chạy.</div>')+
 (sap.length?`<details class="the" data-k="tn-sap" open><summary><b>Sắp thử (${sap.length})</b></summary>${sap.map(x=>`<div class="dong"><b>${e(x.ten)}</b><br><small>${e(x.vi_sao||'')} ${e(x.nhom||'')}</small></div>`).join('')}<div class="nho">Có chỗ trống mới mở và sẽ hỏi bạn trước.</div></details>`:'')+
 (D&&D.cau_hoi?.length?`<details class="the" data-k="tn-hoi"><summary><b>Câu hỏi đang chờ tra (${D.cau_hoi.length})</b></summary>${D.cau_hoi.map(x=>`<div class="dong">${e(x.hoi)}<br><small>chờ từ ${nTN(x.ngay)}</small></div>`).join('')}</details>`:'')+
 (chot.length?`<details class="the" data-k="tn-chot"><summary><b>Đã chốt (${chot.length})</b></summary>${chot.map(x=>`<div class="dong"><b>${e(x.ten_gon||x.ten)}</b><br><span class="nhan ${/^Thắng/.test(x.chot)?'n-thang':'n-ngang'}">${e(x.chot)}</span> <small>${e(x.may)} · ${nTN(x.bat_dau)}–${nTN(x.ngay_so)}</small><details data-k="tn-${e(x.may+x.ma)}"><summary>Xem số</summary>${soTN(x)}</details></div>`).join('')}</details>`:'')}
"""
