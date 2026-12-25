"""APP WEB CHO DIEN THOAI (12/12) — khung chung + trang Hom nay / Can quyet / Them.

Nguoi dung dung iPhone 13 Pro, chan nut noi che bam → BO het nut noi. Moi trang dung chung KHUNG:
  body = cot doc cao 100dvh: [dau trang] [noi dung cuon] [thanh tab day — nam TRONG dong chay, khong fixed]
  → khong bao gio de len noi dung; chua vung tai tho / thanh vuot (safe-area).
Tab: 🏠 Hôm nay · 💬 Chat · ✅ Cần quyết · 🖥 Màn hình · ☰ Thêm   (vai "xem" khong thay Chat/Màn hình)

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
.dau{flex:none;display:flex;align-items:center;gap:8px;padding:calc(10px + env(safe-area-inset-top)) 14px 10px;background:#fff;border-bottom:1px solid #e5e7eb}
.dau h1{font-size:18px;margin:0;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dau .phu{font-size:12px;color:#64748b}
main{flex:1;overflow-y:auto;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;padding:12px 12px 18px}
nav.tab{flex:none;display:flex;background:#fff;border-top:1px solid #e5e7eb;padding-bottom:env(safe-area-inset-bottom)}
nav.tab a{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;gap:1px;padding:7px 0 6px;font-size:10.5px;white-space:nowrap;color:#64748b;text-decoration:none;min-height:50px}
nav.tab a b{font-size:21px;line-height:1.1;font-weight:400}nav.tab a.on{color:#2563eb;font-weight:600}
nav.tab a .so{background:#dc2626;color:#fff;border-radius:9px;font-size:10px;padding:0 5px;margin-left:2px}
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
@view-transition{navigation:auto}
.dau{view-transition-name:dau}nav.tab{view-transition-name:tab}
::view-transition-old(root){animation:.16s ease both mo-ra}::view-transition-new(root){animation:.22s ease both mo-vao}
@keyframes mo-ra{to{opacity:0}}@keyframes mo-vao{from{opacity:0;transform:translateY(6px)}}
@keyframes len{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes sang{0%{background-position:-200px 0}100%{background-position:200px 0}}
@supports not (view-transition-name:a){main{animation:len .28s ease both}}
.hien>.the,.hien>div>.the,.hien>details{animation:len .32s cubic-bezier(.2,.7,.3,1) both}
.hien>:nth-child(2),.hien>div:nth-child(2)>.the{animation-delay:.04s}.hien>:nth-child(3){animation-delay:.08s}
.hien>:nth-child(4){animation-delay:.12s}.hien>:nth-child(n+5){animation-delay:.16s}
.xong>.the,.xong>div>.the,.xong>details{animation:none}
@media(min-width:900px){
nav.tab{order:-1;border-bottom:1px solid #e2e8f0;padding:6px max(20px,calc((100% - 1180px)/2))}
nav.tab a{flex-direction:row;justify-content:center;gap:8px;font-size:14px;min-height:44px;border-radius:9px}
nav.tab a.on{color:#126455;background:#e4f4ef}nav.tab a:hover{background:#eef4f5}
.dau{padding-inline:max(24px,calc((100% - 1180px)/2))}}
@media(max-width:380px){nav.tab a{font-size:10px}nav.tab a .so{position:absolute;margin-top:-23px;margin-left:-5px}}
a.dong,.nut,nav.tab a{transition:transform .12s ease,background-color .2s}
a.dong:active,.nut:active{transform:scale(.97)}nav.tab a:active{transform:scale(.9)}
nav.tab a.on b{animation:nhun .3s ease}@keyframes nhun{40%{transform:scale(1.18)}}
details summary{list-style:none;display:flex;align-items:center;gap:6px}details summary::-webkit-details-marker{display:none}
details summary::before{content:'›';font-size:20px;line-height:1;color:#94a3b8;transition:transform .22s ease;display:inline-block;width:12px}
details[open]>summary::before{transform:rotate(90deg)}
details.mo>:not(summary){animation:len .26s ease both}
.tai{background:linear-gradient(90deg,transparent,#e2e8f0aa,transparent) #f8fafc;background-size:200px 100%;background-repeat:no-repeat;animation:sang 1.2s linear infinite;border-radius:14px}
@media (prefers-reduced-motion:reduce){*,::view-transition-old(root),::view-transition-new(root){animation:none!important;transition:none!important}}
"""

TAB = [("app", "🏠", "Hôm nay", "/app", False), ("nc", "🔬", "Nghiên cứu", "/nghien-cuu", False), ("chat", "💬", "Chat", "{may1}/chat", True),
       ("quyet", "✅", "Cần quyết", "/can-quyet", False), ("them", "☰", "Thêm", "/them", False)]


def _may_dau(qua_internet: bool) -> str:
    try:
        import cum
        ds = cum.ds_may(ca_may_nay=True)
        return f"/may/{ds[0]['ma']}" if qua_internet and ds else ""
    except Exception: return ""


def nav(tab: str, admin: bool, qua_internet: bool) -> str:
    may1 = _may_dau(qua_internet)
    if tab == "mh": tab = "them"   # 22/12: Man hinh chuyen vao trang Them
    o = []
    for k, bt, ten, href, chi_admin in TAB:
        if chi_admin and not admin: continue
        extra = '<span class="so" id="so-quyet" hidden></span>' if k == "quyet" else ""
        o.append(f'<a href="{href.replace("{may1}", may1)}" class="{"on" if k == tab else ""}"><b>{bt}</b><span>{ten}{extra}</span></a>')
    return '<nav class="tab">' + "".join(o) + "</nav>"


DAU_HTML = ('<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<meta name="apple-mobile-web-app-status-bar-style" content="default"><meta name="format-detection" content="telephone=no">')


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
            f'<div class="dau"><h1>{e(tieu_de)}</h1>{dau_phai}</div><main {main_attr}>{than}</main>{sau_main}{nav(tab, admin, qua_internet)}'
            f'<script>{dau}{JS_CHUNG}{js}{dem_quyet}</script></body></html>').encode("utf-8")


# dem so "can quyet" cho huy hieu tab — chay o moi trang
JS_CHUNG = """
// 12/12 nhanh: hien ngay so lan truoc (luu tren dien thoai) roi cap nhat; may nao qua 9s thi bo qua, khong cho
function layMay(api,fn,ms){const K=m=>'v1|'+m.goc+'|'+api+(api==="chu-de"||api==="thi-nghiem"?"|2":""),xong=DS_MAY.map(()=>0),
 ds=DS_MAY.map(m=>{if(["live","chu-de","thi-nghiem"].includes(api))return null;try{return JSON.parse(localStorage.getItem(K(m))||'null')}catch(e){return null}}),
 goi=()=>{if(DS_MAY.every((m,j)=>ds[j]||xong[j])||(api==="live"&&ds.some(Boolean)&&!document.querySelector("#noi")?._h))try{fn(ds.slice(),xong.slice())}catch(e){console.error(e)}};
 goi();
 return Promise.all(DS_MAY.map((m,i)=>{const ac=new AbortController(),t=setTimeout(()=>ac.abort(),ms||(["chu-de","nghien-cuu","gemini"].includes(api)?25000:api==="live"?20000:9000));
  return fetch(m.goc+'/app/api/'+api,{cache:'no-store',signal:ac.signal,redirect:'manual'}).then(r=>{if(!r.ok)throw r.status;return r.json()})
  .then(d=>{if(api==="live"&&d?.may?.ma_may!==m.ma)throw Error("Sai máy");ds[i]=d;if(api==="live"||api==="chu-de"||api==="thi-nghiem")return;try{localStorage.setItem(K(m),JSON.stringify(d))}catch(e){}})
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
// cham vao link → tai truoc trang (mo tab nhanh hon)
(()=>{const da=new Set();const t=e=>{const a=e.target.closest&&e.target.closest('a[href]');if(!a||a.origin!==location.origin||da.has(a.href)||a.href===location.href)return;
 da.add(a.href);const l=document.createElement('link');l.rel='prefetch';l.href=a.href;document.head.appendChild(l)};
 document.addEventListener('touchstart',t,{passive:true});document.addEventListener('mouseover',t)})();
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
    import cho_duyet, web_bang
    # Doc rieng so viec nho de khong cho bo nho dem 60 giay.
    def muc(k, v):
        loc = web_bang.an_nhay_cam
        return dict(viec=loc(str(v.get("viec", k))), de_xuat=loc(str(v.get("de_xuat", ""))),
                    tu_ngay=v.get("tu_ngay", ""), loai=cho_duyet.loai(v),
                    giao_luc=v.get("giao_luc"), chat_giao=v.get("chat_giao"),
                    ai_tra_loi=loc(str(v.get("ai_tra_loi") or "")), chat_cu=v.get("chat_cu"))
    try: cho_duyet.nha_viec_ket()   # 22/12: viec AI lam do dang → tra ve Can quyet
    except Exception as loi: tt = dict(tt, loi_nha_viec=type(loi).__name__)
    tt = dict(tt, cho_duyet={k: muc(k, v) for k, v in cho_duyet.doc().items() if isinstance(v, dict)})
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
        ra["chat_chay"] = len(web_chat._chay)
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
    import view_ngay
    vt = view_ngay.doc()
    for ng in sorted(theo)[-so_ngay:]:
        d = theo[ng]; mc = d.get("qua_moc") or {}
        ra.append({"ngay": ng, **{k: d.get(k) for k in KHOA_DO}, "moc100": mc.get("100"), "moc1k": mc.get("1000"),
                   "view_tang": (vt.get(ng) or {}).get("tang")})
        if d.get("du_doc") is False: ra[-1].update(dict.fromkeys(KHOA_QUET))   # 25/12: quet do dang → de trong, khong ve tong gia
    return ra


def luot_ai() -> dict:
    """data/luot_ai/ngay.json (scripts/luot_ai.py ghi). Cu hon 2 tieng → chay lai nen (khong cho)."""
    p = os.path.join(DA, "data", "luot_ai", "ngay.json")
    try: tuoi = time.time() - os.path.getmtime(p)
    except OSError: tuoi = 1e9
    if tuoi > 7200:
        with _khoa:
            dang = _nho.get("luot_ai_chay", 0)
            if time.time() - dang > 600:
                _nho["luot_ai_chay"] = time.time()
                import subprocess
                subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "luot_ai.py")], cwd=DA,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {"ds": []}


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


# ---------- trang Hom nay ----------
JS_HOM_NAY = r"""
function bang10k(ds,homNay){
 const chu=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
 const hang=ds.map((d,i)=>{
   const k=d?.dieu_hanh?.dich;
   return {ma:DS_MAY[i].ma,k:k?.ngay===homNay&&k.doc>0?k:null,bu:d?.dieu_hanh?.bu};
 });
 const co=hang.filter(x=>x.k), thieu=hang.filter(x=>!x.k).map(x=>x.ma);
 if(!co.length)return '<section class="the">Mốc 10.000 FL · Chưa có số quét hôm nay.</section>';
 const goc=co[0].k;
 const du=!thieu.length&&co.every(x=>x.k.han===goc.han&&x.k.dich===goc.dich);
 const tong=lay=>co.reduce((n,x)=>n+lay(x.k),0);
 const dat=tong(k=>k.dat), kip=tong(k=>k.kip), mau=tong(k=>k.du), so=tong(k=>k.doc);
 const ngay=goc.han.split('-').reverse().join('/');
 const trangThai=du?(goc.con>=0?'Còn '+f(goc.con)+' ngày':'Đã qua ngày mục tiêu'):
     (thieu.length?'Chưa có số '+thieu.join(', '):'Hai máy khác mục tiêu');
 function tocDo(){
   if(!du||goc.con<=0||dat>=goc.dich||co.some(x=>!x.k.phan?.mau))return '';
   const can=goc.dich-dat, dsNhanh=co.flatMap(({ma,k})=>k.phan.nhanh.map(x=>({...x,ma}))).sort((a,b)=>a.he-b.he);
   const hang=dsNhanh[can-1], nhat=dsNhanh.slice(0,can);
   const nhom=co.map(({ma})=>ma+' '+f(nhat.filter(x=>x.ma===ma).length)).join(' · ');
   const sat=dsNhanh.filter(x=>x.he>1).slice(0,5);
   const duoc=tong(k=>k.phan.kip);
   return `<details data-k="kich-ban"><summary>Nếu giữ tốc độ 3 ngày gần nhất · thêm ${f(duoc)} nick đủ nhịp</summary>
    <div>Đo ${f(tong(k=>k.phan.mau))} nick dưới 10k có đủ hai mốc. Xếp theo số lần cần tăng tốc để kịp hạn.</div>
    ${hang?`<p>Trong ${f(can)} nick gần đích nhất (${nhom}), nick thứ ${f(can)} là ${nk(hang.ma,hang.pid)} trên ${hang.ma}.
    Đang tăng ${f(Math.round(hang.tang/3))} FL/ngày, cần ${f(Math.ceil((10000-hang.fl)/goc.con))} FL/ngày${hang.he>1?' (gấp '+f(Math.round(hang.he*10)/10)+' lần)':''}.</p>`:'<p>Chưa đủ nick có đà tăng để lấp phần còn thiếu.</p>'}
    ${sat.length?'<b>Gần đủ nhịp nhất</b>'+sat.map(x=>'<div class="hang10">'+x.ma+' '+nk(x.ma,x.pid)+' · '+f(x.fl)+' FL · tăng '+f(Math.round(x.tang/3))+' / cần '+f(Math.ceil((10000-x.fl)/goc.con))+' mỗi ngày</div>').join(''):''}
    <div class="nho">Đây là kịch bản giữ nguyên tốc độ. Mức thận trọng phía trên dùng mức thấp hơn giữa 3 ngày qua và 4 ngày trước đó.</div></details>`;
 }
 function nghen(k,ma){
   const p=k.phan;
   if(!p)return '';
   const ty=x=>x.mau?f(x.dat)+'/'+f(x.mau)+' nick ('+f(Math.round(1000*x.dat/x.mau)/10)+'%)':'thiếu mẫu';
   return `<details data-k="nghen-${ma}"><summary>Vì sao chưa lên 10k · ${ma}</summary>
    <b>Ba bài đầu có bài đạt 1.000 lượt xem sau 48 giờ</b>
    <div>Nick 7–10 ngày · ${ty(p.nhom[0])}</div><div>Nick 13–16 ngày · ${ty(p.nhom[1])}</div>
    <div class="nho">Chỉ tính nick bật lịch, đủ số cả ba bài thuộc nguồn hiện tại. Nhóm ít mẫu chưa đủ để kết luận.</div>
    <b>Bài 4–6 cũng có bài đạt 1.000 lượt xem</b>
    <div>Ba bài đầu từng đạt · ${ty(p.sau[1])}</div><div>Ba bài đầu chưa đạt · ${ty(p.sau[0])}</div>
    <div class="nho">Nhóm 7–10 ngày, đủ số cả sáu bài. Dùng để tìm cách mở đầu hiệu quả, không loại nick chỉ vì ba bài đầu yếu.</div>
    <b>Lượt xem có mang lại người theo dõi?</b>
    ${p.studio?`<div>${f(p.kem.length)}/${f(p.studio)} nick dưới 0,5 FL mỗi 1.000 lượt xem. ${f(p.manh)} nick đạt từ 1 FL.</div>
    <div class="nho">Mẫu Studio 14 ngày trọn vẹn gần nhất, nick từ 7 ngày tuổi, ít nhất 3 bài và 10.000 lượt xem. Số FL mới từ các bài đã đo.</div>
    ${p.kem.length?`<details data-k="kem-${ma}"><summary>Nick nhiều lượt xem nhưng ít FL</summary>
    <p>Ưu tiên bài cùng chủ đề, dễ hiểu khi xem riêng. Giữ nguyên khi đang thử nghiệm hoặc chưa có lựa chọn tốt hơn.</p>
    ${p.kem.map(x=>`<div class="hang10">${nk(ma,x.pid)} · ${f(x.bai)} bài · ${f(x.xem)} lượt xem · +${f(x.tang)} FL · ${tyLeFL(1000*x.tang/x.xem)} FL/1.000 lượt xem</div>`).join('')}</details>`:''}`:'<div>Chưa đủ số liệu Studio.</div>'}</details>`;
 }
 function tyLeFL(x){return x.toLocaleString('vi-VN',{maximumFractionDigits:3})}
 function daXep(k,ma){
   const ds=k.mo_bai;
   if(!Array.isArray(ds))return '<div class="nho">Chưa kiểm được hàng chờ.</div>';
   const ok=ds.filter(x=>['da_xep','da_tra','da_doi'].includes(x.tt));
   const dau=ok.filter(x=>x.nhom==='dau').length;
   return `<details data-k="mo-bai-${ma}"><summary>Đã xếp lại · ${dau} nick mới · ${ok.length-dau} nick nhiều lượt xem, ít FL</summary>
   <div class="nho">Chỉ tính bài khớp mã video đã chọn. Chờ đủ 48 giờ để đo lượt xem và chờ Studio để đo FL. Tỷ lệ trước khi xếp lấy từ 14 ngày trọn vẹn. Số bài mới còn ít, cần theo dõi thêm.</div>
   ${ds.filter(x=>!ok.includes(x)).map(x=>`<div class="hang10">${nk(ma,x.pid)} · ${x.tt==='khac_du_kien'?'Giữ cách xếp cũ do hàng chờ thay đổi':'Chưa xác nhận thứ tự'}</div>`).join('')}
   ${ok.map(x=>`<div class="hang10">${nk(ma,x.pid)} · ${x.nhom==='dau'?'Bài đầu':'Tăng FL'} · đã đăng ${x.dang}/${x.so}
   ${x.do?' · '+x.dat+'/'+x.do+' bài đạt 1.000 lượt xem sau 48 giờ':''}
   ${x.truoc!=null?' · Trước '+tyLeFL(x.truoc)+' FL/1.000 lượt xem':''}
   ${x.xem?' · Studio '+x.stu+' bài, +'+f(x.fl)+' FL / '+f(x.xem)+' lượt xem ('+tyLeFL(1000*x.fl/x.xem)+' FL/1.000 lượt xem)':''}</div>`).join('')}</details>`;
 }
 function dong(x,ma){
   const vuong=[x.loi?'lượt cuối lỗi':'',x.thieu?'thiếu video dự trữ':''].filter(Boolean);
   return `<div class="hang10">${nk(ma,x.pid)} <b>${f(x.fl)} FL</b>
    <span>${x.nhip==null?'thiếu mốc đo':f(x.nhip)+' FL/ngày'}${x.can==null?'':' · cần '+f(x.can)}</span>
    ${vuong.length?'<small class="xuong">'+vuong.join(' · ')+'</small>':x.kip?'<small class="len">Đủ nhịp</small>':''}</div>`;
 }
 const may=co.map(({ma,k,bu})=>{
   const nhom=k.goi_y.map(x=>'<div>'+chu(x.cd)+' · '+f(x.tang)+'/'+f(x.mau)+' nick tăng, '+f(x.nhanh)+' tăng từ 30 FL trong 3 ngày</div>').join('');
   const dsNick=[...k.vuong,...k.dau.filter(x=>!k.vuong.some(y=>y.pid===x.pid))];
   return `<details data-k="dich-${ma}"><summary>${ma} · ${f(k.dat)} đạt · ${f(k.kip)} đủ nhịp · ${bu?'bù được '+f(bu.ok)+'/'+f(bu.tong):'chưa rõ lượt bù'}</summary>
   <div class="nho">Đọc ${f(k.doc)}/${f(k.bat)} nick bật lịch · Mới qua 10k từ hôm qua ${f(k.moi)} trên ${f(k.mau)} nick có đủ số.
   ${bu?'Bù hôm nay theo nick, lấy lần cuối · '+f(bu.hong)+' lỗi · '+f(bu.cho)+' chưa rõ.':''}</div>
   ${daXep(k,ma)}${nghen(k,ma)}
   <b>Nick cần xem trước</b>${dsNick.map(x=>dong(x,ma)).join('')}
   <div class="nho">Lấy mức tăng mỗi ngày thấp hơn giữa 3 ngày gần nhất và 4 ngày trước đó. Mức cần là số FL mỗi ngày còn thiếu để kịp hạn. Đây là so sánh theo đà hiện tại.</div>
   <b>Chủ đề có nhiều nick tăng hơn nhóm cùng tuổi qua hai kỳ</b>
   ${nhom||'<div>Chưa đủ bằng chứng.</div>'}
   <div class="nho">${f(k.thu.so)} thử nghiệm · ${f(k.thu.trung)} nick tham gia nhiều thử nghiệm · ${f(k.thu.ngoai)} ngoài nhóm bật lịch${k.thu.thieu?' · có thử nghiệm chưa đọc được':''}</div></details>`;
 }).join('');
 return `<section class="the dich10"><div class="tieu10"><b>Đích 10.000 FL</b><span>${trangThai}</span></div>
 <div class="so10"><strong>${du?f(dat)+' / '+f(goc.dich):'—'}</strong> nick đạt${du?' · '+ngay:''}</div>
 <div class="nho">${du?(goc.con>0&&mau?f(kip)+'/'+f(mau)+' nick dưới 10k đủ nhịp đến hạn · ':'')+'Đã đọc '+f(so)+'/'+f(tong(k=>k.bat))+' nick bật lịch':'Chưa tính tổng cả cụm'}</div>
 ${du?'<div class="moc10">'+['100–999','1.000–4.999','5.000–9.999'].map((ten,i)=>'<div>'+ten+' FL<b>'+f(tong(k=>k.moc[i]))+'</b></div>').join('')+'</div>':''}
 ${tocDo()}<div class="may-luoi">${may}</div></section>`;
}
function tinhHinh(ds){
 const bao=ds.map((d,i)=>{
   const v=d?.dieu_hanh,s=v?.su_co,ma=DS_MAY[i].ma;
   if(!s)return '<div class="nhac">'+ma+' · Chưa nhận được tình hình đăng bài</div>';
   const a=s.gan,b=s.truoc;
   const doi=s.cho==='ky'?'Dịch vụ ký web thiếu URL (400)':s.cho==='tai'?'Nhiều nick tải video thất bại':'';
   const hd=doi?'Đã giữ lượt bù. Tự xét lại khi lịch đăng được bài hoặc chuỗi lỗi đã qua 3 giờ. Bài đăng riêng không mở lại lượt bù.':
     s.han!=null?'Giảm lượt bù còn tối đa '+f(s.han)+' nick vì lỗi tải hoặc hiệu quả bù giảm.':
     a.tong&&!a.ok?'Chưa có bài thành công trong giờ qua. Xem lỗi bên dưới.':a.tong?'Đang theo dõi theo lịch.':'Chưa có lượt đăng trong giờ qua.';
   const lap=v.tai_lap;
   const dau=v.tin_hieu?.DAILY_LIMIT&&a.tai?' Nhật ký có báo hết hạn mức tải ngày.':'';
   return `<div class="trangthai ${doi?'gap':!a.ok||s.han!=null?'nhac':''}">
    <b>${ma} · ${doi|| (a.tong?f(a.ok)+'/'+f(a.tong)+' lượt thành công':'Chưa có lượt đăng')}</b>
    <div>Đăng được gần nhất · ${s.cuoi||'Chưa thấy trong 24 giờ'}</div>
    <div class="so-loi">Giờ qua · ${f(a.ky)} lỗi ký · ${f(a.tai)} lỗi tải · ${f(a.khac)} lỗi khác</div>
    ${lap?.so?`<details data-k="tai-lap-${ma}"><summary>${f(lap.so)} nick bật lịch gặp ${f(lap.luot)} lỗi tải trong 24 giờ</summary>
     <div class="nho">Từ 3 lỗi mỗi nick · hiện tối đa 8 nick nhiều lỗi nhất</div>
     ${lap.mau.map(x=>`<div>${nk(ma,x.pid)} · ${f(x.so)} lần${x.da_dang?' · lượt cuối đã đăng được':''}</div>`).join('')}
     <div class="nho">Kiểm tra video đang chờ và kết nối trước khi đổi nguồn.</div></details>`:''}
    <div>${hd}${dau}</div>
    <details data-k="sosanh-${ma}"><summary>So với giờ trước</summary>
    <div>Giờ trước · ${f(b.ok)}/${f(b.tong)} lượt thành công · ${f(b.ky)} lỗi ký · ${f(b.tai)} lỗi tải</div>
    ${s.hoc?.mau?'<div>Bù sau lỗi tải · hôm nay '+f(s.hoc.ok)+'/'+f(s.hoc.mau)+' thành công. 7 ngày trước '+(s.hoc.mau_cu?f(s.hoc.ok_cu)+'/'+f(s.hoc.mau_cu):'chưa có mẫu')+'. Mỗi nick tính lần cuối trong ngày, chỉ so thành công với lỗi tải lặp lại.</div>':''}
    <div>${f(s.lien)} lượt lỗi liên tiếp trong 24 giờ. Lịch đăng chính giữ nguyên.</div></details>
    </div>`;
 }).join('');
 const ten={thi_truong:'thị trường',chu_de:'chủ đề',nick_moi:'nick mới',van_hanh:'vận hành'};
 const qt=ds.map((d,i)=>d?.may?.ma_may===DS_MAY[i].ma?d?.dieu_hanh?.quy_tac:null);
 let so='Chưa đủ dữ liệu để so quy tắc giữa các máy.';
 if(qt.length===DS_MAY.length && qt.length>=2 && qt.every(q=>Object.keys(ten).every(k=>q?.[k]))){
   const lech=Object.keys(ten).filter(k=>qt.some(q=>q[k]!==qt[0][k])).map(k=>ten[k]);
   so=lech.length?'Các máy khác nhau về '+lech.join(', ')+'.':'Các máy cùng quy tắc thị trường, chủ đề, nick mới và vận hành.';
 }
 return '<section class="the uu-tien"><h2>Đăng theo lịch · 60 phút qua</h2><div class="may-luoi">'+bao+'</div><div class="nho">'+so+'</div></section>';
}
function dungLuong(v){
 const k=v?.kho_may;
 if(!k)return '';
 return `<div class="nho">Dữ liệu dự án · ${f(k.mb)} MB trong ${f(k.tep)} tệp, gồm ${f(k.sao)} MB bản sao. Ổ còn ${f(k.trong)} GB · ${k.luc}</div>`;
}
function dieuHanh(v,ma){
 if(!v)return '<div class="nho">Chưa đọc được tình hình đăng bài.</div>';
 const n=k=>v.nhom[k]?.so||0;
 const dung=n('it_view')+n('co_view')+n('thieu_view');
 const mau=o=>o?.mau?.length?' · '+o.mau.map(p=>nk(ma,p)).join(', '):'';
 const dong=(o,ten,goiY)=>o?.so?'<div class="dong"><b>'+f(o.so)+' '+ten+'</b><div class="nho">'+goiY+mau(o)+'</div></div>':'';
 const top=v.top.map(([ten,so])=>String(ten).replace(/[<>&]/g,'')+' '+f(so)).join(' · ');
 const bao=v.tin_hieu?.DAILY_LIMIT?'Có báo hết hạn mức tải trong nhật ký gần đây. ':'';
 const chinh=v.loi&&v.luot&&v.loi/v.luot>=.1?'xuong':'';
 return `<details data-k="dh-${ma}" class="dh"><summary>Đứng 3 ngày · ${f(dung)} nick &nbsp; <span class="${chinh}">${f(v.loi)} lỗi đăng 24h</span></summary>
 <div class="nho">Nick bật lịch, từ 7 ngày tuổi, có bài trong 3 ngày trước và cùng số follow qua 4 lần đo liên tiếp. Số ngày ${v.ngay}.</div>
 ${dong(v.nhom.it_view,'ít lượt xem','Kiểm tra phân phối và nội dung')}
 ${dong(v.nhom.co_view,'có lượt xem','Xem video nào khiến người xem theo dõi trong Studio')}
 ${dong(v.nhom.thieu_view,'thiếu lượt xem để so','Cần ít nhất 3 video có số sau 48 giờ')}
 <div class="nho">Tách theo trung vị 300 lượt xem sau 48 giờ, bài từ 3–9 ngày trước trên nguồn hiện tại. Mỗi nhóm hiện tối đa 8 mã.</div>
 ${dong(v.nhom.chua_dang,'không có bài thành công trong 3 ngày trước','Kiểm tra lịch sử đăng')}
 <div class="nho">${f(n('non'))} chưa có bài hoặc chưa đủ 7 ngày · ${f(n('thieu'))} thiếu số follow</div>
 <h3>Đăng bài trong 24 giờ</h3>
 <div class="nho">${f(v.loi)}/${f(v.luot)} lượt lỗi · ${top||'Chưa ghi nhận lỗi'}</div>
 ${dong(v.ket,'có lượt gần nhất lỗi tải',bao+'Kiểm tra dịch vụ tải trước khi đổi nguồn')}
 <h3>Nguồn video</h3>
 ${v.mot?`<div class="nho">Một khung/ngày · ${f(v.mot.chua||0)} chưa có bài thành công · ${f(v.mot.moi||0)} chưa đủ 7 ngày · ${f(v.mot.cu||0)} từ 7 ngày</div>`:''}
 <div class="nho">${f(v.bat)} lịch bật · ${f(v.khung)} khung đăng/ngày · ${f(v.thieu_gio)} lịch thiếu giờ</div>
 ${dong(v.sap_het,'còn dưới 3 ngày video chờ',f(v.het)+' đã hết. Ước tính mỗi khung dùng 1 video')}
 <div class="nho">Đo được ${f(v.da_do)}/${f(v.bat)} nick bật lịch · ${f(v.tu_1k)} từ 1.000–9.999 · ${f(v.tu_10k)} từ 10.000 follow</div></details>`;
}
function thongTinMay(x){
 const sach=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
 if(!x?.doc)return '<div class="nho">Chưa xác minh được tác vụ Windows</div>';
 const loi=x.loi||[],thieu=x.thieu||[],k=x.kho;
 const canh=loi.length+thieu.length;
 return `<details data-k="tac-${sach(x.ma).replace(/[^a-z0-9]/gi,'')}">
 <summary><span class="${canh?'xuong':''}">${canh?f(canh)+' tác vụ cần kiểm tra':'Theo dõi tác vụ'}</span></summary>
 <div class="nho">${sach(x.luc)} · ${f(x.doc)} tác vụ Windows · ${f(x.dung)} tạm tắt</div>
 ${loi.length?'<div class="nho">Lỗi hoặc dừng giữa chừng · '+loi.map(sach).join(', ')+'</div>':''}
 ${thieu.length?'<div class="nho">Chưa tìm thấy · '+thieu.map(sach).join(', ')+'</div>':''}
 <div class="nho">${x.studio?'Studio · '+f(x.studio.nick)+' nick · '+f(x.studio.bai)+' video · '+f(x.studio.hong)+' dòng lỗi':'Chưa có kết quả Studio trong ngày ghi nhận'}</div>
 ${x.nhuong?.length?`<div class="nho">Máy khác phụ trách · ${x.nhuong.map(sach).join(', ')}</div>`:''}
 ${k?`<div class="nho">Kho sau lần tìm ${sach(k.luc)} · ${f(k.gan_duoc)}/${f(k.muc)} kênh · ${f(k.loi)} bước lỗi${k.moi!=null?' · mới vào '+f(k.moi)+' · rời kho '+f(k.roi_kho):''}</div>`:''}
 ${x.cho!=null?`<div class="nho">${f(x.cho)} câu hỏi nghiên cứu còn chờ</div>`:''}</details>`
}
function bangTuoi(k){
 if(!k?.tuoi?.length)return '';
 const s=k.so_sanh, b=k.bien_dong;
 const con=b.mau-k.tuoi.reduce((a,x)=>a+x.mau,0);
 return `<details data-k="tuoi-${k.ma}"><summary>Tăng theo tuổi nick</summary>
 <table class="tuoi"><thead><tr><th>Tuổi</th><th>Nick tăng</th><th>Tỷ lệ</th><th>+10 trở lên</th></tr></thead>
 <tbody>${k.tuoi.map(x=>`<tr><td>${x.tuoi} ngày</td><td>${f(x.tang)}/${f(x.mau)}</td><td>${f(Math.round(x.tang*1000/x.mau)/10)}%</td><td>${f(x.nhanh)}</td></tr>`).join('')}</tbody></table>
 <div class="nho">Từ bài thành công đầu tiên · ${f(con)} nick chưa đủ dữ liệu tuổi.</div>
 ${s?.mau?`<p class="nho">Cùng ${f(s.mau)} nick qua 3 lần quét · số nick tăng kỳ trước <b>${f(s.truoc)}</b> · kỳ này <b>${f(s.nay)}</b></p>`:''}</details>`
}
function tienDo(k,ma){
 if(!k||!k.ngay)return '<div class="nho">Chưa có số 1.000 mới</div>';
 const n=k.nhom;
 const som=n&&(n.som||n.som_it||n.som_thieu)?'<div class="dong"><b>Nick 7–14 ngày dưới 10 follow</b>'+
 (n.som_it!=null?'<div class="nho">'+f(n.som_it)+' ít lượt xem · '+f(n.som)+' có lượt xem · '+f(n.som_thieu)+' thiếu số</div>':'')+
 '<div class="nho">Chỉ tính nick bật lịch. Nhóm có lượt xem có ít nhất 3 bài đã đo và trung vị từ 300 lượt xem sau 48 giờ.</div>'+
 (n.som&&n.co_studio!=null?'<div class="moc">Studio có số follow mới cho ít nhất một bài của <b>'+f(n.co_studio)+'/'+f(n.som)+'</b> nick có lượt xem.</div>':'')+
 n.canh_bao.map(x=>'<div>'+nk(ma,x.pid)+' · '+f(x.fl)+' follow · '+f(x.xem)+' lượt xem'+(x.view?' · Studio ghi nhận '+f(x.moi)+' follow từ '+f(x.view)+' lượt xem':' · thiếu số Studio')+'</div>').join('')+
 '</div>':'';
 const do15=n&&n.du?'<div class="dong"><b>Đạt 1.000 sau 15 ngày · '+
 (n.co_so?f(n.dat)+'/'+f(n.co_so)+' ('+(100*n.dat/n.co_so).toLocaleString('vi-VN',{maximumFractionDigits:2})+'%)':'chưa có số')+
 '</b><div class="nho">Tính từ bài đăng thành công đầu tiên, trong số nick còn đọc được · thiếu số ngày 15 của '+f(n.du-n.co_so)+' nick</div>'+
 (n.du_15_lan?'<div class="moc"><b>Tốc độ đạt mốc</b></div><div class="nho">Theo '+f(n.du_15_lan)+' nick có số từ ngày 1 đến 15. Ngày đầu ghi nhận, lấy trung vị của nhóm đã đạt.</div>'+n.toc_do.map(x=>'<div class="cot"><span>'+f(x.moc)+' follow</span><b>'+f(x.dat)+' nick'+(x.dat?' · ngày '+f(x.ngay_tv):'')+'</b></div>').join(''):'')+
 (n.ngay7?.length?'<div class="moc"><b>Từ ngày 7 đến ngày 15</b></div><div class="nho">Số nick đạt 100 follow vào ngày 15, chia theo số follow ngày 7</div>'+n.ngay7.map(x=>'<div class="cot"><span>'+x.nhom+' follow</span><b>'+f(x.dat)+'/'+f(x.mau)+'</b></div>').join(''):'')+
 '<div style="margin-top:7px">Hiện có '+f(n.cham)+'/'+f(n.du)+' nick từ 15 ngày tuổi vẫn dưới 10 follow</div>'+
 '<div class="nho">Trong số này, '+f(n.it_view+n.co_view+n.thieu)+' nick đang bật lịch và đã đăng ít nhất 15 bài.</div>'+
 '<div style="margin-top:7px"><b>'+f(n.it_view)+'</b> ít lượt xem · Xem lại chủ đề và đoạn mở đầu</div>'+
 '<div><b>'+f(n.co_view)+'</b> có lượt xem · Kiểm tra lý do để người xem theo dõi tiếp</div>'+
 '<div class="nho">Chia theo trung vị 300 lượt xem sau 48 giờ, trên các bài đăng 3–9 ngày trước. '+f(n.thieu)+' nick chưa đủ 3 bài có số.</div></div>':'';
 return '<div class="dong"><b>Trên 1.000 · '+f(k.tren)+'</b> · đúng 1.000 · '+f(k.dung)+
 '<div class="nho">Quét '+k.ngay+' · '+f(k.doc)+' nick · '+f(k.sat.length)+' nick từ 500 đến 999</div>'+
 k.sat.slice(0,5).map(x=>'<div style="margin-top:7px"><b>'+nk(ma,x.pid)+' · '+f(x.fl)+'</b> <small>thiếu '+f(1000-x.fl)+' · '+
 (x.tang==null?'chưa đủ số':(x.tang>=0?'+':'')+f(x.tang)+' trong 3 ngày')+'</small></div>').join('')+'</div>'+som+do15+
 (k.cai_to?.length?'<div class="dong"><b>Theo dõi từ 17/12 · '+f(k.cai_to[0].goc)+' nick có số gốc</b>'+
 k.cai_to.map(x=>'<div class="moc">'+x.ngay+' · '+(x.cho?'Chờ đo sau '+f(x.ky)+' ngày':
 (x.mau?'Số nick tăng trước và sau trên cùng '+f(x.mau)+' nick · '+f(x.truoc)+' → '+f(x.tang)+'. Có '+f(x.nhanh)+' nick tăng bình quân từ 10/ngày.':'Chưa đủ hai kỳ.')+
 ' Chỉ có kỳ sau · '+f(x.moi_tang)+'/'+f(x.moi)+' tăng. Qua 1.000 trong cả nhóm · '+f(x.dat)+'. Thiếu số cuối kỳ · '+f(x.thieu))+'</div>').join('')+'</div>':'')+
 (k.sau_doi||[]).map(x=>'<div class="dong"><b>Sau đổi kênh '+f(x.ngay)+' ngày</b>'+
 (x.mau?'<div>Trên '+f(x.mau)+' nick, số nick tăng follow trước và sau đổi là '+f(x.truoc)+' → '+f(x.tang)+'. Có '+f(x.nhanh)+' nick tăng từ 10 follow. Trung vị thay đổi '+f(x.tv)+' follow.</div>':'')+
 '<div class="nho">Trong 30 ngày qua · thiếu số '+f(x.thieu)+' · không khớp lần gán '+f(x.khac)+'. Chưa đủ để kết luận do đổi kênh.</div></div>').join('')
}
const f=n=>n==null?'–':Number(n).toLocaleString('vi-VN'),$=s=>document.querySelector(s);
function den(c,d){if(!c)return'vang';const l=(d&&d.ok+d.loi)?d.loi/(d.ok+d.loi):0;if(c.o_trong_gb<20||l>.2)return'do';if(c.o_trong_gb<50||l>.1)return'vang';return'xanh'}
function ve(ds,xong){
 if(window.capNhatTien)window.capNhatTien(ds);
 const du=ds.filter(Boolean), con=du.length, dem=d=>Object.values(d.cho_duyet||{}).filter(v=>v.loai==='quyet').length;
 const tong=lay=>du.length&&du.every(d=>Number.isFinite(lay(d)))?du.reduce((a,d)=>a+lay(d),0):null;
 const soQuet=k=>d=>d.may?.chi_so?.du_doc===false?null:d.may?.chi_so?.[k];
 const fl=tong(soQuet('tang_fl_1n')),nick=tong(soQuet('nick_doc')),q=tong(dem);
 const homNay=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Ho_Chi_Minh'}).format(new Date());
 const quetDo=d=>{const z=d?.quet?.fl;return !!(z?.co_tep&&z.can&&z.doc<.95*z.can&&d.moc_1k?.ngay_quet===homNay)};
 const ngay=du.filter(d=>!quetDo(d)).map(d=>d.moc_1k?.ngay_quet).filter(Boolean).sort().pop();
 const coSo=ds.map((d,i)=>({k:quetDo(d)?null:d?.moc_1k,ma:DS_MAY[i].ma})).filter(x=>ngay&&x.k?.ngay_quet===ngay);
 const tenMay=coSo.map(x=>x.ma).join(' + ');
 const tongMoc=lay=>coSo.length&&coSo.every(x=>Number.isFinite(lay(x.k)))?coSo.reduce((a,x)=>a+lay(x.k),0):null;
 const dat1=tongMoc(k=>k.tren+k.dung);
 const tang=n=>n>0?'+'+f(n):f(n);
 const gop=k=>tongMoc(m=>m.bien_dong?.[k]);
 const mau=gop('mau'),len=gop('tang'),pt=(x,n)=>n?f(Math.round(1000*x/n)/10)+'%':'–';
 const mocMoi=[10,100,1000].map(n=>({n,v:tongMoc(k=>k.bien_dong?k.qua_moc?.find(m=>m.moc===n)?.dat:null)}));
 const denHan=tongMoc(k=>k.nhom?.co_so),datHan=tongMoc(k=>k.nhom?.dat);
 const muc15=denHan?`${f(datHan)}/${f(denHan)} đạt 1.000 ở ngày 15`:'Chưa đủ số ngày 15';
 const moi=mocMoi.every(x=>x.v!=null)?`<div class="moi"><span>Vừa qua mốc</span>${mocMoi.map(x=>`<div><b>${f(x.v)}</b> nick <small>≥ ${f(x.n)}</small></div>`).join('')}</div>`:'';
 const the=ds.map((d,i)=>{
 const ma=DS_MAY[i].ma;
 if(!d)return `<div class="the">${ma} · ${xong[i]?'Chưa kết nối, đã loại khỏi tổng':'Đang tải…'}</div>`;
 const c=d.may?.chi_so||{}, dn=d.dang_nay||{}, k=d.moc_1k, b=k?.bien_dong, nh=k?.nhom;
 const n=dn.ok+dn.loi, loi=n?Math.round(1000*dn.loi/n)/10:null;
 const quet=d.quet?Object.entries(d.quet).map(([ten,z])=>(ten==='fl'?'Follow':'Lượt xem')+' · '+(!z.co_tep?'chưa quét hôm nay':f(z.doc)+(z.can==null?'':'/'+f(z.can))+' đọc được, '+f(z.loi)+' lỗi'+(z.thieu==null?', chưa rõ số thiếu':z.thieu?', thiếu '+f(z.thieu):'')+(z.hong?', dòng hỏng '+f(z.hong):''))).join('<br>'):'Chưa có số quét hôm nay';
 const lyDoVang=[!k?.ngay_quet?'Thiếu số tăng trưởng':k.ngay_quet!==homNay?'Số quét cũ':null,
 d.kiem?.thieu_studio?'Thiếu Studio':null,!d.kiem?.doc?'Chưa kiểm tác vụ':d.kiem.cu?'Số tác vụ đã cũ':null,
 (d.kiem?.loi?.length||d.kiem?.thieu?.length)?'Kiểm tra tác vụ':null,
 d.quet?.fl?.thieu?'Đang quét hoặc còn thiếu nick':null].filter(Boolean);
 const mauDen=d.dieu_hanh?.su_co?.cho?'do':den(c,dn);
 return `<section class="the may"><h2><span class="den ${lyDoVang.length&&mauDen==='xanh'?'vang':mauDen}"></span>${ma}<span class="nho" style="margin-left:auto">${f(k?.doc??c.nick_doc)} nick · ${tang(b?.rong??c.tang_fl_1n)} follow</span></h2>
 ${lyDoVang.length?'<div class="luuy">'+lyDoVang.join(' · ')+'</div>':''}
 ${b?`<div class="cot"><b>${f(b.tang)} tăng</b><span>${f(b.dung)} đứng yên</span><span>${f(b.giam)} giảm</span></div>
 <div class="thang" aria-hidden="true"><i style="width:${100*b.tang/b.mau}%"></i><i style="width:${100*b.dung/b.mau}%"></i></div>
 <div class="nho">So ${f(b.mau)} hồ sơ qua 2 ngày đến ${k.ngay}${b.duong&&b.mau>10?' · 10 nick dẫn đầu đóng góp '+pt(b.dau,b.duong)+' lượng tăng':''}</div>`:'<div class="nho">Chưa đủ số của hai ngày liên tiếp</div>'}
 ${k?.ngay?`<div class="moc"><b>${f(k.tren+k.dung)}</b> nick đạt 1.000 · <b>${f(k.sat.length)}</b> nick từ 500–999</div>`:'<div class="xuong">Chưa tính được mốc 1.000</div>'}
 ${nh?.co_so?`<div class="nho">Ngày thứ 15 · ${f(nh.dat)}/${f(nh.co_so)} nick đạt 1.000 (${pt(nh.dat,nh.co_so)})</div>`:''}
 ${nh&&(nh.som_it||nh.som||nh.som_thieu)?`<div class="som"><b>7–14 ngày · dưới 10 follow</b>
 <div>${f(nh.som_it)} ít lượt xem · ${f(nh.som)} có lượt xem · ${f(nh.som_thieu)} thiếu số</div>
 ${nh.som?`<div>Đã đo follow từ video ở ${f(nh.co_studio)}/${f(nh.som)} nick có lượt xem</div>`:''}</div>`:''}
 ${bangTuoi({...k,ma})}
 ${dieuHanh(d.dieu_hanh,ma)}
 <details data-k="m-${ma}"><summary>Tăng trưởng và nick cần xem</summary>${tienDo(k,ma)}</details>
 <div class="nho">Hôm nay · ${f(dn.ok)} bài đăng thành công · <b class="${loi>=10?'xuong':''}">${f(dn.loi)} lỗi${loi==null?'':' ('+f(loi)+'%)'}</b></div>
 ${thongTinMay({...d.kiem,ma})}
 ${dungLuong(d.dieu_hanh)}
 <details data-k="kt-${ma}"><summary>Kiểm tra dữ liệu và vận hành</summary><div class="nho">${quet}<br>${f(c.tong_fl)} follow · ${f(c.bat_lich)} lịch bật · ${f(c.nick_chet)} nick ngừng hoạt động<br>${f(c.o_trong_gb)} GB trống · ${f(d.tri_duyet_mo)} trình duyệt · ${f(d.chat_chay)} chat · ${(d.luc_live||'').slice(0,5)}</div></details></section>`}).join('');
 const dauSo=coSo.length?`${coSo.length<ds.length?'Chỉ tính '+tenMay+' · ':''}Quét ${coSo[0].k.ngay} · ${f(tongMoc(k=>k.doc))} nick đã đọc`:`${con}/${ds.length} máy · ${f(nick)} nick đã đọc`;
 const lyDo=(coSo.length<ds.length?' · Chưa đủ số cả cụm':'')+(du.some(quetDo)?' · Đang quét dở':'')+(ngay&&ngay!==homNay?' · Chưa có số hôm nay':'');
 const chiSo=mau?`<div><b>${pt(len,mau)}</b><span>Nick tăng follow</span></div><div><b>${tang(gop('rong'))}</b><span>Follow ròng</span></div>`:
   `<div><b>${f(tongMoc(k=>k.doc)??nick)}</b><span>Nick có số</span></div>`;
 const dang=tomTatDang(ds,xong);
 dat('#noi',`${dang}${bang10k(ds,homNay)}<div class="dau-trang"><section class="the tong"><div class="dau-so">${dauSo}${lyDo}</div>
 <div class="kpi">${chiSo}${dat1!=null?`<div><b>${f(dat1)}</b><span>Nick đạt 1.000</span></div>`:`<div><b>${tang(fl)}</b><span>Follow theo báo cáo</span></div>`}</div>
 <div class="dau-so">${mau?f(len)+'/'+f(mau)+' nick tăng so với hôm trước':'Chưa đủ dữ liệu so sánh'} · ${muc15}</div>${moi}</section>
 <div>${hieuQua(ds,homNay)}</div></div>
 <div class="viec"><a class="the buoc" href="/can-quyet">${q?(con<ds.length?'Ít nhất ':'')+f(q)+' việc cần bạn quyết':con===ds.length?'Không có việc chờ duyệt':'Chưa đủ số từ các máy'} <span>›</span></a>
 <a class="the buoc" href="/nghien-cuu?muc=cd">Ngách tăng đều <span>›</span></a>
 <a class="the buoc" href="/nghien-cuu?muc=tn">Kết quả thử nghiệm <span>›</span></a></div>
 <div class="may-luoi">${the}</div>
 <details data-k="sau" id="sau" class="the"><summary>Biểu đồ, lô nick và lượt AI</summary><div id="do">${DO_HTML||'Đang tải…'}</div><div id="lo">${LO_HTML}</div><div id="ai">${AI_HTML}</div></details>`);
 soQuyet(ds)}
let dangTai=false,lanSau=0;
function tai(){if(dangTai||document.visibilityState==='hidden'&&document.querySelector('#noi')._h)return;
 dangTai=true;layMay('live',ve).finally(()=>dangTai=false)}
function taiSau(){if(!document.querySelector('#sau')?.open||Date.now()-lanSau<600000)return;lanSau=Date.now();taiDo();taiLo();taiAI()}
document.addEventListener('toggle',e=>{if(e.target.id==='sau')taiSau()},true);
// ---- bieu do (SVG tu ve, khong thu vien) ----
let DO_HTML='';
const MAU=['#2563eb','#f59e0b','#10b981','#ef4444'];
function bd(tieu,ng,dong,o={}){/* dong=[{ten,v:[...]}] ; o.cot = cot chong */
 const W=340,H=120,P=26,n=ng.length;if(!n)return'';const all=dong.flatMap(d=>d.v).filter(x=>x!=null);if(!all.length)return'';
 let mx=o.cot?Math.max(...ng.map((_,i)=>dong.reduce((s,d)=>s+(d.v[i]||0),0))):Math.max(...all),mn=o.cot||o.tu0?0:Math.min(...all);if(mx===mn)mx=mn+1;
 const x=i=>P+(n<2?0:i*(W-P-6)/(n-1)),y=v=>H-16-(v-mn)*(H-26)/(mx-mn),bw=Math.max(3,(W-P-6)/n*.7);
 let g=`<line x1="${P}" y1="${H-16}" x2="${W}" y2="${H-16}" stroke="#ddd"/><text x="0" y="12" font-size="10" fill="#888">${f(Math.round(mx))}</text><text x="0" y="${H-18}" font-size="10" fill="#888">${f(Math.round(mn))}</text>`;
 if(o.cot){ng.forEach((_,i)=>{let b=0;dong.forEach((d,k)=>{const v=d.v[i]||0,h=v*(H-26)/(mx||1);g+=`<rect x="${x(i)-bw/2}" y="${H-16-b-h}" width="${bw}" height="${h}" fill="${d.mau||MAU[k]}"><title>${ng[i]} ${d.ten}: ${f(v)}</title></rect>`;b+=h})})}
 else dong.forEach((d,k)=>{const mau=d.mau||MAU[k],doan=[];
  for(let i=0;i<=d.v.length;i++){
   const v=d.v[i];if(v!=null){doan.push([x(i),y(v)]);continue}
   if(doan.length>1)g+=`<polyline points="${doan.map(p=>p.join(',')).join(' ')}" fill="none" stroke="${mau}" stroke-width="2"/>`;
   if(doan.length){const [cx,cy]=doan.pop();g+=`<circle cx="${cx}" cy="${cy}" r="3" fill="${mau}"/>`;doan.length=0}
  }});
 [0,n-1].forEach(i=>g+=`<text x="${i?W-30:P}" y="${H-3}" font-size="10" fill="#888">${ng[i].slice(8,10)}/${ng[i].slice(5,7)}</text>`);
 const cuoi=dong.map((d,k)=>`<span style="color:${(d.mau||MAU[k])}">● ${d.ten} <b>${f(d.v[d.v.length-1])}</b></span>`).join(' ');
 return`<div class="the"><h2 style="font-size:15px">${tieu}</h2><div class="nho" style="margin-bottom:4px">${cuoi}</div><svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">${g}</svg></div>`}
function veDo(ds){
 const theoMay=ds.map(a=>new Map((a||[]).map(r=>[r.ngay,r])));
 const ng=[...new Set(theoMay.flatMap(m=>[...m.keys()]))].sort().slice(-21);
 const R=ng.map(n=>theoMay.map(m=>m.get(n)));
 const du=(rs,k)=>rs.every(r=>Number.isFinite(r?.[k]));
 const tong=(rs,k)=>rs.reduce((s,r)=>s+r[k],0);
 const c=k=>R.map(rs=>du(rs,k)?tong(rs,k):null);
 const tb=R.map(rs=>{
  if(!du(rs,'tang_fl_tb_nick')||!du(rs,'nick_doc'))return null;
  const mau=tong(rs,'nick_doc');
  return mau?Math.round(100*rs.reduce((s,r)=>s+r.tang_fl_tb_nick*r.nick_doc,0)/mau)/100:null});
 const pl=R.map(rs=>{
  if(!du(rs,'ok24')||!du(rs,'loi24'))return null;
  const loi=tong(rs,'loi24'),luot=tong(rs,'ok24')+loi;
  return luot?Math.round(100*loi/luot):null});
 const thieu=R.flatMap((rs,i)=>{
  const may=rs.flatMap((r,j)=>r?[]:[DS_MAY[j].ma]);
  return may.length?[`${ng[i].slice(8,10)}/${ng[i].slice(5,7)} thiếu ${may.join(', ')}`]:[]});
 const view=theoMay.map((m,i)=>({ten:DS_MAY[i].ma,mau:MAU[i%MAU.length],v:ng.map(n=>m.get(n)?.view_tv??null)}));
 DO_HTML=`<div class="nho" style="margin:14px 4px 6px">📈 Đo theo ngày · ${ng.length} ngày</div>`+
  (!ng.length?'<div class="nho">Chưa nhận được số biểu đồ.</div>':'')+
  (thieu.length?`<details class="nho" data-k="do-thieu"><summary>${thieu.length} ngày thiếu máy trong số cả cụm</summary>${thieu.join(' · ')}</details>`:'')+
  bd('Follower tăng mỗi ngày',ng,[{ten:'+fl/ngày',v:c('tang_fl_1n')}],{cot:1,tu0:1})+
  bd('Follow tăng mỗi nick mỗi ngày',ng,[{ten:'+fl/nick',v:tb}],{tu0:1})+
  bd('Tổng follower',ng,[{ten:'tổng fl',v:c('tong_fl')}])+
  bd('Đăng bài 24 giờ',ng,[{ten:'✅ ok',v:c('ok24')},{ten:'❌ lỗi',v:c('loi24'),mau:'#ef4444'}],{cot:1})+
  bd('Tỷ lệ lỗi đăng (%)',ng,[{ten:'% lỗi',v:pl}],{tu0:1})+
  bd('Số nick',ng,[{ten:'nick',v:c('nick_doc')},{ten:'bật lịch',v:c('bat_lich')},{ten:'đứng im',v:c('dung_yen')}],{tu0:1})+
  bd('Qua mốc so với đầu kỳ 7 ngày',ng,[{ten:'≥100 fl',v:c('moc100')},{ten:'≥1k fl',v:c('moc1k')}],{tu0:1})+
  bd('Lượt xem tăng thêm mỗi 24 giờ · từng máy',ng,theoMay.map((m,i)=>({ten:DS_MAY[i].ma,mau:MAU[i%MAU.length],v:ng.map(n=>m.get(n)?.view_tang??null)})),{tu0:1})+
  bd('Lượt xem trung vị mỗi video · từng máy',ng,view,{tu0:1})+
  '<div class="nho">Trung vị là bài đứng giữa của các bài 1–7 ngày tuổi nên ít nhúc nhích. Muốn biết view có lên không, xem biểu đồ tăng thêm.</div>';
 dat(document.getElementById('do'),DO_HTML)}
let LO_HTML='';
function veLo(ds){const R=[];ds.forEach((d,i)=>(d&&d.ds||[]).forEach(x=>R.push({...x,m:DS_MAY[i].ma})));R.sort((a,b)=>a.lo<b.lo?1:-1);
 const tt=x=>!x.dang_nhap?'⏳ chưa đăng nhập':!x.bat_lich?'🛁 đang ngâm':!x.bai_ok?'⏳ chờ bài đầu':'';
 LO_HTML=`<details class="the" data-k="lo"><summary style="color:inherit"><b>🆕 Nick mới theo lô</b> <span class="nho">(14 ngày · chạm để mở)</span></summary>`+R.map(x=>{const pl=(x.bai_ok+x.bai_loi)?Math.round(100*x.bai_loi/(x.bai_ok+x.bai_loi)):0;
  return`<div class="dong"><b>${x.lo.slice(8,10)}/${x.lo.slice(5,7)}</b> · ${x.m} · ${x.nick} nick <small>#${x.id}</small> ${tt(x)?'<span class="nhan n-chay">'+tt(x)+'</span>':''}
  <div class="nho">Cả lô · đăng thành công ${f(x.bai_ok)}, lỗi ${f(x.bai_loi)}${pl>=10?' ('+pl+'%)':''} · có follow ${x.co_fl}/${x.doc_fl??x.nick} nick đọc được · ${f(x.fl_ngay,2)} follow/nick/ngày
  ${x.so_24h?' · '+f(x.pt_0view,1)+'% trong '+f(x.so_24h)+' bài từ 24 giờ không có lượt xem':''}</div>
  <div class="nho">Đang bật ${x.bat_lich}/${x.nick} · ${x.bai_do?'Đo được '+f(x.nick_do)+' nick trên kênh hiện tại, '+f(x.khong_xem)+'/'+f(x.bai_do)+' bài từ 24 giờ không có lượt xem, '+f(x.han_che)+' bài bị hạn chế đề xuất':x.bat_lich?'Chưa có số bài đủ 24 giờ trên kênh hiện tại':'Chưa có nick bật lịch'}</div></div>`}).join('')+`</details>`;
 dat(document.getElementById('lo'),LO_HTML)}
function taiLo(){layMay('lo',veLo)}
let AI_HTML='';
function veAI(ds){const t={};ds.forEach(a=>((a&&a.ds)||[]).forEach(r=>{const o=t[r.ngay]||(t[r.ngay]={ngay:r.ngay});['tu_chay','nguoi_dung','chat_web','phu'].forEach(k=>o[k]=(o[k]||0)+(r[k]||0))}));
 const R=Object.values(t).sort((a,b)=>a.ngay<b.ngay?-1:1).slice(-14),ng=R.map(r=>r.ngay),c=k=>R.map(r=>Math.round(r[k]*10)/10);
 if(!R.length){AI_HTML='';return}
 const tb=(a,b)=>{const x=R.slice(a,b).map(r=>r.tu_chay);return x.length?x.reduce((p,q)=>p+q,0)/x.length:0},truoc=tb(-6,-2),nay=R[R.length-1].tu_chay;
 AI_HTML=bd('🤖 Lượt AI mỗi ngày (triệu token, cả cụm)',ng,[{ten:'tự chạy',v:c('tu_chay')},{ten:'bạn hỏi',v:c('nguoi_dung'),mau:'#94a3b8'},{ten:'chat web',v:c('chat_web'),mau:'#10b981'},{ten:'phụ',v:c('phu'),mau:'#f59e0b'}],{cot:1})
  .replace('</h2>',`</h2><div class="nho">Tự chạy hôm nay <b>${f(nay,1)}</b> · TB 4 ngày trước <b>${f(truoc,1)}</b>${truoc?` → <b class="${nay<=truoc?'len':'xuong'}">${nay<=truoc?'giảm':'tăng'} ${f(Math.abs(100*(1-nay/truoc)))}%</b>`:''}</div>`);
 dat(document.getElementById('ai'),AI_HTML)}
function taiAI(){layMay('luot-ai',veAI)}
function taiDo(){layMay('do',(ds,xong)=>{if(xong.every(Boolean))veDo(ds)})}
// 20/12: han muc Claude tung may (5 gio / tuan) — 1 dong tren cung, bam → Chat
function veHMC(ds){const h=document.getElementById('hmc');if(!h)return;const mau=p=>p>=90?'xuong':p>=70?'vang':'len';
 const L=DS_MAY.map((m,i)=>{const d=ds[i];if(!d||!(d.muc||[]).length)return '';const bay=Date.now()/1000,g=x=>x.mo_lai&&bay>=x.mo_lai?'đã mở lại':
  `<b class="${mau(x.dung)}">${Math.round(x.dung)}%</b>${x.mo_lai_chu?' · mở '+x.mo_lai_chu:''}`,ph=d.muc.find(x=>x.ma==='phien'),tu=d.muc.find(x=>x.ma==='tuan');
  return `<div><b>${m.ma}</b> 5 giờ ${ph?g(ph):'?'} · tuần ${tu?g(tu):'?'}</div>`}).filter(Boolean);
 h.hidden=!L.length;if(L.length)h.innerHTML='<span class="nho">🔋 Lượt Claude</span>'+L.join('')}
function taiHMC(){if(ADMIN&&document.getElementById('hmc'))layMay('han-muc',veHMC,15000)}
// 22/12: tien do dang nhap nick moi tung may, 1 dong tren cung (nguoi dung phai hoi chat ~12 lan)
function veDN(ds,xong){const h=document.getElementById('dn');if(!h)return;
 const L=DS_MAY.map((m,i)=>{const d=ds[i];if(!d)return xong&&!xong[i]?'':`<div><b>${m.ma}</b> chưa lấy được số</div>`;
  const L0=d.ds||[],tr=L0.reduce((s,x)=>s+(x.trong||0),0),duoi=tr?` · ${f(tr)} profile trống, chưa gán nick`:'';
  const co=L0.map(x=>({...x,nick:x.nick-(x.trong||0)})),con=co.filter(x=>x.dang_nhap<x.nick),a=co.reduce((s,x)=>s+x.dang_nhap,0),b=co.reduce((s,x)=>s+x.nick,0);
  if(!con.length)return `<div><b>${m.ma}</b> đã vào hết ${f(a)} nick${duoi}</div>`;
  return `<div><b>${m.ma}</b> đã vào <b>${f(a)}/${f(b)}</b> · còn ${f(b-a)} <span class="nho" style="display:inline;font-weight:400">(${con.map(x=>'lô '+x.lo.slice(8,10)+'/'+x.lo.slice(5,7)+': '+f(x.dang_nhap)+'/'+f(x.nick)).join(', ')})</span>${duoi}</div>`}).filter(Boolean);
 h.hidden=!L.length;if(L.length)h.innerHTML='<span class="nho">🔑 Đăng nhập nick mới · 14 ngày</span>'+L.join('')}
function taiDN(){layMay('lo',veDN,15000)}
taiDN();setInterval(()=>{if(document.visibilityState==='visible')taiDN()},300000);
taiHMC();setInterval(()=>{if(document.visibilityState==='visible')taiHMC()},180000);
tai();setInterval(tai,20000);setInterval(()=>{if(document.visibilityState==='visible')taiSau()},60000);document.addEventListener('visibilitychange',tai);
"""


def trang_hom_nay(admin: bool, qua_internet: bool) -> bytes:
    import web_nay   # 25/12: trang gon; ban day du o /chi-tiet
    return web_nay.trang(admin, qua_internet)


def trang_chi_tiet(admin: bool, qua_internet: bool) -> bytes:
    import web_chi_phi as tien, web_hieu_qua as hq
    # 23/12: tinh hinh dang bai len dau; luot Claude + dang nhap nick moi xuong duoi
    than = ('<div id="noi"><div class="tai">Đang tải…</div></div><div id="dn" class="hmc" hidden></div>'
            + ('<a id="hmc" class="hmc" href="{may1}/chat" hidden></a>'.replace("{may1}", _may_dau(qua_internet)) if admin else "") + (tien.HTML if admin else ""))
    return khung("Chi tiết vận hành", than, "app", admin, qua_internet,
                 js=(tien.JS if admin else "") + hq.JS + JS_HOM_NAY, css_them=tien.CSS+hq.CSS+"""
.hmc{display:block;max-width:1180px;margin:0 auto 10px;padding:9px 12px;border-radius:12px;background:#fff;border:1px solid #dde7e8;color:#334155;text-decoration:none;font-size:13.5px;line-height:1.55}
.hmc .nho{display:block;font-weight:600}.hmc b.vang{color:#d97706}.hmc b.len{color:#16a34a}.hmc b.xuong{color:#dc2626}
 .dich10{font-size:14px;line-height:1.55}.tieu10,.hang10{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px}
 .tieu10{justify-content:space-between;color:#11645b}.tieu10 b{font-size:17px}.so10 strong{font-size:28px;color:#103c40}
 .moc10{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin:9px 0;font-size:clamp(10px,2.8vw,13px);color:#526776}
 .moc10 div{padding:7px 3px;border-radius:9px;background:#f0f7f6;text-align:center}.moc10 b{display:block;color:#103c40;font-size:19px}
 .hang10{font-variant-numeric:tabular-nums;padding:7px 0;border-bottom:1px solid #e7eef1}.hang10 a{padding:5px 0}.dich10 details{min-width:0;overflow-wrap:anywhere}
 .dich10 details .nho{margin:6px 0 10px}.dich10 summary{font-size:14px}
 .dh h3{font-size:15px;margin:16px 0 4px}.dh .dong{display:block;font-size:14px;padding:9px 0}
.uu-tien .may-luoi{gap:10px}.uu-tien h2{font-size:17px;margin:0 0 10px}
.trangthai,.nhac{border-radius:12px;padding:12px;font-size:14px;background:#e9f6f1;color:#12574d;line-height:1.6;overflow-wrap:anywhere}
.trangthai b{display:block;font-size:16px}.trangthai .so-loi{font-weight:600;margin:4px 0}
.nhac{background:#fff6e2;color:#754100}.gap{background:#fff0ec;color:#882d1a}
.trangthai summary{font-size:13px;color:inherit;min-height:34px;padding:7px 0 0}
.trangthai details{border-color:currentColor;margin:9px 0 0}
.dh summary{line-height:1.6}.dh .nho{overflow-wrap:anywhere}
#noi{max-width:1180px;margin:auto}.tong{background:#123c43;color:white;padding:18px}.tong .lon{color:#a5f3d0;margin:6px 0}
.buoc{display:flex;justify-content:space-between;align-items:center;color:#125d55;text-decoration:none;font-weight:650}
.buoc span{font-size:22px}section details{border-top:1px solid #e7eef1;margin-top:9px}
details summary{padding:12px 0;min-height:44px;font-weight:600;color:#164e63}
section.the{padding-bottom:8px}section.tong{padding:clamp(14px,2vw,26px);background:#103c40}
.kpi,.cot{display:flex;justify-content:space-between;align-items:center;gap:5px}
.kpi{margin:14px 0}.kpi b{display:block;font-size:clamp(20px,5.6vw,38px);line-height:1.25;font-variant-numeric:tabular-nums}
.kpi div:first-child b{color:#86efcd}.kpi span,.dau-so{font-size:clamp(11px,2.8vw,14px);color:#d5ebe8}
.kpi div{flex:1}.kpi div:last-child{text-align:right}.kpi div:nth-child(2){text-align:center}
.cot{font-size:clamp(12px,3.2vw,15px)}.cot b{color:#087460}.moc{font-size:14px;margin-top:12px}
.thang{height:7px;border-radius:8px;background:#e9846f;display:flex;overflow:hidden;margin:7px 0}
.thang i:first-child{background:#0d9279}.thang i+i{background:#dbe4ec}
.som{color:#824312;background:#fff5e1;padding:8px 10px;border-radius:8px;font-size:13px;margin:10px 0}
.may-luoi,.viec,#do{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));column-gap:16px;align-items:start}
#do>.nho{grid-column:1/-1}
.may,.viec a{min-width:0}.viec a{font-size:14px;padding:8px 14px;min-height:48px}
.may h2{font-size:18px}.may .nho{line-height:1.6}.may details[open]{padding-bottom:12px}
@media(min-width:900px){main{padding:24px}.may{padding:20px}.kpi{max-width:850px}.viec a{font-size:16px}
.dau-trang{display:grid;grid-template-columns:1fr 1fr;gap:16px}.dau-trang>div{min-width:0}
.dau-trang .tong{display:flex;flex-direction:column;justify-content:center}.dau-trang .kpi b{font-size:clamp(23px,2.5vw,32px)}
.dau-trang .kpi{margin:26px 0}.dau-trang .moi{margin-top:24px}.dau-trang .dau-so{line-height:1.65}}
.moi{margin-top:15px;border-top:1px solid #ffffff30;padding-top:13px;display:flex;align-items:center;gap:4px;font-size:14px}
.moi>*{flex:1}.moi div{text-align:right}.moi span,.moi small{color:#b7ddd6}.moi small{display:block}
.tuoi{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
.tuoi td,.tuoi th{text-align:right;border-bottom:1px solid #e6eeee;padding:8px 0}
.tuoi th{font-size:12px;color:#506470}.tuoi :first-child{text-align:left}
.tuoi+.nho{margin-top:6px}.may details summary{font-size:14px}
.may,.buoc{border:1px solid #dde7e8;box-shadow:none}.may h2{flex-wrap:wrap}
.luuy{color:#995006;font-size:13px;font-weight:600;margin-bottom:8px}
.som div{padding-top:4px}.may .som{line-height:1.5}
@media(min-width:740px){.viec{grid-template-columns:repeat(3,1fr)}.moi{max-width:850px}.moi small{display:inline;margin-left:4px}}
@media(max-width:739px){.viec{grid-template-columns:1fr 1fr;gap:7px;margin-bottom:12px}.viec a{font-size:13px;padding:6px 10px;margin:0;line-height:1.3}.viec a:first-child{grid-column:1/-1}.moi{font-size:12px}}
@media(max-width:360px){main{padding:8px}.the{padding:10px}.kpi span{font-size:10.5px}}
""")


# ---------- trang Nghien cuu (12/12): chu de · thi nghiem · tai lieu — so do web_do.py tinh, khong ton luot AI ----------
CSS_NC = """
.chon{display:flex;gap:6px;margin:0 0 12px;overflow-x:auto;scrollbar-width:none}.chon::-webkit-scrollbar{display:none}.chon button{flex:none;border:0;border-radius:18px;padding:8px 14px;font-size:14px;background:#e2e8f0;color:#0f172a}
.chon button.on{background:#125d55;color:#fff}
.goiy{border:1px solid #d7e7e2;border-radius:14px;padding:14px;margin-top:12px;font-size:14px}
.goiy h2{color:#116556}.goiy small{font-weight:400;color:#64748b}
.goiy .dong{line-height:1.5}.goiy .dong:last-child{padding-bottom:0}
.danh-sach summary{min-height:44px}.danh-sach .dong summary{display:block}
.danh-sach .dong summary:before{margin-right:6px}
main{overflow-wrap:anywhere}main>.chon,main>#noi{max-width:1180px;margin-inline:auto}
.chon{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.chon button{min-height:44px;border-radius:10px;padding:6px;cursor:pointer}
@media(max-width:560px){.chon{grid-template-columns:repeat(2,1fr)}}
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
.gm-nut{display:flex;gap:8px}.gm-nut .nut{flex:1}.gm-v{border-top:1px solid #f1f5f9}.gm summary{min-height:48px;line-height:1.6}
"""

from web_thi_nghiem import JS_TN  # noqa: E402  (22/12: muc Thu nghiem, ham veTN)
JS_NC = r"""
const f=(n,d=0)=>n==null?'–':Number(n).toLocaleString('vi-VN',{maximumFractionDigits:d}),$=s=>document.querySelector(s),
 e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let MUC=new URLSearchParams(location.search).get('muc')||localStorage.nc_muc||'cd',DL={};
const NHAN={thang:['✅ THẮNG','n-thang'],thua:['❌ THUA','n-thua'],trai_chieu:['↕ Trái chiều','n-ngang'],ngang:['Chưa rõ khác biệt','n-ngang'],
 lech_san:['⚖️ Hai nhóm lệch sẵn, chưa kết luận được','n-ngang'],dinh_cheo:['Dính thử nghiệm khác, chưa kết luận được','n-ngang'],
 som_thang:['↗ Nghiêng thắng (chưa đủ ngày)','n-som'],som_thua:['↘ Nghiêng thua (chưa đủ ngày)','n-som'],som_trai_chieu:['↕ Trái chiều (sớm)','n-som'],
 dang_chay:['⏳ Đang chạy','n-chay'],thieu_so:['… Chưa đủ số','n-ngang']};
function chon(m){MUC=m;localStorage.nc_muc=m;document.querySelectorAll('.chon button').forEach(b=>b.classList.toggle('on',b.dataset.m===m));ve()}

function deXuat(ds){
 return `<section class="the danh-sach"><h2>Tăng đều qua hai kỳ 3 ngày</h2>
 <div class="nho">Tỷ lệ nick tăng cao hơn các nhóm cùng tuổi trên từng máy trong cả hai kỳ. Mỗi kỳ có ít nhất 15 nick giữ nguyên kênh. Cần thử có đối chứng trước khi nhân rộng.</div>
 <div class="ds-cd">${ds.map((d,i)=>{
 const nhom=d?.de_xuat||[];
 return `<div class="goiy"><h2>${e(DS_MAY[i].ma)} <small>${e(ngayGon(d?.ngay_quet))}</small></h2>
 ${!d?.du_quet?'Chưa đủ dữ liệu quét hôm nay':!nhom.length?'Chưa có nhóm đủ điều kiện':nhom.slice(0,5).map(x=>
 `<div class="dong"><b>${e(vn(x.ngach||x.cd))}</b>${x.ngach?' · '+e(vn(x.cd)):''}
 <div class="nho">${f(x.tang)}/${f(x.mau)} nick tăng · ${f(x.nhanh)} tăng từ 10/ngày · ${x.lech>0?'+':''}${f(x.lech,1)} điểm % so với nhóm khác cùng tuổi</div></div>`).join('')}</div>`
 }).join('')}</div>
 <details data-k="tinh"><summary>Cách chọn nhóm</summary><div class="nho">Điểm mỗi kỳ lấy 70% chênh lệch tỷ lệ nick tăng và 30% chênh lệch tỷ lệ tăng từ 30 follow trong 3 ngày. Nhân với số nick chia cho số nick cộng 20 để giảm ảnh hưởng của mẫu nhỏ. Hiện tối đa 5 nhóm có điểm dương cả hai kỳ và bình quân từ 2 điểm, ưu tiên ngách cụ thể.</div></details></section>`
}
let locRaSoat='',raSoatGan=[];
const ngayGon=s=>/^\d{4}-\d\d-\d\d$/.test(s||'')?s.slice(8)+'/'+s.slice(5,7):s||'';
function raSoatHTML(ds){
 raSoatGan=ds;
 const tim=locRaSoat.trim().replace(/^#/,'').toLowerCase();
 const dong=(x)=>`<div class="dong" style="overflow-wrap:anywhere"><b>${nk(x.may,x.pid)} · ${e(x.ten_nho||vn(x.cd)||'Chưa rõ chủ đề')}</b>
  ${x.doi?'<span class="len"> → '+(x.thu?'Thử ':'')+e(vn(x.doi))+'</span>':''}
  <div>${x.tang>0?'+':''}${f(x.tang)} follow/7 ngày · ${f(x.bai)} bài · ${f(x.xem)} lượt xem</div>
  <div class="nho">${e(x.kenh)} · ${f(x.fl)} follow hiện tại · ${e(x.ly_do)}</div>
  ${x.doi?'<div class="nho">'+f(x.so_tang)+'/'+f(x.mau)+' nick ở nhóm đích tăng, trung vị +'+f(x.tv,1)+'/tuần'+(x.goi?'<br>Ngách gợi ý · '+e(x.goi.ten)+' ('+f(x.goi.mau)+' nick, trung vị +'+f(x.goi.tv,1)+')':'')+'</div>':''}</div>`;
 const may=ds.map((d,i)=>{
  const r=d?.ra_soat,ma=DS_MAY[i].ma;
  if(!r||r.loi_doc)return `<div class="the"><b>${e(ma)}</b><div class="nho">Chưa đủ dữ liệu rà soát${r?.loi_doc?' · '+e(r.loi_doc):''}</div></div>`;
  const dsNick=(r.ds||[]).map(x=>({...x,may:ma})), uu=dsNick.filter(x=>x.uu_tien), thu=dsNick.filter(x=>x.thu), theo=dsNick.filter(x=>!x.uu_tien&&!x.thu);
  const khop=x=>!tim||String(x.pid)===tim;
  const hien=(a)=>{const b=a.filter(khop);return b.slice(0,4).map(dong).join('')+(b.length>4?'<details><summary>Xem '+f(b.length-4)+' nick còn lại</summary>'+b.slice(4).map(dong).join('')+'</details>':'')||'<div class="nho">Không có nick phù hợp.</div>'};
  const nhom=(a)=>a.map(x=>`${e(vn(x.cd))} (${f(x.mau)} nick · trung vị ${f(x.tv,1)}/7 ngày)`).join(' · ');
  return `<section class="the danh-sach"><h3>${e(ma)} · ${e(ngayGon(r.tu))} đến ${e(ngayGon(r.den))}</h3>
   <div><b class="xuong">${f(uu.length)} ưu tiên xem đổi</b> · ${f(thu.length)} có hướng thử · ${f(theo.length)} theo dõi</div>
   <div class="nho">${f(r.du)}/${f(r.tong)} nick đủ điều kiện xét · ${f(r.giu)} giữ nguyên · ${f(r.thieu)} mới hoặc thiếu số · ${f(r.loi)} nghi lỗi vận hành</div>
   <details ${uu.length&&(!tim||uu.some(khop))?'open':''}><summary>Ưu tiên xem đổi (${f(uu.length)})</summary>${hien(uu)}</details>
   ${thu.length?`<details ${(!tim&&!uu.length)||(tim&&thu.some(khop))?'open':''}><summary>Có hướng thử (${f(thu.length)})</summary><div class="nho">Chỉ nên thử ít nick, chưa có bằng chứng tăng đều.</div>${hien(thu)}</details>`:''}
   <details ${tim&&theo.some(khop)?'open':''}><summary>Theo dõi thêm (${f(theo.length)})</summary>${hien(theo)}</details>
   <details ${tim&&(r.loi_ids||[]).some(p=>String(p)===tim)?'open':''}><summary>Lỗi vận hành và nhóm chủ đề</summary>
    <div class="nho">Nghi lỗi vận hành · ${(r.loi_ids||[]).filter(p=>!tim||String(p)===tim).map(p=>nk(ma,p)).join(', ')||'chưa có'}</div>
    <div class="nho">Chủ đề mạnh · ${nhom(r.manh||[])||'chưa đủ số'}</div>
    <div class="nho">Chủ đề yếu · ${nhom(r.yeu||[])||'chưa đủ số'}</div>
   </details><details><summary>Cách tính</summary><div class="nho">${e(r.ghi_chu||'')}</div></details></section>`;
 });
 return `<section class="the danh-sach"><h2>Rà soát follow thấp</h2>
  <div class="nho">Chỉ đề xuất, chưa đổi kênh hay lịch. Số liệu từng máy, không dự báo mức tăng.</div>
  <form id="form-ra-soat"><label class="nho">Tra mã nick <input id="tim-ra-soat" inputmode="numeric" placeholder="Ví dụ 369" value="${e(locRaSoat)}" style="display:block;width:100%;max-width:260px;padding:8px;margin:5px 0"></label>
   <button type="submit" class="nut phu">Tra nick</button></form>
  <div class="ds-cd">${may.join('')}</div></section>`;
}
document.addEventListener('input',ev=>{if(ev.target.id==='tim-ra-soat')locRaSoat=ev.target.value});
document.addEventListener('submit',ev=>{if(ev.target.id==='form-ra-soat'){ev.preventDefault();locRaSoat=ev.target.querySelector('input').value;const a=ev.target.closest('section');if(a)a.outerHTML=raSoatHTML(raSoatGan)}});
function veCD(ds){/* gop cac may: cong nick/bai, trung binh co trong so */
 const g=new Map(),ngay=new Set(ds.filter(Boolean).map(d=>d.ngay_quet));
 const coCu=ds.some(d=>d&&!d.ngay_quet);
 if(coCu&&ds.some(d=>d?.ngay_quet)){
  return '<div class="the danh-sach">Chỉ xếp các máy có số mới. Máy còn lại chưa có dữ liệu cùng định dạng.</div>'+veCD(ds.map(d=>d?.ngay_quet?d:null))
 }
 const cungNgay=ngay.size===1&&!ngay.has(undefined);
 ds.forEach((d,i)=>(d?.ds||[]).forEach(x=>{
  if(!g.has(x.chu_de))g.set(x.chu_de,{...x,nick:0,bai:0,_v:0,_1k:0,_fl:0,_nfl:0,_tang:0,_ng:new Map(),_top:[],may:[],chiTiet:[]});
  const o=g.get(x.chu_de),ma=DS_MAY[i].ma;
  o.nick+=x.nick;o.bai+=x.bai;o.may.push(ma);
  if(x.n_view){o._v+=x.n_view;o._1k+=x.pt_1k*x.n_view}
  if(x.fl_ngay!=null&&x.n_fl){o._fl+=x.fl_ngay*x.n_fl;o._nfl+=x.n_fl;o._tang+=x.n_tang??0}
  o.chiTiet.push(`${e(ma)} · ${f(x.n_tang)}/${f(x.n_fl)} nick tăng · Trung vị ${f(x.fl_trung_vi,2)} follow/ngày và ${f(x.view_tv)} lượt xem sau 48 giờ${x.xu_huong_pt==null?'':' · '+(x.xu_huong_pt>0?'+':'')+f(x.xu_huong_pt,1)+'% so với tuần trước'}`);
  if(x.theo_tuoi?.length)o.chiTiet.push('Tuổi từ bài đầu · '+x.theo_tuoi.map(a=>`${e(a.nhom)} ngày · ${f(a.tang)}/${f(a.mau)} tăng, ${f(a.nhanh)} tăng từ 10/ngày`).join('<br>'));
  (x.ngach||[]).forEach(n=>{
    if(!o._ng.has(n.ngach))o._ng.set(n.ngach,{ngach:n.ngach,nick:0,_f:0,_n:0});
    const q=o._ng.get(n.ngach);q.nick+=n.nick;
    if(n.fl_ngay!=null&&n.n_fl){q._f+=n.fl_ngay*n.n_fl;q._n+=n.n_fl}
  });
  o._top.push(...(x.top_nick||[]).map(t=>({...t,may:ma})))
 }));
 const R=Array.from(g.values(),o=>({...o,pt_1k:o._v?o._1k/o._v:null,fl_ngay:cungNgay&&o._nfl?o._fl/o._nfl:null,
    tyLe:cungNgay&&o._nfl?100*o._tang/o._nfl:null})).sort((a,b)=>(b.tyLe??-1)-(a.tyLe??-1)||b._nfl-a._nfl);
 const lon=R.filter(o=>o._nfl>=15),nho=R.filter(o=>o._nfl<15);
 const dong=o=>`<details class="dong"><summary style="color:inherit"><b>${e(vn(o.chu_de))}</b>
 <div class="nho">${o.tyLe==null?'Chưa đủ số so sánh':`<b class="len">${f(o.tyLe,1)}%</b> tăng · ${f(o._tang)}/${f(o._nfl)} nick · TB ${f(o.fl_ngay,2)} follow/ngày`}</div>
 <div class="thanh"><i style="width:${o.tyLe||0}%;background:#0f8a77"></i></div></summary>
 <div class="nho">${o.chiTiet.join('<br>')}<br>${f(o.pt_1k,1)}% bài đạt 1.000 lượt xem sau 48 giờ</div>
 ${o._ng.size?`<div class="nho" style="margin-top:6px">Ngách · ${[...o._ng.values()].sort((a,b)=>b._n-a._n).map(q=>`${e(vn(q.ngach))} <b>${q.nick}</b> nick${q._n&&cungNgay?' · '+f(q._f/q._n,1)+' follow/ngày ('+q._n+' nick có số)':''}`).join(' | ')}</div>`:''}
  ${o._top&&o._top.length?`<div class="nho">Nick mạnh nhất: ${o._top.sort((a,b)=>b.fl_ngay-a.fl_ngay).slice(0,3).map(t=>`${nk(t.may,t.pid)} (${t.may}) +${f(t.fl_ngay,1)}/ngày ${e(t.kenh||'')}`).join(' · ')}</div>`:''}
  ${o.nhan_cu?`<div class="nho">Nhãn cũ lúc gắn kênh: ${Object.entries(o.nhan_cu).map(([k,v])=>e(vn(k))+' '+v).join(', ')}</div>`:''}
  <div class="nho" style="margin-top:6px">Trọng số đăng: <b>${o.trong_so??'–'}</b> · ${o.bai} bài/10 ngày · máy ${[...new Set(o.may)].join(', ')}${o.ly_do?'<br>📝 '+e(o.ly_do):''}</div></details>`;
 const d0=ds.find(x=>x)||{},th=[].concat(...ds.map(d=>d?d.dang_thu||[]:[])),ls=[].concat(...ds.map(d=>d?d.lich_su||[]:[])).slice(0,10);
 const no=[].concat(...ds.map((d,i)=>d?(d.nick_no||[]).map(x=>({...x,may:DS_MAY[i].ma})):[])).sort((a,b)=>b.fl_ngay-a.fl_ngay).slice(0,12);
 const lech=ds.reduce((a,d)=>a+(d?d.lech_nhan||0:0),0),tsn=ds.reduce((a,d)=>a+(d?d.so_nick||0:0),0);
 return raSoatHTML(ds)+deXuat(ds)+`<div class="the danh-sach"><h2>Tỷ lệ nick tăng follow trong 3 ngày</h2>
 <div class="nho">${cungNgay?'Đến '+e(d0.ngay_quet):'Thiếu hoặc lệch ngày quét, xem riêng từng máy'} · ${ds.filter(Boolean).length}/${ds.length} máy. Xếp theo tỷ lệ tăng trong nhóm có từ 15 nick đủ số. Tuổi nick và lịch đăng có thể khác nhau. Chạm để xem từng máy và ngách.</div>
 <div class="ds-cd">${lon.map(dong).join('')}</div></div>`+
  `<details class="the" data-k="nho"><summary>Chưa đủ 15 nick có số (${nho.length} chủ đề)</summary>${nho.map(dong).join('')}</details>`+
  (no.length?`<details class="the" data-k="noi-bat"><summary>Nick nổi bật trong 3 ngày</summary>${no.map(x=>`<div class="dong"><b>${nk(x.may,x.pid)}</b> ${x.may} · <b>+${f(x.fl_ngay,1)} follow/ngày</b> · ${e(vn(x.chu_de)||'?')} › ${e(vn(x.ngach)||'?')}<br><small>${e(x.kenh||'')}${x.nhan_cu&&x.nhan_cu!==x.chu_de?' · nhãn cũ: '+e(vn(x.nhan_cu)):''}</small></div>`).join('')}</details>`:'')+
  (th.length?`<details class="the"><summary>📋 Danh sách chủ đề thử (${th.length})</summary>${th.map(x=>`<div class="dong"><b>${e(vn(x.chu_de))}</b> <span class="nhan ${x.trang_thai==='bo'?'n-ngang':'n-chay'}">${e(x.trang_thai)}</span><br><small>từ ${e(x.bat_dau_thu||x.bat_dau||'')} · ${e(x.ly_do||'')}</small></div>`).join('')}</details>`:'')+
  (ls.length?`<details class="the"><summary>🕘 Thay đổi chủ đề gần đây</summary>${ls.map(x=>`<div class="dong"><b>${e(vn(x.chu_de))}</b>: ${e(x.tu)} → ${e(x.toi)}<br><small>${e(x.ngay)} · ${e(x.so_lieu||'')}</small></div>`).join('')}</details>`:'')+
  `<div class="nho">Số lúc ${e(d0.luc||'')} · trọng số cập nhật ${e(d0.cap_nhat_trong_so||'?')}</div>`}
function veTL(ds){
 const tl=[],db=[],stNg=[],ngNo=[],sk=[];
 ds.forEach((d,i)=>{if(!d)return;const m=DS_MAY[i];
  (d.tai_lieu||[]).forEach(x=>tl.push({...x,m}));
  if(d.don_bay&&d.don_bay.noi_bat)db.push({...d.don_bay,m});
  (d.studio_ngach||[]).forEach(x=>stNg.push({...x,may:m.ma}));
  (d.ngach_dang_len||[]).forEach(x=>ngNo.push({...x,may:m.ma}));
  if(d.san_kenh_no&&d.san_kenh_no.luc)sk.push({...d.san_kenh_no,m})});
 for(let i=stNg.length-1;i>=0;i--)if(!(stNg[i].so_du>=3))stNg.splice(i,1); stNg.sort((a,b)=>b.fl_1k_tv-a.fl_1k_tv||b.so_du-a.so_du);
 const nb=x=>Array.isArray(x)?x.map(y=>`<li>${e(typeof y==='string'?y:JSON.stringify(y))}</li>`).join(''):`<li>${e(typeof x==='string'?x:JSON.stringify(x))}</li>`;
 return (stNg.length?`<div class="the"><h2>Follow trên 1.000 lượt xem · Studio</h2><div class="nho">Xếp theo trung vị từng nick có từ 1.000 lượt xem được đo trên kênh hiện tại. Mẫu chọn lọc.</div>${stNg.slice(0,10).map(x=>`<div class="dong"><b>${e(vn(x.chu_de))} › ${e(vn(x.ngach))}</b> (${e(x.may)})<br><small><b>${f(x.fl_1k_tv,2)} follow/1.000</b> · ${f(x.co_follow)}/${f(x.so_du)} nick có follow mới</small></div>`).join('')}</div>`:'')+
  ((ngNo.length||sk.length)?`<div class="the"><h2>🔥 Ngách đang nổ & Kênh anh em mới săn</h2>${ngNo.slice(0,6).map(x=>`<div class="dong"><b>${e(vn(x.ngach))}</b> (${e(x.may)}) · ${x.so_video} video nổ · ${f(x.view_tong)} view${x.fl_moi_studio!=null?' · +'+f(x.fl_moi_studio)+' fl Studio':''}</div>`).join('')}${sk.map(s=>`<div class="dong"><b>Săn kênh nổ (${e(s.m.ma)})</b> · ${e(s.luc)} · chấm ${s.da_cham||0} → đạt <b>${s.dat||0}</b>${(s.kenh_dat||[]).slice(0,5).map(k=>`<br><small>✅ <a href="${e(k.link)}" target="_blank">${e(k.handle||k.ten)}</a> (${f(k.trung_vi)} view/video${k.chu_de_lon&&k.chu_de_lon!=='?'?' · '+e(vn(k.chu_de_lon))+(k.ngach_nho&&k.ngach_nho!=='?'?' › '+e(vn(k.ngach_nho)):''):''})</small>`).join('')}</div>`).join('')}</div>`:'')+
  db.map(d=>`<div class="the"><h2>💡 Phát hiện đòn bẩy +fl — ${d.m.ma}</h2><div class="nho">${e(d.luc||'')} · ${f(d.n_nick)} nick · +fl TB ${f(d.tb,2)} · đứng im ${f(d.pt_dung_im,1)}%</div><ul style="padding-left:18px;margin:6px 0">${nb((Array.isArray(d.noi_bat)?d.noi_bat:[d.noi_bat]).map(x=>typeof x==='string'?vnCau(x):x))}</ul></div>`).join('')+
  `<div class="the"><h2>📚 Tài liệu nghiên cứu</h2>${tl.map(x=>`<a class="dong" href="${x.m.goc}/xem?f=${encodeURIComponent(x.rel)}">${e(x.tieu_de)}<br><small>${x.m.ma} · ${e(x.nhom)} · ${e(x.luc)}</small></a>`).join('')||'<div class="nho">Chưa có.</div>'}</div>`}
// 24/12 lam lai muc Gemini: o nhap co dinh (khong bi ve lai luc dang go), viec dang chay tu cap nhat, ket qua gon theo tung chu de
let GMD=null,GMB={},GMH=0,GMX={};   // GMD = so moi nhat tung may, GMB = trang thai nut tung kenh, GMX = viec dang theo doi
const gmChay=x=>x.trang_thai==='cho'||x.trang_thai==='dang_chay',gmKhoa=x=>x.noi_dung+'|'+(x.luc||x.ly_do||'');
function gmViec(ds){const m=new Map();ds.forEach((d,i)=>d&&(d.hang_doi||[]).forEach(x=>{x={...x,may:DS_MAY[i].ma};const k=gmKhoa(x),c=m.get(k),
  diem=y=>(y.trang_thai==='xong'?'2':y.trang_thai==='dang_chay'?'1':'0')+(y.xong_luc||'');if(!c||diem(x)>diem(c))m.set(k,x)}));
 const theo=new Map();[...m.values()].sort((a,b)=>(b.luc||'').localeCompare(a.luc||'')).forEach(x=>{const k=x.noi_dung.trim().toLowerCase();
  if(gmChay(x)){theo.set('c|'+gmKhoa(x),x);return}
  if(!theo.has(k))theo.set(k,x)});   // cung 1 chu de: chi hien lan moi nhat
 return[...theo.values()]}
const gmGio=s=>{const t=new Date(String(s||'').replace(' ','T'));if(isNaN(t))return'';const p=Math.max(0,Math.round((Date.now()-t)/60000));return p<1?'vừa xong':p<60?p+' phút trước':p<1440?Math.floor(p/60)+' giờ trước':Math.floor(p/1440)+' ngày trước'};
const gmLink=k=>`<a href="https://www.youtube.com/${String(k.handle||'').startsWith('@')?e(k.handle)+'/shorts':'channel/'+encodeURIComponent(k.cid)}" target="_blank" rel="noopener">${e(k.handle||k.ten||k.cid)}</a>`;
function gmKenh(k,x,phu){   // k = kenh trong ket qua, x = ban ghi duyet (co nut) neu co
 const t=GMB[k.cid]||{},q=x&&x.quyet;
 return `<div class="gm-k"><b>${gmLink(k)}</b>${k.trung_vi!=null?` <small>~${f(k.trung_vi)} view/video</small>`:''}${k.sub!=null?` <small>· ${f(k.sub)} sub</small>`:''}
 ${phu?`<div class="nho">${e(phu)}</div>`:''}
 ${q?`<span class="nhan ${q==='ok'||q==='dung'?'n-thang':'n-ngang'}">${{ok:'✅ Đã chọn dùng',dung:'✅ Đang có nick dùng',khong:'Không dùng được'}[q]||'Đã bỏ'}</span>${q==='khong'&&x.vuong?` <small>${e(x.vuong)}</small>`:''}`
  :x&&x.dat&&ADMIN?`<div class="gm-nut"><button class="nut" onclick="duyetGm('${x.goc}','${e(x.cid)}','ok')">✅ Dùng</button><button class="nut phu" onclick="duyetGm('${x.goc}','${e(x.cid)}','bo')">✖ Bỏ</button></div>`:''}
 ${t.tb?`<div class="nho" role="status">${e(t.tb)}</div>`:''}</div>`}
function veGM(ds){
 const st=(ds.find(x=>x&&x.trang_thai)||{}).trang_thai||{},g4=st.gemini4||{},qt=st.yt_quota||{};
 const khs=new Map();ds.forEach((d,i)=>d&&(d.kenh_xem||[]).forEach(x=>{const c=khs.get(x.cid);if(!c||(!c.quyet&&x.quyet)||(!!c.quyet===!!x.quyet&&(x.luc||'')>(c.luc||'')))khs.set(x.cid,{...x,may:DS_MAY[i].ma,goc:DS_MAY[i].goc})}));
 khs.forEach((x,c)=>{if((GMB[c]||{}).q)x.quyet=GMB[c].q});
 const kx=[...khs.values()].sort((a,b)=>(b.luc||'').localeCompare(a.luc||'')),viec=gmViec(ds),chay=viec.filter(gmChay),xong=viec.filter(x=>!gmChay(x));
 const cho=kx.filter(x=>x.dat&&!x.quyet&&x.de_bai),tuDung=kx.filter(x=>x.dat&&!x.quyet&&!x.de_bai),quyet=kx.filter(x=>x.quyet),loai=kx.filter(x=>!x.dat&&!x.quyet);
 const ngach=x=>[vn(x.chu_de_lon),vn(x.ngach_nho)].filter(Boolean).join(' › ');
 const the1=x=>{const dat=x.kenh_dat||[],tk=x.tham_khao||[],kho=x.kho_co||[],lech=x.bo_vi||[],k=gmKhoa(x);
  const con=dat.filter(c=>!(khs.get(c.cid)||{}).quyet).length;
  const kl=dat.length?`<span class="nhan n-thang">${dat.length} kênh dùng được${con&&con<dat.length?', còn '+con+' chưa chọn':''}</span>`
   :x.kieu==='kenh'&&!x.thong_ke?`<span class="nhan n-ngang">đã xem kênh</span>`
   :`<span class="nhan n-ngang">Chưa có kênh dùng được</span>${tk.length?` <small>${tk.length} kênh để tham khảo</small>`:''}`;
  return `<details class="gm-v" data-k="gmv-${e(k)}"><summary><span><b>${e(x.ten_gon||x.noi_dung)}</b><br>${kl} <small>· ${gmGio(x.xong_luc||x.luc)}</small></span></summary>
  ${(x.kenh_mau||[]).map(c=>gmKenh(c,null,'Kênh bạn gửi'+(c.vuong?.length?'. Không dùng thẳng được: '+c.vuong.join('; '):''))).join('')}
  ${dat.map(c=>gmKenh(c,khs.get(c.cid),(c.bang_chung||[])[0])).join('')}
  ${tk.length?`<h3>Để tham khảo, không đăng được</h3>${tk.map(c=>gmKenh(c,null,c.ly_do)).join('')}`:''}
  ${kho.length?`<h3>Đã có sẵn trong kho</h3><div class="nho">${kho.map(gmLink).join(' · ')}</div>`:''}
  ${!dat.length&&!tk.length?`<div class="nho">${e(x.ket_qua||'')}</div>`:''}
  ${x.nhan_xet?`<h3>Gemini nhận xét</h3><div class="nho">${e(x.nhan_xet)}</div>`:''}
  <details data-k="gmc-${e(k)}"><summary>Máy đã tìm thế nào</summary><div class="nho">${e(x.ket_qua||'')}${x.tu_khoa?'<br>Từ khóa: '+e(x.tu_khoa.join(' · ')):''}${lech.length?'<br>Lệch đề: '+lech.map(c=>e(c.handle)+' ('+e(c.ly_do)+')').join('; '):''}</div></details>
  ${ADMIN?`<button class="nut phu" onclick="giaoGm(this,${e(JSON.stringify(x.noi_dung))})">🔄 Tìm lại</button>`:''}</details>`};
 const muc=(k,ten,h)=>h?`<details data-k="gmm-${k}"><summary>${ten}</summary>${h}</details>`:'';
 const bns=[].concat(...ds.map((d,i)=>d?(d.bung_no||[]).map(x=>({...x,may:DS_MAY[i].ma})):[]));
 const nguon=g4.giao_tran?(g4.giao_con?`✅ Gemini sẵn sàng · còn ${f(Math.max(0,g4.giao_tran-g4.giao_da_dung))} lượt hôm nay`:'⏸ Hết lượt Gemini 4 hôm nay, việc giao sẽ dùng bản nhẹ hơn'):(st.loi?'⚠ Chưa đọc được trạng thái Gemini':'');
 return (chay.length?`<div class="the"><h2>⏳ Đang làm</h2>${chay.map(x=>`<div class="gm-k"><b>${e(x.noi_dung)}</b><div class="nho" role="status">${x.trang_thai==='cho'?(e(x.ket_qua||'')||'Đang chờ tới lượt'):e(x.ket_qua||'Đang chạy')}${x.trang_thai==='dang_chay'&&x.chay_luc?' · bắt đầu '+gmGio(x.chay_luc).replace('vừa xong','vừa rồi'):''}</div>
   ${x.trang_thai==='dang_chay'?`<div class="thanh"><i style="width:${gmPt(x.ket_qua)}%"></i></div>`:''}${ADMIN&&x.trang_thai==='cho'&&x.lan_thu?`<button class="nut phu" onclick="giaoGm(this,${e(JSON.stringify(x.noi_dung))})">🔄 Thử ngay</button>`:''}</div>`).join('')}</div>`:'')+
  (cho.length?`<div class="the"><h2>👉 Chờ bạn chọn (${cho.length})</h2>${cho.map(x=>gmKenh(x,x,`“${x.de_bai}”${ngach(x)?' · '+ngach(x):''}${x.co_watermark?' · ⚠ dính logo':''}${x.ly_do?'. '+x.ly_do:''}`)).join('')}</div>`:'')+
  `<div class="the"><h2>Kết quả đã tìm</h2>${xong.map(the1).join('')||'<div class="nho">Chưa có. Gõ một chủ đề ở trên để bắt đầu.</div>'}</div>`+
  `<details class="the" data-k="gmm"><summary>Việc máy tự làm và trạng thái</summary><div class="nho">${nguon}${qt.con!=null?`<br>YouTube: còn ${f(qt.con)}/${f(qt.tran)} lượt tìm hôm nay`:''}${g4.han_tuan!=null?`<br>Tài khoản Pro: còn ${Math.round(g4.han_tuan*100)}% hạn mức tuần`:''}<br>Đã xem video của ${f(st.da_xem||0)} kênh</div>
  ${muc('tu',`Máy tự tìm, Gemini cho qua (${tuDung.length})`,tuDung.map(x=>gmKenh(x,x,ngach(x)+(x.ly_do?'. '+x.ly_do:''))).join(''))}
  ${muc('q',`Kênh đã chọn hoặc bỏ (${quyet.length})`,quyet.map(x=>gmKenh(x,x,ngach(x))).join(''))}
  ${muc('l',`Gemini tự loại (${loai.length})`,loai.map(x=>gmKenh(x,null,x.ly_do)).join(''))}
  ${muc('n',`Video nổ vừa xem (${bns.length})`,bns.map(x=>`<div class="gm-k"><b>${nk(x.may,x.pid)}</b> (${e(x.may)}) · ${f(x.tiktok_view)} view · ${e(vn(x.chu_de))}<div class="nho">3 giây đầu: ${e(x.hook_3s||'')}<br>Vì sao nổ: ${e(x.vi_sao_viral||x.loi||'')}</div></div>`).join(''))}</details>`}
function gmPt(s){const m=/Bước (\d)\/4(?:.*?(\d+)\/(\d+))?/.exec(s||'');if(!m)return 5;const b=+m[1],p=m[3]>0?m[2]/m[3]:0;return Math.round([0,4,8,25,35][b]+[0,0,17,0,63][b]*p)}
function gmBao(t){const o=$('#gm_tb');if(o)o.textContent=t}
function gmVe(){if(MUC==='gm'&&GMD&&$('#gm_than'))dat('#gm_than',veGM(GMD))}
// sua so dang nho (ca ban luu tren dien thoai) → mo lai muc khong hien kenh vua chon nhu chua chon
function gmLuu(i,d){if(!GMD)GMD=DS_MAY.map(()=>null);GMD[i]=d;try{localStorage.setItem('v1|'+DS_MAY[i].goc+'|gemini',JSON.stringify(d))}catch(x){}}
function gmHoi(ngay){clearTimeout(GMH);if(MUC!=='gm')return;
 const hen=()=>{const c=GMD?gmViec(GMD).filter(gmChay):[];c.forEach(x=>GMX[gmKhoa(x)]=1);if(c.length)GMH=setTimeout(()=>gmHoi(1),c.some(x=>x.trang_thai==='dang_chay')?5000:15000)};
 if(!ngay)return hen();if(document.visibilityState!=='visible')return;   // mo lai man hinh thi hoi tiep
 const ac=new AbortController(),h=setTimeout(()=>ac.abort(),20000);
 return fetch(DS_MAY[0].goc+'/app/api/gemini',{cache:'no-store',signal:ac.signal}).then(r=>{if(!r.ok)throw r.status;return r.json()}).then(d=>{gmLuu(0,d);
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
function moGM(){const noi=$('#noi');if($('#gm_than'))return;noi._h=null;noi.dataset.muc='gm';
 noi.innerHTML=`<div class="gm">${ADMIN?`<form class="the" onsubmit="themGm(event)"><h2>Tìm kênh theo chủ đề</h2><input id="gm_in" maxlength="300" enterkeyhint="search" autocomplete="off" placeholder="Ví dụ: sửa đồ cũ" aria-label="Chủ đề hoặc link kênh"><div class="nho">Gõ chủ đề, hoặc dán link kênh YouTube để tìm kênh giống vậy.</div><button class="nut">Tìm kênh</button><div id="gm_tb" class="nho" role="status"></div></form>`:''}<div id="gm_than"><div class="tai">Đang tải…</div></div></div>`}
function ve(){const api={cd:'chu-de',tn:'thi-nghiem',tl:'nghien-cuu',gm:'gemini'}[MUC]||'chu-de';const k=MUC;
 const fn={cd:veCD,tn:veTN,tl:veTL}[k]||veCD;
 if(k==='gm'){moGM();if(GMD)gmVe();
  layMay(api,ds=>{if(!ds.some(Boolean)){if(!GMD)dat('#gm_than','<div class="the">Chưa nhận được dữ liệu từ máy. <button class="nut" onclick="ve()">Thử lại</button></div>');return}
   GMD=ds.map((d,i)=>d||(GMD&&GMD[i])||null);gmVe();gmHoi()});return}
 clearTimeout(GMH);
 if(DL[k]){$('#noi').dataset.muc=k;dat('#noi',fn(DL[k]),1);return}
 const noi=$('#noi');
 if(noi.dataset.muc!==k){noi.dataset.muc=k;noi._h=null;noi.innerHTML='<div class="tai">Đang tính…</div>'}
 layMay(api,ds=>{if(ds.every(Boolean))DL[k]=ds;if(MUC===k)dat('#noi',ds.some(Boolean)?(ds.every(Boolean)?'':'<div class="the danh-sach">Thiếu dữ liệu từ một máy. Chọn lại mục này để thử lại.</div>')+fn(ds):'<div class="the">Chưa nhận được dữ liệu. Chọn lại mục để thử.</div>')})}
document.querySelectorAll('.chon button').forEach(b=>b.onclick=()=>chon(b.dataset.m));chon(MUC);
setInterval(()=>{if(document.visibilityState==='visible'){DL={};ve()}},600000);
"""


def kiem_gemini() -> dict:
    """23/12: hoi han muc = goi agy CLI / may kia, mat 4–12 giay → nho 20 phut, het han van tra so cu ngay va hoi lai o nen."""
    import cau_hinh_ai, web_do
    return web_do._nho_tam("gem_kiem", 1200, lambda: cau_hinh_ai.kiem(thu_ket_noi=False))


def du_lieu_gemini() -> dict:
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
        if i >= 30 and not (v.get("cho_chon") and cid not in da_duyet_set):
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
        })
    bn = []
    try:
        with open(os.path.join(DA, "data", "nghien_cuu", "gemini_bung_no_moi_nhat.json"), encoding="utf-8") as f:
            bn = (json.load(f) or {}).get("ds") or []
    except (OSError, ValueError):
        pass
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
        diem = (1 if x.get("ten_gon") else 0, x.get("xong_luc") or "", i)
        if k not in tot or diem > tot[k][0]: tot[k] = (diem, x)
    hd = [v[1] for v in sorted(tot.values(), key=lambda v: v[0][2])]
    return {"trang_thai": st, "kenh_xem": kenh_xem, "bung_no": bn[:8], "hang_doi": hd[-15:][::-1]}


def _dong_kho(tep, cid: str) -> dict | None:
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
                    with open(m.t.DANH_GIA, "a", encoding="utf-8") as f:
                        f.write(json.dumps(dg, ensure_ascii=False) + "\n")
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
        import subprocess
        with open(os.path.join(DA, "data", "gemini_yt", "log_hang_doi.txt"), "a", encoding="utf-8") as log:
            subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "gemini_youtube.py"), "hang-doi", "--that"],
                             cwd=DA, stdout=log, stderr=subprocess.STDOUT, creationflags=0x08000000)
    except OSError:
        return {"ok": True, "tb": "Đã nhận nhưng chưa chạy ngay được, máy sẽ làm tối nay."}
    return {"ok": True, "tb": "Đã nhận, đang chạy. Thường mất 2–10 phút, trang tự cập nhật."}


def ten_js() -> str:
    """Bang ten chu de / ngach co dau cho JS: vn("cau ca") → "câu cá"."""
    import chu_de_lon
    return ("const TEN_VN=" + json.dumps(chu_de_lon.bang_ten(), ensure_ascii=False).replace("</", "<\\/")
            + ",vn=s=>TEN_VN[s]||(/ › /.test(s||'')?s.split(' › ').map(x=>TEN_VN[x]||x).join(' › '):s||''),"
            "vnCau=s=>String(s||'').replace(/ = (.+?):(?= \\d+ nick| ≥)/,(m,t)=>': '+vn(t)+',').replace(/ — đủ$/,'').replace(/ fl\\/nick\\/ngày/g,' follow/nick/ngày');\n")


def trang_nghien_cuu(admin: bool, qua_internet: bool) -> bytes:
    than = ('<div class="chon"><button data-m="cd">🎯 Chủ đề</button><button data-m="tn">🧪 Thí nghiệm</button>'
            '<button data-m="tl">💡 Phát hiện</button>' + ('<button data-m="gm">🎬 Gemini YT</button>' if admin else "") + '</div><div id="noi"><div class="tai">Đang tải…</div></div>')
    return khung("Nghiên cứu", than, "nc", admin, qua_internet, js=ten_js() + JS_TN + JS_NC, css_them=CSS_NC)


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
function tai(){if(dangQuyet)return;const so=++dot;layMay('live',(ds,xong)=>{
 if(so!==dot)return;
 const q=[],t=[];ds.forEach((d,i)=>{if(!d)return;Object.entries(d.cho_duyet||{}).forEach(([k,v])=>(v.loai==='quyet'?q:t).push({k,...v,m:DS_MAY[i]}))});
 const the=x=>`<div class="the"><div class="nho">${x.m.ma} · từ ${e(x.tu_ngay)}</div><div style="margin:4px 0 6px"><b>${e(x.viec)}</b></div><div class="nho">Đề xuất: ${e(x.de_xuat)}</div>`+
  (x.ai_tra_loi?`<div class="nho" style="background:#fff6e2;color:#754100;border-radius:10px;padding:8px 10px;margin-top:6px"><b>Bạn đã đồng ý nhưng AI chưa làm xong:</b> ${e(x.ai_tra_loi)}${ADMIN&&x.chat_cu?` <a href="${x.m.goc}/chat?c=${encodeURIComponent(x.chat_cu)}">Trả lời AI</a>`:''}</div>`:'')+
  (ADMIN?`<div id="q-${e(x.m.ma)}-${e(x.k)}"><button class="nut" onclick="quyet('${x.m.goc}','${x.m.ma}','${x.k}','dong_y')">✅ Đồng ý</button> <button class="nut phu" onclick="quyet('${x.m.goc}','${x.m.ma}','${x.k}','khong')">✖ Không</button>
   <a class="nut phu" href="${x.m.goc}/chat?nhap=${encodeURIComponent('Về việc chờ quyết "'+x.k+'" ('+x.viec+'): ')}">💬 Bàn</a></div>`:'')+`</div>`;
 const tuoi=x=>{const n=Math.floor((Date.now()-new Date(x.tu_ngay))/864e5);return n>=3?` · <b class="xuong">đã ${n} ngày</b>`:''};t.sort((a,b)=>(a.tu_ngay||'').localeCompare(b.tu_ngay||''));
 const xongGan=ds.flatMap((d,i)=>(d?.da_lam||[]).map(v=>({...v,may:DS_MAY[i].ma}))).sort((a,b)=>b.luc.localeCompare(a.luc)).slice(0,5);
 const thieu=ds.map((d,i)=>d?'':DS_MAY[i].ma+(xong[i]?' chưa kết nối':' đang tải')).filter(Boolean);
 dat('#noi',(thieu.length?'<div class="the">'+thieu.join(' · ')+'</div>':'')+(q.length?q.map(the).join(''):thieu.length?'':'<div class="the">✅ Không có việc nào cần bạn quyết.</div>')+
  (t.length?`<details class="the" data-k="td"><summary>Đang làm và theo dõi (${t.length})</summary>${t.map(x=>`<div class="dong"><b>${e(x.viec)}</b><br><small>${x.m.ma}${tuoi(x)} · ${x.giao_luc?'Chờ kết quả từ '+e(x.giao_luc.replace('T',' ')):e(x.de_xuat)}</small>${ADMIN&&x.chat_giao?` <a href="${x.m.goc}/chat?c=${encodeURIComponent(x.chat_giao)}">Xem tiến độ</a>`:''}</div>`).join('')}</details>`:'')+
 (xongGan.length?`<details class="the" data-k="ketqua"><summary>Kết quả gần đây</summary>${xongGan.map(x=>`<div class="dong"><small>${e(x.may)} · ${e(x.luc)}</small><br><b>${e(x.viec)}</b><div>${e(x.ket_qua)}</div></div>`).join('')}</details>`:''));
 const b=document.getElementById('so-quyet');if(b){b.hidden=!q.length;b.textContent=q.length}})}
function quyet(goc,may,ma,y){const ghi=y==='dong_y'?prompt('Đồng ý — Claude sẽ làm theo đề xuất. Ghi thêm gì không? (để trống cũng được)',''):'';if(ghi===null)return;
 if(y==='khong'&&!confirm('Không làm việc này?'))return;
 const o=document.getElementById('q-'+may+'-'+ma);if(!o)return;
 ++dot;++dangQuyet;o.querySelector('[role=status]')?.remove();
 const nut=o.innerHTML;o.innerHTML='<span class="nho">⏳ Đang ghi…</span>';
 const baoLoi=tb=>{o.innerHTML=nut+'<div class="nho" role="status">⚠️ '+e(tb)+'</div>'};
 const ac=new AbortController(),han=setTimeout(()=>ac.abort(),35000);
 fetch(goc+'/app/api/quyet',{method:'POST',body:new URLSearchParams({ma,y,ghi:ghi||''}),signal:ac.signal}).then(r=>r.json()).then(d=>{
  if(!d.ok){baoLoi(d.tb||'Chưa ghi được lựa chọn.');return}
  o.innerHTML='<span class="nho">✅ '+e(d.tb)+'</span>'+(d.chat?` <a class="nut phu" href="${goc}/chat?c=${d.chat}">Xem Claude làm</a>`:'')
 }).catch(()=>baoLoi('Chưa xác nhận được. Đang kiểm tra lại…')).finally(()=>{clearTimeout(han);--dangQuyet;setTimeout(tai,1800)})}
function taiKhiMo(){if(document.visibilityState==='visible')tai()}
tai();setInterval(taiKhiMo,30000);document.addEventListener('visibilitychange',taiKhiMo);
"""


def trang_can_quyet(admin: bool, qua_internet: bool) -> bytes:
    return khung("Cần bạn quyết", '<div id="noi"><div class="tai">Đang tải…</div></div>', "quyet", admin, qua_internet, js=JS_QUYET, css_them=".the{overflow-wrap:anywhere}")


# ---------- trang Them ----------
# ---------- muc cua web cu (12/12): "co nhieu tinh nang o web cu hay lam toi hay xem" → dua vao khung app ----------
# 12/12 chuan doanh nghiep (goc nguoi dung): chi giu muc nguoi dung XEM; muc AI dung (bao cao chu, nhat ky, bai hoc, so tay) → Luu tru (admin)
MUC_CU = [("Theo dõi", [("tong", "📈", "Tăng trưởng nick", "Mục tiêu, phễu follower, nick sắp 1.000, cái gì làm nick lên"),
                        ("video", "🎬", "Video & View", "Bài đăng mỗi ngày, view theo ngày và theo tuổi, nick 0 view")]),
          ("Trợ giúp", [("giaithich", "❓", "Giải thích", "Từ khó, cách đọc số, màu đèn")])]
MUC_LUU_TRU = [("baocao", "📄", "Báo cáo cũ", "Bài viết của các phòng AI (đã ngừng viết)"), ("nhatky", "📓", "Nhật ký", "Mọi việc AI đã làm"),
               ("baihoc", "💡", "Bài học", "Luật AI tự rút ra"), ("sotay", "📘", "Sổ tay", "Quy trình công ty")]
TEN_MUC = {"tong": "Tăng trưởng nick"}
# Tang truong nick: bo khoi trung voi tab khac (Hom nay / Nghien cuu / Can quyet) hoac chi AI can
# 25/12: 2 bang xep hang da co o Hom nay (ca cum, bam duoc) → bo ban trung. Dien thoai: nguoi dung bo qua tu 16/12 → an khoi Them, /muc/dienthoai van mo duoc
_BO_KHOI_TONG = ("Video nhiều view nhất", "Tăng mạnh nhất", "Có việc chờ bạn", "Tổng follower theo ngày", "Tự kiểm", "Đèn các phòng", "Chủ đề nào đang ăn", "Thí nghiệm đang chạy")


def _loc_tong(nd: str) -> str:
    import re
    giu = []
    for l in nd.split("\n"):
        hs = re.findall(r"<h2>(.*?)</h2>", l)
        if any(b in h for h in hs for b in _BO_KHOI_TONG): continue
        if not hs and len(l) < 300: continue
        giu.append(l.replace('<details class="khoi gap" open>', '<details class="khoi gap">'))
    return "\n".join([l for l in giu if "Đòn bẩy" not in l] + [l for l in giu if "Đòn bẩy" in l])   # don bay (phan tich) xuong cuoi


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
    if k == "tong": nd = _loc_tong(nd)
    ds = json.loads(ds_may_json(qua_internet))
    chip = "".join(f'<a class="chip" href="{m["goc"]}/muc/{k}">{e(m["ma"])}</a>' for m in ds) if len(ds) > 1 and k != "dienthoai" else ""   # dien thoai chi 1 may co
    css = css_cu() + ".chip{padding:5px 12px;border-radius:16px;background:#e2e8f0;color:#0f172a;text-decoration:none;font-size:14px;font-weight:600}"
    goc = next((m["goc"] for m in ds if m["ma"] == __import__("cum").may_nay()["ma_may"]), "")
    js_link = ("document.querySelectorAll('.cu a[href^=\"#\"],.cu [data-t]').forEach(a=>{const k=(a.getAttribute('href')||'#'+a.dataset.t).slice(1);"
               "if(!k)return;const d=k==='homnay'?'/can-quyet':k==='tong'?'/app':'" + goc + "/muc/'+k;a.setAttribute('href',d);a.onclick=null});")
    return khung(TEN_MUC.get(k, tab[2]), f'<div class="cu" data-viet-lai>{nd}</div>', "them", admin, qua_internet, js=wb.JS_XEM + js_link,
                 css_them=css, dau_phai=chip)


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
    import web_bang as wb
    co = {x[0] for x in wb.TABS}
    import cum, web_dien_thoai as wdt
    dsm = json.loads(ds_may_json(qua_internet))
    goc = dsm[0]["goc"]   # qua Internet luon /may/<ma> (Cloudflare co the dua sang may kia)
    # 16/12 audit: link Dien thoai tro nham M1 (502). Dien thoai chi cam o 1 may: may nay co -> may nay; khong -> may kia
    toi = cum.may_nay()["ma_may"]
    goc_dt = next((m["goc"] for m in dsm if (m["ma"] == toi) == wdt.co_dien_thoai()), None)
    if goc_dt is not None: co = co | {"dienthoai"}
    d = []
    for nhom, ds in MUC_CU:
        hang = (["""<a class="dong" href="/chi-tiet">🧭 <b>Chi tiết vận hành</b><br><small>Biểu đồ, đích 10.000, lỗi đăng, lô nick mới, thu chi, lượt AI</small></a>"""] if nhom == "Theo dõi" else []) + [f'<a class="dong" href="{goc_dt if k == "dienthoai" else goc}/muc/{k}">{b} <b>{e(t)}</b><br><small>{e(m)}</small></a>'
                for k, b, t, m in ds if k in co]
        d.append(f'<div class="the"><h2>{e(nhom)}</h2>{"".join(hang)}</div>')
    if admin:
        d.append(f'<div class="the"><h2>⚙️ Quản trị</h2><a class="dong" href="/man-hinh">🖥 <b>Màn hình máy</b><br><small>Xem trực tiếp màn hình máy tính</small></a><a class="dong" href="{goc}/lenh">⚡ <b>Lệnh nhanh</b><br><small>Chạy việc của máy bằng 1 nút (có hỏi lại)</small></a>'
                 f'<a class="dong" href="{goc}/muc/lich">⏰ <b>Lịch tự động</b><br><small>Việc máy + nhân viên AI chạy giờ nào, lần cuối ra sao</small></a>'
                 '<a class="dong" href="/quyen">👥 <b>Quyền vào web</b><br><small>Đồng ý / thu hồi thiết bị, cho làm admin</small></a></div>')
        # 22/12 nguoi dung duyet lam gon: an nhom Luu tru (MUC_LUU_TRU) khoi menu, duong /muc/<ma> van mo duoc
    d.append('<div class="the"><h2>📲 Cài như app</h2><div class="nho">iPhone (Safari): nút Chia sẻ ⬆ → <b>Thêm vào MH chính</b>. Android (Chrome): ⋮ → <b>Cài đặt ứng dụng</b>.</div></div>')
    d.insert(0, '<div class="the"><h2>🔎 Tìm nick</h2><form action="/nick" style="display:flex;gap:8px"><input name="tim" placeholder="Số nick, @TikTok hoặc kênh" aria-label="Tìm nick" autocapitalize="off" '
                'style="flex:1;min-width:0;font-size:16px;padding:10px 12px;border:1px solid #cbd5e1;border-radius:10px"><button class="nut" style="margin:0">Tìm</button></form></div>')
    if admin:   # 23/12: thong bao day len dien thoai
        d.insert(1, '<div class="the"><h2>🔔 Thông báo</h2><div class="nho" id="tb-chu">Tổng kết mỗi sáng 7h15, việc bạn giao đã xong, việc cần bạn quyết, nick tốt gặp chuyện, và khi máy không đăng được bài quá 30 phút hoặc mất liên lạc (kể cả khi 2 máy cùng mất điện). Từ 23h đến 7h chỉ báo việc gấp và câu bạn đang chờ trả lời.</div>'
                    '<button class="nut" id="tb-nut" onclick="batTB()">Bật thông báo trên máy này</button>' + tin_gan_day() + '</div>')
    return khung("Thêm", "".join(d), "them", admin, qua_internet, js=JS_THONG_BAO if admin else "")
