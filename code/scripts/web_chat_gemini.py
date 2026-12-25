"""CHAT TU DO VOI GEMINI (25/12/2026) — Nghien cuu → 💬 Chat. Nguoi dung hoi gi cung duoc, ke ca chuyen ngoai du an.
KHAC muc Gemini (tim kenh) va model "Gemini (YT/NC)" trong chat Claude: o day KHONG nap so lieu may, KHONG ep luat chon ngach.

Duong goi: 1) `agy` CLI (tai khoan Google Pro)  2) hong / het han muc → Gemini API mien phi (chi hoi chu)  3) het ca hai → bao ro.
CHI TRA LOI CHU, hai lop chan trong agy (da thu that 25/12: ghi tep, chay lenh, doc tep, tac tu con deu bi chan):
  - tac tu rieng `hoidap` chi co cong cu search_web (.agents/agents/hoidap.md); thieu tep nay thi agy bao loi, khong tu dung tac tu thuong
  - luat cam permissions.deny (cam.json) cho lenh / ghi / doc tep / mcp
Cau hoi gui qua stdin (dong lenh Windows chi ~32.000 ky tu; stdin tren ~60 KB thi agy treo → LS_BYTE).
Han muc: tran rieng TRAN_NGAY cau/ngay/may; viec nen dung o 35%, viec giao o 10% han tuan → chat luon con phan duoi de dung.
So: data/gemini_chat/cuoc/<id>.json (o may da tra loi, giu toi khi nguoi dung xoa), dem.json, log.jsonl (khong ghi noi dung hoi).
Chi ADMIN — gate o web_bang.py.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.join(DA, "data", "gemini_chat")
MODEL = "gemini-helium-medium"
TRAN_NGAY = 100          # cau/ngay/may
HAN_TUAN_SAN, HAN_5H_SAN = 0.04, 0.03
CHU_TOI_DA = 6000        # ky tu 1 cau hoi (ma hoa gui len van duoi 64 KB cua web_bang)
LS_BYTE = 36000          # lich su gui kem, tinh theo byte
GIAY_TOI_DA = 170
CUNG_LUC = 3
_AN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_khoa = threading.RLock()
_chay: dict = {}         # id → {"c": cuoc, "p": Popen | None, "dung": bool}
_da_gui: dict = {}       # ma lan gui (dien thoai tu sinh) → id cuoc

LOI_DAN = """Bạn là Gemini, đang trò chuyện với một người dùng Việt Nam trên điện thoại. Họ hỏi tự do bất cứ chủ đề gì.
- Luôn trả lời bằng tiếng Việt đơn giản, dễ hiểu, trừ khi họ yêu cầu ngôn ngữ khác. Vào thẳng câu trả lời, dài ngắn tùy câu hỏi.
- Việc có thể đã thay đổi (tin tức, giá, thời tiết, lịch, phiên bản) thì tìm web trước rồi trả lời kèm nguồn. Kiến thức ổn định thì trả lời luôn.
- Không chắc thì nói là không chắc, không bịa số hay nguồn.
- Bạn chỉ trả lời bằng chữ. Bạn không mở được tệp, không chạy lệnh, không điều khiển máy hay ứng dụng nào. Họ nhờ việc đó thì nói thẳng là không làm được ở đây.
- Không nhắc tới công cụ nội bộ, quyền hay cấu hình."""
CAM = {"permissions": {"deny": ["command(*)", "write_file(*)", "read_file(*)", "execute_url(*)", "mcp(*)"]}}


# ---------- tep ----------
def _doc_json(p: str, mac):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def _ghi_json(p: str, d) -> None:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tam = f"{p}.{threading.get_ident()}.tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    for lan in range(20):   # Windows: tep dang bi doc thi replace loi → thu lai
        try: os.replace(tam, p); return
        except PermissionError:
            if lan == 19: raise
            time.sleep(0.05)


def _tep(cid: str) -> str: return os.path.join(GOC, "cuoc", cid + ".json")


def doc(cid: str) -> dict | None:
    return _doc_json(_tep(cid), None) if re.fullmatch(r"[0-9a-f]{12}", cid or "") else None


def _dem() -> dict:
    d = _doc_json(os.path.join(GOC, "dem.json"), {}) or {}
    nay = dt.date.today().isoformat()
    return d if d.get("ngay") == nay else {"ngay": nay, "n": 0}


def con_luot() -> int: return max(0, TRAN_NGAY - _dem()["n"])


def _log(**muc) -> None:
    """Chi ghi so do + ten loi, KHONG ghi cau hoi / cau tra loi / khoa."""
    try:
        os.makedirs(GOC, exist_ok=True)
        with open(os.path.join(GOC, "log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"luc": dt.datetime.now().isoformat(timespec="seconds"), **muc}, ensure_ascii=False) + "\n")
    except OSError: pass


# ---------- soan cau hoi ----------
def _lich_su(tin: list[dict]) -> list[dict]:
    """Cap hoi–dap da xong, bo cau loi, giu phan MOI NHAT vua LS_BYTE."""
    cap = [(a, b) for a, b in zip(tin, tin[1:]) if a.get("ai") == "ban" and b.get("ai") == "ai" and b.get("xong") and not b.get("loi") and b.get("chu")]
    ra, tong = [], 0
    for a, b in reversed(cap):
        n = len((a["chu"] + b["chu"]).encode("utf-8"))
        if tong + n > LS_BYTE:
            if not ra: ra = [{"ai": "ban", "chu": a["chu"][:2000]}, {"ai": "ai", "chu": b["chu"][:8000] + " […]"}]   # 1 cau qua dai: giu phan dau, dung quen sach
            break
        ra[:0] = [{"ai": "ban", "chu": a["chu"]}, {"ai": "ai", "chu": b["chu"]}]; tong += n
    return ra


def _ngay() -> str:
    n = dt.datetime.now()
    return f"{['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật'][n.weekday()]} {n:%d/%m/%Y, %H:%M} giờ Việt Nam"


def soan(ls: list[dict], hoi: str) -> str:
    dau = f"Bây giờ là {_ngay()}.\n\n"
    if ls:
        dau += ("Cuộc trò chuyện trước đó giữa hai bên:\n<lich_su>\n" + "\n\n".join(f"[{'Người dùng' if t['ai'] == 'ban' else 'Bạn'}]\n{t['chu']}" for t in ls)
                + "\n</lich_su>\n\nHãy trả lời tin mới nhất dưới đây, nối tiếp cuộc trò chuyện:\n\n")
    return dau + "[Người dùng]\n" + hoi


# ---------- goi Gemini ----------
class HetHan(Exception): pass


def _thu_muc_agy() -> str:
    """Thu muc rieng cho agy + tac tu chi co search_web + luat cam. Ghi lai moi khi noi dung khac (bi sua tay cung ve dung)."""
    tm = os.path.join(GOC, "agy")
    tep = {os.path.join(tm, ".agents", "agents", "hoidap.md"): "---\nname: hoidap\ndescription: Hoi dap tu do, chi tra loi bang chu\nmainAgent: true\ntools: [search_web]\n---\n" + LOI_DAN + "\n",
           os.path.join(tm, "cam.json"): json.dumps(CAM)}
    for p, chu in tep.items():
        try:
            with open(p, encoding="utf-8") as f:
                if f.read() == chu: continue
        except OSError: pass
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(chu)
    return tm


def _giet(p) -> None:
    if p is None or p.poll() is not None: return
    try: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=15, creationflags=_AN)
    except Exception: p.kill()


def _bao_het_han(s: str) -> bool: return bool(re.search(r"quota|exhaust|rate.?limit|\b429\b|usage limit", s or "", re.I))


def hoi_agy(cau: str, viet, dang: dict) -> str:
    """Goi agy, chu ve toi dau goi viet(chu=…) toi do. Loi → RuntimeError (ten loi ngan), het han muc → HetHan."""
    import antigravity as ag
    st = ag.trang_thai_agy()
    if not st.get("co_bin") or not st.get("da_dang_nhap"): raise RuntimeError("chua dang nhap")
    if (st.get("han_con") is not None and st["han_con"] < HAN_TUAN_SAN) or (st.get("han_5h") is not None and st["han_5h"] < HAN_5H_SAN): raise HetHan()
    tm = _thu_muc_agy()
    lenh = [ag.AGY, "--agent", "hoidap", "--model", MODEL, "--settings", os.path.join(tm, "cam.json"), "--disable-slash-commands",
            "--output-format", "stream-json", "--print-timeout", f"{GIAY_TOI_DA}s"]
    env = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "YOUTUBE_API_KEY", "GOOGLE_API_KEY")}
    p = subprocess.Popen(lenh, cwd=tm, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=_AN)
    with _khoa:
        dang["p"] = p
        if dang.get("dung"): _giet(p)
    hen = threading.Timer(GIAY_TOI_DA + 15, _giet, [p]); hen.daemon = True; hen.start()
    kq, buoc, ma = {}, {}, None
    try:
        try: p.stdin.write(cau.encode("utf-8")); p.stdin.close()
        except OSError: pass   # agy thoat som → doc loi o duoi
        for dong in p.stdout:
            try: x = json.loads(dong)
            except ValueError: continue
            if x.get("event") == "init":
                ma = x.get("conversation_id")
                if (x.get("init") or {}).get("agent") != "hoidap": raise RuntimeError("sai tac tu")   # khong bao gio chay tac tu co du cong cu
            elif x.get("event") == "result": kq = x.get("result") or {}
            s = x.get("step_update") or {}
            if s.get("step_type") == "agent_response" and s.get("text_delta"):
                i = s.get("step_index"); buoc[i] = buoc.get(i, "") + s["text_delta"]
                viet(chu=buoc[i], buoc="Đang viết")
            elif s.get("step_type") == "tool" and s.get("state") == "ACTIVE":
                q = str(((s.get("tool_info") or {}).get("parameters") or {}).get("query") or "")[:80]
                viet(chu="", buoc="Đang tìm trên web" + (": " + q if q else ""))
        p.wait(timeout=20)
    finally:
        hen.cancel(); _giet(p)
        if ma: threading.Thread(target=_don_agy, args=(ag.AGY, ma), daemon=True).start()
    chu = (kq.get("response") or "").strip()
    if kq.get("status") == "SUCCESS" and chu and not kq.get("finished_reason"): return chu
    loi = str(kq.get("error") or "")
    if _bao_het_han(loi): raise HetHan()
    if dang.get("dung"): raise RuntimeError("da dung")
    do_dang = (chu or (buoc[max(buoc)] if buoc else "")).strip()
    if len(do_dang) > 80: return do_dang + "\n\n⚠ Câu trả lời bị ngắt giữa chừng. Nhắn “tiếp” để Gemini viết tiếp."
    raise RuntimeError("qua gio" if kq.get("finished_reason") == "print_timeout" or not kq else "agy loi")


def _don_agy(agy: str, ma: str) -> None:
    """agy luu ~0,5 MB moi lan hoi; lich su da nam o data/gemini_chat → xoa dung ban ghi vua tao."""
    if not re.fullmatch(r"[0-9a-f-]{36}", ma): return
    try: subprocess.run([agy, "conversations", "clean", "--yes", ma], capture_output=True, stdin=subprocess.DEVNULL, timeout=60, creationflags=_AN)
    except Exception: pass


def hoi_api(ls: list[dict], hoi: str) -> tuple[str, str]:
    """Du phong: Gemini API mien phi, chi hoi chu, khong cong cu. Khong dung Gemini 4 (20 luot/ngay de cho viec nghien cuu)."""
    import cau_hinh_ai as ch
    import gemini_youtube as gy
    k = ch.lay_khoa()
    if not k["gemini_api_key"]: raise RuntimeError("chua co khoa")
    nho = gy._doc_json(gy.MODEL_TU_TIM, {}) or {}; nay = gy._ngay_google()
    het = {m for m, d in (nho.get("het_han_muc") or {}).items() if d == nay}
    bo = het | set(nho.get("tat") or []) | {ch.MODEL_GEMINI_4}
    ds = [m for m in dict.fromkeys([k["gemini_model"], *k["gemini_model_du_phong"]]) if m not in bo]
    than = json.dumps({"systemInstruction": {"parts": [{"text": LOI_DAN + "\n- Lúc này bạn không tìm web được. Cần tin mới thì nói rõ là chưa kiểm được."}]},
                       "contents": [{"role": "user" if t["ai"] == "ban" else "model", "parts": [{"text": t["chu"]}]} for t in ls]
                       + [{"role": "user", "parts": [{"text": f"(Bây giờ là {_ngay()}.)\n{hoi}"}]}]}).encode()
    het_han = not ds
    for m in ds:
        rq = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", data=than, method="POST",
                                    headers={"Content-Type": "application/json", "x-goog-api-key": k["gemini_api_key"]})
        try:
            with urllib.request.urlopen(rq, timeout=60) as r: j = json.loads(r.read())
            u = (j.get("candidates") or [{}])[0]
            chu = "".join(x.get("text", "") for x in (u.get("content") or {}).get("parts") or [] if not x.get("thought")).strip()
            if chu: return chu, m
        except urllib.error.HTTPError as loi:
            if loi.code == 429: het_han = True
        except Exception: pass
    if het_han: raise HetHan()
    raise RuntimeError("api loi")


def _cau_loi(loi: list) -> str:
    if any(isinstance(x, HetHan) for x in loi):
        return "⚠ Gemini đã hết hạn mức lúc này. Hạn mức tự mở lại sau vài giờ, bạn thử lại sau nhé."
    if any("qua gio" in str(x) for x in loi): return "⚠ Gemini nghĩ quá lâu nên máy đã dừng. Thử hỏi ngắn hơn hoặc tách thành nhiều câu."
    if any("dang nhap" in str(x) for x in loi): return "⚠ Máy này chưa đăng nhập Gemini và đường dự phòng cũng chưa trả lời được."
    return "⚠ Gemini chưa trả lời được, có thể do mạng. Bấm Hỏi lại để thử."


# ---------- cuoc ----------
def gui(cid: str | None, chu: str, ma_gui: str = "") -> dict:
    chu = (chu or "").strip()
    if not chu: return {"tb": "Chưa có câu hỏi."}
    if len(chu) > CHU_TOI_DA: return {"tb": f"Câu hỏi dài quá {CHU_TOI_DA:,} ký tự, tách bớt ra nhé.".replace(",", ".")}
    with _khoa:
        if ma_gui and ma_gui in _da_gui: return {"id": _da_gui[ma_gui], "tb": "ok"}   # dien thoai mat mang gui lai cung 1 tin → khong hoi 2 lan
        if cid in _chay: return {"tb": "Gemini đang trả lời câu trước. Đợi xong rồi gửi nhé."}
        c = doc(cid) if cid else None
        if cid and not c: return {"tb": "Không tìm thấy cuộc này, có thể đã xóa."}
        if len(_chay) >= CUNG_LUC: return {"tb": f"Đang có {CUNG_LUC} câu trả lời cùng lúc. Đợi xong một câu rồi gửi nhé."}
        d = _dem()
        if d["n"] >= TRAN_NGAY: return {"tb": f"Hôm nay đã hỏi đủ {TRAN_NGAY} câu ở máy này. Sang ngày mai lại hỏi được."}
        d["n"] += 1; _ghi_json(os.path.join(GOC, "dem.json"), d)
        nay = time.time()
        if not c: c = {"id": uuid.uuid4().hex[:12], "tieu_de": " ".join(chu.split())[:70], "tao": nay, "tin": []}
        ls = _lich_su(c["tin"])
        c["tin"] += [{"ai": "ban", "chu": chu, "luc": nay}, {"ai": "ai", "chu": "", "luc": nay, "xong": False, "buoc": "Đang nghĩ"}]
        c["sua"] = nay; _ghi_json(_tep(c["id"]), c)
        if ma_gui:
            _da_gui[ma_gui] = c["id"]
            while len(_da_gui) > 200: _da_gui.pop(next(iter(_da_gui)))
        _chay[c["id"]] = {"c": c, "p": None, "dung": False}
    threading.Thread(target=_tra_loi, args=(c["id"], ls, chu), daemon=True).start()
    return {"id": c["id"], "tb": "ok"}


def _tra_loi(cid: str, ls: list[dict], hoi: str) -> None:
    dang = _chay[cid]; c = dang["c"]; m = c["tin"][-1]; t0 = time.time(); loi: list = []; chu = nguon = ""

    def viet(chu=None, buoc=None):
        with _khoa:
            if chu is not None: m["chu"] = chu
            if buoc: m["buoc"] = buoc
    try:
        try: chu, nguon = hoi_agy(soan(ls, hoi), viet, dang), "Gemini Pro"
        except Exception as x:
            loi.append(x)
            if not dang["dung"]:
                viet(chu="", buoc="Đang thử đường dự phòng")
                try: chu, nguon = hoi_api(ls, hoi)[0], "Gemini dự phòng"
                except Exception as y: loi.append(y)
    finally:
        with _khoa:
            if dang["dung"]:
                do_dang = (m.get("chu") or "").strip()
                m.update(chu=(do_dang + "\n\n" if do_dang else "") + "⏹ Đã dừng.", loi=not do_dang)
            elif chu: m.update(chu=chu, nguon=nguon)
            else: m.update(chu=_cau_loi(loi), loi=True)
            m.update(xong=True, giay=round(time.time() - t0)); m.pop("buoc", None)
            c["sua"] = time.time()
            try: _ghi_json(_tep(cid), c)
            finally: _chay.pop(cid, None)
        _log(nguon=nguon or None, giay=m["giay"], dung=dang["dung"] or None,
             loi=[type(x).__name__ if not isinstance(x, RuntimeError) else str(x)[:40] for x in loi] or None)


def dung(cid: str) -> dict:
    with _khoa:
        x = _chay.get(cid)
        if x: x["dung"] = True
    if x: _giet(x["p"])
    return {"tb": "ok"}


def xoa(cid: str) -> dict:
    with _khoa:
        if cid in _chay: return {"tb": "Gemini đang trả lời cuộc này. Dừng trước rồi xóa."}
        if doc(cid):
            try: os.remove(_tep(cid))
            except OSError: return {"tb": "Chưa xóa được, thử lại."}
    return {"tb": "ok"}


def danh_sach() -> dict:
    ra = []
    with _khoa: chay = set(_chay)
    for p in glob.glob(os.path.join(GOC, "cuoc", "*.json")):
        c = _doc_json(p, None)
        if not c: continue
        cuoi = next((t for t in reversed(c["tin"]) if t["ai"] == "ai"), {})
        ra.append({"id": c["id"], "tieu_de": c["tieu_de"], "sua": c["sua"], "dang_chay": c["id"] in chay, "so": sum(t["ai"] == "ban" for t in c["tin"]),
                   "xem": " ".join(re.sub(r"\[([^\]]*)\]\([^)]*\)|[*#`|>]", r"\1", cuoi.get("chu") or "").split())[:110]})
    return {"ds": sorted(ra, key=lambda x: -x["sua"]), "con": con_luot(), "tran": TRAN_NGAY}


def tra_cuoc(cid: str) -> dict:
    with _khoa:
        x = _chay.get(cid); c = x["c"] if x else doc(cid)
        if not c: return {"mat": True, "tin": []}
        if not x and c["tin"] and not c["tin"][-1].get("xong"):   # web khoi dong lai giua chung
            m = c["tin"][-1]; m.update(xong=True, loi=True, chu="⚠ Web vừa khởi động lại nên câu này chưa xong. Bấm Hỏi lại."); m.pop("buoc", None)
            _ghi_json(_tep(cid), c)
        return json.loads(json.dumps({"id": c["id"], "tieu_de": c["tieu_de"], "tin": c["tin"], "dang_chay": bool(x), "bay_gio": time.time(), "con": con_luot()}))


# ---------- web ----------
API = "/app/api/gemini-chat-"


def api(viec: str, f: dict) -> dict:
    if viec == "ds": return danh_sach()
    if viec == "cuoc": return tra_cuoc(f.get("id", ""))
    if viec == "gui": return gui(f.get("id") or None, f.get("chu", ""), f.get("ma", ""))
    if viec == "dung": return dung(f.get("id", ""))
    if viec == "xoa": return xoa(f.get("id", ""))
    return {"tb": "Lệnh lạ."}


CSS = """
#dau-gm{width:100%;max-width:820px;margin-inline:auto}#dau-gm .chon{display:grid;gap:4px;margin:0 0 12px;padding:0;background:none}
.go .hang{align-items:flex-end}.con{font-size:12.5px;color:#64748b;margin:0 4px 5px}.con:empty{display:none}
.cuoc{position:relative;width:100%;text-align:left;border:0;font:inherit;cursor:pointer}.hoi-lai,.xoa{border:0;background:none;color:#2563eb;font:600 14px system-ui;min-height:44px;padding:0 4px;cursor:pointer}.xoa{color:#b91c1c}
.goi-y{display:flex;flex-direction:column;gap:8px;margin:4px 0 16px}.goi-y button{min-height:44px;text-align:left;border:1px solid #cbd5e1;border-radius:12px;background:#fff;color:#0f172a;font:15px/1.35 system-ui;padding:9px 13px;cursor:pointer}
.dung{min-height:36px}.chep{min-height:32px}#moi{border:0;background:none;min-height:44px;cursor:pointer}h2.cu{font-size:15px;margin:4px 2px 8px}#noi{width:100%;max-width:820px;margin-inline:auto}.go>*{max-width:820px;margin-inline:auto}
"""

JS = r"""
const $=s=>document.querySelector(s),e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const Q=new URLSearchParams(location.search),o=$('#o'),noi=$('#noi'),k=document.querySelector('main'),nut=$('#nut'),cam=matchMedia('(pointer:coarse)').matches,LS=localStorage;
let may=DS_MAY.find(m=>m.ma===Q.get('may'))||DS_MAY[0],cid=Q.get('c'),tin=[],chay=false,hen=0,lech=0,luot=0,gui1=null,ds=null;
const api=(m,viec,b,ms=15000)=>{const ac=new AbortController(),h=setTimeout(()=>ac.abort(),ms),p=b&&b._post;if(p)delete b._post;const q=new URLSearchParams(b||{});
 return fetch(m.goc+API+viec+(p?'':'?'+q),{cache:'no-store',signal:ac.signal,...(p?{method:'POST',body:q}:{})}).then(r=>{if(!r.ok)throw r.status;return r.json()}).finally(()=>clearTimeout(h))};
const gio=s=>{s=Math.max(0,Math.round(s));return s<60?s+' giây':Math.floor(s/60)+' phút '+s%60+' giây'};
// [chu](link) → giu cho rieng, vi md() chi biet link tran
function chuHTML(s){const L=[];s=String(s||'').replace(/\u0003/g,'').replace(/\[([^\]\n]{1,300})\]\((https?:\/\/[^\s)]+)\)/g,(m,t,u)=>{L.push([t,u]);return '\u0003'+(L.length-1)+'\u0003'});
 return md(s).replace(/\u0003(\d+)\u0003/g,(m,i)=>L[i]?`<a href="${e(L[i][1])}" target="_blank" rel="noopener noreferrer">${e(L[i][0])}</a>`:'')}
const khoaNhap=()=>'gchat_nhap|'+(cid||'moi');
function veTin(m,i){if(m.ai==='ban')return `<div class="tin ban"><span>${e(m.chu)}</span></div>`;const cuoi=i===tin.length-1;
 return `<div class="tin ai">${m.chu?chuHTML(m.chu):''}${m.xong?`<div class="meta">${m.nguon?e(m.nguon)+' · ':''}${gio(m.giay||0)}${m.loi?'':` · <button type="button" class="chep" data-i="${i}">📋 Chép</button>`}</div>${m.loi&&cuoi?'<button type="button" class="hoi-lai">↻ Hỏi lại</button>':''}`
  :`<div class="dang" role="status"><span class="cham"></span><span class="bc">${e(m.buoc||'Đang nghĩ')}</span><span class="dh" data-luc="${m.luc||0}"></span><button type="button" class="dung">■ Dừng</button></div>`}</div>`}
function dongHo(){document.querySelectorAll('.dh').forEach(x=>x.textContent=gio(Date.now()/1000-lech-x.dataset.luc))}setInterval(dongHo,1000);
function ve(){const day=k.scrollHeight-k.scrollTop-k.clientHeight<150,H=tin.map(veTin);if(!noi._chat){noi.innerHTML='';noi._chat=1}
 H.forEach((h,i)=>{let d=noi.children[i];if(!d){d=document.createElement('div');noi.appendChild(d)}if(d._h!==h){d.innerHTML=h;d._h=h}});
 while(noi.children.length>H.length)noi.lastChild.remove();dongHo();if(day)k.scrollTop=k.scrollHeight}
function conChu(n){$('#con').textContent=n==null?'':n>0?(n<=20?`Còn ${n} câu hôm nay`:''):'Hôm nay đã hết lượt hỏi, mai hỏi tiếp nhé'}
function bao(t){$('#con').textContent=t}
function tai(){if(!cid)return;clearTimeout(hen);const c0=cid,l=++luot;
 api(may,'cuoc',{id:cid}).then(c=>{if(c0!==cid||l!==luot)return;if(c.mat){noi._chat=0;noi.innerHTML='<div class="the">Không tìm thấy cuộc này, có thể đã xóa. Bấm ＋ Mới để hỏi câu khác.</div>';return}
  lech=Date.now()/1000-c.bay_gio;tin=c.tin;chay=c.dang_chay;ve();conChu(c.con);nutGui();if(chay)hen=setTimeout(tai,900)})
 .catch(()=>{if(c0===cid&&l===luot){bao('Mất kết nối, đang thử lại…');hen=setTimeout(tai,3000)}})}
function nutGui(){nut.disabled=chay||!!gui1;nut.textContent=gui1?'Đang gửi':'Gửi'}
const GOI_Y=['Giải thích lạm phát là gì cho người mới','Gợi ý bữa tối nhanh từ trứng và cà chua','Tin công nghệ đáng chú ý hôm nay'];
function veDs(){if(cid)return;noi._chat=0;const R=(ds||[]).flatMap((d,i)=>(d?.ds||[]).map(x=>({...x,m:DS_MAY[i]}))).sort((a,b)=>b.sua-a.sua),thieu=(ds||[]).map((d,i)=>d?null:DS_MAY[i].ma).filter(Boolean);
 noi.innerHTML=(R.length?'':`<div class="nho" style="margin:4px 2px 10px">Hỏi Gemini bất cứ điều gì. Gemini chỉ trả lời bằng chữ, không đụng vào máy hay nick của bạn.</div><div class="goi-y">${GOI_Y.map(x=>`<button type="button">${e(x)}</button>`).join('')}</div>`)
 +(R.length?'<h2 class="cu">Các cuộc trước</h2>':'')+R.map(c=>`<button type="button" class="cuoc" data-c="${e(c.id)}" data-m="${e(c.m.ma)}"><b>${e(c.tieu_de)}</b>${c.dang_chay?'<span class="xem">⏳ Đang trả lời</span>':c.xem?`<span class="xem">${e(c.xem)}</span>`:''}<small>${new Date(c.sua*1000).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'})} · ${c.so} câu hỏi</small></button>`).join('')
 +(thieu.length?`<div class="nho">Chưa đọc được các cuộc ở máy ${e(thieu.join(', '))}.</div>`:'')}
function taiDs(){return Promise.all(DS_MAY.map(m=>api(m,'ds').catch(()=>null))).then(L=>{ds=L;if(cid)return;
 if(L.every(x=>!x)){noi.innerHTML='<div class="the">Chưa kết nối được máy. Kiểm mạng rồi mở lại trang này.</div>';return}
 const i=L.findIndex(x=>x&&x.con>0);may=DS_MAY[i<0?L.findIndex(Boolean):i];conChu(i<0?0:L[i].con);veDs()})}
function mo(m,c,day){may=m;cid=c;tin=[];chay=false;luot++;clearTimeout(hen);const u=c?'?may='+encodeURIComponent(m.ma)+'&c='+c:location.pathname;if(day)history.pushState(null,'',u);else history.replaceState(null,'',u);
 $('#moi').hidden=!c;$('#xoa').hidden=!c;$('#dau-gm').hidden=!!c;noi._chat=0;noi.innerHTML='<div class="tai">Đang tải…</div>';o.value=LS.getItem(khoaNhap())||'';co();nutGui();bao('');if(c)tai();else{if(ds)veDs();taiDs()}}
addEventListener('popstate',()=>{const q=new URLSearchParams(location.search);const m=DS_MAY.find(x=>x.ma===q.get('may'))||DS_MAY[0];mo(m,q.get('c'))});
function gui(t){t=t.trim();if(!t||chay||gui1)return;const luc=Date.now()/1000-lech,moi=!cid,m=may,ma=Math.random().toString(36).slice(2)+Date.now();gui1={t};nutGui();luot++;clearTimeout(hen);
 const cu=tin.slice();tin=[...tin,{ai:'ban',chu:t},{ai:'ai',chu:'',luc,buoc:'Đang gửi'}];ve();k.scrollTop=k.scrollHeight;
 const hong=x=>{gui1=null;tin=cu;if(!o.value)o.value=t;co();LS.setItem(khoaNhap(),o.value);if(moi)veDs();else ve();nutGui();bao('⚠ '+x)};
 const lan=n=>api(m,'gui',{id:cid||'',chu:t,ma,_post:1},25000).catch(x=>{if(n&&typeof x!=='number')return new Promise(r=>setTimeout(r,1500)).then(()=>lan(n-1));throw x});
 if(o.value.trim()===t){o.value='';co();if(cam)o.blur()}
 lan(2).then(j=>{if(j.tb!=='ok')return hong(j.tb||'Chưa gửi được, thử lại.');LS.removeItem(khoaNhap());gui1=null;chay=true;
  if(moi){cid=j.id;history.pushState(null,'','?may='+encodeURIComponent(m.ma)+'&c='+cid);LS.removeItem('gchat_nhap|moi');$('#moi').hidden=$('#xoa').hidden=false;$('#dau-gm').hidden=true;ds=null}nutGui();tai()})
 .catch(()=>hong('Chưa gửi được. Kiểm mạng rồi bấm Gửi lại.'))}
$('#f').onsubmit=ev=>{ev.preventDefault();gui(o.value)};
$('#moi').onclick=()=>{mo(DS_MAY[0],null,1);if(!cam)o.focus()};
$('#xoa').onclick=()=>{if(!cid||!confirm('Xóa cuộc này? Không lấy lại được.'))return;const c=cid,m=may;api(m,'xoa',{id:c,_post:1}).then(j=>{if(j.tb!=='ok')return alert(j.tb);LS.removeItem('gchat_nhap|'+c);ds=null;mo(DS_MAY[0],null)}).catch(()=>alert('Chưa xóa được, kiểm mạng.'))};
noi.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;
 if(b.matches('.cuoc'))return mo(DS_MAY.find(m=>m.ma===b.dataset.m),b.dataset.c,1);
 if(b.closest('.goi-y'))return gui(b.textContent);
 if(b.matches('.dung')){b.disabled=true;if(cid)api(may,'dung',{id:cid,_post:1}).catch(()=>{}).finally(tai);return}
 if(b.matches('.hoi-lai')){const t=[...tin].reverse().find(x=>x.ai==='ban');if(t)gui(t.chu);return}
 if(b.matches('.chep')){const x=(tin[+b.dataset.i]||{}).chu||'',ok=()=>b.textContent='✅ Đã chép';
  if(navigator.clipboard&&isSecureContext)navigator.clipboard.writeText(x).then(ok,()=>{});else{const a=document.createElement('textarea');a.value=x;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()}}});
const co=()=>{o.style.height='auto';o.style.height=Math.min(o.scrollHeight+2,140)+'px'};
o.addEventListener('input',()=>{co();LS.setItem(khoaNhap(),o.value)});o.enterKeyHint=cam?'enter':'send';
o.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&!cam&&!ev.isComposing){ev.preventDefault();$('#f').requestSubmit()}});
// iPhone: ban phim mo → khung vua phan nhin thay, an thanh tab (giong chat Claude)
const vv=window.visualViewport;if(vv&&cam){const khop=()=>{document.body.style.height=vv.height+'px';if(document.body.classList.contains('go-dang'))scrollTo(0,0)};vv.addEventListener('resize',khop);vv.addEventListener('scroll',khop)}
o.addEventListener('focus',()=>{const day=k.scrollHeight-k.scrollTop-k.clientHeight<150;document.body.classList.add('go-dang');setTimeout(()=>{if(day&&cid)k.scrollTop=k.scrollHeight},350)});
o.addEventListener('blur',()=>setTimeout(()=>document.body.classList.remove('go-dang'),350));
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!gui1){if(cid)tai();else taiDs()}});
mo(may,cid);
"""


def trang(qua_internet: bool) -> bytes:
    import web_app
    import web_chat
    go = (f'<form class="go" id="f"><div class="con" id="con" role="status"></div><div class="hang"><textarea id="o" rows="1" maxlength="{CHU_TOI_DA}" placeholder="Hỏi Gemini…" aria-label="Câu hỏi"></textarea>'
          '<button id="nut">Gửi</button></div></form>')
    dau = ('<div id="dau-gm">' + web_app.thanh_muc(True, "gm") + '<div class="doi-gm"><a href="/nghien-cuu?muc=gm">Tìm kênh</a><a class="on">💬 Chat</a></div></div>')   # 25/12 toi: chung muc Gemini cua tab Nghien cuu
    return web_app.khung("Gemini", dau + '<div id="noi"><div class="tai">Đang tải…</div></div>', "nc", True, qua_internet,
                         js=f"const API={json.dumps(API)};" + web_chat.JS_MD + JS, css_them=web_app.CSS_MUC + web_chat.CSS_CHAT + CSS,
                         dau_phai='<button id="xoa" class="xoa" hidden>Xóa</button><button id="moi" class="moi" hidden>＋ Mới</button>', sau_main=go)
