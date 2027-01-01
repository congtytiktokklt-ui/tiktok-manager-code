// Goi tu thu_web.py: node thu_web.mjs <goc> <thu muc ra> <json ds trang>
import {spawn} from 'node:child_process';import fs from 'node:fs';
const PC=process.argv[6]||'9334',[B,G,DS]=[process.argv[2],process.argv[3],JSON.parse(process.argv[4])],cho=t=>new Promise(r=>setTimeout(r,t));
const c=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port='+PC,'--user-data-dir='+G+'/ho_so','about:blank'],{stdio:'ignore'});
let ds;for(let i=0;i<40;i++){try{ds=await (await fetch('http://127.0.0.1:'+PC+'/json')).json();if(ds.some(x=>x.type==='page'))break}catch{}await cho(300)}
const ws=new WebSocket(ds.find(x=>x.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
let id=0;const doi={},loi=[];ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id){doi[d.id]?.(d.result);delete doi[d.id]}
 if(d.method==='Runtime.exceptionThrown')loi.push('JS '+d.params.exceptionDetails.exception?.description?.slice(0,160));
 if(d.method==='Network.responseReceived'&&d.params.response.status>=400&&!/favicon/.test(d.params.response.url))loi.push(d.params.response.status+' '+d.params.response.url.replace(B,''))};
const g=(m,p={})=>new Promise(r=>{doi[++id]=r;ws.send(JSON.stringify({id,method:m,params:p}))}),js=async x=>(await g('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true})).result?.value;
for(const m of ['Page.enable','Runtime.enable','Network.enable'])await g(m);
const cao=h=>g('Emulation.setDeviceMetricsOverride',{width:390,height:h,deviceScaleFactor:1,mobile:true});await cao(760);
await g('Page.addScriptToEvaluateOnNewDocument',{source:`window.__n=0;new PerformanceObserver(l=>l.getEntries().forEach(e=>__n+=e.value)).observe({type:'layout-shift',buffered:true})`});
await g('Page.navigate',{url:B+DS[0]});await cho(2500);await js(`navigator.serviceWorker.register('/sw.js').then(()=>navigator.serviceWorker.ready).then(()=>1)`);
await g('Emulation.setCPUThrottlingRate',{rate:4});await g('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:500000,uploadThroughput:200000});
let hong=0;for(const u of DS){loi.length=0;await cao(760);await g('Page.navigate',{url:B+u});await cho(5000);
 const v=await js(`(()=>{const m=document.querySelector('main')||document.body,r=x=>x.getBoundingClientRect(),n=[...m.querySelectorAll('a,button,summary')].filter(x=>r(x).height>0&&r(x).height<30&&!x.closest('p,small,.nho,td')),
  t=[...m.querySelectorAll('*')].filter(x=>r(x).right>391&&!x.closest('.cuon,table,svg,pre'));return{man:+(m.scrollHeight/m.clientHeight).toFixed(1),chu:m.innerText.length,nutNho:n.length,vd:n.slice(0,3).map(x=>x.innerText.slice(0,20)),tran:t.length,nhay:+__n.toFixed(2),dangTai:/Đang tải(?! sẵn video)/.test(m.innerText)}})()`);
 const xau=loi.length||v.tran||v.nhay>.1||v.dangTai||v.chu<60;if(xau)hong++;
 console.log((xau?'XAU ':'ok  ')+u,JSON.stringify(v),[...new Set(loi)].join(' | '));
 await cao(Math.min(3200,Math.max(760,Math.round(v.man*650)+110)));await cho(500);
 fs.writeFileSync(G+'/'+(u.replace(/[^a-z0-9]+/gi,'_').replace(/^_/,'')||'goc')+'.png',Buffer.from((await g('Page.captureScreenshot',{format:'png'})).data,'base64'))}
// bam nhu ngon tay: moi nut loc phai ra noi dung khac rong, tab phai toi dung trang, quay lai phai ve dung cho
await cao(760);await g('Emulation.setTouchEmulationEnabled',{enabled:true});loi.length=0;
const bam=async(x,t=1500)=>{const r=await js(`(()=>{const a=${x};if(!a)return null;a.scrollIntoView({block:'center'});const b=a.getBoundingClientRect();return[b.x+b.width/2,b.y+b.height/2]})()`);if(!r)return false;
 await g('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:r[0],y:r[1]}]});await g('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await cho(t);return true};
const kiem=(ten,ok,them='')=>{if(!ok)hong++;console.log((ok?'ok  ':'XAU ')+'bam '+ten,them)};
if(DS.at(-1)==='/app'&&await js("!!document.querySelector('[data-mo=hieuqua]')")){
 const nut="document.querySelector('[data-mo=hieuqua]')";
 await bam(nut,450);
 kiem('xem hieu qua',await js(`${nut}.getAttribute('aria-expanded')==='true'&&document.querySelector('#s1').innerText.includes('Falcon 1')&&document.querySelector('#s1').scrollWidth<=390`));
 await bam(nut,450);
 kiem('thu gon hieu qua',await js(`${nut}.getAttribute('aria-expanded')==='false'`))}
if(process.argv[5]){
 await g('Page.navigate',{url:B+'/nick'});await cho(2500);
 for(const loai of ['nick','video']){await bam(`document.querySelector('[data-n=loai][data-k=${loai}]')`,300);
  for(const k of await js(`[...document.querySelectorAll('.chon.so3 button,.chon.ba button')].map(x=>x.dataset.k)`))for(const m of ['','M1','M2']){await bam(`document.querySelector('[data-n=may][data-k="${m}"]')`,120);await bam(`document.querySelector('.chon:is(.ba,.so3) [data-k=${k}]')`,200);
   const v=await js(`({rong:document.querySelector('#ds .rong')?.innerText==='Không có gì ở nhóm này.'&&Array.isArray(D['${m}']?.buff)&&!D['${m}'].buff.length,n:document.querySelectorAll('.hang').length,sai:[...document.querySelectorAll('.hang .g')].filter(x=>'${m}'&&!x.innerText.includes('${m} #')).length,on:document.querySelector('.chon:is(.ba,.so3) [data-k=${k}]').getAttribute('aria-pressed')})`);kiem(loai+' '+k+' '+(m||'ca 2'),v.on==='true'&&!v.sai&&(v.n>0||k==='can'||(k==='buff'&&v.rong)),JSON.stringify(v))}}
 await bam(`document.querySelector('[data-n=may][data-k=""]')`,120);await bam(`document.querySelector('[data-n=loai][data-k=nick]')`,300);await bam(`document.querySelector('.chon.so3 [data-k=fl1]')`,300);await bam(`document.querySelector('.them')`,300);kiem('xem them',await js(`document.querySelectorAll('.hang').length`)>15);
 await bam(`document.querySelectorAll('.hang')[17]`,3500);kiem('mo nick',(await js('location.search')).includes('id='));await js('history.back()');await cho(2000);kiem('quay lai danh sach',await js(`location.pathname==='/nick'&&document.querySelectorAll('.hang').length>0`));
 for(const [i,d] of [[0,'/app'],[1,'/nick'],[2,'/nghien-cuu'],[3,'/can-quyet']]){await bam(`document.querySelectorAll('nav.tab a')[${i}]`,2200);const v=await js(`location.pathname+' '+document.querySelector('nav.tab a.on')?.innerText.replace(/\\s+/g,' ')`);kiem('tab '+d,v.split(' ')[0].endsWith(d),v)}
 // Nghien cuu: 4 muc, mo tung dong phai co chu; link cu ve dung muc; bam qua lai Gemini - Chat
 await g('Page.navigate',{url:B+'/nghien-cuu'});await cho(4000);
 for(const m of ['lv','tn','gm','kl']){await bam(`document.querySelector('.chon [data-m=${m}]')`,3500);const v=await js(`(()=>{const D=[...document.querySelectorAll('#noi details.hg')];D.forEach(d=>d.open=true);return{on:document.querySelector('.chon .on')?.dataset.m,url:location.search,dong:D.length,rong:D.filter(d=>d.innerText.trim().length<30).length,chu:document.querySelector('#noi').innerText.length,xau:/undefined|NaN|\\[object/.test(document.querySelector('#noi').innerText),tran:[...document.querySelectorAll('#noi *')].filter(x=>x.getBoundingClientRect().right>391).length}})()`);
  kiem('Nghien cuu '+m,v.on===m&&v.url==='?muc='+m&&!v.rong&&!v.xau&&!v.tran&&v.chu>200&&(m==='gm'||v.dong>2),JSON.stringify(v))
  if(m==='gm'&&await js("!!document.querySelector('[onclick^=gmDoiLoc]')")){
   for(const i of [1,2,0]){
    await bam(`document.querySelectorAll('[onclick^=gmDoiLoc]')[${i}]`,500);
    const loc=await js(`(()=>{const b=document.querySelectorAll('[onclick^=gmDoiLoc]')[${i}],ds=[...b.closest('.the').querySelectorAll('.gm-k')];return {on:b.getAttribute('aria-pressed'),so:ds.length,can:Number(b.textContent.match(/\\d+/g).at(-1)),dung:ds.every(d=>${i}!==1||d.querySelector('.gm-so .len'))}})()`);
    kiem('loc Gemini '+i,loc.on==='true'&&loc.so===Math.min(loc.can,12)&&loc.dung,JSON.stringify(loc))
   }
  }}
 for(const [c,m] of [['key','lv'],['cd','kl'],['ph','kl'],['tn','tn'],['gm','gm']]){await g('Page.navigate',{url:B+'/nghien-cuu?muc='+c});await cho(1500);kiem('link cu '+c,await js(`document.querySelector('.chon .on')?.dataset.m`)===m)}
 await cho(1500);await bam(`document.querySelector('.doi-gm a[href]')`,3000);kiem('sang chat Gemini',await js(`location.pathname==='/nghien-cuu/chat'&&!document.querySelector('#dau-gm').hidden`));await bam(`document.querySelector('.doi-gm a[href]')`,3500);kiem('ve tim kenh',await js(`location.search==='?muc=gm'&&!!document.querySelector('#gm_in')`));
 await g('Page.navigate',{url:B+'/app'});await cho(2500);const n=await js(`document.querySelectorAll('.tt').length`);
 for(let i=0;i<n;i++){await g('Page.navigate',{url:B+'/app'});await cho(1800);const ten=await js(`document.querySelectorAll('.tt')[${i}].querySelector('b').innerText`);await bam(`document.querySelectorAll('.tt')[${i}]`,2500);const v=await js(`location.pathname+location.search+' chu='+document.querySelector('main').innerText.length`);kiem('Tinh hinh: '+ten,!v.startsWith('/app')&&+v.split('chu=')[1]>150,v)}
 if(loi.length){hong++;console.log('XAU loi khi bam',[...new Set(loi)].join(' | '))}}
await g('Browser.close').catch(()=>{});c.kill();process.exit(hong?1:0);
