"""TRANG GHI CHU (31/12) — admin ghi o /ghi-chu, ai co link /g/<ma> thi XEM duoc ngay, khong can xin duyet (nguoi dung chon).

- Ma link ngau nhien 128 bit, khong doan duoc; lo link thi bam "Đổi link" → link cu chet. Link chi cho XEM, khong sua, khong thay trang khac.
- Ghi chu tat "Người có link xem được" = chi admin thay. Xoa = danh dau, lay lai duoc.
- Moi 2 giay trang hoi lai 1 lan (ETag, khong doi thi 304) → gan nhu thoi gian thuc.
- Duong ham chia khach ngau nhien M1/M2 → luu xong day ngay sang may kia, 20 giay/lan keo lai cho khop (giong web_quyen).
- So o data/ghi_chu_web/ — KHONG dua len GitHub (kho cong khai). nhat_ky.jsonl giu moi ban da luu, lo tay thi tim lai o do.
"""
from __future__ import annotations

import hmac
import json
import os
import secrets
import sys
import threading
import time
import urllib.request

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
import so_an_toan  # noqa: E402

TEP = os.path.join(DA, "data", "ghi_chu_web", "so.json")
_khoa = threading.RLock()
_tat: dict[str, float] = {}   # may khong tra loi → bo qua 15 giay
COT = ("tieu", "noi", "ghim", "rieng", "xoa", "ai", "tao", "sua")


def _doc() -> dict:
    d = so_an_toan.doc(TEP, {})
    return {"link": d.get("link") or {}, "ghi": d.get("ghi") or {}}


def _ghi(d: dict) -> None:
    os.makedirs(os.path.dirname(TEP), exist_ok=True)
    so_an_toan.ghi(TEP, d)


def _nhat_ky(ma: str, x: dict) -> None:
    with open(os.path.join(os.path.dirname(TEP), "nhat_ky.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"ma": ma, **x}, ensure_ascii=False) + "\n")


# ---------- khop giua cac may ----------
def _may_khac() -> list[str]:
    import web_quyen
    return web_quyen._may_khac()


def hop_nhat(moi: dict) -> bool:
    """Gop so cua may khac: tung ghi chu (va ma link), ban 'sua' moi hon thang."""
    if not isinstance(moi, dict): return False
    doi = False
    with _khoa:
        d = _doc()
        l = moi.get("link")
        if isinstance(l, dict) and isinstance(l.get("ma"), str) and l.get("sua", 0) > d["link"].get("sua", 0): d["link"] = l; doi = True
        for ma, x in (moi.get("ghi") or {}).items():
            if not isinstance(x, dict) or not isinstance(x.get("sua"), int): continue
            if x["sua"] > d["ghi"].get(ma, {}).get("sua", 0):
                d["ghi"][ma] = {k: x.get(k) for k in COT}; _nhat_ky(ma, d["ghi"][ma]); doi = True
        if doi: _ghi(d)
    return doi


def _day(phan: dict) -> None:
    def chay():
        for dc in _may_khac():
            try:
                rq = urllib.request.Request(f"http://{dc}/api/ghi-chu-dong-bo", data=json.dumps(phan, ensure_ascii=False).encode(),
                                            headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(rq, timeout=4).read()
            except Exception: _tat[dc] = time.time()
    threading.Thread(target=chay, daemon=True).start()


def keo(cho: float = 3) -> None:
    for dc in _may_khac():
        if time.time() - _tat.get(dc, 0) < 15: continue
        try:
            with urllib.request.urlopen(f"http://{dc}/api/ghi-chu", timeout=cho) as r: hop_nhat(json.loads(r.read()))
        except Exception: _tat[dc] = time.time()


def giu_khop() -> None:
    while True:
        try: keo()
        except Exception: pass
        time.sleep(20)


# ---------- doc ----------
def ma_link() -> str:
    if not _doc()["link"].get("ma"):
        keo()   # may kia co the da co link → dung chung, khong tao cai thu hai
        with _khoa:
            d = _doc()
            if not d["link"].get("ma"):
                d["link"] = {"ma": secrets.token_urlsafe(16), "sua": int(time.time() * 1000)}; _ghi(d); _day({"link": d["link"]})
    return _doc()["link"]["ma"]


def dung_link(ma: str) -> bool:
    that = _doc()["link"].get("ma") or ""
    return bool(that) and hmac.compare_digest(that.encode(), ma.encode("utf-8", "replace"))


def _ban(d: dict) -> int:
    """So ban cua ca so. Khach luc hoi M1 luc hoi M2: ban nho hon ban dang hien = may kia chua nhan kip → trang bo qua, khong nhay lui."""
    return max([d["link"].get("sua", 0)] + [x.get("sua", 0) for x in d["ghi"].values()])


def _xep(ds: list[dict]) -> list[dict]: return sorted(ds, key=lambda x: (not x["ghim"], -x["sua"]))


def cho_khach() -> dict:
    """Nguoi xem bang link (hoac thiet bi chi xem): chi ghi chu dang mo, khong co ten nguoi sua."""
    d = _doc()
    return {"v": _ban(d), "ghi": _xep([{"ma": m, **{k: x.get(k) for k in ("tieu", "noi", "ghim", "sua")}} for m, x in d["ghi"].items() if not x.get("xoa") and not x.get("rieng")])}


def cho_admin() -> dict:
    import duong_ham
    ma = ma_link(); d = _doc(); ds = [{"ma": m, **x} for m, x in d["ghi"].items()]
    return {"v": _ban(d), "ghi": _xep([x for x in ds if not x.get("xoa")]), "xoa": _xep([x for x in ds if x.get("xoa")]), "link": f"https://{duong_ham.TEN_MIEN}/g/{ma}"}


# ---------- ghi (chi admin, web_bang da kiem quyen) ----------
def lam(f: dict, ai: str) -> dict:
    viec = f.get("viec"); ma = str(f.get("ma") or "")
    if viec not in ("luu", "xoa", "lay_lai", "doi_link"): return {"ok": False, "tb": "Không rõ việc"}
    keo(1)   # lay ban moi nhat cua may kia truoc → biet co ai vua sua khong
    with _khoa:
        d = _doc(); nay = int(time.time() * 1000)
        if viec == "doi_link":
            d["link"] = {"ma": secrets.token_urlsafe(16), "sua": max(nay, d["link"].get("sua", 0) + 1)}
            _ghi(d); _day({"link": d["link"]}); return {"ok": True, "d": cho_admin()}
        cu = d["ghi"].get(ma)
        if ma and cu is None: return {"ok": False, "tb": "Không thấy ghi chú này"}
        if viec == "luu":
            tieu, noi = str(f.get("tieu") or "").strip()[:200], str(f.get("noi") or "").rstrip()
            if not tieu and not noi.strip(): return {"ok": False, "tb": "Ghi chú đang trống"}
            if cu and f.get("goc") != cu["sua"] and (cu.get("xoa") or (cu["tieu"], cu["noi"]) != (tieu, noi)):
                return {"ok": False, "xung_dot": {"ma": ma, **cu}}
            x = {"tieu": tieu, "noi": noi, "ghim": bool(f.get("ghim")), "rieng": bool(f.get("rieng")), "xoa": False, "tao": cu["tao"] if cu else nay}
            ma = ma or secrets.token_hex(6)
        elif not cu: return {"ok": False, "tb": "Không thấy ghi chú này"}
        else: x = {**cu, "xoa": viec == "xoa"}
        x.update(ai=ai[:40], sua=max(nay, (cu or {}).get("sua", 0) + 1))
        d["ghi"][ma] = x; _ghi(d); _nhat_ky(ma, x)
    _day({"ghi": {ma: x}})
    return {"ok": True, "ma": ma, "sua": x["sua"], "d": cho_admin()}   # tra luon ca so → trang ve ngay, khong phai hoi them 1 lan


# ---------- trang ----------
CSS = """
.gc-dau{display:flex;gap:8px;margin-bottom:12px}.gc-dau input{flex:1;min-width:0}
.gc-o{width:100%;font:inherit;font-size:16px;padding:10px 12px;border:1px solid #cbd5e1;border-radius:10px;background:#fff;color:inherit}
textarea.gc-o{min-height:42vh;resize:vertical;line-height:1.5;margin:8px 0}
.gc-nut{min-height:42px;padding:9px 14px;border-radius:10px;border:0;background:#2563eb;color:#fff;font:600 14px system-ui;cursor:pointer}
.gc-nut.phu{background:#e2e8f0;color:#0f172a}.gc-nut.do{background:#fee2e2;color:#991b1b}.gc-nut:disabled{opacity:.5}
.gc-hang{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
.gc-ten{font-size:16px;font-weight:700;margin:0 0 4px;overflow-wrap:anywhere}.gc-noi{white-space:pre-wrap;overflow-wrap:anywhere}
.gc-noi.gon{max-height:9em;overflow:hidden;-webkit-mask-image:linear-gradient(#000 65%,transparent)}
.gc-noi a{color:#1d4ed8}.gc-kt{display:flex;align-items:center;gap:10px;min-height:42px;font-size:15px}.gc-kt input{width:20px;height:20px}
.gc-bao{background:#fff6e2;color:#754100;border-radius:10px;padding:10px 12px;margin-bottom:10px;font-size:14px}
.gc-link{font-size:13px;overflow-wrap:anywhere;color:#475569}[hidden]{display:none!important}
"""

THAN = """<div id="gc-mat" class="gc-bao" hidden>Mất kết nối, đang tự thử lại…</div><div id="gc-sua"></div><div id="gc-xem">
<div class="gc-dau"><input class="gc-o" id="gc-tim" type="search" placeholder="Tìm ghi chú" aria-label="Tìm ghi chú">%s</div><div id="gc-ds"><div class="tai">Đang tải…</div></div>%s</div>"""

JS = r"""
const $g=i=>document.getElementById(i),E=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
let GC=null,GCtho='',MO={},SUA=null,dangHoi=0,hong=0,mat=0;
const gio=t=>{const d=new Date(t),h=d.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'});return d.toDateString()===new Date().toDateString()?h+' hôm nay':h+' ngày '+d.getDate()+'/'+(d.getMonth()+1)};
const coLink=s=>E(s).replace(/https?:\/\/[^\s<]+/g,u=>`<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`);
const boDau=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d');
async function chep(s,n){let ok=1;try{await navigator.clipboard.writeText(s)}catch(_){const t=document.createElement('textarea');t.value=s;document.body.append(t);t.select();ok=document.execCommand('copy');t.remove()}
 const cu=n.dataset.cu||(n.dataset.cu=n.textContent);n.textContent=ok?'✓ Đã chép':'Chưa chép được';setTimeout(()=>n.textContent=cu,1500)}
function the(x){const dai=x.noi.length>420||x.noi.split('\n').length>7;
 return `<div class="the">${x.tieu?`<div class="gc-ten">${x.ghim?'📌 ':''}${E(x.tieu)}</div>`:x.ghim?'📌':''}<div class="gc-noi${dai&&!MO[x.ma]?' gon':''}">${coLink(x.noi)}</div>
 <div class="nho" style="margin-top:6px">Sửa ${gio(x.sua)}${GCsua?` · ${x.rieng?'🔒 Chỉ admin xem':'👁 Ai có link cũng xem được'}`:''}</div>
 <div class="gc-hang">${dai?`<button class="gc-nut phu" data-v="mo" data-ma="${x.ma}">${MO[x.ma]?'Thu gọn':'Xem hết'}</button>`:''}<button class="gc-nut phu" data-v="chep" data-ma="${x.ma}">Chép</button>${GCsua?`<button class="gc-nut phu" data-v="sua" data-ma="${x.ma}">Sửa</button>`:''}</div></div>`}
function ve(){if(!GC)return;const q=boDau($g('gc-tim').value.trim()),ds=GC.ghi.filter(x=>!q||boDau(x.tieu+' '+x.noi).includes(q));
 $g('gc-ds').innerHTML=ds.map(the).join('')||`<div class="the nho">${q?'Không có ghi chú nào khớp.':'Chưa có ghi chú nào.'}</div>`;
 if(GCsua){$g('gc-link').textContent=GC.link;const t=$g('gc-thung');t.hidden=!GC.xoa.length;t.querySelector('summary').textContent=`Đã xoá (${GC.xoa.length})`;
  t.querySelector('div').innerHTML=GC.xoa.map(x=>`<div class="dong"><b>${E(x.tieu||x.noi.slice(0,60))}</b><br><button class="gc-nut phu" data-v="lay_lai" data-ma="${x.ma}" style="margin-top:6px">Lấy lại</button></div>`).join('')}}
function nhan(d){if(GC&&d.v<GC.v)return;const t=JSON.stringify(d);if(t===GCtho)return;GC=d;GCtho=t;if(!SUA)ve();coNguoiSua()}
async function hoi(){if(dangHoi||document.visibilityState!=='visible')return;dangHoi=1;const ac=new AbortController(),h=setTimeout(()=>ac.abort(),8000);
 try{const r=await fetch(GCapi,{cache:'no-cache',signal:ac.signal});
  if(r.status===404&&!GCsua){if(++mat>2){GC=null;GCtho='';$g('gc-ds').innerHTML='<div class="the">Link này không còn dùng được. Hỏi người gửi để lấy link mới.</div>'}return}
  if(!r.ok)throw r.status;const d=await r.json();mat=hong=0;$g('gc-mat').hidden=true;nhan(d)}
 catch(_){if(++hong>2)$g('gc-mat').hidden=false}finally{clearTimeout(h);dangHoi=0}}
function coNguoiSua(){if(!SUA||!SUA.ma)return;const x=GC.ghi.find(y=>y.ma===SUA.ma),b=$g('gc-khac');if(b)b.hidden=!!x&&x.sua===SUA.goc}
$g('gc-tim').oninput=ve;
document.addEventListener('click',ev=>{const n=ev.target.closest('[data-v]');if(!n)return;const v=n.dataset.v,x=GC&&[...GC.ghi,...(GC.xoa||[])].find(y=>y.ma===n.dataset.ma);
 if(v==='mo'){MO[x.ma]=!MO[x.ma];ve()}else if(v==='chep')chep((x.tieu?x.tieu+'\n':'')+x.noi,n);else if(GCsua)bam(v,x,n)});
nhan(GCdau);setInterval(hoi,2000);document.addEventListener('visibilitychange',hoi);
"""

JS_SUA = r"""
let henNhap=0;addEventListener('pagehide',()=>luuNhap());
const NHAP='gc-nhap',luuNhap=()=>{try{SUA?localStorage.setItem(NHAP,JSON.stringify(SUA)):localStorage.removeItem(NHAP)}catch(_){}};
function moSua(s){clearTimeout(henNhap);SUA=s;$g('gc-xem').hidden=!!s;luuNhap();if(!s){$g('gc-sua').innerHTML='';ve();return}
 $g('gc-sua').innerHTML=`<div class="the"><div id="gc-khac" class="gc-bao" hidden>Ghi chú này vừa được sửa ở máy khác. Bạn cứ viết tiếp, lúc lưu sẽ được hỏi giữ bản nào.</div><div id="gc-tb"></div>
 <input class="gc-o" id="gc-t" maxlength="200" placeholder="Tiêu đề" aria-label="Tiêu đề"><textarea class="gc-o" id="gc-n" placeholder="Nội dung" aria-label="Nội dung"></textarea>
 <label class="gc-kt"><input type="checkbox" id="gc-m">Người có link xem được</label><label class="gc-kt"><input type="checkbox" id="gc-g">Ghim lên đầu</label>
 <div class="gc-hang"><button class="gc-nut" data-v="luu">Lưu</button><button class="gc-nut phu" data-v="dong">Đóng</button>${s.ma?'<button class="gc-nut do" data-v="xoa" style="margin-left:auto">Xoá</button>':''}</div></div>`;
 $g('gc-t').value=s.tieu;$g('gc-n').value=s.noi;$g('gc-m').checked=!s.rieng;$g('gc-g').checked=s.ghim;
 $g('gc-sua').oninput=()=>{Object.assign(SUA,{tieu:$g('gc-t').value,noi:$g('gc-n').value,rieng:!$g('gc-m').checked,ghim:$g('gc-g').checked,doi:1});clearTimeout(henNhap);henNhap=setTimeout(luuNhap,300)};
 document.querySelector('main').scrollTop=0;if(!s.ma&&!s.noi)$g('gc-t').focus();if(GC)coNguoiSua()}
const baoSua=h=>{const o=$g('gc-tb');if(o)o.innerHTML=h?`<div class="gc-bao">${h}</div>`:'';else if(h)alert(h.replace(/<[^>]+>/g,''))};
async function gui(d,n){const than=JSON.stringify(d);if(new Blob([than]).size>60000){baoSua('Ghi chú dài quá, tách làm hai rồi lưu.');return null}
 const chu=n.textContent;n.disabled=true;if(d.viec==='luu')n.textContent='Đang lưu…';try{const r=await fetch('/app/api/ghi-chu',{method:'POST',headers:{'Content-Type':'application/json'},body:than});if(!r.ok)throw r.status;return await r.json()}
 catch(x){baoSua(x===404?'Web đang nạp bản mới, chờ một chút rồi bấm lại. Chữ bạn viết vẫn còn.':'Chưa lưu được, kiểm tra mạng rồi bấm lại. Chữ bạn viết vẫn còn.');return null}finally{n.disabled=false;n.textContent=chu}}
let XD=null;
async function bam(v,x,n){
 if(v==='moi')return moSua({ma:'',goc:0,tieu:'',noi:'',rieng:false,ghim:false});
 if(v==='sua')return moSua({ma:x.ma,goc:x.sua,tieu:x.tieu,noi:x.noi,rieng:!!x.rieng,ghim:!!x.ghim});
 if(v==='dong'){if(!SUA.doi||confirm('Bỏ phần vừa viết, không lưu?'))moSua(null);return}
 if(v==='chep_link')return chep(GC.link,n);
 if(v==='gop'){Object.assign(SUA,{goc:XD.sua,noi:XD.noi+'\n\n--- Bản của tôi ---\n'+SUA.noi,doi:1});return moSua(SUA)}
 if(v==='de'){SUA.goc=XD.sua;v='luu'}
 if(v==='xoa'&&!confirm('Xoá ghi chú này? Lấy lại được ở mục Đã xoá.'))return;
 if(v==='doi_link'&&!confirm('Đổi link? Người đang giữ link cũ sẽ không xem được nữa.'))return;
 const r=await gui(v==='luu'?{viec:v,ma:SUA.ma,goc:SUA.goc,tieu:SUA.tieu,noi:SUA.noi,rieng:SUA.rieng,ghim:SUA.ghim}:{viec:v,ma:x?x.ma:SUA?SUA.ma:''},n);if(!r)return;
 if(r.xung_dot){XD=r.xung_dot;return baoSua(`<b>Ghi chú này vừa được ${XD.xoa?'xoá':'sửa'} ở máy khác.</b><div class="gc-noi" style="margin:6px 0">${E(XD.noi)}</div><div class="gc-hang"><button class="gc-nut" data-v="gop">Giữ cả hai</button><button class="gc-nut phu" data-v="de">Dùng bản của tôi</button></div>`)}
 if(!r.ok)return baoSua(E(r.tb));if(v==='luu'||v==='xoa')moSua(null);r.d?nhan(r.d):hoi()}
try{const s=JSON.parse(localStorage.getItem(NHAP)||'null');if(s&&s.doi)moSua(s)}catch(_){}
"""


def _nhung(d: dict) -> str:
    """So nhung san trong trang → mo ra la thay chu ngay, khong cho them 1 luot mang."""
    return json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")


def trang(admin: bool, qua_internet: bool) -> bytes:
    import web_app
    than = THAN % ('<button class="gc-nut" data-v="moi">＋ Mới</button>' if admin else "",
                   '<details class="the" id="gc-thung" hidden><summary>Đã xoá</summary><div></div></details><section class="the"><h2>Link cho người khác xem</h2>'
                   '<div class="gc-link" id="gc-link"></div><div class="nho" style="margin-top:4px">Mở link là xem được, không cần duyệt. Đừng ghi mật khẩu vào ghi chú mở.</div>'
                   '<div class="gc-hang"><button class="gc-nut" data-v="chep_link">Chép link</button><button class="gc-nut phu" data-v="doi_link">Đổi link</button></div></section>' if admin else "")
    js = f"const GCsua={json.dumps(admin)},GCapi='/app/api/ghi-chu',GCdau={_nhung(cho_admin() if admin else cho_khach())};" + JS + (JS_SUA if admin else "")
    return web_app.khung("Ghi chú", than, "them", admin, qua_internet, js=js, css_them=CSS)


def trang_khach(ma: str) -> bytes:
    """Trang cho nguoi co link: khong thanh tab, khong duong nao dan vao web. no-referrer: bam link ngoai khong lo ma."""
    import web_app
    dau = web_app.DAU_HTML + '<meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer"><!-- rel="manifest" khong cai nhu app -->'
    return (f'{dau}<title>Ghi chú</title><style>{web_app.CSS}{CSS}main>*{{max-width:760px;margin-inline:auto}}</style></head><body><div class="dau"><h1>📝 Ghi chú</h1></div>'
            f'<main>{THAN % ("", "")}</main><script>const GCsua=false,GCapi={json.dumps("/g/" + ma + "/so")},GCdau={_nhung(cho_khach())};{JS}</script></body></html>').encode("utf-8")
