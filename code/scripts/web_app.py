"""APP WEB CHO DIEN THOAI (12/12) — khung chung + trang Hom nay / Can quyet / Them.

Nguoi dung dung iPhone 13 Pro, chan nut noi che bam → BO het nut noi. Moi trang dung chung KHUNG:
  body = cot doc cao 100dvh: [dau trang] [noi dung cuon] [thanh tab day — nam TRONG dong chay, khong fixed]
  → khong bao gio de len noi dung; chua vung tai tho / thanh vuot (safe-area).
Tab: Hôm nay · Nick (ca video) · Nghiên cứu · Cần quyết; goc tren: 💬 M1 M2 (chat) + ☰ Thêm   (vai "xem" khong thay Chat/Màn hình)

So lieu: /app/api/live cua TUNG may (qua /may/<ma>/app/api/live) = tom tat may (web_cum.tom_tat_may_nay, nho 60 giay)
+ dem bai dang HOM NAY tinh toi phut nay (post_history) + so trinh duyet dang mo + chat dang chay. Trang hoi 20 giay/lan.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import threading
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
e = html.escape
_nho: dict = {}
_khoa = threading.Lock()

CSS = """
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{-webkit-text-size-adjust:100%}
body{margin:0;height:100vh;height:100dvh;display:flex;flex-direction:column;overflow:hidden;
 font:16px/1.45 -apple-system,system-ui,Segoe UI,Roboto,Arial;background:#f2f4f8;color:#0f172a}
.dau{flex:none;display:flex;align-items:center;gap:8px;padding:calc(6px + env(safe-area-inset-top)) 12px 6px 14px;background:#fff;border-bottom:1px solid #e5e7eb}
.dau h1{font-size:18px;margin:0;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dau .phu{font-size:12px;color:#64748b}
main{flex:1;overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;padding:12px 12px 18px}
nav.tab{flex:none;display:flex;background:#fff;border-top:1px solid #e5e7eb;padding-bottom:env(safe-area-inset-bottom)}
nav.tab a{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;gap:1px;padding:7px 0 6px;font-size:10.5px;white-space:nowrap;color:#64748b;text-decoration:none;min-height:50px}
nav.tab a b{font-size:21px;line-height:1.1;font-weight:400}nav.tab a.on{color:#0b6b5c;font-weight:700}nav.tab a:not(.on) b{filter:grayscale(.7);opacity:.75}
nav.tab .so{background:#dc2626;color:#fff;border-radius:9px;font-size:11px;font-weight:700;padding:0 5px;margin-left:3px}
.dm{flex:none;display:flex;align-items:center;justify-content:center;min-height:40px;border-radius:10px;background:#eef2f6;color:#334155;text-decoration:none;font-weight:600;font-size:13.5px;padding:0 11px}.nc{flex:none;display:flex;align-items:center;gap:3px;height:40px;padding:0 3px 0 9px;border-radius:12px;background:#dcebfd;font-size:17px}.nc a{display:flex;align-items:center;justify-content:center;min-width:38px;height:34px;border-radius:9px;color:#1d4ed8;text-decoration:none;font-size:14px;font-weight:700}.nc a.on{background:#2563eb;color:#fff}
.dm{min-width:42px;font-size:19px;padding:0}.dm.on{background:#d9efe9;color:#0b5a4d}
.the{background:#fff;border-radius:14px;padding:14px;margin-bottom:12px;box-shadow:0 1px 2px #0000000d}
.the h2{font-size:15px;margin:0 0 8px;display:flex;align-items:center;gap:6px}
.lon{font-size:30px;font-weight:700;letter-spacing:-.5px}.nho{font-size:13px;color:#64748b}
.luoi{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.o{background:#f8fafc;border-radius:10px;padding:8px}
.o .s{font-size:17px;font-weight:700;white-space:nowrap}.len{color:#16a34a}.xuong{color:#dc2626}
.nhan{display:inline-block;border-radius:8px;padding:1px 8px;font-size:12px;font-weight:600}.n-chay{background:#dbeafe;color:#1e40af}.o .t{font-size:11.5px;color:#64748b}
.den{width:10px;height:10px;border-radius:50%;display:inline-block}.xanh{background:#16a34a}.vang{background:#eab308}.do{background:#dc2626}
.dong{display:block;padding:11px 2px;border-top:1px solid #f1f5f9;color:inherit;text-decoration:none}.dong:first-of-type{border-top:0}
.dong small{color:#64748b}.nut{display:inline-block;margin-top:8px;padding:9px 14px;border-radius:10px;background:#2563eb;color:#fff;text-decoration:none;font-weight:600;font-size:14px;border:0}
.nut.phu{background:#e2e8f0;color:#0f172a}details summary{cursor:pointer;color:#475569;font-size:14px;padding:4px 0}
.nk{color:inherit;text-decoration:underline;text-decoration-color:#94a3b8;text-underline-offset:3px}
.tai{color:#94a3b8;text-align:center;padding:30px 0}
/* 12/12 muot: hieu ung nhe, GPU (transform/opacity), tat khi may bat "giam chuyen dong" */
body.dang-di main{opacity:.45;transition:opacity .2s .25s}
@keyframes len{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes sang{0%{background-position:-200px 0}100%{background-position:200px 0}}
/* 25/12: bo hieu ung the truot len moi lan mo trang (nguoi dung thay kho chiu) */
#noi>.tai:only-child{min-height:75vh}
@media(min-width:900px){
nav.tab{order:-1;border-bottom:1px solid #e2e8f0;padding:6px max(20px,calc((100% - 1180px)/2))}
nav.tab a{flex-direction:row;justify-content:center;gap:8px;font-size:14px;min-height:44px;border-radius:9px}
nav.tab a.on{color:#126455;background:#e4f4ef}nav.tab a:hover{background:#eef4f5}
.dau{padding-inline:max(24px,calc((100% - 1180px)/2))}}
@media(max-width:380px){nav.tab a{font-size:10px}.dau .phu{display:none}}
a.dong,.nut,nav.tab a{transition:transform .12s ease,background-color .2s}
a.dong:active,.nut:active{transform:scale(.97)}nav.tab a:active{transform:scale(.9)}
nav.tab a.on b{animation:nhun .3s ease}@keyframes nhun{40%{transform:scale(1.18)}}
details summary{list-style:none;display:flex;align-items:center;gap:6px}details summary::-webkit-details-marker{display:none}
details summary::before{content:'›';font-size:20px;line-height:1;color:#94a3b8;transition:transform .22s ease;display:inline-block;width:12px}
details[open]>summary::before{transform:rotate(90deg)}
details.mo>:not(summary){animation:len .26s ease both}
.tai{background:linear-gradient(90deg,transparent,#e2e8f0aa,transparent) #f8fafc;background-size:200px 100%;background-repeat:no-repeat;animation:sang 1.2s linear infinite;border-radius:14px}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

TAB = [("app", "🏠", "Hôm nay", "/app", False), ("nick", "👤", "Nick", "/nick", False), ("nc", "🔬", "Nghiên cứu", "/nghien-cuu", False),
       ("quyet", "✅", "Cần quyết", "/can-quyet", False)]   # 25/12: nick + video chung 1 tab; Chat (tung may) + Them = goc tren moi trang


def _may_dau(qua_internet: bool) -> str:
    try:
        import cum
        ds = cum.ds_may(ca_may_nay=True)
        return f"/may/{ds[0]['ma']}" if qua_internet and ds else ""
    except Exception: return ""


def nav(tab: str, admin: bool, qua_internet: bool) -> str:
    may1 = _may_dau(qua_internet)
    o = []
    for k, bt, ten, href, chi_admin in TAB:
        if chi_admin and not admin: continue
        huy = '<span class="so" id="so-quyet" hidden></span>' if k == "quyet" else ""
        o.append(f'<a href="{href.replace("{may1}", may1)}" class="{"on" if k == tab else ""}"><b>{bt}</b><span>{ten}{huy}</span></a>')
    return '<nav class="tab">' + "".join(o) + "</nav>"


DAU_HTML = ('<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<meta name="apple-mobile-web-app-status-bar-style" content="default"><meta name="format-detection" content="telephone=no">')


def nut_chat(tab: str, qua_internet: bool) -> str:
    """Nut vao chat tung may, luon o goc tren (nguoi dung chat rat nhieu). Trang chat: to sang may dang mo."""
    import cum
    toi = cum.may_nay()["ma_may"] if tab == "chat" else ""
    return '<span class="nc" aria-label="Chat với Claude">💬' + "".join(f'<a class="{"on" if m["ma"] == toi else ""}" href="{m["goc"]}/chat">{e(m["ma"])}</a>' for m in json.loads(ds_may_json(qua_internet))) + "</span>"


def khung(tieu_de: str, than: str, tab: str, admin: bool, qua_internet: bool, js: str = "", css_them: str = "",
          dau_phai: str = "", main_attr: str = "", sau_main: str = "") -> bytes:
    """Trang day du theo khung chung. JS duoc san: DS_MAY, ADMIN, soQuyet()."""
    dau = f"const DS_MAY={ds_may_json(qua_internet)};const ADMIN={json.dumps(admin)};"
    dem_quyet = "" if tab in ("app", "quyet") else """
function taiHuyHieuQuyet(){if(document.visibilityState==='visible')soQuyet()}
 taiHuyHieuQuyet();setInterval(taiHuyHieuQuyet,120000);
 document.addEventListener('visibilitychange',taiHuyHieuQuyet);
"""
    return (f'{DAU_HTML}<title>{e(tieu_de)}</title><style>{CSS}{css_them}</style></head><body>'
            f'<div class="dau"><h1>{e(tieu_de)}</h1>{dau_phai}{nut_chat(tab, qua_internet) if admin else ""}<a class="dm{" on" if tab in ("them", "mh") else ""}" href="/them" aria-label="Thêm">☰</a></div><main {main_attr}>{than}</main>{sau_main}{nav(tab, admin, qua_internet)}'
            f'<script>{dau}{JS_CHUNG}{js}{dem_quyet}</script></body></html>').encode("utf-8")


# dem so "can quyet" cho huy hieu tab — chay o moi trang
JS_CHUNG = """
// 12/12 nhanh: hien ngay so lan truoc (luu tren dien thoai) roi cap nhat; may nao qua 9s thi bo qua, khong cho
function layMay(api,fn,ms){const K=m=>'v1|'+m.goc+'|'+api+(api==="chu-de"||api==="thi-nghiem"?"|2":""),xong=DS_MAY.map(()=>0),
 ds=DS_MAY.map(m=>{if(["live","chu-de","thi-nghiem","phat-hien"].includes(api))return null;try{return JSON.parse(localStorage.getItem(K(m))||'null')}catch(e){return null}}),
 goi=()=>{if(DS_MAY.every((m,j)=>ds[j]||xong[j])||(api==="live"&&ds.some(Boolean)&&!document.querySelector("#noi")?._h))try{fn(ds.slice(),xong.slice())}catch(e){console.error(e)}};
 goi();
 return Promise.all(DS_MAY.map((m,i)=>{const ac=new AbortController(),t=setTimeout(()=>ac.abort(),ms||(["chu-de","phat-hien","gemini"].includes(api)?25000:api==="live"?20000:9000));
  return fetch(m.goc+'/app/api/'+api,{cache:'no-store',signal:ac.signal,redirect:'manual'}).then(r=>{if(!r.ok)throw r.status;return r.json()})
  .then(d=>{if(api==="live"&&d?.may?.ma_may!==m.ma)throw Error("Sai máy");ds[i]=d;if(api==="live"||api==="chu-de"||api==="thi-nghiem"||api==="phat-hien")return;try{localStorage.setItem(K(m),JSON.stringify(d))}catch(e){}})
  .catch(x=>{if(x===0||x===401||x===403)Object.keys(localStorage).filter(z=>z.startsWith('v1|')).forEach(z=>localStorage.removeItem(z));ds[i]=null})
  .finally(()=>{clearTimeout(t);xong[i]=1;goi()})})).then(()=>ds)}
const nk=(may,pid)=>`<a class="nk" href="/nick?may=${encodeURIComponent(may)}&id=${Number(pid)}">#${Number(pid)}</a>`;
let dangDemQuyet=null;
function soQuyet(ds){if(!ds){
 if(!dangDemQuyet)dangDemQuyet=layMay('live',soQuyet).finally(()=>dangDemQuyet=null);
 return dangDemQuyet}
 let n=0;ds.forEach(d=>{if(d&&d.cho_duyet)n+=Object.values(d.cho_duyet).filter(v=>v.loai==='quyet').length});
 const b=document.getElementById('so-quyet');if(b){b.hidden=!n;b.textContent=n}}
// 12/12 muot: chi ve lai khi noi dung DOI, giu trang thai mo/gap cua <details data-k>, hieu ung hien chi lan dau (moi=true: hien lai)
function dat(el,h,moi){if(typeof el==='string')el=document.querySelector(el);if(!el||el._h===h)return;
 const mo={};el.querySelectorAll('details[data-k]').forEach(d=>mo[d.dataset.k]=d.open);
 const go=[...el.querySelectorAll('input[id]')].filter(x=>x.value&&x.type!=='checkbox').map(x=>[x.id,x.value,x===document.activeElement]);
 const sy=document.querySelector('main')?.scrollTop;if(moi||!el._h){el.classList.remove('xong');el.classList.add('hien');clearTimeout(el._t);el._t=setTimeout(()=>el.classList.add('xong'),700)}
 el._h=h;window._datLuc=Date.now();el.innerHTML=h;el.querySelectorAll('details[data-k]').forEach(d=>{if(d.dataset.k in mo)d.open=mo[d.dataset.k]});
 go.forEach(([i,v,tro])=>{const x=document.getElementById(i);if(x&&!x.value){x.value=v;if(tro)x.focus({preventScroll:true})}});
 const m=document.querySelector('main');if(m&&sy!=null&&!moi)m.scrollTop=sy}
// mo the (nguoi bam) → noi dung truot vao; mo lai do dat() ve lai thi khong
document.addEventListener('toggle',e=>{const d=e.target;if(d.tagName!=='DETAILS'||!d.open||Date.now()-(window._datLuc||0)<80)return;
 d.classList.remove('mo');void d.offsetWidth;d.classList.add('mo');setTimeout(()=>d.classList.remove('mo'),320)},true);
// bam tab → sang tab do ngay, trang mo dan khi mang cham; quay lai (nut Back) thi tra ve nhu cu
(()=>{const T=[...document.querySelectorAll('nav.tab a')],on=T.find(a=>a.classList.contains('on')),dat=x=>T.forEach(a=>a.classList.toggle('on',a===x));
 document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[href]');if(!a||e.defaultPrevented||e.ctrlKey||e.metaKey||e.button||a.target||a.origin!==location.origin||a.getAttribute('href')[0]==='#')return;
  document.body.classList.add('dang-di');setTimeout(()=>document.body.classList.remove('dang-di'),8000);if(T.includes(a))dat(a)});
 addEventListener('pageshow',()=>{document.body.classList.remove('dang-di');dat(on)});
 // 02/01: tai san 4 tab + nut chat khi vua mo trang va khi nguoi dung cham man hinh; link khac thi tai ngay luc ngon tay cham (truoc khi nhac tay)
 const sw=navigator.serviceWorker,pf=a=>{try{sw.controller&&sw.controller.postMessage({pf:a.href.split('#')[0]})}catch(x){}};let am=0;
 const nong=()=>{if(document.hidden||Date.now()-am<45000||navigator.connection?.saveData)return;am=Date.now();[...T,...document.querySelectorAll('.nc a')].forEach(a=>{if(a!==on&&!a.classList.contains('on'))pf(a)})};
 if(sw){setTimeout(nong,1200);document.addEventListener('pointerdown',e=>{const a=e.target.closest&&e.target.closest('a[href]');if(a&&!a.target&&a.origin===location.origin&&a.getAttribute('href')[0]!=='#')pf(a);nong()},{passive:true})}})();
"""


def ds_may_json(qua_internet: bool) -> str:
    import cum
    toi = cum.may_nay()["ma_may"]
    ds = cum.ds_may(ca_may_nay=True) or [{"ma": toi}]
    if not qua_internet: ds = [x for x in ds if x["ma"] == toi]   # mang noi bo: chi may nay
    return json.dumps([{"ma": x["ma"], "goc": f"/may/{x['ma']}" if qua_internet else ""} for x in ds])


# ---------- du lieu ----------
_tinh_tom_tat = threading.Lock()
CU_TOI_DA = 600   # giay


def live() -> dict:
    # Trang dang mo tu hoi moi 20 giay. Chuan bi so moi truoc khi het han 60 giay.
    # 23/12: so cu duoi 10 phut thi tra NGAY roi tinh lai o nen (truoc: mo app sau luc nghi phai cho 3-9 giay); 20 giay sau trang tu co so moi.
    with _khoa:
        x = _nho.get("tt")
    tuoi = time.time()-x[0] if x else None
    if tuoi is not None and 0 <= tuoi < CU_TOI_DA:
        tt = x[1]
        if tuoi >= 39 and _tinh_tom_tat.acquire(blocking=False):
            try:
                threading.Thread(target=_lam_moi_so, args=(x,), daemon=True).start()
            except RuntimeError:
                _tinh_tom_tat.release()
    else:
        with _tinh_tom_tat:
            tt = _tom_tat()
    return _truc_tiep(tt)


def _lam_moi_so(cu):
    try:
        with _khoa:
            if _nho.get("tt") is not cu:
                return
        _tom_tat(lam_moi=True)
    except (Exception, SystemExit) as loi:
        with _khoa:
            _nho["loi_tom_tat"] = type(loi).__name__
    finally:
        _tinh_tom_tat.release()


def _tom_tat(lam_moi=False):
    with _khoa:
        x = _nho.get("tt")
        tt = x[1] if not lam_moi and x and 0 <= time.time() - x[0] < 60 else None
    if tt is None:
        import web_cum
        tt = web_cum.tom_tat_may_nay()
        tt = dict(tt, **so_tang_truong())
        try:
            import dieu_hanh
            tt["dieu_hanh"] = dieu_hanh.doc()
        except (Exception, SystemExit) as loi:
            tt["loi_so"]["dieu_hanh"] = type(loi).__name__
        try:
            import kiem_cum
            tt["kiem"] = kiem_cum.hien_tai()
            import web_lich   # 22/12: hien ten de doc thay ten task tho
            ten = web_lich.ten_hien()
            for k in ("loi", "thieu", "nhuong"): tt["kiem"][k] = [ten.get(x, x) for x in tt["kiem"].get(k) or []]
        except Exception:
            tt["kiem"] = None
        tt["luc_tinh"] = time.strftime("%H:%M:%S")
        with _khoa:
            _nho.pop("loi_tom_tat", None)
            _nho["tt"] = (time.time(), tt)
            lan_dau = not _nho.get("da_chuan_bi")
            _nho["da_chuan_bi"] = True
        if lan_dau:
            threading.Thread(target=_chuan_bi_chu_de, daemon=True).start()
    return tt


def _truc_tiep(tt):
    import cho_duyet, lua_chon, web_bang
    # Doc rieng so viec nho de khong cho bo nho dem 60 giay.
    def muc(k, v):
        loc = web_bang.an_nhay_cam
        dx = loc(str(v.get("de_xuat", "")))
        return dict(viec=loc(str(v.get("viec", k))), de_xuat=dx, chon=None if v.get("nc") else lua_chon.tach(dx),   # 26/12: moi cach 1 nut
                    tu_ngay=v.get("tu_ngay", ""), loai=cho_duyet.loai(v),
                    **{a: loc(str(v.get(a) or "")) for a in ("han","phu_trach","bang_chung","dieu_kien","buoc_tiep","rui_ro")},
                    giao_luc=v.get("giao_luc"), chat_giao=v.get("chat_giao"),
                    ai_tra_loi=loc(str(v.get("ai_tra_loi") or "")), chat_cu=v.get("chat_cu"), nc=v.get("nc"))
    try: cho_duyet.nha_viec_ket()   # 22/12: viec AI lam do dang → tra ve Can quyet
    except Exception as loi: tt = dict(tt, loi_nha_viec=type(loi).__name__)
    viec = cho_duyet.doc(); ds = {k: muc(k, v) for k, v in viec.items() if isinstance(v, dict)}
    for phu, chinh in cho_duyet.gom(viec).items():   # 25/12: moi van de 1 the — the cu cung chuyen gop vao the chinh
        ds[chinh].setdefault("gop", []).append(ds[phu]["viec"]); ds[phu]["loai"] = "gop"
    tt = dict(tt, cho_duyet=ds)
    ra = dict(tt)
    # Chi lay cac viec giao tren web, gioi han du lieu doc moi lan.
    ra["da_lam"] = []
    try:
        with open(cho_duyet.TEP_XONG, "rb") as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size - 65536))
            for dong in reversed(f.readlines()):
                try:
                    v = json.loads(dong)
                except ValueError:
                    continue
                if not isinstance(v, dict) or not v.get("phien_giao"):
                    continue
                ra["da_lam"].append(dict(luc=v.get("luc", ""), viec=web_bang.an_nhay_cam(str(v.get("viec", "")))[:180],
                                         ket_qua=web_bang.an_nhay_cam(str(v.get("ket_qua", "")))[:300]))
                if len(ra["da_lam"]) == 5:
                    break
    except OSError:
        pass
    try:
        import db_app
        dau = dt.datetime.combine(dt.date.today(), dt.time()).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        c = db_app.ket_noi()
        try:
            d = dict(c.execute("select result, count(*) from post_history where posted_at >= ? group by result", (dau,)).fetchall())
        finally:
            c.close()
        ra["dang_nay"] = {"ok": d.get("success", 0), "loi": d.get("failed", 0)}
    except Exception: ra["dang_nay"] = None
    try:
        import web_man_hinh
        ra["tri_duyet_mo"] = len(web_man_hinh.ds_profile())
    except Exception: ra["tri_duyet_mo"] = None
    try:
        import web_chat
        import web_chat_gemini
        ra["chat_chay"] = len(web_chat._chay) + len(web_chat_gemini._chay)   # 26/12: Gemini tim kenh mat vai phut → web cung phai doi no xong moi khoi dong lai
    except Exception: ra["chat_chay"] = 0
    ra["luc_live"] = time.strftime("%H:%M:%S")
    return ra


def _chuan_bi_chu_de():
    # Chuan bi mot lan khi mo trang chinh. Web_do dung chung bo nho voi trang nghien cuu.
    try:
        import web_do
        web_do.chu_de()
    except Exception as loi:
        with _khoa:
            _nho["loi_chuan_bi"] = type(loi).__name__


def so_tang_truong():
    # Khong de loi mot chi so lam an ca lan quet. Khong gui duong dan/loi DB ra web.
    from contextlib import closing
    ra = {"quet": None, "moc_1k": None, "loi_so": {}}
    try:
        import chat_luong_quet
        ra["quet"] = chat_luong_quet.so()
    except Exception as loi:
        ra["loi_so"]["quet"] = type(loi).__name__
    try:
        import db_app
        from moc_1k import do_moc
        with closing(db_app.ket_noi()) as ket:
            ra["moc_1k"] = do_moc(ket, chi_tiet=True)
    except (Exception, SystemExit) as loi:
        ra["loi_so"]["moc_1k"] = type(loi).__name__
    return ra


# ---------- do (12/12): chuoi chi so theo ngay — script cong_ty.py ghi data/cong_ty/chi_so.jsonl, KHONG ton luot AI ----------
KHOA_DO = ("tong_fl", "tang_fl_1n", "tang_fl_tb_nick", "ok24", "loi24", "nick_doc", "bat_lich", "view_tv", "ty_bop", "dung_yen", "viral_7n", "nick_chet")
KHOA_QUET = ("tong_fl", "tang_fl_1n", "tang_fl_tb_nick", "nick_doc", "dung_yen", "moc100", "moc1k")   # lay tu lan quet follow


def chuoi_do(so_ngay: int = 30) -> list[dict]:
    """1 dong/ngay (dong cuoi moi ngay thang) — {ngay, <KHOA_DO>, moc100, moc1k}."""
    theo = {}
    try:
        with open(os.path.join(DA, "data", "cong_ty", "chi_so.jsonl"), encoding="utf-8") as f:
            for x in f:
                try: d = json.loads(x)
                except ValueError: continue
                if d.get("ngay"): theo[d["ngay"]] = d
    except OSError: return []
    ra = []
    import fl_24h, view_ngay
    vt = view_ngay.doc()
    for ng in sorted(theo)[-so_ngay:]:
        d = theo[ng]; mc = d.get("qua_moc") or {}
        ra.append({"ngay": ng, **{k: d.get(k) for k in KHOA_DO}, "moc100": mc.get("100"), "moc1k": mc.get("1000"),
                   "view_tang": (vt.get(ng) or {}).get("tang")})
        ra[-1]["tang_fl_1n"] = fl_24h.quy(d)   # 31/12: hai lan quet cach 20–28 gio → quy ve 24 gio
        if d.get("du_doc") is False: ra[-1].update(dict.fromkeys(KHOA_QUET))   # 25/12: quet do dang → de trong, khong ve tong gia
    return ra


JS_THONG_BAO = r"""
const tbChu=s=>{document.getElementById('tb-chu').textContent=s},khoaTB=s=>Uint8Array.from(atob((s+'='.repeat((4-s.length%4)%4)).replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
async function batTB(){const n=document.getElementById('tb-nut');
 if(!('PushManager' in window)||!('serviceWorker' in navigator)||!window.Notification)return tbChu('Trình duyệt này chưa nhận được thông báo. Trên iPhone: bấm Chia sẻ, chọn Thêm vào MH chính, rồi mở app từ màn hình chính.');
 n.disabled=true;
 try{if(await Notification.requestPermission()!=='granted')return tbChu('Bạn chưa cho phép thông báo. Vào Cài đặt của điện thoại để bật lại.');
  const k=(await (await fetch('/app/api/thong-bao',{cache:'no-store'})).json()).khoa;if(!k)return tbChu('Máy chủ chưa sẵn sàng, thử lại sau 2 phút.');
  const r=await navigator.serviceWorker.ready;let s=await r.pushManager.getSubscription();
  if(s){const c=s.options.applicationServerKey,m=khoaTB(k);if(!c||new Uint8Array(c).join()!==m.join()){await s.unsubscribe();s=null}}
  s=s||await r.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:khoaTB(k)});
  const j=s.toJSON(),x=await (await fetch('/app/api/thong-bao',{method:'POST',body:new URLSearchParams({endpoint:j.endpoint,p256dh:j.keys.p256dh,auth:j.keys.auth})})).json();
  tbChu(x.ok?'Đã bật. Bạn sẽ nhận một tin thử ngay bây giờ.':x.tb||'Chưa bật được.');if(x.ok)n.textContent='Gửi lại tin thử'
 }catch(e){tbChu('Chưa bật được ('+(e.name||'lỗi')+'). Thử lại sau.')}finally{n.disabled=false}}
"""


# ---------- trang chinh: noi dung o web_nay.py (Hom nay, Nick) va web_may.py (Van hanh) ----------
def trang_hom_nay(admin: bool, qua_internet: bool) -> bytes:
    import web_nay
    return web_nay.trang(admin, qua_internet)


def trang_chi_tiet(admin: bool, qua_internet: bool) -> bytes:
    import web_may
    return web_may.trang(admin, qua_internet)


# ---------- trang Nghien cuu (25/12: 4 muc Ket luan · Lam video · Thu nghiem · Gemini) — so do web_do.py tinh, khong ton luot AI ----------
CSS_MUC = """
.chon{display:grid;gap:4px;margin:0 0 12px}.chon a{font-size:13px;padding:4px 2px}
.chon button,.chon a{font-weight:600;white-space:nowrap}.chon a{display:flex;align-items:center;justify-content:center;min-height:44px;border-radius:10px;background:#e2e8f0;color:#0f172a;text-decoration:none;font-size:14px}.chon a.on{background:#125d55;color:#fff}
.doi-gm{display:flex;gap:4px;padding:3px;border-radius:12px;background:#e6ecf0;margin:0 0 12px}.doi-gm a{flex:1;display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:9px;font-size:14px;font-weight:600;color:#41566d;text-decoration:none}.doi-gm a.on{background:#fff;color:#06584c;box-shadow:0 1px 3px #16363a26}
"""   # thanh 4 muc + 2 nut cua Gemini, trang chat Gemini dung chung
CSS_NC = CSS_MUC + """
.chon{display:flex;gap:6px;margin:0 0 12px;overflow-x:auto;scrollbar-width:none}.chon::-webkit-scrollbar{display:none}.chon button{flex:none;border:0;border-radius:18px;padding:8px 14px;font-size:14px;background:#e2e8f0;color:#0f172a}
.chon button.on{background:#125d55;color:#fff}
.goiy{border:1px solid #d7e7e2;border-radius:14px;padding:14px;margin-top:12px;font-size:14px}
.goiy h2{color:#116556}.goiy small{font-weight:400;color:#64748b}
.goiy .dong{line-height:1.5}.goiy .dong:last-child{padding-bottom:0}
.danh-sach summary{min-height:44px}.danh-sach .dong summary{display:block}
.danh-sach .dong summary:before{margin-right:6px}
main{overflow-wrap:anywhere}main>.chon,main>#noi{max-width:1180px;margin-inline:auto}
.chon{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.chon button{min-height:44px;border-radius:10px;padding:6px;cursor:pointer}
@media(max-width:560px){.chon{gap:4px}.chon button,.chon a{font-size:13px;padding:4px 2px}}
.hg{border-top:1px solid #f1f5f9}h2+.hg,.nho+.hg.dau1{border-top:0}.hg>summary{min-height:54px;padding:6px 0;color:#0f172a;gap:8px}.hg>summary .g{flex:1;min-width:0}.hg .g b{display:block;font-size:15px;font-weight:600;line-height:1.35}.hg .g small{display:block;color:#64748b;font-size:13px;line-height:1.4}
.hg>summary .nhan,.hg>summary .phai{flex:none;white-space:nowrap}.hg .phai{font-size:13px;color:#64748b}.hg-t{padding:0 0 14px 20px}.hang-nut{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;min-height:48px;border:0;border-top:1px solid #f1f5f9;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer;padding:6px 0;text-decoration:none}h2+.hang-nut{border-top:0}.hang-nut u{text-decoration:none;color:#94a3b8;font-size:20px}
.ph,.ky{display:contents}
#noi input,.ss>*{min-width:0}.dong summary{flex-wrap:wrap}.dong summary .thanh{width:100%}
#noi .the{min-width:0}.dong summary{min-height:44px}
@media(min-width:900px){#noi{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 16px;align-items:start}
#noi>.danh-sach,#noi>.nho,#noi>.tai{grid-column:1/-1}.danh-sach .ds-cd{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:22px;align-items:start}}
.bang{width:100%;border-collapse:collapse;font-size:13px}.bang td,.bang th{padding:6px 4px;border-top:1px solid #f1f5f9;text-align:right;white-space:nowrap}
.bang th{font-weight:600;color:#64748b;font-size:11.5px;border-top:0}.bang td:first-child,.bang th:first-child{text-align:left;white-space:normal}
.cuon{overflow-x:auto;margin:0 -6px;padding:0 6px}
.nhan{display:inline-block;border-radius:8px;padding:1px 8px;font-size:12px;font-weight:600}
.n-thang{background:#dcfce7;color:#166534}.n-thua{background:#fee2e2;color:#991b1b}.n-ngang{background:#e2e8f0;color:#334155}
.n-chay{background:#dbeafe;color:#1e40af}.n-som{background:#fef9c3;color:#854d0e}
.ss{display:grid;grid-template-columns:auto 1fr 1fr;gap:2px 10px;font-size:13.5px;margin-top:6px}.ss b{text-align:right}.ss span{color:#64748b}
.thanh{height:6px;border-radius:3px;background:#e2e8f0;margin-top:6px;overflow:hidden}.thanh i{display:block;height:100%;background:#2563eb}
.len{color:#16a34a}.xuong{color:#dc2626}
#noi>.gm{grid-column:1/-1;width:100%;max-width:760px;margin-inline:auto}.gm h3{font-size:14px;margin:14px 0 4px}
.gm form input{display:block;width:100%;box-sizing:border-box;min-height:48px;padding:10px 12px;border:1px solid #94a3b8;border-radius:10px;font-size:16px;margin:8px 0}
.gm form .nut{width:100%;min-height:48px;font-size:16px}#gm_tb:not(:empty){margin-top:10px;font-size:14px;color:#0f172a}
.gm .nut{min-height:44px;cursor:pointer}.gm .nut:disabled{opacity:.55}.gm-k{padding:12px 0;border-top:1px solid #f1f5f9;line-height:1.5}.gm h2+.gm-k,.gm h2+.gm-v{border-top:0}
.gm-k b>a{display:inline-block;min-height:44px;padding:9px 0;overflow-wrap:anywhere;max-width:100%}
.gm-ul{margin:4px 0;padding-left:20px;line-height:1.5}.gm-nut{display:flex;gap:8px}.gm-nut .nut{flex:1}.gm-v{border-top:1px solid #f1f5f9}.gm summary{min-height:48px;line-height:1.6}
"""

from web_chu_de import JS_DAU  # noqa: E402  (25/12: ham chung + so tung chu de, trang rieng)
from web_phat_hien import CSS_PH, JS_PH  # noqa: E402  (25/12: muc Ket luan, ham veKL)
from web_key import CSS_KEY, JS_KEY  # noqa: E402  (25/12: muc Lam video, ham veKey)
from web_kenh_cho import CSS as CSS_CHO, JS as JS_CHO  # noqa: E402  (28/12: the kenh cho chon, ham gmThe)
from web_thi_nghiem import JS_TN  # noqa: E402  (22/12: muc Thu nghiem, ham veTN)
JS_NC = r"""
/* 25/12 toi: 4 muc kl (Ket luan) · lv (Lam video) · tn (Thu nghiem) · gm (Gemini). Link cu key/cd/ph tu chuyen. */
const MUC_CU={key:'lv',cd:'kl',ph:'kl'};
let MUC=new URLSearchParams(location.search).get('muc'),DL={};MUC=MUC_CU[MUC]||MUC;if(!['kl','lv','tn',...(ADMIN?['gm']:[])].includes(MUC))MUC='kl';
const NHAN={thang:['✅ THẮNG','n-thang'],thua:['❌ THUA','n-thua'],trai_chieu:['↕ Trái chiều','n-ngang'],ngang:['Chưa rõ khác biệt','n-ngang'],
 lech_san:['⚖️ Hai nhóm lệch sẵn, chưa kết luận được','n-ngang'],dinh_cheo:['Dính thử nghiệm khác, chưa kết luận được','n-ngang'],
 som_thang:['↗ Nghiêng thắng (chưa đủ ngày)','n-som'],som_thua:['↘ Nghiêng thua (chưa đủ ngày)','n-som'],som_trai_chieu:['↕ Trái chiều (sớm)','n-som'],
 dang_chay:['⏳ Đang chạy','n-chay'],thieu_so:['… Chưa đủ số','n-ngang']};
function chon(m){if(MUC==='lv'&&m!=='lv')document.querySelectorAll('#noi .ky form').forEach(kyLuu);MUC=m;history.replaceState(null,'','?muc='+m);document.querySelectorAll('.chon button').forEach(b=>{b.classList.toggle('on',b.dataset.m===m);b.setAttribute('aria-pressed',b.dataset.m===m)});const o=$('main');if(o)o.scrollTop=0;ve()}
/* tai them so cua muc khac roi ve lai muc dang mo; tra null khi chua co */
let KYD={};
function kyLay(api){const x=KYD[api];if(x)return x.ds;const o=KYD[api]={ds:null};layMay(api,(ds,xong)=>{if(KYD[api]!==o)return;o.ds=ds;o.xong=xong;if(MUC===(api==='kiem-soat'?'lv':'kl')&&$('#noi').dataset.muc===MUC)veLai()},40000);return null}

// 24/12 lam lai muc Gemini: o nhap co dinh (khong bi ve lai luc dang go), viec dang chay tu cap nhat, ket qua gon theo tung chu de
let GMD=null,GMB={},GMH=0,GMX={};   // GMD = so moi nhat tung may, GMB = trang thai nut tung kenh, GMX = viec dang theo doi
const gmChay=x=>x.trang_thai==='cho'||x.trang_thai==='dang_chay',gmKhoa=x=>x.noi_dung+'|'+(x.luc||x.ly_do||'');
function gmViec(ds){const m=new Map();ds.forEach((d,i)=>d&&(d.hang_doi||[]).forEach(x=>{x={...x,may:DS_MAY[i].ma};const k=gmKhoa(x),c=m.get(k),
  diem=y=>(y.trang_thai==='xong'?'2':y.trang_thai==='dang_chay'?'1':'0')+(y.xong_luc||'')+(y.phan_bien?'1':'0')+(y.gpt?.y?'1':'0');if(!c||diem(x)>diem(c))m.set(k,x)}));
 const theo=new Map();[...m.values()].sort((a,b)=>(b.luc||'').localeCompare(a.luc||'')).forEach(x=>{const k=x.noi_dung.trim().toLowerCase();
  if(gmChay(x)){theo.set('c|'+gmKhoa(x),x);return}
  if(!theo.has(k))theo.set(k,x)});   // cung 1 chu de: chi hien lan moi nhat
 return[...theo.values()]}
const gmGio=s=>{const t=new Date(String(s||'').replace(' ','T'));if(isNaN(t))return'';const p=Math.max(0,Math.round((Date.now()-t)/60000));return p<1?'vừa xong':p<60?p+' phút trước':p<1440?Math.floor(p/60)+' giờ trước':Math.floor(p/1440)+' ngày trước'};
const gmLink=k=>`<a href="https://www.youtube.com/${String(k.handle||'').startsWith('@')?e(k.handle)+'/shorts':'channel/'+encodeURIComponent(k.cid)}" target="_blank" rel="noopener">${e(k.handle||k.ten||k.cid)}</a>`;
function gmKenh(k,x,phu){   // k = kenh trong ket qua, x = ban ghi duyet (co nut) neu co
 const t=GMB[k.cid]||{},q=x&&x.quyet;
 return `<div class="gm-k"><b>${gmLink(k)}</b>${k.trung_vi!=null?` <small>~${f(k.trung_vi)} view/video</small>`:''}${k.sub!=null?` <small>· ${f(k.sub)} sub</small>`:''}
 ${phu?`<div class="nho">${e(phu)}</div>`:''}${(x&&x.de_gay)||k.de_gay?`<div class="nho">⚠ Ngách dễ gãy: ${e((x&&x.de_gay)||k.de_gay)}</div>`:''}${(x&&x.nghi_tiktok)||k.nghi_tiktok?`<div class="nho">⚠ TikTok: ${e((x&&x.nghi_tiktok)||k.nghi_tiktok)}</div>`:''}
 ${q?`<span class="nhan ${q==='ok'||q==='dung'?'n-thang':'n-ngang'}">${{ok:'✅ Đã chọn dùng',dung:'✅ Đang có nick dùng',khong:'Không dùng được'}[q]||'Đã bỏ'}</span>${q==='khong'&&x.vuong?` <small>${e(x.vuong)}</small>`:''}`
  :x&&x.dat&&ADMIN?`<div class="gm-nut"><button class="nut" onclick="duyetGm('${x.goc}','${e(x.cid)}','ok')">✅ Dùng</button><button class="nut phu" onclick="duyetGm('${x.goc}','${e(x.cid)}','bo')">✖ Bỏ</button></div>`:''}
 ${t.tb?`<div class="nho" role="status">${e(t.tb)}</div>`:''}</div>`}
// 25/12: bai hoc Gemini rut ra sau khi tu luot YouTube, vi du bam vao xem duoc
function gmHoc(b){if(!b)return'';const s=b.so||{},ds=(t,l)=>(l||[]).length?`<h3>${t}</h3><ul class="gm-ul">${l.map(x=>`<li>${e(x)}</li>`).join('')}</ul>`:'';
 return `<h3>Gemini rút ra</h3><div>${e(b.tom_tat)}</div>${(b.cong_thuc||[]).map(c=>`<div class="gm-k"><b>${e(c.ten)}</b><div class="nho">${e(c.vi_sao)}</div>${(c.vi_du||[]).map(v=>`<div class="nho">▶ <a href="https://www.youtube.com/shorts/${encodeURIComponent(v.id)}" target="_blank" rel="noopener">${e(v.ten)}</a> · ${f(v.view)} view</div>`).join('')}</div>`).join('')}
 ${ds('Ngách nên thử',b.ngach_nen_thu)}${ds('Nên tránh',b.nen_tranh)}<div class="nho">Dựa trên ${f(s.video||0)} video đã lướt, ${f(s.xem||0)} video xem kỹ.</div>`}
// 26/12 vong tu mo rong: may chon cho dao → Gemini tim → Claude phan bien → dem nick dung kenh do co len khong
const PB={thu:['Claude phản biện: đáng thử','n-thang'],bo:['Claude phản biện: không nên theo','n-thua'],chua_ro:['Claude phản biện: chưa đủ bằng chứng','n-ngang']};
const gmClaude=x=>{const p=x.phan_bien;return p&&PB[p.kq]?`<div class="gm-k"><span class="nhan ${PB[p.kq][1]}">${PB[p.kq][0]}</span><div class="nho">${e(p.chu)}</div></div>`:x.thong_ke?'<div class="nho">Claude chưa phản biện lượt này.</div>':''};
function gmPB(x){
 const g=x.gpt,t=x.thong_ke;
 const a=g?.y?`<div class="gm-k"><b>ChatGPT góp ý</b><div>${e(g.y)}</div>${g.tu?`<div class="nho">Gợi ý tìm thêm · ${e(g.tu)}</div>`:''}</div>`:g?.bo?`<div class="nho">Chưa có ý kiến ChatGPT · ${e(g.bo)}</div>`:'';
 const ds=t?[['lệch đề',t.lech],['chưa xem được',t.gemini_loi],['thiếu mẫu trên 1 phút',t.thieu_dai],['chưa đo được độ dài',t.chua_do_dai],['chưa đọc được kênh',t.loi_do],['không qua kiểm nguồn',t.loai_som],['chưa tới lượt',t.chua_xet]]:[];
 if(t?.ly_do_do){
  ds.push(['ít bài',t.it_bai],['ít lượt xem',t.it_view],['khác kiểu tiêu đề',t.loai_tieu_de]);
  const l=t.ly_do_do;
  ds.splice(4,1,['bị giới hạn',l.chan],['quá giờ sau khi thử lại',l.qua_gio],['không có mẫu Shorts',l.rong],['thiếu số xem',l.thieu_view],['sai định dạng',l.dinh_dang],['lỗi đọc khác',l.khac]);
 }
 return (t?`<div class="nho">Đã xét video của ${f(t.da_xet)} kênh${ds.filter(a=>a[1]>0).map(a=>' · '+f(a[1])+' '+a[0]).join('')}</div>`:'')+a+gmClaude(x)
}
let GMLoc='tatca',GMN=12;   // GMN = so kenh dang hien
function gmDoiLoc(k){GMLoc=k;GMN=12;gmVe()}
function gmThem(){GMN+=20;gmVe()}
function gmChoChon(cho,ngach){
 if(!cho.length)return '';
 const dai=cho.filter(x=>x.so?.do?.dai>0),chua=cho.filter(x=>!x.so?.do);
 const ds=GMLoc==='dai'?dai:GMLoc==='chua'?chua:cho;
 const nut=(k,t,n)=>`<button class="nut ${GMLoc===k?'':'phu'}" aria-pressed="${GMLoc===k}" onclick="gmDoiLoc('${k}')">${t} (${n})</button>`;
 return `<div class="the"><h2>Chờ bạn chọn</h2><div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px">${nut('tatca','Tất cả',cho.length)}${nut('dai','Có bài trên 1 phút',dai.length)}${nut('chua','Chưa đo',chua.length)}</div>${gmXepCho(ds).slice(0,GMN).map(x=>x.so?gmThe(x):gmKenh(x,x,ngach(x)+(x.co_watermark?' · ⚠ dính logo':'')+(x.ly_do?'. '+x.ly_do:''))).join('')||'<div class="nho">Chưa có kênh trong nhóm này. Chọn Tất cả để xem các kênh còn lại.</div>'}${ds.length>GMN?`<button class="nut phu" onclick="gmThem()">Xem thêm (còn ${ds.length-GMN} kênh)</button>`:''}</div>`
}
function gmDung(x){let n=0,l=0;(GMD||[]).forEach(d=>{const u=d?.mo_rong?.dung||{};(x.kenh_dat||[]).forEach(k=>{const v=u[String(k.handle||'').toLowerCase()]||u[String(k.cid||'').toLowerCase()];if(v){n+=v[0];l+=v[1]}})});
 return n?`<div class="nho">${f(n)} nick đang dùng kênh từ lần tìm này, ${f(l)} nick lên follow trong 7 ngày.</div>`:''}
function gmMoRong(ds){const k=ds.map(d=>d?.mo_rong?.ke).find(Boolean);if(!k)return '';
 return `<div class="the"><h2>Máy tự mở rộng</h2><div class="nho">Lượt 22:30 kế tiếp · ${{dao_sau:'đào sâu ngách đang lên',chu_de_lon:'mở chủ đề lớn ít làm',ngach_moi:'thử ngách mới được gợi ý'}[k.kieu]||''}</div><div style="margin:4px 0"><b>${e(k.noi_dung)}</b></div><div class="nho">${e(k.vi_sao)}.</div>${ADMIN?`<button class="nut phu" onclick="giaoGm(this,${e(JSON.stringify(k.noi_dung))})">Tìm ngay</button>`:''}</div>`}
// moi kenh Gemini da xem 1 ban ghi (gop cac may), tinh ca nut vua bam
function gmGop(ds){const khs=new Map();ds.forEach((d,i)=>d&&(d.kenh_xem||[]).forEach(x=>{const c=khs.get(x.cid);if(!c||(!c.quyet&&x.quyet)||(!!c.quyet===!!x.quyet&&(x.luc||'')>(c.luc||'')))khs.set(x.cid,{...x,may:DS_MAY[i].ma,goc:DS_MAY[i].goc})}));
 khs.forEach((x,c)=>{if((GMB[c]||{}).q)x.quyet=GMB[c].q});return khs}
const gmCho=x=>x.dat&&!x.quyet&&x.de_bai;
function veGM(ds){
 const st=(ds.find(x=>x&&x.trang_thai)||{}).trang_thai||{},g4=st.gemini4||{},qt=st.yt_quota||{};
 const khs=gmGop(ds);
 const kx=[...khs.values()].sort((a,b)=>(b.luc||'').localeCompare(a.luc||'')),viec=gmViec(ds),chay=viec.filter(gmChay),xong=viec.filter(x=>!gmChay(x));
 const cho=kx.filter(gmCho),tuDung=kx.filter(x=>x.dat&&!x.quyet&&!x.de_bai),quyet=kx.filter(x=>x.quyet),loai=kx.filter(x=>!x.dat&&!x.quyet);
 const ngach=gmNgach;
 const the1=x=>{const dat=x.kenh_dat||[],tk=x.tham_khao||[],kho=x.kho_co||[],lech=x.bo_vi||[],k=gmKhoa(x);
  const con=dat.filter(c=>!(khs.get(c.cid)||{}).quyet).length;
  const kl=dat.length?`<span class="nhan n-thang">${dat.length} kênh dùng được${con&&con<dat.length?', còn '+con+' chưa chọn':''}</span>`
   :x.kieu==='kenh'&&!x.thong_ke?`<span class="nhan n-ngang">đã xem kênh</span>`
   :kho.length?`<span class="nhan n-thang">${kho.length} kênh có sẵn trong kho</span> <small>chưa có kênh mới</small>`
   :`<span class="nhan n-ngang">Chưa có kênh dùng được</span>${tk.length?` <small>${tk.length} kênh để tham khảo</small>`:''}`;
  return `<details class="gm-v" data-k="gmv-${e(k)}"><summary><span><b>${e(x.ten_gon||x.noi_dung)}</b><br>${x.tu_chon?'<small>Máy tự chọn · </small>':''}${kl} <small>· ${gmGio(x.xong_luc||x.luc)}</small></span></summary>
  ${x.tu_chon?`<div class="nho">Máy tự chọn. ${e(x.tu_chon.vi_sao)}.</div>`:''}
  ${x.de_gpt?`<div class="gm-k"><b>ChatGPT đề xuất</b><div>${e(x.de_gpt.vi)}</div><div class="nho">${e((x.de_gpt.tu||[]).join(' · '))}</div></div>`:''}${gmPB(x)}${gmDung(x)}
  ${(x.kenh_mau||[]).map(c=>gmKenh(c,null,'Kênh bạn gửi'+(c.vuong?.length?'. Không dùng thẳng được: '+c.vuong.join('; '):''))).join('')}
  ${dat.map(c=>{const y=khs.get(c.cid);return y&&gmCho(y)&&y.so?gmThe(y):gmKenh(c,y,(c.bang_chung||[])[0])}).join('')}
  ${tk.length?`<h3>Để tham khảo, không đăng được</h3>${tk.map(c=>gmKenh(c,null,c.ly_do)).join('')}`:''}
  ${(x.ngoai_de||[]).length?`<h3>Khác đề nhưng qua bộ lọc nguồn</h3>${x.ngoai_de.map(c=>gmKenh(c,null,c.ly_do)).join('')}`:''}
  ${kho.length?`<h3>Đúng đề, đã có sẵn trong kho, chưa nick nào dùng</h3><div class="nho">${kho.map(gmLink).join(' · ')}</div>`:''}
  ${!dat.length&&!tk.length?`<div class="nho">${e(x.ket_qua||'')}</div>`:''}
  ${gmHoc(x.bai_hoc)}
  ${x.nhan_xet?`<h3>Gemini nhận xét</h3><div class="nho">${e(x.nhan_xet)}</div>`:''}
  <details data-k="gmc-${e(k)}"><summary>Máy đã tìm thế nào</summary><div class="nho">${e(x.ket_qua||'')}${x.tu_khoa?'<br>Từ khóa: '+e(x.tu_khoa.join(' · ')):''}${lech.length?'<br>Lệch đề: '+lech.map(c=>e(c.handle)+' ('+e(c.ly_do)+')').join('; '):''}${(x.loai_som||[]).length?'<br>Loại trước khi xem: '+x.loai_som.map(c=>e(c.handle)+' ('+e(c.ly_do)+')').join('; '):''}</div></details>
  ${ADMIN?`<button class="nut phu" onclick="giaoGm(this,${e(JSON.stringify(x.noi_dung))})">🔄 Tìm lại</button>`:''}</details>`};
 const muc=(k,ten,h)=>h?`<details data-k="gmm-${k}"><summary>${ten}</summary>${h}</details>`:'';
 const bns=[].concat(...ds.map((d,i)=>d?(d.bung_no||[]).map(x=>({...x,may:DS_MAY[i].ma})):[]));
 const nguon=g4.giao_tran?(g4.giao_con?`✅ Gemini sẵn sàng · còn ${f(Math.max(0,g4.giao_tran-g4.giao_da_dung))} lượt hôm nay`:'⏸ Hết lượt Gemini 4 hôm nay, việc giao sẽ dùng bản nhẹ hơn'):(st.loi?'⚠ Chưa đọc được trạng thái Gemini':'');
 return [(chay.length?`<div class="the"><h2>⏳ Đang làm</h2>${chay.map(x=>`<div class="gm-k"><b>${e(x.noi_dung)}</b><div class="nho" role="status">${x.trang_thai==='cho'?(e(x.ket_qua||'')||'Đang chờ tới lượt'):e(x.ket_qua||'Đang chạy')}${x.trang_thai==='dang_chay'&&x.chay_luc?' · bắt đầu '+gmGio(x.chay_luc).replace('vừa xong','vừa rồi'):''}</div>
   ${x.trang_thai==='dang_chay'?`<div class="thanh"><i style="width:${gmPt(x.ket_qua)}%"></i></div>`:''}${ADMIN&&x.trang_thai==='cho'&&x.lan_thu?`<button class="nut phu" onclick="giaoGm(this,${e(JSON.stringify(x.noi_dung))})">🔄 Thử ngay</button>`:''}</div>`).join('')}</div>`:''),
  `<div class="the"><h2>Kết quả gần đây</h2>${xong.slice(0,3).map(the1).join('')+(xong.length>3?`<details class="gm-v" data-k="gm-cu"><summary>Xem ${f(xong.length-3)} lần tìm trước</summary>${xong.slice(3).map(the1).join('')}</details>`:'')||'<div class="nho">Chưa có. Gõ một chủ đề ở trên để bắt đầu.</div>'}</div>`,
  gmChoChon(cho,ngach),gmMoRong(ds),
  `<details class="the" data-k="gmm"><summary>Việc máy tự làm và trạng thái</summary><div class="nho">${nguon}${qt.con!=null?`<br>YouTube: còn ${f(qt.con)}/${f(qt.tran)} lượt tìm hôm nay`:''}${g4.han_tuan!=null?`<br>Tài khoản Pro: còn ${Math.round(g4.han_tuan*100)}% hạn mức tuần`:''}<br>Đã xem video của ${f(st.da_xem||0)} kênh</div>
  ${muc('tu',`Máy tự tìm, Gemini cho qua (${tuDung.length})`,tuDung.map(x=>gmKenh(x,x,ngach(x)+(x.ly_do?'. '+x.ly_do:''))).join(''))}
  ${muc('q',`Kênh đã chọn hoặc bỏ (${quyet.length})`,quyet.map(x=>gmKenh(x,x,ngach(x))).join(''))}
  ${muc('l',`Gemini tự loại (${loai.length})`,loai.map(x=>gmKenh(x,null,x.ly_do)).join(''))}
  ${muc('n',`Video nổ vừa xem (${bns.length})`,bns.map(x=>`<div class="gm-k"><b>${nk(x.may,x.pid)}</b> (${e(x.may)}) · ${f(x.tiktok_view)} view · ${e(vn(x.chu_de))}<div class="nho">3 giây đầu: ${e(x.hook_3s||'')}<br>Vì sao nổ: ${e(x.vi_sao_viral||x.loi||'')}</div></div>`).join(''))}</details>`]}
function gmPt(s){const m=/Bước (\d)\/4(?:.*?(\d+)\/(\d+))?/.exec(s||'');if(!m)return 5;const b=+m[1],p=m[3]>0?m[2]/m[3]:0;return Math.round([0,4,8,25,35][b]+[0,0,17,0,63][b]*p)}
function gmBao(t){const o=$('#gm_tb');if(o)o.textContent=t}
// 30/12: moi khoi 1 o rieng, chi ve lai khoi DOI (truoc: moi 5 giay ve lai ca trang 3.000 the + 140 anh, dien thoai dung ~0,45 giay)
function gmVe(){const o=$('#gm_than');if(MUC!=='gm'||!GMD||!o)return;const H=veGM(GMD);
 if(!o._o){o.innerHTML='';o._o=H.map(()=>o.appendChild(document.createElement('div')))}
 H.forEach((h,i)=>dat(o._o[i],h))}
// sua so dang nho (ca ban luu tren dien thoai) → mo lai muc khong hien kenh vua chon nhu chua chon
function gmLuu(i,d){if(!GMD)GMD=DS_MAY.map(()=>null);GMD[i]=d;try{localStorage.setItem('v1|'+DS_MAY[i].goc+'|gemini',JSON.stringify(d))}catch(x){}}
// thay cac viec dang chay bang ban moi; false = danh sach viec da khac, phai lay ca trang
function gmGon(m,chay){const M=new Map(chay.map(x=>[gmKhoa(x),x])),cu=(m.hang_doi||[]).filter(gmChay);
 if(cu.length!==M.size||!cu.every(x=>M.has(gmKhoa(x))))return false;
 m.hang_doi=m.hang_doi.map(x=>gmChay(x)?M.get(gmKhoa(x)):x);return true}
function gmHoi(ngay){clearTimeout(GMH);if(MUC!=='gm')return;
 const hen=()=>{const c=GMD?gmViec(GMD).filter(gmChay):[];c.forEach(x=>GMX[gmKhoa(x)]=1);if(c.length)GMH=setTimeout(()=>gmHoi(1),c.some(x=>x.trang_thai==='dang_chay')?5000:15000)};
 if(!ngay)return hen();if(document.visibilityState!=='visible')return;   // mo lai man hinh thi hoi tiep
 const ac=new AbortController(),h=setTimeout(()=>ac.abort(),20000);
 // 30/12: viec con chay thi chi xin dung cac viec do (~1 KB thay 280 KB); co viec moi / vua xong moi lay ca trang
 const lay=q=>fetch(DS_MAY[0].goc+'/app/api/gemini'+q,{cache:'no-store',signal:ac.signal}).then(r=>{if(!r.ok)throw r.status;return r.json()});
 return lay('?gon=1').then(d=>{if(!d.chay)return d;const m=GMD&&GMD[0];return m&&gmGon(m,d.chay)?m:lay('')}).then(d=>{if(d===(GMD&&GMD[0]))return gmVe();gmLuu(0,d);
  gmViec(GMD).forEach(x=>{const k=gmKhoa(x);if(GMX[k]&&!gmChay(x)){delete GMX[k];const n=(x.kenh_dat||[]).length;gmBao(`✅ Xong “${x.ten_gon||x.noi_dung}”: ${n?n+' kênh dùng được':'chưa có kênh dùng được'}. Xem ngay bên dưới.`)}});gmVe()})
  .catch(()=>{}).finally(()=>{clearTimeout(h);hen()})}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&MUC==='gm')gmHoi(1)});
// 24/12: bam la hien ket qua NGAY, may luu o nen (truoc phai nhin "Dang luu…"). Luu hong thi kenh hien lai kem ly do.
function duyetGm(goc,cid,quyet){if((GMB[cid]||{}).q)return;GMB[cid]={q:quyet};gmBao(quyet==='ok'?'✅ Đã chọn dùng kênh.':'Đã bỏ kênh.');gmVe();
 const hong=t=>{GMB[cid]={tb:'⚠ '+t};gmBao('⚠ Có kênh chưa lưu được: '+t);gmVe()},ac=new AbortController(),h=setTimeout(()=>ac.abort(),35000);
 fetch(goc+'/app/api/gemini-duyet',{method:'POST',keepalive:true,signal:ac.signal,body:new URLSearchParams({cid,quyet})}).then(r=>r.json()).then(d=>{
  if(!d.ok&&!d.quyet)return hong(d.tb||'Máy chưa lưu được, bấm lại.');
  const q=d.quyet||quyet;GMB[cid]={q};
  GMD.forEach((m,i)=>{if(!m)return;let doi=0;(m.kenh_xem||[]).forEach(x=>{if(x.cid===cid){x.quyet=q;if(d.quyet)x.vuong=d.tb;doi=1}});if(doi)gmLuu(i,m)});
  if(d.quyet)gmBao(d.tb+' Đã đưa ra khỏi mục chờ chọn.');gmVe()}).catch(()=>hong('Mất kết nối. Bấm lại, không bị trùng.')).finally(()=>clearTimeout(h))}
function giaoGm(nut,v){if(nut.disabled)return;nut.disabled=true;gmBao('⏳ Đang giao…');const ac=new AbortController(),h=setTimeout(()=>ac.abort(),30000);
 return fetch(DS_MAY[0].goc+'/app/api/gemini-them-viec',{method:'POST',signal:ac.signal,body:new URLSearchParams({kieu:/^@\S+$/.test(v)?'kenh':'chu_de',noi_dung:v})}).then(r=>r.json()).then(d=>{
  gmBao((d.ok?'✅ ':'⚠ ')+(d.tb||'Chưa giao được, bấm lại.'));if(d.ok){gmHoi(1);const m=document.querySelector('main');if(m)m.scrollTo({top:0,behavior:'smooth'})}return d.ok})
  .catch(()=>{gmBao('⚠ Mất kết nối. Bấm lại, không bị trùng.');return false}).finally(()=>{clearTimeout(h);nut.disabled=false})}
function themGm(ev){ev.preventDefault();const o=$('#gm_in'),v=o.value.trim();if(!v){o.focus();return}
 const p=giaoGm(ev.target.querySelector('button'),v);if(p)p.then(ok=>{if(ok&&o.value.trim()===v){o.value='';o.blur()}})}
const GM_DOI=`<div class="doi-gm"><a class="on">Tìm kênh</a><a href="/nghien-cuu/chat">💬 Chat</a></div>`;
function moGM(){const noi=$('#noi');if($('#gm_than'))return;noi._h=null;noi.dataset.muc='gm';
 noi.innerHTML=`<div class="gm">${ADMIN?GM_DOI:''}${ADMIN?`<form class="the" onsubmit="themGm(event)"><h2>Tìm kênh theo chủ đề</h2><input id="gm_in" maxlength="300" enterkeyhint="search" autocomplete="off" placeholder="Ví dụ: sửa đồ cũ" aria-label="Chủ đề hoặc link kênh"><div class="nho">Gõ chủ đề, dán link kênh YouTube để tìm kênh giống vậy, hoặc gõ “lướt youtube” để Gemini tự đi tìm thứ đang nổi.</div><button class="nut">Tìm kênh</button><div id="gm_tb" class="nho" role="status"></div></form>`:''}<div id="gm_than"><div class="tai">Đang tải…</div></div></div>`}
const VE={kl:d=>'<div class="ph">'+veKL(d)+'</div>',tn:d=>veTN(d)};
function veLai(){if(MUC==='lv')kyVe();else if(DL[MUC])dat('#noi',VE[MUC](DL[MUC]));else ve()}
function ve(){const k=MUC,api={kl:'phat-hien',lv:'key',tn:'thi-nghiem',gm:'gemini'}[k],fn=VE[k];
 if(k==='gm'){moGM();if(GMD)gmVe();
  layMay(api,ds=>{if(!ds.some(Boolean)){if(!GMD)dat('#gm_than','<div class="the">Chưa nhận được dữ liệu từ máy. <button class="nut" onclick="ve()">Thử lại</button></div>');return}
   GMD=ds.map((d,i)=>d||(GMD&&GMD[i])||null);gmVe();gmHoi();gmDoLai(ds)});return}
 clearTimeout(GMH);
 if(k==='lv'){if(DL.lv&&Date.now()-KYS.luc<600000)kyVe();else kyTai();return}   // 31/12: moi the 1 o rieng, xem web_key
 if(DL[k]){$('#noi').dataset.muc=k;dat('#noi',fn(DL[k]),1);return}
 const noi=$('#noi');
 if(noi.dataset.muc!==k){noi.dataset.muc=k;noi._h=null;noi.innerHTML='<div class="tai">Đang tính…</div>'}
 layMay(api,ds=>{if(ds.every(Boolean))DL[k]=ds;if(MUC===k)dat('#noi',ds.some(Boolean)?(ds.every(Boolean)||k!=='tn'?'':'<div class="the danh-sach">Thiếu dữ liệu từ một máy. Chọn lại mục này để thử lại.</div>')+fn(ds):'<div class="the">Chưa nhận được dữ liệu. Chọn lại mục để thử.</div>')})}
document.querySelectorAll('.chon button').forEach(b=>b.onclick=()=>chon(b.dataset.m));chon(MUC);
setInterval(()=>{if(document.visibilityState==='visible'){DL={};KYD={};ve()}},600000);
// 31/12: tab an lau roi mo lai → so cu, lay lai ngay (nhip 10 phut khong chay luc an)
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&MUC==='lv'&&Date.now()-KYS.luc>600000){DL={};KYD={};ve()}});
"""


def kiem_gemini() -> dict:
    """23/12: hoi han muc = goi agy CLI / may kia, mat 4–12 giay → nho 20 phut, het han van tra so cu ngay va hoi lai o nen."""
    import cau_hinh_ai, web_do
    return web_do._nho_tam("gem_kiem", 1200, lambda: cau_hinh_ai.kiem(thu_ket_noi=False))


def _hang_doi_web() -> list[dict]:
    """15 viec giao Gemini moi nhat, moi truoc."""
    hd = []
    try:
        with open(os.path.join(DA, "data", "gemini_yt", "hang_doi.json"), encoding="utf-8") as f:
            hd = (json.load(f) or {}).get("ds") or []
    except (OSError, ValueError):
        pass
    # 21/12: hang_doi.json dung chung 2 may (gop 3 chieu) → trung muc; giu ban moi/day du nhat moi viec
    tot = {}
    for i, x in enumerate(hd):
        k = (x.get("noi_dung"), x.get("luc") or x.get("ly_do"))
        diem = (1 if x.get("ten_gon") else 0, x.get("xong_luc") or "", bool(x.get("phan_bien")), i)
        if k not in tot or diem > tot[k][0]: tot[k] = (diem, x)
    hd = [v[1] for v in sorted(tot.values(), key=lambda v: v[1].get("luc") or "")]
    # 30/12: mat dien giua chung ma web van ghi "Dang lam" ca buoi. Moi buoc deu ghi cap_nhat; im qua 75 phut (gom 30-45 phut tre dong bo) la bi ngat
    cu = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 75 * 60))
    hd = [{**x, "trang_thai": "cho", "ket_qua": "Máy bị ngắt giữa chừng, sẽ tự chạy lại."}
          if x.get("trang_thai") == "dang_chay" and (x.get("cap_nhat") or x.get("chay_luc") or "") < cu else x for x in hd]
    return hd[-15:][::-1]


def gemini_dang_chay() -> dict:
    """30/12: trang hoi lai 5 giay/lan khi co viec chay → chi tra viec dang chay / dang cho."""
    return {"chay": [x for x in _hang_doi_web() if x.get("trang_thai") in ("cho", "dang_chay")]}


def du_lieu_gemini() -> dict:
    import loc_noi_dung, web_kenh_cho
    try:
        import gemini_youtube as gy
        st = gy.trang_thai(kiem_gemini())
    except Exception as loi:
        st = {"loi": str(loi)}
    da_xem = {}
    try:
        with open(os.path.join(DA, "data", "gemini_yt", "da_xem.json"), encoding="utf-8") as f:
            da_xem = json.load(f) or {}
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(DA, "data", "kho_kenh_duyet.json"), encoding="utf-8") as f:
            kd = json.load(f) or {}
        da_duyet_set = set(kd.get("ok") or []) | set((kd.get("bo") or {}).keys())
        ok_set = set(kd.get("ok") or [])
    except (OSError, ValueError):
        da_duyet_set, ok_set = set(), set()
    try:
        import kho_kenh, web_do
        dang_dung = web_do._nho_tam("gem_dang_dung", 120, kho_kenh.kenh_trong_app)
    except Exception:
        dang_dung = set()
    kenh_xem = []
    for i, (cid, v) in enumerate(sorted(da_xem.items(), key=lambda kv: kv[1].get("luc", ""), reverse=True)):
        if i >= 30 and not v.get("cho_chon"):   # 02/01: gui ca kenh DA duyet, neu khong may kia chua dong bo van bao "cho" → web hien lai kenh vua duyet
            continue
        quyet, vuong = (("ok" if cid in ok_set else "bo") if cid in da_duyet_set else None), ""
        if v.get("dat") and quyet is None:
            if v.get("de_bai"): quyet, vuong = _vuong_kenh(cid, v, dang_dung)
            elif "channel/" + cid.lower() in dang_dung or (v.get("handle") or "").lower() in dang_dung: quyet = "dung"
        kenh_xem.append({
            "cid": cid, "handle": v.get("handle"), "dat": v.get("dat"), "diem": v.get("diem"),
            "chu_de_lon": v.get("chu_de_lon"), "ngach_nho": v.get("ngach_nho"),
            "faceless": v.get("faceless"), "co_watermark": v.get("co_watermark"),
            "ly_do": v.get("ly_do_vi") or v.get("ly_do"), "luc": v.get("luc"), "da_duyet": cid in da_duyet_set,
            "gemini4": bool(v.get("gemini4")), "de_bai": v.get("de_bai"),
            "quyet": quyet or None, "vuong": vuong,
            "nghi_tiktok": (v.get("cho_chon") or {}).get("nghi_tiktok") or "",
            "luu_y": "; ".join([*((v.get("cho_chon") or {}).get("vuong_nhe") or []), *(["khác yêu cầu: " + v["khac_de"]] if v.get("khac_de") else [])]),
            "de_gay": (v.get("de_gay") or loc_noi_dung.de_gay(v.get("cho_chon") or {})) if v.get("de_bai") else "",
            **({"so": web_kenh_cho.so_kenh(v)} if v.get("cho_chon") and v.get("dat") and not quyet else {}),
        })
    web_kenh_cho.them_do(kenh_xem)
    bn = []
    try:
        with open(os.path.join(DA, "data", "nghien_cuu", "gemini_bung_no_moi_nhat.json"), encoding="utf-8") as f:
            bn = (json.load(f) or {}).get("ds") or []
    except (OSError, ValueError):
        pass
    import mo_rong
    hd = _hang_doi_web()
    return {"trang_thai": st, "kenh_xem": kenh_xem, "bung_no": bn[:8], "hang_doi": hd, "mo_rong": mo_rong.cho_web(hd)}


_dong_nho = {}      # (tep, cid) → (dau tep, dong)


def _dong_kho(tep, cid: str) -> dict | None:
    """28/12: kenh moi chua co trong tep → phai do het 185 MB, 32 kenh cho chon = 4 giay moi lan mo trang. Tep chua doi thi dung lai."""
    try: st = os.stat(tep)
    except OSError: return None
    dau, cu = (st.st_size, st.st_mtime_ns), _dong_nho.get((str(tep), cid))
    if not cu or cu[0] != dau: cu = _dong_nho[(str(tep), cid)] = (dau, _do_dong_kho(tep, cid))
    return dict(cu[1]) if cu[1] else None


def _do_dong_kho(tep, cid: str) -> dict | None:
    """23/12: dong DAU TIEN cua kenh trong danh_gia.jsonl (130 MB). Doc json tung dong mat 3–8 giay, luc may ban >30 giay
    → web bao loi 502 du da luu. Tim thang chu trong tep (~0,1 giay), chi doc json dong trung."""
    import mmap
    khoa = f'"{cid}"'.encode()
    try:
        with open(tep, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as b:
            i = b.find(khoa)
            while i >= 0:
                dau, cuoi = b.rfind(b"\n", 0, i) + 1, b.find(b"\n", i)
                cuoi = len(b) if cuoi < 0 else cuoi
                k = json.loads(b[dau:cuoi].decode("utf-8-sig"))
                if k.get("cid") == cid: return k
                i = b.find(khoa, cuoi)
    except (FileNotFoundError, ValueError):   # chua co tep / tep rong
        pass
    return None


def _vuong_kenh(cid: str, v: dict, dang_dung: set) -> tuple[str, str]:
    """24/12: vi sao kenh Gemini de xuat KHONG chon duoc nua. ("", "") = chon duoc. Dung chung cho luc hien va luc bam,
    de web khong moi chon kenh ma bam vao chac chan bi tu choi."""
    import gemini_youtube as gy
    import tim_99_link as m
    dg, mau = v.get("cho_chon") or {}, v.get("videos") or []
    if "channel/" + cid.lower() in dang_dung or (dg.get("handle") or v.get("handle") or "").lower() in dang_dung:
        return "dung", "Kênh này đang có nick dùng rồi."
    if (dg.get("cid") != cid or not dg.get("dat") or len({x.get("url") for x in mau if x.get("url")}) < 2 or gy._kiem_de_bai(mau)
            or any(gy.gemini4_loai(x) for x in mau)):
        return "khong", "Chưa đủ bằng chứng để dùng kênh này."
    cu = _dong_kho(m.t.DANH_GIA, cid)
    if cu and not cu.get("dat"):
        return "khong", "Kênh bị loại khi kiểm tra kho."
    import kiem_tich_xanh as kx, web_do      # 25/12: soat TikTok theo ten truoc khi moi chon
    if web_do._nho_tam("gem_tiktok_bo", 120, lambda: {c for c, x in kx.ket_qua().items() if x.get("ket_luan") == "bo"}) & {cid}:
        return "khong", "Kênh này đã có TikTok chính chủ."
    return "", ""


_khoa_duyet = threading.Lock()


def gemini_duyet(cid: str, quyet: str, ai: str = "") -> dict:
    if not cid or quyet not in ("ok", "bo"):
        return {"ok": False, "tb": "Tham số không hợp lệ."}
    with _khoa_duyet:   # 24/12: bam nhanh 2 kenh lien nhau → 2 luong cung doc-ghi 1 tep, mat 1 lua chon
        return _gemini_duyet(cid, quyet, ai)


def _gemini_duyet(cid: str, quyet: str, ai: str) -> dict:
    import khoa_viec
    for lan in range(9):   # viec khac thuong chi giu vai giay → tu cho, khong bat nguoi dung bam lai
        if khoa_viec.giu("web_gemini", "duyet kenh web", file=["data/kho_kenh_duyet.json", "data/tim_link_99/danh_gia.jsonl"], gio=0.2): break
        if lan == 8: return {"ok": False, "tb": "Máy đang bận sửa kho kênh, vài phút nữa bấm lại."}
        time.sleep(1)
    try:
        p = os.path.join(DA, "data", "kho_kenh_duyet.json")
        try:
            with open(p, encoding="utf-8") as f: d = json.load(f) or {}
        except (OSError, ValueError):
            d = {}
        ok_ds = [x for x in (d.get("ok") or []) if x != cid]
        bo_ds = dict(d.get("bo") or {})
        if quyet == "ok":
            import gemini_youtube as gy
            v = gy._doc_json(gy.DA_XEM, {}).get(cid) or {}
            if v.get("dat") is not True or cid in bo_ds:
                return {"ok": False, "tb": "Kênh không còn trong danh sách đề xuất."}
            if v.get("de_bai"):
                import tim_99_link as m
                import kho_kenh
                import web_do   # nho 2 phut: khong doi may kia tra loi moi lan bam. Luc gan that kho_kenh.kho() van kiem lai
                ma_loi, tb = _vuong_kenh(cid, v, web_do._nho_tam("gem_dang_dung", 120, kho_kenh.kenh_trong_app))
                if ma_loi:   # khong con dung duoc → bao ly do, web bo khoi muc cho chon
                    return {"ok": False, "tb": tb, "quyet": ma_loi}
                dg, cu = v["cho_chon"], _dong_kho(m.t.DANH_GIA, cid)
                if not cu:
                    with open(m.t.DANH_GIA, "a", encoding="utf-8") as f:   # nguoi_chon: kho_kenh khong chan vi the thao / phim / tre em
                        f.write(json.dumps({**dg, "nguoi_chon": True}, ensure_ascii=False) + "\n")
            bo_ds.pop(cid, None)
            ok_ds.append(cid)
        else:
            bo_ds[cid] = f"Duyệt bỏ trên web ({ai})"
        d["ok"] = sorted(set(ok_ds))
        d["bo"] = bo_ds
        tam = p + ".tmp"
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tam, p)
        return {"ok": True, "tb": f"Đã {'giữ' if quyet == 'ok' else 'bỏ'} {cid}"}
    finally:
        khoa_viec.tha("web_gemini")


def gemini_them_viec(kieu: str, noi_dung: str, ai: str = "") -> dict:
    nd = (noi_dung or "").strip()[:300]
    if not nd:
        return {"ok": False, "tb": "Nội dung trống."}
    import gemini_youtube as gy
    p = os.path.join(DA, "data", "gemini_yt", "hang_doi.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    try:
        with gy.khoa_hang_doi():
            hd = gy._doc_json(p, {"ds": []}) or {"ds": []}
            ds = hd.setdefault("ds", [])
            # 24/12: bam 2 lan / giao lai cau dang cho → khong tao viec trung
            cu = next((x for x in ds if x.get("trang_thai") in ("cho", "dang_chay")
                       and (x.get("noi_dung") or "").strip().lower() == nd.lower()), None)
            if not cu:
                ds.append({"kieu": "kenh" if kieu == "kenh" or nd.startswith("@") else "chu_de", "noi_dung": nd, "trang_thai": "cho",
                           "nguoi_giao": ai, "luc": time.strftime("%Y-%m-%d %H:%M:%S")})
                gy._ghi_json(p, hd)
    except OSError:
        return {"ok": False, "tb": "Máy đang bận ghi danh sách, bấm lại giúp."}
    if gy.hang_doi_ban():   # tien trinh dang chay tu lay viec moi sau viec hien tai
        return {"ok": True, "tb": "Việc này đang có trong danh sách rồi." if cu else "Đã nhận. Máy làm ngay sau việc đang chạy."}
    # 21/12: chay ngay (truoc chi chay luc dem ~22:30 → nguoi dung giao xong khong thay gi). Co khoa chong chay trung.
    try:
        gy.chay_hang_doi_nen()
    except OSError:
        return {"ok": True, "tb": "Đã nhận nhưng chưa chạy ngay được, máy sẽ làm tối nay."}
    return {"ok": True, "tb": "Đã nhận, đang chạy. Gemini tự lướt YouTube nên mất khoảng 10–35 phút, trang tự cập nhật."}


def ten_js() -> str:
    """Bang ten chu de / ngach co dau cho JS: vn("cau ca") → "câu cá"."""
    import chu_de_lon
    return ("const TEN_VN=" + json.dumps(chu_de_lon.bang_ten(), ensure_ascii=False).replace("</", "<\\/")
            + ",vn=s=>TEN_VN[s]||(/ › /.test(s||'')?s.split(' › ').map(x=>TEN_VN[x]||x).join(' › '):s||''),"
            "vnCau=s=>String(s||'').replace(/ = (.+?):(?= \\d+ nick| ≥)/,(m,t)=>': '+vn(t)+',').replace(/ — đủ$/,'').replace(/ fl\\/nick\\/ngày/g,' follow/nick/ngày');\n")


def trang_nghien_cuu(admin: bool, qua_internet: bool) -> bytes:
    than = thanh_muc(admin) + '<div id="noi"><div class="tai">Đang tải…</div></div>'
    return khung("Nghiên cứu", than, "nc", admin, qua_internet, js=ten_js() + JS_DAU + JS_TN + JS_PH + JS_KEY + JS_CHO + JS_NC, css_them=CSS_NC + CSS_PH + CSS_KEY + CSS_CHO)


def thanh_muc(admin: bool, dang: str = "") -> str:
    """4 muc cua tab Nghien cuu. dang = trang rieng (chat Gemini): nut thanh link."""
    ds = [("kl", "Kết luận"), ("lv", "Làm video"), ("tn", "Thử nghiệm")] + ([("gm", "Gemini")] if admin else [])
    nut = (f'<a class="{"on" if m == dang else ""}" href="/nghien-cuu?muc={m}">{t}</a>' if dang else f'<button data-m="{m}">{t}</button>' for m, t in ds)
    return f'<div class="chon" style="grid-template-columns:repeat({len(ds)},1fr)">' + "".join(nut) + "</div>"


# ---------- trang Lenh nhanh (12/12, admin) ----------
JS_LENH = r"""
const $=s=>document.querySelector(s),e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function chay(goc,ma,ten,kieu){if(kieu==='nen'&&!confirm('Chạy "'+ten+'" trên máy '+goc.split('/').pop()+'?'))return;
 const o=$('#ra');o.hidden=false;o.textContent='⏳ Đang chạy '+ten+'…';o.scrollIntoView({behavior:'smooth'});
 fetch(goc+'/app/api/lenh',{method:'POST',body:new URLSearchParams({ma})}).then(r=>r.json()).then(d=>{o.textContent=(d.ok?'✅ ':'⚠️ ')+ten+'\n\n'+d.ra}).catch(x=>o.textContent='Lỗi: '+x)}
"""


def trang_lenh(qua_internet: bool) -> bytes:
    import web_lenh
    ds = json.loads(ds_may_json(qua_internet)); nhom = {}
    for x in web_lenh.ds_lenh(): nhom.setdefault(x["nhom"], []).append(x)
    than = []
    for n, xs in nhom.items():
        hang = []
        for x in xs:
            nut = "".join(f'<button class="nut{" phu" if x["kieu"] == "doc" else ""}" style="margin:6px 6px 0 0" onclick="chay(\'{m["goc"]}\',\'{x["ma"]}\',\'{e(x["ten"])}\',\'{x["kieu"]}\')">{e(m["ma"])}</button>' for m in ds)
            hang.append(f'<div class="dong"><b>{e(x["ten"])}</b><br><small>{e(x["mo_ta"])}</small><br>{nut}</div>')
        than.append(f'<div class="the"><h2>{e(n)}</h2>{"".join(hang)}</div>')
    than.append('<pre id="ra" hidden style="white-space:pre-wrap;background:#0f172a;color:#e2e8f0;border-radius:12px;padding:12px;font-size:12px;max-height:60vh;overflow:auto"></pre>')
    than.append('<div class="nho">Chỉ admin thấy trang này. Không có lệnh xoá, đổi kênh hàng loạt, tắt/bật lịch hàng loạt hay đụng acc đã bán — việc đó vẫn qua Cần quyết / Chat.</div>')
    return khung("Lệnh nhanh", "".join(than), "them", True, qua_internet, js=JS_LENH)


# ---------- trang Can quyet ----------
JS_QUYET = r"""
const $=s=>document.querySelector(s),e=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let dot=0;
let dangQuyet=0;
// 25/12: ban nang cap may tu soan ban dem — xem anh truoc/sau roi Ap dung | Bo, ap roi van quay lai duoc
let NC={};const anhNC=(g,ma,t)=>`<a href="${g}/app/api/nang-cap-anh?ma=${ma}&ten=${t}" target="_blank" rel="noopener"><img loading="lazy" alt="Màn hình ${t==='sau'?'sau':'trước'} khi đổi" src="${g}/app/api/nang-cap-anh?ma=${ma}&ten=${t}"></a>`;
function taiNC(){if(!ADMIN)return;Promise.all(DS_MAY.map(m=>fetch(m.goc+'/app/api/nang-cap',{cache:'no-store',redirect:'manual'}).then(r=>r.ok?r.json():null).then(d=>{if(d)NC[m.ma]=d}).catch(()=>{}))).then(()=>tai())}
const theNC=x=>{const cho=ADMIN&&!NC[x.m.ma],n=NC[x.m.ma]?.cho?.[x.nc]||(cho?{ten:x.viec.replace('Bản nâng cấp mới: ',''),vi_sao:x.de_xuat}:{}),o=(t,k)=>`<div><b>${t}</b><p>${cho?'Đang mở…':e(n[k])}</p>${cho?'<i class="cho"></i>':n.anh?anhNC(x.m.goc,x.nc,k):''}</div>`;
 return `<div class="the"><div class="nho">🌙 Máy tự soạn đêm ${e(x.nc.slice(0,2)+'/'+x.nc.slice(2,4))}, chưa áp dụng</div><div style="margin:4px 0 6px"><b>${e(n.ten||x.viec)}</b></div><div class="nho">Vì sao: ${e(n.vi_sao||x.de_xuat)}</div>${n.do_lai?`<div class="nho">Đo lại · ${e(n.do_lai)}</div>`:''}${n.ten?`<div class="nc2">${o('Trước','truoc')}${o('Sau','sau')}</div>${n.rui_ro?`<div class="nho">Cần để ý: ${e(n.rui_ro)}</div>`:''}`:''}
 ${n.tac_gia==='ChatGPT'?`<p><b>ChatGPT soạn · Claude phản biện</b><br>${e(n.phan_bien||'Chưa có kết luận')}</p>`:n.gpt?.y?`<p><b>ChatGPT góp ý</b><br>${e(n.gpt.y)}</p>`:n.gpt?.bo?`<p>Chưa có ý kiến ChatGPT · ${e(n.gpt.bo)}</p>`:''}
 ${n.thu_nghiem?`<p><b>Claude đã thử</b><br>${e(n.thu_nghiem)}</p>`:''}
 ${ADMIN?`<div id="q-${e(x.m.ma)}-${e(x.k)}"><button class="nut" onclick="quyet('${x.m.goc}','${x.m.ma}','${x.k}','dong_y',1)">✅ Áp dụng</button> <button class="nut phu" onclick="quyet('${x.m.goc}','${x.m.ma}','${x.k}','khong',1)">✖ Bỏ</button> <a class="nut phu" href="${x.m.goc}/chat?nhap=${encodeURIComponent('Về bản nâng cấp đêm "'+(n.ten||x.viec)+'" (mã '+x.nc+'): ')}">💬 Bàn</a></div>`:''}</div>`};
const quaNC=()=>{const l=DS_MAY.flatMap(m=>(NC[m.ma]?.qua||[]).map(v=>({...v,m})));return l.length?`<details class="the" data-k="ncqua"><summary>Bản nâng cấp trước (${l.length})</summary>${l.map(v=>`<div class="dong"><small>${e(v.luc)} · ${e(v.tt_chu)}</small><br><b>${e(v.ten||'Chưa đặt tên')}</b>${v.ly_do?`<div class="nho">${e(v.ly_do)}</div>`:''}${v.tt==='ap'?` <button class="nut phu" onclick="luiNC(this,'${v.m.goc}','${v.ma}')">↩️ Quay lại bản cũ</button>`:''}</div>`).join('')}</details>`:''};
function luiNC(b,goc,ma){if(!confirm('Quay lại như trước khi áp bản này?'))return;b.disabled=true;b.textContent='Đang gửi…';
 fetch(goc+'/app/api/nang-cap-lui',{method:'POST',body:new URLSearchParams({ma})}).then(r=>r.json()).then(d=>b.outerHTML='<span class="nho">'+e(d.tb)+'</span>').catch(()=>{b.disabled=false;b.textContent='Chưa gửi được, bấm lại'})}
// 26/12: de xuat co nhieu cach / nhieu viec → moi cach 1 nut, moi viec 1 o danh dau (truoc chi 1 nut Dong y, may khong biet chon cach nao)
const LC={};
function nutChon(x){const id=x.m.ma+'-'+x.k,c=x.chon,goi=`'${x.m.goc}','${x.m.ma}','${x.k}'`;
 if(LC[id]?.dx!==x.de_xuat)LC[id]={dx:x.de_xuat,ds:c.ds,bo:new Set()};   // the doi noi dung → danh dau lai tu dau
 return c.nhieu?`<div class="nho lc">Bỏ dấu việc bạn không muốn làm:</div>${c.ds.map((t,i)=>`<label class="lc-o"><input type="checkbox" ${LC[id].bo.has(i)?'':'checked'} onchange="danhDau('${id}',${i},this)"><span>${e(t)}</span></label>`).join('')}<button class="nut" id="lc-${e(id)}" ${LC[id].bo.size===c.ds.length?'disabled':''} onclick="chonViec(${goi})">${chuNut(id)}</button> `
 :`<div class="nho lc">Bấm cách bạn chọn:</div>${c.ds.map((t,i)=>`<button class="nut lc-n" onclick="chonCach(${goi},${i})"><span>${e(t)}</span><b>›</b></button>`).join('')}`}
const chuNut=id=>{const n=LC[id].ds.length,k=n-LC[id].bo.size;return k===n?`✅ Làm cả ${n} việc`:k?`✅ Chỉ làm ${k} việc đã đánh dấu`:'Chưa đánh dấu việc nào'};
function danhDau(id,i,o){o.checked?LC[id].bo.delete(i):LC[id].bo.add(i);o.toggleAttribute('checked',o.checked);const b=document.getElementById('lc-'+id);b.innerHTML=chuNut(id);b.disabled=LC[id].bo.size===LC[id].ds.length}
function chonCach(goc,may,ma,i){const t=LC[may+'-'+ma].ds[i];quyet(goc,may,ma,'dong_y',0,{hoi:'Chọn cách này?\n\n'+t,ghi:'CHỈ CHỌN cách này: "'+t+'". KHÔNG làm các cách còn lại'})}
function chonViec(goc,may,ma){const {ds,bo}=LC[may+'-'+ma],so=co=>ds.map((_,i)=>i).filter(i=>bo.has(i)!==co).map(i=>'('+(i+1)+')').join(', ');if(bo.size===ds.length)return;
 quyet(goc,may,ma,'dong_y',0,{hoi:(bo.size?'Chỉ làm':'Làm cả '+ds.length+' việc')+':\n\n'+ds.filter((_,i)=>!bo.has(i)).map(t=>'• '+t).join('\n'),ghi:bo.size?'CHỈ làm việc số '+so(true)+' trong đề xuất. KHÔNG làm việc số '+so(false):'Làm cả '+ds.length+' việc'})}
// 31/12: tu_ngay thuong la ngay mo the, nhung co noi ghi lai ngay moi (doi_kenh_het_video.bao_chi_dinh) → chi goi la moc, khong phai ngay do so. Theo ngay Viet Nam; moc thieu, sai dang, tuong lai → khong ro; may khong cho biet hom nay → van hien moc, khong doan so ngay
const homNayVN=()=>{try{return new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date())}catch(x){return ''}};
const nhanMoc=s=>{const so=z=>{const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(z);if(!m)return null;const t=Date.UTC(+m[1],m[2]-1,+m[3]);return new Date(t).toISOString().slice(0,10)===z?t:null},t=typeof s==='string'?so(s):null,h=so(homNayVN());
 if(t===null||h!==null&&t>h)return '<b>Không rõ mốc ngày</b> · Kiểm tra thời điểm đo trước khi quyết định.';
 const ngay=h===null?null:(h-t)/864e5,nhan=ngay===null?'chưa rõ số ngày':ngay===0?'hôm nay':ngay===1?'hôm qua':ngay+' ngày trước';
 return `<b>${s.slice(8)}/${s.slice(5,7)}/${s.slice(0,4)} · ${nhan}</b>`+(ngay===0?'':' · Kiểm tra thời điểm đo trước khi quyết định.')};
function tai(){if(dangQuyet)return;const so=++dot;layMay('live',(ds,xong)=>{
 if(so!==dot)return;
 // Cho du phan hoi (hoac het han) de nut quyet khong nhay khi may con lai tra loi.
 if(xong.some(x=>!x))return;
 const q=[],t=[];ds.forEach((d,i)=>{if(!d)return;Object.entries(d.cho_duyet||{}).forEach(([k,v])=>v.loai!=='gop'&&(v.loai==='quyet'?q:t).push({k,...v,m:DS_MAY[i]}))});
 q.sort((a,b)=>(a.han||'9999').localeCompare(b.han||'9999')||String(a.tu_ngay).localeCompare(String(b.tu_ngay)));
 const canCu=x=>`<div class="nho">${e(x.phu_trach||'Chưa giao')} · ${x.han?'Hạn '+e(x.han):'Chưa hẹn ngày'}</div>
 <details data-k="bc-${e(x.m.ma)}-${e(x.k)}"><summary>Căn cứ và rủi ro</summary>${[['Bằng chứng',x.bang_chung],['Rủi ro',x.rui_ro],['Điều kiện đạt',x.dieu_kien],['Tiếp theo',x.buoc_tiep]].map(([t,v])=>`<p class="nho">${t} · ${e(v||'Chưa ghi')}</p>`).join('')}</details>`;
 const the=x=>x.nc?theNC(x):`<div class="the"><div style="font-size:15px;line-height:1.45;color:#1e293b">${x.m.ma} · ${nhanMoc(x.tu_ngay)}</div><div style="margin:4px 0 6px"><b>${e(x.viec)}</b></div>${ADMIN&&x.chon?[x.chon.dau,x.chon.cuoi].filter(Boolean).map(t=>`<div class="nho">${e(t)}</div>`).join(''):`<div class="nho">Đề xuất: ${e(x.de_xuat)}</div>`}`+
  (ADMIN?canCu(x):'')+
  (x.gop?`<details data-k="gop-${e(x.k)}"><summary class="nho">Cùng chuyện này, đã gộp ${x.gop.length} thẻ</summary>${x.gop.map(g=>`<div class="nho">${e(g)}</div>`).join('')}</details>`:'')+
  (x.ai_tra_loi?`<div class="nho" style="background:#fff6e2;color:#754100;border-radius:10px;padding:8px 10px;margin-top:6px"><b>Bạn đã đồng ý nhưng AI chưa làm xong:</b> ${e(x.ai_tra_loi)}${ADMIN&&x.chat_cu?` <a href="${x.m.goc}/chat?c=${encodeURIComponent(x.chat_cu)}">Trả lời AI</a>`:''}</div>`:'')+
  (ADMIN?`<div id="q-${e(x.m.ma)}-${e(x.k)}">${x.chon?nutChon(x):`<button class="nut" onclick="quyet('${x.m.goc}','${x.m.ma}','${x.k}','dong_y')">✅ Đồng ý</button> `}<button class="nut phu" onclick="quyet('${x.m.goc}','${x.m.ma}','${x.k}','khong')">✖ Không${x.chon&&!x.chon.nhieu?' làm':''}</button>
   <a class="nut phu" href="${x.m.goc}/chat?nhap=${encodeURIComponent('Về việc chờ quyết "'+x.k+'" ('+x.viec+'): ')}">💬 Bàn</a></div>`:'')+`</div>`;
 const tuoi=x=>{const n=(Date.parse(homNayVN())-Date.parse(x.tu_ngay))/864e5;return n>=3?` · <b class="xuong">đã ${n} ngày</b>`:''};t.sort((a,b)=>String(a.tu_ngay||'').localeCompare(String(b.tu_ngay||'')));
 const xongGan=ds.flatMap((d,i)=>(d?.da_lam||[]).map(v=>({...v,may:DS_MAY[i].ma}))).sort((a,b)=>b.luc.localeCompare(a.luc)).slice(0,5);
 const thieu=ds.map((d,i)=>d?'':DS_MAY[i].ma+(xong[i]?' chưa kết nối':' đang tải')).filter(Boolean);
 dat('#noi',(thieu.length?'<div class="the">'+thieu.join(' · ')+'</div>':'')+(q.length?q.map(the).join(''):thieu.length?'':'<div class="the">✅ Không có việc nào cần bạn quyết.<div class="nho">Kênh Gemini tìm được và thử nghiệm chờ bạn chọn nằm ở <a href="/nghien-cuu">Nghiên cứu</a>.</div></div>')+
  (t.length?`<details class="the" data-k="td"><summary>Đang làm và theo dõi (${t.length})</summary>${t.map(x=>`<div class="dong"><b>${e(x.viec)}</b><br><small>${x.m.ma}${tuoi(x)} · ${x.giao_luc?'Chờ kết quả từ '+e(x.giao_luc.replace('T',' ')):e(x.de_xuat)}</small>${ADMIN&&x.chat_giao?` <a href="${x.m.goc}/chat?c=${encodeURIComponent(x.chat_giao)}">Xem tiến độ</a>`:''}</div>`).join('')}</details>`:'')+
 quaNC()+(xongGan.length?`<details class="the" data-k="ketqua"><summary>Kết quả gần đây</summary>${xongGan.map(x=>`<div class="dong"><small>${e(x.may)} · ${e(x.luc)}</small><br><b>${e(x.viec)}</b><div>${e(x.ket_qua)}</div></div>`).join('')}</details>`:''));
 const b=document.getElementById('so-quyet');if(b){b.hidden=!q.length;b.textContent=q.length}})}
function quyet(goc,may,ma,y,nc,san){const ghi=san?(confirm(san.hoi)?san.ghi:null):nc?(y==='dong_y'?(confirm('Áp dụng bản này cho cả hai máy? Không thích thì quay lại được.')?'':null):prompt('Bỏ bản này. Ghi lý do để máy rút kinh nghiệm (để trống cũng được)','')):y==='dong_y'?prompt('Đồng ý — Claude sẽ làm theo đề xuất. Ghi thêm gì không? (để trống cũng được)',''):'';if(ghi===null)return;
 if(!nc&&y==='khong'&&!confirm('Không làm việc này?'))return;
 const o=document.getElementById('q-'+may+'-'+ma);if(!o)return;
 ++dot;++dangQuyet;o.querySelector('[role=status]')?.remove();
 const nut=o.innerHTML;o.innerHTML='<span class="nho">⏳ Đang ghi…</span>';
 const baoLoi=tb=>{o.innerHTML=nut+'<div class="nho" role="status">⚠️ '+e(tb)+'</div>'};
 const ac=new AbortController(),han=setTimeout(()=>ac.abort(),35000);
 fetch(goc+'/app/api/quyet',{method:'POST',body:new URLSearchParams({ma,y,ghi:ghi||''}),signal:ac.signal}).then(r=>r.json()).then(d=>{
  if(!d.ok){baoLoi(d.tb||'Chưa ghi được lựa chọn.');return}
  o.innerHTML='<span class="nho">✅ '+e(d.tb)+'</span>'+(d.chat?` <a class="nut phu" href="${goc}/chat?c=${d.chat}">Xem Claude làm</a>`:'')
 }).catch(()=>baoLoi('Chưa xác nhận được. Đang kiểm tra lại…')).finally(()=>{clearTimeout(han);--dangQuyet;setTimeout(nc?taiNC:tai,1800)})}
function taiKhiMo(){if(document.visibilityState==='visible')tai()}
tai();taiNC();setInterval(taiKhiMo,30000);document.addEventListener('visibilitychange',taiKhiMo);
"""


def trang_can_quyet(admin: bool, qua_internet: bool) -> bytes:
    import web_cong_viec as cv
    return khung("Cần quyết", (cv.HTML if admin else "") + '<div id="noi"><div class="tai">Đang tải…</div></div>', "quyet", admin, qua_internet, js=JS_QUYET+(cv.JS if admin else ""), css_them=cv.CSS+"#noi{max-width:1180px;margin-inline:auto}.the .nut:not(.lc-n){display:inline-flex;align-items:center;justify-content:center;min-height:44px;cursor:pointer}.the .nut:disabled{cursor:default}.the .nho{line-height:1.55}.the summary{min-height:44px;padding:10px 0}.the{overflow-wrap:anywhere}.lc{margin-top:8px}.lc-n{display:flex;width:100%;align-items:center;justify-content:space-between;gap:10px;text-align:left;font:inherit;font-size:15px;font-weight:600;line-height:1.35;padding:12px 14px;min-height:48px;background:#e8f0fe;color:#1e3a8a}.lc-n b{font-size:20px}.lc-o{display:flex;gap:10px;align-items:flex-start;padding:10px 0;min-height:44px;font-size:15px;line-height:1.35;border-bottom:1px solid #f1f5f9}.lc-o input{flex:none;width:22px;height:22px;margin:0;accent-color:#2563eb}.nut:disabled{opacity:.5}.nc2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0}.nc2 p{margin:2px 0 6px;font-size:14px;line-height:1.4;min-height:40px}.nc2 .cho{display:block;height:340px}.nc2 img{width:100%;height:340px;object-fit:cover;object-position:top;border:1px solid #dbe3ea;border-radius:10px;display:block}")


# ---------- trang Them ----------
# ---------- muc cua web cu (12/12): "co nhieu tinh nang o web cu hay lam toi hay xem" → dua vao khung app ----------
# 12/12 chuan doanh nghiep (goc nguoi dung): chi giu muc nguoi dung XEM; muc AI dung (bao cao chu, nhat ky, bai hoc, so tay) → Luu tru (admin)
_BO_CSS = ("html", "body", "header", "main", "nav", ".top", ".day", ".tabs", ".man", ".tam", ".hang1", ".logo", ".ten", ".chon-may",
           ".nut-icon", ".tab", "#nut-them", ".keo", ".bt")


def css_cu() -> str:
    """CSS bang cu, bo phan khung (body/header/nav...) va che do toi, de nhung noi dung tab cu vao khung app."""
    with _khoa:
        if "css_cu" in _nho: return _nho["css_cu"]
    import re
    import web_bang as wb
    c = re.sub(r"/\*.*?\*/", "", wb.CSS, flags=re.S)
    c = re.sub(r"@media \(prefers-color-scheme:dark\)\{:root\{[^}]*\}\}", "", c)

    def loc(c: str) -> list[str]:
        ra, i, n = [], 0, len(c)
        while i < n:
            j = c.find("{", i)
            if j < 0: break
            sel = c[i:j].strip(); sau, k = 1, j + 1
            while k < n and sau:
                sau += {"{": 1, "}": -1}.get(c[k], 0); k += 1
            than = c[j + 1:k - 1]; i = k
            if sel.startswith("@media"):
                trong = loc(than)
                if trong: ra.append(sel + "{" + "".join(trong) + "}")
                continue
            if sel.startswith("@"): ra.append(sel + "{" + than + "}"); continue
            ds = [x.strip() for x in sel.split(",")]
            if all(any(x == b or x.startswith(b + " ") or x.startswith(b + ":") or x.startswith(b + ".") or x.startswith(b + ">") or x.startswith(b + "[") for b in _BO_CSS) for x in ds):
                continue
            ra.append(sel + "{" + than + "}")
        return ra
    ra = loc(c)
    v = "".join(ra) + ".cu{font-size:15px}.cu table{font-size:13.5px}.cu .khoi,.cu details{background:#fff;border-radius:14px;padding:12px;margin-bottom:12px}"
    with _khoa: _nho["css_cu"] = v
    return v


def trang_muc(k: str, admin: bool, qua_internet: bool) -> bytes | None:
    import web_bang as wb
    tab = next((x for x in wb.TABS if x[0] == k), None)
    if not tab: return None
    try: nd = tab[3]()
    except Exception as loi: nd = f'<div class="the">Mục lỗi: {e(str(loi))}</div>'
    ds = json.loads(ds_may_json(qua_internet))
    toi = __import__("cum").may_nay()["ma_may"]
    chip = '<div class="chon-may">' + "".join(f'<a class="{"on" if m["ma"] == toi else ""}" href="{m["goc"]}/muc/{k}">Máy {e(m["ma"][1:])}</a>' for m in ds) + "</div>" if len(ds) > 1 and k in ("lich",) else ""
    css = css_cu() + ".chon-may{display:flex;gap:4px;padding:3px;border-radius:12px;background:#e6ecf0;margin:0 0 10px}.chon-may a{flex:1;min-height:42px;display:flex;align-items:center;justify-content:center;border-radius:9px;color:#41566d;text-decoration:none;font-size:14px;font-weight:600}.chon-may a.on{background:#fff;color:#06584c}"
    goc = next((m["goc"] for m in ds if m["ma"] == __import__("cum").may_nay()["ma_may"]), "")
    js_link = ("document.querySelectorAll('.cu a[href^=\"#\"],.cu [data-t]').forEach(a=>{const k=(a.getAttribute('href')||'#'+a.dataset.t).slice(1);"
               "if(!k)return;const d=k==='homnay'?'/can-quyet':k==='tong'?'/app':'" + goc + "/muc/'+k;a.setAttribute('href',d);a.onclick=null});")
    return khung(tab[2], chip + f'<div class="cu" data-viet-lai>{nd}</div>', "them", admin, qua_internet, js=wb.JS_XEM + js_link,
                 css_them=css)


def tin_gan_day() -> str:
    """24/12: xem lai tin da gui (lo tay vuot mat tren dien thoai)."""
    import datetime as dt, thong_bao
    hom = dt.date.today(); hang = []
    for t in thong_bao.gan_day():
        g = dt.datetime.fromtimestamp(t.get("luc") or 0)
        u = str(t.get("u") or "/app"); u = u if u.startswith("/") and not u.startswith("//") else "/app"
        hang.append(f'<a class="dong" href="{e(u)}"><b>{e(str(t.get("t") or ""))}</b><br><small style="white-space:pre-line">{g:%H:%M}{"" if g.date() == hom else f" ngày {g:%d/%m}"}\n{e(str(t.get("n") or ""))}</small></a>')
    return f'<details style="margin-top:12px"><summary style="padding:10px 0;cursor:pointer">Tin đã gửi gần đây ({len(hang)})</summary>{"".join(hang)}</details>' if hang else ""


def trang_them(admin: bool, qua_internet: bool) -> bytes:
    dsm = json.loads(ds_may_json(qua_internet))
    goc = dsm[0]["goc"]   # qua Internet luon /may/<ma> (Cloudflare co the dua sang may kia)
    def muc(href, ten, mo_ta): return f'<a class="muc" href="{href}"><b>{ten}</b><small>{mo_ta}</small></a>'
    def khoi(ten, *ds): return f'<section class="the"><h2>{ten}</h2><div class="luoi-muc">{"".join(ds)}</div></section>'
    d = [khoi("Dùng chung", muc("/ghichu", "📝 Ghi chú", "Lưu thứ cần nhớ, mọi người cùng xem")),
         khoi("Máy", muc("/thi-dua", "Thi đua", "Máy nào đang hơn"), muc("/chi-tiet", "Vận hành", "Lỗi đăng, nick mới, lượt Claude, thu chi"),
              *([muc(f"{goc}/muc/lich", "Lịch tự động", "Việc nào chạy giờ nào"), muc("/man-hinh", "Màn hình máy", "Xem trực tiếp"),
                 muc(f"{goc}/lenh", "Lệnh nhanh", "Chạy việc bằng 1 nút")] if admin else []))]
    if admin:   # 23/12: thong bao day len dien thoai
        d.append('<section class="the"><h2>Thông báo</h2><div class="nho" id="tb-chu">Tổng kết 7h15 sáng, việc giao đã xong, việc cần bạn quyết và khi máy ngừng đăng. Từ 23h đến 7h chỉ báo việc gấp và câu bạn đang chờ trả lời.</div>'
                 '<button class="nut" id="tb-nut" onclick="batTB()">Bật thông báo trên máy này</button>' + tin_gan_day() + '</section>')
    d.append(khoi("Khác", *([muc("/quyen", "Quyền vào web", "Đồng ý, thu hồi thiết bị")] if admin else []), muc(f"{goc}/muc/giaithich", "Giải thích", "Từ khó, cách đọc số")))
    d.append('<div class="nho" style="padding:0 4px">Cài như app: iPhone bấm Chia sẻ rồi Thêm vào MH chính. Android bấm ⋮ rồi Cài đặt ứng dụng.</div>')
    css = (".luoi-muc{display:grid;grid-template-columns:repeat(auto-fill,minmax(145px,1fr));gap:8px}.muc{display:block;min-height:72px;padding:11px 12px;border-radius:12px;background:#f3f6f8;color:inherit;text-decoration:none}"
           ".muc:active{background:#e2e9ee}.muc b{display:block;font-size:15px}.muc small{color:#64748b;font-size:13px;line-height:1.35;display:block}")
    return khung("Thêm", "".join(d), "them", admin, qua_internet, js=JS_THONG_BAO if admin else "", css_them=css)
