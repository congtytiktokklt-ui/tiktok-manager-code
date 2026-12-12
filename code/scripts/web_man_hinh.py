"""TRANG MAN HINH + CAI WEB NHU APP (12/12, buoc 1 phan mem dieu hanh — tai_lieu/cong_ty/09_phan_mem_dieu_hanh_1212.md).

- /man-hinh            trang xem man hinh moi may trong cum (CHI ADMIN khi vao tu Internet), tu lam moi 5 giay
                       khi trang dang mo (an tab/khoa may → dung chup), kem anh cac profile dang mo trinh duyet
- /man-hinh.jpg        anh man hinh may nay (thu nho 1280, JPEG) — nho 2 giay, nhieu nguoi xem khong chup lai
- /man-hinh/ds-profile json id profile dang mo trinh duyet (app Tiktok Manager)
- /man-hinh/profile.jpg?id=  anh trinh duyet 1 profile (CHI XEM, qua scripts/mcp.py browser_screenshot)
- /manifest.webmanifest, /icon-192.png, /icon-512.png, /sw.js  → "Them vao man hinh chinh" tren dien thoai
Khong luu anh xuong dia.
"""
from __future__ import annotations

import base64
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


def chup_man_hinh() -> bytes:
    def chup():
        import mss
        from PIL import Image
        with mss.mss() as s:
            m = s.monitors[0]                      # ca cac man hinh gop lai
            a = s.grab(m)
            im = Image.frombytes("RGB", a.size, a.bgra, "raw", "BGRX")
        rong = 2400   # 3 man hinh gop → can rong de dien thoai phong to doc duoc
        if im.width > rong: im = im.resize((rong, int(im.height * rong / im.width)), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "JPEG", quality=55, optimize=True)
        return b.getvalue()
    return _nho_tam("man_hinh", 2, chup)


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


SW = b"self.addEventListener('install',e=>self.skipWaiting());self.addEventListener('activate',e=>self.clients.claim());"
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
def trang(qua_internet: bool) -> bytes:
    import cum
    toi = cum.may_nay()["ma_may"]
    ds = cum.ds_may(ca_may_nay=True) or [{"ma": toi}]
    the = []
    for x in ds:
        ma = x["ma"]
        goc = f"/may/{ma}" if qua_internet else ""   # Internet: luon qua /may/<ma> (Cloudflare chia nguoi xem cho may bat ky)
        if not qua_internet and ma != toi: continue          # mang noi bo: chi may nay (khong qua cong chung)
        the.append(f'<section class="may" data-goc="{e(goc)}"><h2>🖥 {e(ma)} <small class="gio"></small></h2>'
                   f'<a href="{e(goc)}/man-hinh.jpg" target="_blank"><img class="mh" alt="Màn hình {e(ma)}"></a>'
                   f'<div class="pf"><small>Trình duyệt đang mở: <b class="so">…</b></small><div class="luoi"></div></div></section>')
    css = ("body{font-family:system-ui,Segoe UI,Arial;margin:0;background:#0f172a;color:#e2e8f0}header{padding:10px 14px;display:flex;gap:10px;"
           "align-items:center;flex-wrap:wrap}a{color:#93c5fd}h1{font-size:18px;margin:0}.may{padding:6px 10px 18px}h2{font-size:16px;margin:6px 4px}"
           "img.mh{width:100%;border-radius:8px;background:#1e293b;min-height:120px}.luoi{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));"
           "gap:8px;margin-top:6px}.luoi figure{margin:0}.luoi img{width:100%;border-radius:6px;background:#1e293b}figcaption{font-size:12px;color:#94a3b8}"
           ".hd{background:#1e293b;margin:10px;padding:12px 14px;border-radius:10px;font-size:14px;line-height:1.55}small{color:#94a3b8}")
    js = """
const S=[...document.querySelectorAll('.may')];let dem=0;
function moi(){if(document.visibilityState!=='visible')return;const t=Date.now();dem++;
 S.forEach(s=>{const g=s.dataset.goc,i=s.querySelector('img.mh'),n=new Image();
  n.onload=()=>{i.src=n.src;s.querySelector('.gio').textContent=new Date().toLocaleTimeString('vi-VN')};
  n.onerror=()=>{s.querySelector('.gio').textContent='⚠ máy không trả lời'};n.src=g+'/man-hinh.jpg?t='+t;
  if(dem%4!==1)return;   // anh profile: 20 giay/lan
  fetch(g+'/man-hinh/ds-profile?t='+t).then(r=>r.json()).then(ds=>{s.querySelector('.so').textContent=ds.length;
   const l=s.querySelector('.luoi');l.innerHTML=ds.map(id=>`<figure><a href="${g}/man-hinh/profile.jpg?id=${id}" target="_blank">`+
    `<img loading="lazy" src="${g}/man-hinh/profile.jpg?id=${id}&t=${t}"></a><figcaption>profile #${id}</figcaption></figure>`).join('')}).catch(()=>{})})}
moi();setInterval(moi,5000);document.addEventListener('visibilitychange',moi);
"""
    huong_dan = ('<div class="hd"><b>📱 Giao việc cho AI từ điện thoại (Remote Control)</b><br>'
                 '1) Trên máy: trong app Claude (tab Code) gõ <code>/remote-control</code> ở phiên muốn điều khiển — hoặc bật sẵn trong Cài đặt Code để mọi phiên mới đều bật.<br>'
                 '2) Trên điện thoại: app Claude → <b>Code</b> → chọn phiên của M1/M2 → gõ việc như ngồi trước máy.<br>'
                 '<small>Máy phải bật và app Claude phải mở. Việc vẫn chạy trên máy; điện thoại chỉ là cửa sổ.</small><br><br>'
                 '<b>📲 Cài web như app</b>: Android Chrome → ⋮ → <i>Thêm vào màn hình chính / Cài đặt ứng dụng</i>; '
                 'iPhone Safari → nút Chia sẻ → <i>Thêm vào MH chính</i>.</div>')
    than = (f'<header><a href="/">← Web</a><h1>🖥 Màn hình các máy</h1><small>tự làm mới 5 giây · chỉ xem · ảnh không lưu lại</small></header>'
            + "".join(the) + huong_dan + f"<script>{js}</script>")
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Màn hình</title><style>{css}</style></head><body>{than}</body></html>').encode("utf-8")
