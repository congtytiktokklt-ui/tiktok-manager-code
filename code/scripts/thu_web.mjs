// Goi tu thu_web.py: node thu_web.mjs <goc> <thu muc ra> <json ds trang>
import {spawn} from 'node:child_process';import fs from 'node:fs';
const [B,G,DS]=[process.argv[2],process.argv[3],JSON.parse(process.argv[4])],cho=t=>new Promise(r=>setTimeout(r,t));
const c=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port=9334','--user-data-dir='+G+'/ho_so','about:blank'],{stdio:'ignore'});
let ds;for(let i=0;i<40;i++){try{ds=await (await fetch('http://127.0.0.1:9334/json')).json();if(ds.some(x=>x.type==='page'))break}catch{}await cho(300)}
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
  t=[...m.querySelectorAll('*')].filter(x=>r(x).right>391&&!x.closest('.cuon,table,svg,pre'));return{man:+(m.scrollHeight/m.clientHeight).toFixed(1),chu:m.innerText.length,nutNho:n.length,vd:n.slice(0,3).map(x=>x.innerText.slice(0,20)),tran:t.length,nhay:+__n.toFixed(2),dangTai:/Đang tải/.test(m.innerText)}})()`);
 const xau=loi.length||v.tran||v.nhay>.1||v.dangTai||v.chu<60;if(xau)hong++;
 console.log((xau?'XAU ':'ok  ')+u,JSON.stringify(v),[...new Set(loi)].join(' | '));
 await cao(Math.min(3200,Math.max(760,Math.round(v.man*650)+110)));await cho(500);
 fs.writeFileSync(G+'/'+(u.replace(/[^a-z0-9]+/gi,'_').replace(/^_/,'')||'goc')+'.png',Buffer.from((await g('Page.captureScreenshot',{format:'png'})).data,'base64'))}
await g('Browser.close').catch(()=>{});c.kill();process.exit(hong?1:0);
