"""CHAT VOI CLAUDE QUA WEB (12/12) — dien thoai nhan tin cho Claude chay TREN MAY (M1/M2), nhu ngoi truoc may.

Moi may dung tai khoan Claude cua chinh may do (Claude Code CLI, dang nhap 1 lan: `claude auth login`).
Moi tin nhan → `claude -p <tin> --output-format stream-json --verbose --permission-mode auto [--resume <phien>]`
o thu muc du an (doc CLAUDE.md, skill, luat nhu moi phien). Che do "auto" = co bo kiem duyet tung lenh.
Web hien tung buoc (chu + cong cu dang dung) gan nhu truc tiep; nut Dung giet tien trinh.

Chi ADMIN (vao tu Internet) — gate o web_bang.py. Luu gon: data/web_chat/<id>.json (tu xoa cuoc > 30 ngay).
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import threading
import time
import uuid

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU = os.path.join(DA, "data", "web_chat")
TOI_DA_CHAY = 2
GIU_NGAY = 30
MO_DAU = ("Ban dang tra loi qua WEB tren DIEN THOAI cua nguoi dung (khong phai ngoi truoc may). "
          "Tra loi tieng Viet, ngan, de doc tren man hinh nho; viec rui ro van phai hoi truoc nhu luat CLAUDE.md. "
          "Neu hoi tinh hinh hai may, doc py -X utf8 scripts/may_kia.py nhanh. May thieu so thi bao chua kiem. "
          "Lenh o may kia di qua scripts/may_kia.py va giu khoa tai may dich. Khong tu lap lenh ghi khi mat phan hoi.")
MO_HINH = {"opus": "Opus", "sonnet": "Sonnet", "haiku": "Haiku", "gemini": "Gemini (YT/NC)"}      # alias CLI → ten hien. 16/12: bo Fable, them Gemini
MUC_NGHI = {"low": "Thấp", "medium": "Vừa", "high": "Cao", "xhigh": "Rất cao", "max": "Tối đa"}
_khoa = threading.Lock()
_chay: dict = {}          # id → Popen | Thread
TIMEOUT_CHAT = 1800   # 20/12: 600s cat ngang moi cau Opus nghi sau (4 lan loi 19–20/12) → 30 phut


def loi_dan():
    import cum
    return MO_DAU + f" Phien nay dang chay tren {cum.may_nay()['ma_may']}."


def tim_claude() -> str | None:
    p = shutil.which("claude")
    if p: return p
    ds = glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages", "Anthropic.ClaudeCode*", "claude.exe"))
    return ds[0] if ds else None


_tt_nho: dict = {}


def trang_thai_dang_nhap() -> dict:
    if time.time() - _tt_nho.get("luc", 0) < 60: return _tt_nho["gt"]
    cl = tim_claude(); gt = {"co": bool(cl), "dang_nhap": False}
    if cl:
        try:
            r = subprocess.run([cl, "auth", "status"], capture_output=True, text=True, timeout=20,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            j = json.loads(r.stdout or "{}"); gt["dang_nhap"] = bool(j.get("loggedIn")); gt["kieu"] = j.get("authMethod")
        except Exception: pass
    _tt_nho.update(luc=time.time(), gt=gt)
    return gt


def _tep(cid: str) -> str:
    return os.path.join(THU, cid + ".json")


def doc(cid: str) -> dict | None:
    if not cid or not cid.replace("-", "").isalnum(): return None
    try:
        with open(_tep(cid), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None


def _ghi(c: dict) -> None:
    os.makedirs(THU, exist_ok=True)
    tam = _tep(c["id"]) + ".tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(c, f, ensure_ascii=False)
    os.replace(tam, _tep(c["id"]))


def danh_sach() -> list[dict]:
    ra = []
    for f in glob.glob(os.path.join(THU, "*.json")):
        try:
            if time.time() - os.path.getmtime(f) > GIU_NGAY * 86400: os.remove(f); continue
            with open(f, encoding="utf-8") as h: c = json.load(h)
            ra.append({"id": c["id"], "tieu_de": c.get("tieu_de", ""), "sua": c.get("sua", 0), "dang_chay": c["id"] in _chay})
        except (OSError, ValueError, KeyError): pass
    return sorted(ra, key=lambda x: -x["sua"])


def _tom_cong_cu(ten: str, vao: dict) -> str:
    for k in ("description", "command", "file_path", "pattern", "url", "query", "prompt"):
        if isinstance(vao.get(k), str): return f"{ten}: {vao[k][:140]}"
    return ten


def gui(cid: str | None, chu: str, mo_hinh: str = "sonnet", nghi: str = "medium") -> tuple[str | None, str]:
    mo_hinh = mo_hinh if mo_hinh in MO_HINH else "sonnet"; nghi = nghi if nghi in MUC_NGHI else "medium"
    chu = (chu or "").strip()
    if not chu: return None, "Tin trống"
    if mo_hinh == "gemini":
        with _khoa:
            if cid and cid in _chay: return cid, "Đang trả lời tin trước — chờ xong hoặc bấm Dừng"
            if len(_chay) >= TOI_DA_CHAY: return None, f"Máy đang chạy {TOI_DA_CHAY} cuộc chat — chờ 1 cuộc xong"
            c = doc(cid) if cid else None
            if not c:
                c = {"id": uuid.uuid4().hex[:12], "tieu_de": "Gemini: " + chu[:50], "tao": time.time(), "phien": None, "tin": []}
            ls_cu = list(c["tin"])
            c["tin"].append({"ai": "ban", "chu": chu, "luc": time.time()})
            c["tin"].append({"ai": "ai", "chu": "", "cong_cu": ["Gemini + YouTube"], "luc": time.time(), "xong": False, "mo_hinh": "gemini", "nghi": nghi})
            c["sua"] = time.time(); _ghi(c)
            _chay[c["id"]] = True
        threading.Thread(target=_chay_gemini, args=(c["id"], chu, ls_cu), daemon=True).start()
        return c["id"], "ok"
    cl = tim_claude()
    if not cl: return None, "Máy chưa cài Claude Code (winget install Anthropic.ClaudeCode)"
    if not trang_thai_dang_nhap()["dang_nhap"]:   # 13/12: truoc day van gui → tra "Not logged in" kho hieu
        import cum
        toi = cum.may_nay()["ma_may"]
        return None, (f"Claude ở máy {toi} chưa đăng nhập. Bấm tab máy khác ở góc trên để chat (Claude máy kia điều khiển được cả máy {toi}). "
                      f"Muốn dùng máy {toi}: ngồi ở máy đó, mở tệp 'Dang nhap Claude nen' trên Desktop → Authorize.")
    with _khoa:
        if cid and cid in _chay: return cid, "Claude đang trả lời tin trước — chờ xong hoặc bấm Dừng"
        if len(_chay) >= TOI_DA_CHAY: return None, f"Máy đang chạy {TOI_DA_CHAY} cuộc chat — chờ 1 cuộc xong"
        c = doc(cid) if cid else None
        if not c:
            c = {"id": uuid.uuid4().hex[:12], "tieu_de": chu[:60], "tao": time.time(), "phien": None, "tin": []}
        c["tin"].append({"ai": "ban", "chu": chu, "luc": time.time()})
        c["tin"].append({"ai": "ai", "chu": "", "cong_cu": [], "luc": time.time(), "xong": False, "mo_hinh": mo_hinh, "nghi": nghi})
        c["sua"] = time.time(); _ghi(c)
        lenh = [cl, "-p", chu, "--output-format", "stream-json", "--verbose", "--permission-mode", "auto",
                "--model", mo_hinh, "--effort", nghi, "--append-system-prompt", loi_dan()]
        if c.get("phien"): lenh += ["--resume", c["phien"]]
        else: lenh += ["--name", "Web: " + chu[:40]]
        p = subprocess.Popen(lenh, cwd=DA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        _chay[c["id"]] = p
    threading.Thread(target=_doc_luong, args=(c["id"], p), daemon=True).start()
    return c["id"], "ok"


def _chay_gemini(cid: str, chu: str, ls_cu: list[dict]) -> None:
    t0 = time.time()
    with _khoa: c = doc(cid)
    m = c["tin"][-1]
    try:
        import gemini_youtube as gy
        m["chu"] = gy.chat_nhanh(chu, ls_cu)
        m["loi"] = False
    except Exception as loi:
        m["chu"] = f"⚠ Gemini lỗi: {loi}"
        m["loi"] = True
    m["xong"] = True
    m["giay"] = round(time.time() - t0)
    c["sua"] = time.time()
    with _khoa:
        _ghi(c)
        _chay.pop(cid, None)


def _doc_luong(cid: str, p: subprocess.Popen) -> None:
    """Doc tung su kien cua Claude, giu cuoc trong bo nho, ghi ra tep co tiet luu va watchdog timeout."""
    with _khoa: c = doc(cid)
    m = c["tin"][-1]; loi_tho = []
    lan_luu = [0.0]
    def luu(ep=False):
        now = time.time()
        if not ep and now - lan_luu[0] < 0.8: return
        lan_luu[0] = now
        c["sua"] = now
        with _khoa: _ghi(c)
    def watchdog():
        time.sleep(TIMEOUT_CHAT)
        if p.poll() is None:
            try: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=15)
            except Exception: p.kill()
            loi_tho.append(f"Qua thoi gian {TIMEOUT_CHAT}s -> tu dung")
    threading.Thread(target=watchdog, daemon=True).start()
    for dong in iter(p.stdout.readline, b""):
        s = dong.decode("utf-8", "replace").strip()
        if not s: continue
        try: ev = json.loads(s)
        except ValueError: loi_tho.append(s[:300]); continue
        t = ev.get("type")
        if ev.get("session_id") and not c.get("phien"): c["phien"] = ev["session_id"]
        if t == "assistant":
            for b in (ev.get("message") or {}).get("content", []):
                if b.get("type") == "text" and b.get("text"): m["chu"] = (m["chu"] + "\n\n" if m["chu"] else "") + b["text"]
                elif b.get("type") == "tool_use": m["cong_cu"].append(_tom_cong_cu(b.get("name", ""), b.get("input") or {}))
            luu()
        elif t == "result":
            if not m["chu"] and ev.get("result"): m["chu"] = ev["result"]
            if "Not logged in" in (m["chu"] or ""): _tt_nho.clear(); m["chu"] = "⚠ Claude ở máy này chưa đăng nhập — bấm tab máy khác ở góc trên để chat."
            m["xong"] = True; m["loi"] = bool(ev.get("is_error")); m["giay"] = round((ev.get("duration_ms") or 0) / 1000)
            luu(True)
    p.wait()
    if not m.get("xong"):
        m["xong"] = True; m["loi"] = True
        if not m["chu"]: m["chu"] = "⚠ Claude dừng giữa chừng" + (": " + " | ".join(loi_tho[-3:]) if loi_tho else "")
        elif any(x.startswith("Qua thoi gian") for x in loi_tho):   # 20/12: truoc chi hien "co loi", nguoi dung khong biet vi sao
            m["chu"] += f"\n\n⚠ Quá {TIMEOUT_CHAT // 60} phút nên máy tự dừng câu này — nhắn \"tiếp\" để làm tiếp."
    luu(True)
    with _khoa: _chay.pop(cid, None)


def dung(cid: str) -> str:
    with _khoa: p = _chay.get(cid)
    if not p or p is True: return "Không dừng được hoặc không có tiến trình đang chạy"
    try: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=15)
    except Exception: p.kill()
    return "ok"


def tra_cuoc(cid: str) -> dict:
    c = doc(cid) or {}
    dang = cid in _chay
    c["dang_chay"] = dang
    if not dang and c.get("tin") and not c["tin"][-1].get("xong"):
        c["tin"][-1]["xong"] = True
        c["tin"][-1]["loi"] = True
        if not c["tin"][-1].get("chu"):
            c["tin"][-1]["chu"] = "⚠ Phiên chat đã dừng do web khởi động lại."
        with _khoa: _ghi(c)
    return c


# ---------- trang (khung app chung — web_app.khung) ----------
CSS_CHAT = """
main{padding:10px 10px 4px;display:flex;flex-direction:column}
.cuoc{display:block;background:#fff;border-radius:12px;padding:12px 14px;margin-bottom:8px;color:inherit;text-decoration:none;box-shadow:0 1px 2px #0000000d}
.cuoc small{color:#64748b}.tin{max-width:90%;margin:5px 0;padding:10px 13px;border-radius:18px;white-space:pre-wrap;overflow-wrap:anywhere}
.ban{margin-left:auto;background:#2563eb;color:#fff;border-bottom-right-radius:5px}.ai{background:#fff;border-bottom-left-radius:5px;box-shadow:0 1px 2px #0000000d}
.cc{font-size:12.5px;color:#64748b;font-family:ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap}.cc div{padding:3px 0;border-top:1px dashed #e2e8f0}
.ai code{background:#f1f5f9;padding:1px 4px;border-radius:4px;font-size:14px}.ai pre{background:#0f172a;color:#e2e8f0;padding:10px;border-radius:8px;overflow-x:auto;font-size:13px;white-space:pre}
.ai a{color:#2563eb}.dang{color:#2563eb;font-size:13px}.loi{color:#dc2626;font-size:13px}.meta{font-size:11.5px;color:#94a3b8;margin-top:4px}
.go{flex:none;background:#fff;border-top:1px solid #e5e7eb;padding:6px 8px}
.chon{display:flex;gap:6px;margin-bottom:6px}.chon select{flex:1;font-size:16px;padding:6px 8px;border:1px solid #cbd5e1;border-radius:10px;background:#f8fafc;color:#0f172a}
.hang{display:flex;gap:6px;align-items:flex-end}.hang textarea{flex:1;resize:none;font:16px/1.4 -apple-system,system-ui;padding:9px 12px;border:1px solid #cbd5e1;border-radius:20px;max-height:120px;min-height:40px}
.hang button{flex:none;height:40px;border:0;border-radius:20px;padding:0 16px;font:600 15px system-ui;background:#2563eb;color:#fff}.hang button.do{background:#dc2626}
.tabmay{display:flex;gap:6px}.tabmay a{padding:5px 12px;border-radius:14px;background:#e2e8f0;color:#334155;text-decoration:none;font-size:14px;font-weight:600}.tabmay a.on{background:#2563eb;color:#fff}
.canh{padding:12px;background:#fef3c7;border-radius:10px;margin-bottom:8px;font-size:14px}.moi{font-size:14px;color:#2563eb;text-decoration:none;font-weight:600}
"""

JS_CHAT = r"""
const G=GOC;let cid=new URLSearchParams(location.search).get('c'),chay=false,hen;
const $=s=>document.querySelector(s),e=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const LS=localStorage;['mo','ng'].forEach(k=>{const v=LS.getItem('chat_'+k);if(v)$('#'+k).value=v;$('#'+k).onchange=function(){LS.setItem('chat_'+k,this.value)}});
const nhap=new URLSearchParams(location.search).get('nhap');if(nhap){$('#o').value=nhap}
function md(s){s=e(s);s=s.replace(/```[a-z]*\n?([\s\S]*?)```/g,(m,c)=>'<pre>'+c+'</pre>');s=s.replace(/`([^`\n]+)`/g,'<code>$1</code>');
 s=s.replace(/\*\*([^*\n]+)\*\*/g,'<b>$1</b>');s=s.replace(/(https?:\/\/[^\s<)]+)/g,'<a href="$1" target="_blank" rel="noopener">$1</a>');return s}
function veDs(){fetch(G+'/chat/api/ds',{cache:'no-store'}).then(r=>r.json()).then(ds=>{$('#noi').innerHTML=(ds.length?'':'<div class="nho" style="padding:8px 4px">Chưa có cuộc chat nào. Gõ bên dưới để bắt đầu.</div>')+
 ds.map(c=>`<a class="cuoc" href="?c=${c.id}"><b>${e(c.tieu_de)}</b><br><small>${new Date(c.sua*1000).toLocaleString('vi-VN')}${c.dang_chay?' · ⏳ đang chạy':''}</small></a>`).join('')})}
const MH={opus:'Opus',sonnet:'Sonnet',haiku:'Haiku',gemini:'Gemini (YT/NC)'},NG={low:'thấp',medium:'vừa',high:'cao',xhigh:'rất cao',max:'tối đa'};
function ve(c){const noi=$('#noi'),k=document.querySelector('main');const cuoi=k.scrollHeight-k.scrollTop-k.clientHeight<120;
 const html=(c.tin||[]).map((m,idx)=>m.ai==='ban'?`<div class="tin ban">${e(m.chu)}</div>`:
  `<div class="tin ai">${m.cong_cu&&m.cong_cu.length?`<details class="cc" data-i="${idx}"><summary>🔧 ${m.cong_cu.length} bước</summary>${m.cong_cu.map(x=>'<div>'+e(x)+'</div>').join('')}</details>`:''}`+
  `${m.chu?md(m.chu):''}${!m.xong?'<div class="dang">⏳ AI đang làm…</div>':''}${m.loi?'<div class="loi">⚠ có lỗi</div>':''}`+
  `${m.xong?`<div class="meta">${MH[m.mo_hinh]||m.mo_hinh||''}${m.nghi?' · nghĩ '+(NG[m.nghi]||m.nghi):''}${m.giay?' · '+m.giay+' giây':''}</div>`:''}</div>`).join('');
 if(noi._h===html)return;
 const mo={};noi.querySelectorAll('details.cc[data-i]').forEach(d=>mo[d.dataset.i]=d.open);
 noi._h=html;noi.innerHTML=html;
 noi.querySelectorAll('details.cc[data-i]').forEach(d=>{if(d.dataset.i in mo)d.open=mo[d.dataset.i]});
 if(cuoi)k.scrollTop=k.scrollHeight}
function tai(){if(!cid)return;fetch(G+'/chat/api/cuoc?id='+cid,{cache:'no-store'}).then(r=>r.json()).then(c=>{chay=c.dang_chay;ve(c);
 $('#nut').textContent=chay?'Dừng':'Gửi';$('#nut').className=chay?'do':'';clearTimeout(hen);hen=setTimeout(tai,chay?1000:6000)}).catch(()=>{clearTimeout(hen);hen=setTimeout(tai,3000)})}
function mo(){$('#moi').hidden=!cid;if(cid)tai();else veDs()}
const o=$('#o');o.addEventListener('input',()=>{o.style.height='auto';o.style.height=Math.min(o.scrollHeight,120)+'px'});
$('#f').onsubmit=ev=>{ev.preventDefault();if(chay){fetch(G+'/chat/api/dung',{method:'POST',body:'id='+cid});return}
 const t=o.value.trim();if(!t)return;$('#nut').disabled=true;
 fetch(G+'/chat/api/gui',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({id:cid||'',chu:t,mo:$('#mo').value,nghi:$('#ng').value})})
 .then(r=>r.json()).then(j=>{$('#nut').disabled=false;if(!j.id){alert(j.tb);return}o.value='';o.style.height='auto';o.blur();
  if(cid!==j.id){cid=j.id;history.replaceState(null,'','?c='+cid)}mo()}).catch(()=>{$('#nut').disabled=false;alert('Không gửi được — kiểm mạng')})};
mo();soQuyet();
"""


def trang(qua_internet: bool, admin: bool = True) -> bytes:
    import cum, web_app
    toi = cum.may_nay()["ma_may"]
    ds = cum.ds_may(ca_may_nay=True) or [{"ma": toi}]
    goc = f"/may/{toi}" if qua_internet else ""
    tabs = "".join(f'<a class="{"on" if x["ma"] == toi else ""}" href="{f"/may/{x["ma"]}" if qua_internet else ("" if x["ma"] == toi else "http://" + str(x.get("dia_chi")))}/chat">{x["ma"]}</a>'
                   for x in ds if qua_internet or x["ma"] == toi or x.get("dia_chi"))
    tt = trang_thai_dang_nhap(); canh = ""
    if not tt["co"]: canh = f'<div class="canh">Máy {toi} chưa cài Claude Code.</div>'
    elif not tt["dang_nhap"]: canh = (f'<div class="canh">Máy {toi} chưa đăng nhập Claude chạy nền. Ngồi ở máy {toi}, mở tệp '
                                     '<b>Dang nhap Claude nen</b> trên Desktop → bấm Authorize (1 lần).</div>')
    chon_mo = "".join(f'<option value="{k}"{" selected" if k == "sonnet" else ""}>{v}</option>' for k, v in MO_HINH.items())
    chon_ng = "".join(f'<option value="{k}"{" selected" if k == "medium" else ""}>Nghĩ {v.lower()}</option>' for k, v in MUC_NGHI.items())
    go = (f'<form class="go" id="f"><div class="chon"><select id="mo" aria-label="Model">{chon_mo}</select>'
          f'<select id="ng" aria-label="Mức suy nghĩ">{chon_ng}</select></div>'
          '<div class="hang"><textarea id="o" rows="1" placeholder="Nhắn Claude…" enterkeyhint="send"></textarea><button id="nut">Gửi</button></div></form>')
    return web_app.khung("Chat với Claude", canh + '<div id="noi"><div class="tai">Đang tải…</div></div>', "chat", admin, qua_internet,
                         js=f"const GOC={json.dumps(goc)};" + JS_CHAT, css_them=CSS_CHAT,
                         dau_phai=f'<a id="moi" class="moi" href="?" hidden>＋ Mới</a><span class="tabmay">{tabs}</span>', sau_main=go)
