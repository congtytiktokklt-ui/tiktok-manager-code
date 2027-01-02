"""TRANG MAN HINH + CAI WEB NHU APP (12/12, buoc 1 phan mem dieu hanh — ke hoach cu: data/luu_tru/tai_lieu/cong_ty/09_phan_mem_dieu_hanh_1212.md).

- /man-hinh            trang xem man hinh moi may trong cum (CHI ADMIN khi vao tu Internet), tu lam moi 5 giay
                       khi trang dang mo (an tab/khoa may → dung chup), kem anh cac profile dang mo trinh duyet
- /man-hinh.jpg        anh man hinh may nay (thu nho 1280, JPEG) — nho 2 giay, nhieu nguoi xem khong chup lai
- /man-hinh.jpg?rong=1080&sau=<ma hinh dang co>  02/01 xem truc tiep: cho toi khi man hinh doi moi tra hinh (toi da 8 giay, khong doi → rong)
- /man-hinh/ds-profile json id profile dang mo trinh duyet (app Tiktok Manager)
- /man-hinh/profile.jpg?id=  anh trinh duyet 1 profile (CHI XEM, qua scripts/mcp.py browser_screenshot)
- /manifest.webmanifest, /icon-192.png, /icon-512.png, /sw.js  → "Them vao man hinh chinh" tren dien thoai
Khong luu anh xuong dia.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import os
import sys
import threading
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
e = html.escape
_khoa = threading.Lock()
_nho: dict = {}


def _nho_tam(khoa: str, giay: float, ham):
    with _khoa:
        x = _nho.get(khoa)
        if x and time.time() - x[0] < giay: return x[1]
    gt = ham()
    with _khoa: _nho[khoa] = (time.time(), gt)
    return gt


def so_man_hinh() -> int:
    import mss
    with mss.mss() as s: return len(s.monitors) - 1


def chup_man_hinh(mh: int = 1) -> bytes:
    """mh = 1..n: 1 man hinh, giu nguyen do phan giai (doc duoc chu tren dien thoai khi phong to); 0 = gop tat ca (thu nho)."""
    def chup():
        import mss
        from PIL import Image
        with mss.mss() as s:
            m = s.monitors[mh if 0 <= mh < len(s.monitors) else 1]
            a = s.grab(m)
            im = Image.frombytes("RGB", a.size, a.bgra, "raw", "BGRX")
        rong = 1920 if mh else 2400
        if im.width > rong: im = im.resize((rong, int(im.height * rong / im.width)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "JPEG", quality=62 if mh else 55, optimize=True)
        return b.getvalue()
    return _nho_tam(f"man_hinh{mh}", 2, chup)


def _chup_nhanh(mh: int, rong: int) -> bytes:
    import cv2, mss, numpy as np
    with mss.mss() as s:
        a = np.asarray(s.grab(s.monitors[mh if 0 < mh < len(s.monitors) else 1]))[:, :, :3]
    if a.shape[1] > rong: a = cv2.resize(a, (rong, a.shape[0] * rong // a.shape[1]), interpolation=cv2.INTER_AREA)
    return cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, 60 if rong == 1920 else 50])[1].tobytes()


def khung_hinh(mh: str, rong: str, sau: str = "", cho: float = 8) -> bytes:
    """Hinh moi khac hinh `sau` (20 ky tu dau md5 = ETag web_bang._gui, qua may trung gian van giong). Het gio ma man hinh khong doi → b"".
    Moi dien thoai chi 1 hinh tren duong: mang cham thi thua hinh, khong don u thanh tre (MJPEG thi don)."""
    m = int(mh) if mh.isdigit() and len(mh) < 3 else 1; r = 1920 if rong == "1920" else 1080; het = time.time() + cho
    while True:
        b = _nho_tam(f"khung{m}_{r}", 0.12, lambda: _chup_nhanh(m, r))
        if hashlib.md5(b).hexdigest()[:20] != sau: return b
        if time.time() >= het: return b""
        time.sleep(0.12)


def ds_profile() -> list:
    def lay():
        import mcp
        t = mcp.call("browser_running", timeout=15)["result"]["content"][0]["text"]
        ds = json.loads(t).get("running", [])
        return [x.get("id") or x.get("profile_id") if isinstance(x, dict) else x for x in ds]
    try: return _nho_tam("ds_profile", 5, lay)
    except Exception: return []


def chup_profile(pid: str) -> bytes | None:
    if not str(pid).isdigit(): return None
    def chup():
        import mcp
        kq = mcp.call("browser_screenshot", {"profile": int(pid), "maxWidth": 700}, timeout=40)
        for c in (kq.get("result") or {}).get("content", []):
            if c.get("type") == "image" and c.get("data"): return base64.b64decode(c["data"])
        return None
    try: return _nho_tam(f"pf_{pid}", 8, chup)
    except Exception: return None


# ---------- PWA ----------
def manifest() -> bytes:
    return json.dumps({"name": "Công ty TikTok", "short_name": "Cty TikTok", "start_url": "/", "scope": "/",
                       "display": "standalone", "background_color": "#f4f6fa", "theme_color": "#2563eb",
                       "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                                 {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                      ensure_ascii=False).encode("utf-8")


def icon(co: int) -> bytes:
    def ve():
        from PIL import Image, ImageDraw, ImageFont
        im = Image.new("RGB", (co, co), "#2563eb"); d = ImageDraw.Draw(im)
        try: f = ImageFont.truetype("arialbd.ttf", int(co * 0.42))
        except OSError: f = ImageFont.load_default()
        d.text((co / 2, co / 2), "TT", fill="white", font=f, anchor="mm")
        b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()
    return _nho_tam(f"icon{co}", 10 ** 9, ve)


# 25/12: MANG TRUOC. Truoc day tra ban luu truoc roi moi lay ban moi → vua doi web thi trang cu/trang moi lan lon, so la cua lan mo truoc.
# Ban luu chi dung khi mat mang hoac may cho qua 6 giay. Doi cach luu thi tang so C → may dang mo tu tai lai 1 lan (tru trang dang go chu).
# Bi chuyen ve trang dang nhap (thiet bi bi xoa) → xoa het ban luu.
SW = """const C='app-v4';
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil((async()=>{const k=(await caches.keys()).filter(x=>x!==C);await Promise.all(k.map(x=>caches.delete(x)));await self.clients.claim();
 if(k.length)for(const w of await self.clients.matchAll({type:'window'}))if(!/chat|quyen|man-hinh|lenh/.test(new URL(w.url).pathname))w.navigate(w.url).catch(()=>{})})()));
// 02/01: trang tai san (web_app.JS_CHUNG bao khi ngon tay cham man hinh) → bam tab la hien ngay. Chi nam trong bo nho, qua 60 giay thi bo; keo tai lai luon lay moi
const P=new Map();
self.addEventListener('message',e=>{const u=e.data&&e.data.pf;if(typeof u!=='string'||new URL(u).origin!==location.origin)return;const x=P.get(u);if(x&&Date.now()-x.t<45000)return;
 const h=fetch(u).then(r=>r.ok&&!r.redirected&&(r.headers.get('content-type')||'').includes('text/html')?r:null).catch(()=>null);
 P.delete(u);P.set(u,{t:Date.now(),h});if(P.size>12)P.delete(P.keys().next().value);e.waitUntil(h)});
function lay(rq){const x=P.get(rq.url);P.delete(rq.url);return x&&Date.now()-x.t<60000&&!/reload|no-cache/.test(rq.cache)?x.h.then(r=>r||fetch(rq)):fetch(rq)}
function luu(rq,r){if(r.redirected||r.type==='opaqueredirect'){caches.delete(C);return r}
 if(r.ok&&(r.headers.get('content-type')||'').includes('text/html')){const r2=r.clone();caches.open(C).then(c=>c.put(rq,r2)).catch(()=>{})}return r}
const HONG='<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><body style="font:17px system-ui;text-align:center;padding:30vh 24px 0;color:#334155"><p>Chưa vào được web. Kiểm tra mạng rồi thử lại.<p><button onclick="location.reload()" style="font:600 16px system-ui;padding:12px 22px;border:0;border-radius:10px;background:#0b6b5c;color:#fff">Thử lại</button>';
self.addEventListener('fetch',e=>{const rq=e.request,u=new URL(rq.url);
 if(rq.method!=='GET'||rq.mode!=='navigate'||u.origin!==location.origin)return;
 const mang=lay(rq).then(r=>luu(rq,r)),cu=()=>caches.match(rq);e.waitUntil(mang.catch(()=>{}));
 e.respondWith(Promise.race([mang,new Promise(x=>setTimeout(x,6000)).then(cu)]).then(r=>r||mang).catch(()=>cu().then(c=>c||new Response(HONG,{headers:{'Content-Type':'text/html; charset=utf-8'}}))))});
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(x){}
 e.waitUntil(self.registration.showNotification(d.t||'TikTok',{body:d.n||'',icon:'/icon-192.png',badge:'/icon-192.png',data:d.u||'/app',lang:'vi',...(d.l?{timestamp:d.l}:{}),...(d.k?{tag:d.k,renotify:true}:{})}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const u=new URL(e.notification.data||'/app',location.origin).href;
 e.waitUntil(clients.matchAll({type:'window'}).then(w=>w.length?w[0].focus().then(c=>c.navigate(u)).catch(()=>{}):clients.openWindow(u)))});""".encode("utf-8")
DAU_TRANG = ('<link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#2563eb">'
             '<link rel="apple-touch-icon" href="/icon-192.png"><meta name="apple-mobile-web-app-capable" content="yes">'
             '<meta name="mobile-web-app-capable" content="yes">'
             "<script>if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('/sw.js').catch(()=>{})</script>")
DUONG_PWA = {"/manifest.webmanifest": "application/manifest+json", "/icon-192.png": "image/png",
             "/icon-512.png": "image/png", "/sw.js": "text/javascript"}


def tep_pwa(duong: str) -> bytes:
    if duong == "/manifest.webmanifest": return manifest()
    if duong == "/sw.js": return SW
    return icon(192 if "192" in duong else 512)


# ---------- trang ----------
CSS_MH = """
main{padding:8px}.chon{display:flex;gap:6px;flex-wrap:wrap;margin:2px 0 8px}.chon button{border:0;border-radius:14px;padding:6px 12px;background:#e2e8f0;color:#334155;font:600 14px system-ui}
.chon button.on{background:#2563eb;color:#fff}.cuon{overflow:auto;border-radius:10px;background:#0f172a;-webkit-overflow-scrolling:touch;touch-action:pan-x pan-y}
img.mh{width:100%;display:block;min-height:160px}img.mh.to{width:auto;max-width:none}.gio{font-size:12px;color:#64748b;margin:6px 2px}
.luoi{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-top:6px}.luoi figure{margin:0}.luoi img{width:100%;border-radius:8px;background:#e2e8f0;display:block}
figcaption{font-size:12px;color:#64748b}
"""

JS_MH = r"""
const $=s=>document.querySelector(s);let may=new URLSearchParams(location.search).get('may')||DS_MAY[0].ma,mh=1,luot=0;const nghi=t=>new Promise(r=>setTimeout(r,t));
const goc=()=>(DS_MAY.find(m=>m.ma===may)||DS_MAY[0]).goc;
function veChon(){$('#chonmay').innerHTML=DS_MAY.map(m=>`<button class="${m.ma===may?'on':''}" data-m="${m.ma}">🖥 ${m.ma}</button>`).join('')+'<span id="chonman"></span>';
 $('#chonmay').querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>{may=b.dataset.m;mh=1;history.replaceState(null,'','?may='+may);veChon();xem();moi()});
 fetch(goc()+'/man-hinh/so-man').then(r=>r.json()).then(n=>{if(n<2)return;$('#chonman').innerHTML=[...Array(n).keys()].map(i=>`<button class="${i+1===mh?'on':''}" data-i="${i+1}">Màn ${i+1}</button>`).join(' ');
  $('#chonman').querySelectorAll('button').forEach(b=>b.onclick=()=>{mh=+b.dataset.i;$('#chonman').querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));xem()})}).catch(()=>{})}
$('#anh').onclick=function(){this.classList.toggle('to');xem()};
// 02/01: nhan xong hinh nay moi xin hinh sau; may chu giu lai toi khi man hinh doi → tre thap ma khong don hinh
async function xem(){const l=++luot;let sau='',loi=0,moc=[];
 while(l===luot&&document.visibilityState==='visible'){const t0=Date.now();
  try{const r=await fetch(`${goc()}/man-hinh.jpg?mh=${mh}&rong=${$('#anh').classList.contains('to')?1920:1080}&sau=${sau}&t=${t0}`,{cache:'no-store',signal:AbortSignal.timeout(20000)});
   if(!r.ok)throw 0;const b=await r.blob();if(l!==luot)return;loi=0;const tag=(r.headers.get('etag')||'').replace(/[^0-9a-f]/g,'');
   if(b.size&&tag&&tag===sau)await nghi(1500);   // may kia con chay ban cu: khong biet cho hinh moi
   else if(b.size){const a=$('#anh'),cu=a.src;a.src=URL.createObjectURL(b);await a.decode().catch(()=>{});if(cu.startsWith('blob:'))URL.revokeObjectURL(cu);sau=tag;moc.push(Date.now())}
   moc=moc.filter(x=>Date.now()-x<3000);$('#gio').textContent='🟢 Trực tiếp'+(moc.length>2?' · '+Math.round(moc.length/3)+' hình/giây':' · màn hình đang đứng yên')+' · chạm ảnh để phóng to';
   if(Date.now()-t0<100)await nghi(100)}
  catch(x){if(l!==luot)return;$('#gio').textContent='⚠ Máy '+may+' không trả lời, đang thử lại';await nghi(Math.min(8000,1000*2**loi++))}}}
function moi(){if(document.visibilityState!=='visible')return;const t=Date.now(),g=goc();
 fetch(g+'/man-hinh/ds-profile?t='+t).then(r=>r.json()).then(ds=>{$('#sopf').textContent=ds.length;
  $('#luoi').innerHTML=ds.map(id=>`<figure><a href="${g}/man-hinh/profile.jpg?id=${id}" target="_blank"><img loading="lazy" src="${g}/man-hinh/profile.jpg?id=${id}&t=${t}"></a><figcaption>#${id}</figcaption></figure>`).join('')}).catch(()=>{})}
veChon();xem();moi();setInterval(moi,20000);document.addEventListener('visibilitychange',()=>{xem();moi()});soQuyet();
"""


def trang(qua_internet: bool, admin: bool = True) -> bytes:
    import web_app
    than = ('<div class="chon" id="chonmay"></div><div class="cuon"><img id="anh" class="mh" alt="Màn hình"></div><div class="gio" id="gio">Đang tải…</div>'
            '<div class="the" style="margin-top:10px"><h2>🌐 Trình duyệt profile đang mở: <span id="sopf">…</span></h2><div class="luoi" id="luoi"></div></div>'
            '<div class="the"><h2>📱 Giao việc AI bằng app Claude (Remote Control)</h2><div class="nho">Trên máy: ở phiên Claude muốn điều khiển gõ '
            '<code>/remote-control</code>. Trên điện thoại: app Claude → Code → chọn phiên. Hoặc dùng tab 💬 Chat của web này.</div></div>')
    return web_app.khung("Màn hình", than, "mh", admin, qua_internet, js=JS_MH, css_them=CSS_MH)
