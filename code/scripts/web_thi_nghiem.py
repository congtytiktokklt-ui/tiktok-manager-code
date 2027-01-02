# -*- coding: utf-8 -*-
"""Muc 'Thu nghiem' cua trang Nghien cuu. 25/12/2026 toi: moi thu nghiem 1 dong (cung ten o 2 may thi gop), bam moi hien so.
Bo cuc: den ngay chot → da thay khac → chua thay khac → chua du so → sap thu / cau hoi / da chot (gap).
So lieu: so_thi_nghiem.bang(). Dung chung f, e, hang, NHAN, DS_MAY, ADMIN cua web_app.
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
function soChinh(x){const c=x.chinh,T=c?c.T:x.T.fl_ngay,C=c?c.C:x.C.fl_ngay,s=v=>v==null?'chưa có':f(v,2)+x.don_vi;
 return `<div style="margin-top:8px">${e(x.ten_chinh)}${c?.gopT!=null?" · trung bình theo nick":""}: nhóm thử <b>${s(T)}</b>, đối chứng <b>${s(C)}</b></div>${c?.gopT!=null&&c?.gopC!=null?`<div class="nho">Gộp theo bài: ${s(c.gopT)} và ${s(c.gopC)}.</div>`:""}${c||x.T.ty_le_tang==null||x.C.ty_le_tang==null?'':`<div>Nick có tăng follow: nhóm thử <b>${f(x.T.ty_le_tang)}%</b>, đối chứng <b>${f(x.C.ty_le_tang)}%</b></div>`}${
  !c&&x.ket_luan==='dang_chay'&&Math.max(T,C)>1.5*Math.min(T,C)&&Math.min(T,C)>0?'<div class="nho">Số trung bình lệch nhưng chưa chắc, vài nick nổ có thể kéo cả nhóm.</div>':''}`}
/* 30/12: hieu qua da tru muc san co cua tung nick, kem khoang va muc nho nhat ma co nhom nay nhan ra duoc */
const cbTN=x=>{const c=x.cong_bang;if(!c)return '';const d=v=>(v>0?'+':'')+f(v)+'%',g=(t,q)=>q?`<div>${t}: <b>${d(q.pt)}</b> <span class="nho">(có thể từ ${d(q.thap)} tới ${d(q.cao)})</span></div>`:'';
 return `<div style="margin-top:6px"><div class="nho">Đã trừ mức sẵn có của từng nick:</div>${g('Lượt xem',c.view)}${g('Đà tăng follow, gần đúng',c.fl)}${c.can>50?`<div class="nho">Nhóm này chỉ nhận ra được cách làm giúp view hơn từ ${f(c.can)}% trở lên. Không thấy khác nghĩa là chưa biết.</div>`:''}</div>`};
const hangTN=x=>x.it_nick?3:/thang|thua/.test(x.ket_luan)?0:x.ket_luan==='thieu_so'?2:1;
const conTN=x=>x.tong_ngay==null?null:x.tong_ngay-x.ngay_qua;
/* than cua 1 thu nghiem o 1 may (hien khi bam vao dong) */
function thanTN(x,nhieu){const con=conTN(x),pt=x.tong_ngay?Math.min(100,Math.max(3,100*x.ngay_qua/x.tong_ngay)):0,
  nh=kqTN(x)[0],luuY=[],tat=x.lich&&['T','C'].filter(g=>x.lich[g]<.8*x[g].nick);
 if(!x.it_nick&&x.con_thieu?.length)luuY.push('Còn thiếu: '+e(x.con_thieu.join(', '))+'.');
 if(tat?.length)luuY.push(`Nhiều nick đã tắt lịch, chỉ còn đăng ${f(x.lich.T)}/${f(x.T.nick)} nick nhóm thử và ${f(x.lich.C)}/${f(x.C.nick)} nick đối chứng.`);
 if(x.lech_san&&x.ket_luan!=='lech_san'&&x.chi_so_chinh!=='hong')luuY.push('Hai nhóm đã lệch nhau từ trước khi thử.');
 if(x.lech_cheo?.length&&x.chi_so_chinh!=='hong'&&x.ket_luan!=='dinh_cheo')luuY.push('Một nhóm dính thử nghiệm khác nhiều hơn nhóm kia.');
 return `${nhieu?`<h3>${e(x.may)}</h3>`:''}${soChinh(x)}${cbTN(x)}<div class="nho" style="margin-top:6px">${con==null?'Chưa có ngày chốt':con>0?'Chốt '+nTN(x.ngay_so)+', còn '+f(con)+' ngày':'Hẹn chốt '+nTN(x.ngay_so)+(con<0?', trễ '+f(-con)+' ngày':', là hôm nay')}</div>
 ${x.tong_ngay?`<div class="thanh"><i style="width:${pt}%"></i></div>`:''}
 ${luuY.map(t=>`<div class="nho" style="margin-top:4px">⚠️ ${t}</div>`).join('')}
 <details data-k="tn-${e(x.may+x.ma)}"><summary>Xem số hai nhóm</summary>${soTN(x)}<div class="nho">Bắt đầu ${nTN(x.bat_dau)}. Chấm theo: ${e(x.ten_chinh.toLowerCase())}. Dấu ● là chênh lệch khá rõ, ít khả năng do may rủi.</div></details>
 ${ADMIN&&tnHan(x)?`<a class="nut" href="${DS_MAY.find(m=>m.ma===x.may).goc}/chat?nhap=${encodeURIComponent('Thí nghiệm "'+x.ma+'" đã đến ngày chốt, web báo '+nh+'. Xem số rồi đề xuất áp hay bỏ (ngắn): ')}">💬 Chốt với Claude</a>`:''}`}
/* gop so cac may thanh 1 danh sach; den han = qua ngay chot va da du so */
const tnGop=ds=>ds.flatMap((d,i)=>(d&&d.ds||[]).map(x=>({ten_chinh:'Follow mỗi nick mỗi ngày',don_vi:'',...x,may:DS_MAY[i].ma}))),
 tnHan=x=>!x.da_chot&&conTN(x)!=null&&conTN(x)<=0&&x.ket_luan!=='thieu_so';
const NHOM_TN=[['Đến ngày chốt',''],['Đã thấy khác',''],['Chưa thấy khác','Chưa thấy khác'],['Chưa đủ số','Chưa đủ số']];
function dongTN(L,i){const x=L[0],[nh,cl]=kqTN(x),ngay=x.ngay_so?'chốt '+nTN(x.ngay_so):'chưa hẹn chốt',may=L.map(y=>e(y.may)).join(', '),nhan=i<2;
 return hang('tnd-'+L.map(y=>y.may+y.ma).join(),e(x.ten_gon||x.ten),may+(nhan?', '+ngay:nh!==NHOM_TN[i][1]?', '+nh.toLowerCase():''),nhan?`<span class="nhan ${cl}">${nh.replace('Nhóm thử đang','Đang')}</span>`:`<span class="phai">${ngay}</span>`,L.map(y=>thanTN(y,L.length>1)).join(''))}
function veTN(ds){const R=tnGop(ds),chot=R.filter(x=>x.da_chot),N=[[],[],[],[]],
  D=ds.filter(d=>d&&d.doi&&d.doi.lan_cuoi).map(d=>d.doi).sort((a,b)=>b.lan_cuoi.localeCompare(a.lan_cuoi))[0],
  hong=ds.flatMap((d,i)=>(d&&d.hong||[]).map(x=>DS_MAY[i].ma+' '+x)),sap=D&&D.sap_thu||[],hoi=D&&D.cau_hoi||[];
 const chay=new Map();R.filter(x=>!x.da_chot).sort((a,b)=>(a.ngay_so||'9').localeCompare(b.ngay_so||'9')).forEach(x=>{const h=hangTN(x),i=tnHan(x)?0:h===0?1:h===1?2:3,k=[i,x.ma,x.ten_gon||x.ten,x.ngay_so,kqTN(x)[0]].join('|');
  if(chay.has(k))chay.get(k).push(x);else{const L=[x];chay.set(k,L);N[i].push(L)}});
 return (hong.length?`<div class="the">⚠️ Không đọc được nhóm nick của: ${e(hong.join(', '))}</div>`:'')+
 (N.map((L,i)=>L.length?`<div class="the"><h2>${NHOM_TN[i][0]}</h2>${L.map(x=>dongTN(x,i)).join('')}</div>`:'').join('')||'<div class="the">Không có thử nghiệm nào đang chạy.</div>')+
 `<div class="the"><h2>Khác</h2>`+
 (sap.length?hang('tn-sap',`Sắp thử (${sap.length})`,'Chỉ mở khi còn chỗ và đúng phạm vi đã duyệt','',sap.map(x=>`<div class="dong"><b>${e(x.ten)}</b><br><small>${e(x.vi_sao||'')} ${e(x.nhom||'')}</small></div>`).join('')):'')+
 (hoi.length?hang('tn-hoi',`Câu hỏi đang chờ tra (${hoi.length})`,'','',hoi.map(x=>`<div class="dong">${e(x.hoi)}<br><small>chờ từ ${nTN(x.ngay)}</small></div>`).join('')):'')+
 (chot.length?hang('tn-chot',`Đã chốt (${chot.length})`,'','',chot.map(x=>`<div class="dong"><b>${e(x.ten_gon||x.ten)}</b><br><span class="nhan ${/^Thắng/.test(x.chot)?'n-thang':'n-ngang'}">${e(x.chot)}</span> <small>${e(x.may)} · ${nTN(x.bat_dau)}–${nTN(x.ngay_so)}</small><details data-k="tn-${e(x.may+x.ma)}"><summary>Xem số</summary>${soTN(x)}${cbTN(x)}</details></div>`).join('')):'')+
 `<div class="nho" style="margin-top:6px">${D?`Đội nghiên cứu xem lại mỗi ngày lúc 15:30, lần cuối ${e(D.lan_cuoi.slice(11))} ngày ${nTN(D.lan_cuoi)}.`:'Chưa đọc được lần làm việc gần nhất của đội nghiên cứu.'}</div></div>`}
"""
