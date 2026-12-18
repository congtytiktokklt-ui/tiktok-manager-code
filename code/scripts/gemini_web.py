"""GEMINI PRO TREN CHROME RIENG (16/12/2026) — Tang 3 du phong khi chua co API key va agy M2 chua san sang.

Luu phien dang nhap Google Pro o %LOCALAPPDATA%\\tiktokmanager\\gemini_pro_chrome (NGOAI repo GitHub).
An toan tai khoan: toi da 40 cau/ngay, cach nhau it nhat 65 giay. Khong bao gio tu vuot CAPTCHA hay dang nhap lai.

    py -X utf8 scripts/gemini_web.py trang-thai
    py -X utf8 scripts/gemini_web.py dang-nhap              # mo Chrome cho nguoi dung tu dang nhap 1 lan
    py -X utf8 scripts/gemini_web.py hoi "cau hoi" [--url https://youtube.com/shorts/...]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

PROFILE_DIR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "tiktokmanager", "gemini_pro_chrome")
HAN_MUC_FILE = os.path.join(DA, "data", "gemini_yt", "web_han_muc.json")
LOG_FILE = os.path.join(DA, "data", "gemini_yt", "web_log.jsonl")
MIN_GIAN_CACH = 65
TRAN_NGAY = 40

CHROME_UNG_VIEN = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def _doc_hm() -> dict:
    try:
        with open(HAN_MUC_FILE, encoding="utf-8") as f:
            d = json.load(f) or {}
    except (OSError, ValueError):
        d = {}
    hom = dt.date.today().isoformat()
    if d.get("ngay") != hom:
        d["ngay"] = hom
        d["dem"] = 0
    d.setdefault("dem", 0)
    return d


def _ghi_hm(d: dict) -> None:
    os.makedirs(os.path.dirname(HAN_MUC_FILE), exist_ok=True)
    tam = HAN_MUC_FILE + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tam, HAN_MUC_FILE)


def _ghi_log(muc: dict) -> None:
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"luc": dt.datetime.now().isoformat(timespec="seconds"), **muc}, ensure_ascii=False) + "\n")


def _co_cookies() -> bool:
    for rel in ("Default/Cookies", "Default/Network/Cookies"):
        p = os.path.join(PROFILE_DIR, *rel.split("/"))
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            return True
    return False


def trang_thai() -> dict:
    hm = _doc_hm()
    da_cai = any(os.path.isfile(p) for p in CHROME_UNG_VIEN)
    co_prof = os.path.isdir(PROFILE_DIR) and _co_cookies()
    da_dn = bool(hm.get("da_dang_nhap_luc")) and co_prof
    return {
        "da_cai_chrome": da_cai,
        "co_profile": co_prof,
        "da_dang_nhap": da_dn,
        "da_dang_nhap_luc": hm.get("da_dang_nhap_luc"),
        "da_hoi_hom_nay": int(hm.get("dem") or 0),
        "tran_ngay": TRAN_NGAY,
        "lan_cuoi": hm.get("lan_cuoi"),
        "profile_dir": PROFILE_DIR,
        "san_sang": bool(da_cai and da_dn and int(hm.get("dem") or 0) < TRAN_NGAY),
    }


def _tach_json(s: str):
    m = re.search(r"```(?:json)?\s*(.*?)```", s or "", re.S)
    s = m.group(1) if m else (s or "")
    for mo, dong in (("{", "}"), ("[", "]")):
        a, b = s.find(mo), s.rfind(dong)
        if a >= 0 and b > a:
            try: return json.loads(s[a:b + 1])
            except ValueError: pass
    return None


def _mo_context(p, headless: bool):
    os.makedirs(PROFILE_DIR, exist_ok=True)
    args = ["--disable-blink-features=AutomationControlled", "--no-first-run"]
    loi = None
    for kieu in ("chrome", "msedge", None):
        try:
            kw = {"headless": headless, "args": args, "locale": "en-US", "viewport": {"width": 1280, "height": 840}}
            if kieu: kw["channel"] = kieu
            return p.chromium.launch_persistent_context(PROFILE_DIR, **kw)
        except Exception as e:
            loi = e
    raise loi


def dang_nhap(cho_giay: int = 300) -> bool:
    """Mo Chrome co giao dien de nguoi dung tu dang nhap Google Gemini Pro 1 lan."""
    from playwright.sync_api import sync_playwright
    print(f"Mo Chrome tai: {PROFILE_DIR}")
    print("Hay dang nhap tai khoan Google Gemini Pro tren cua so vua mo...")
    with sync_playwright() as p:
        ctx = _mo_context(p, headless=False)
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto("https://gemini.google.com/app", wait_until="domcontentloaded", timeout=45000)
        han = time.time() + cho_giay
        ok = False
        while time.time() < han:
            try:
                u = pg.url or ""
                if "gemini.google.com" in u and "accounts.google.com" not in u:
                    o = pg.locator('rich-textarea div[contenteditable="true"], div[contenteditable="true"][role="textbox"]')
                    if o.count() > 0:
                        # Kiem tra xem da thoat man hinh "Sign in" chua
                        nut_dn = pg.locator('a:has-text("Sign in"), button:has-text("Sign in")')
                        if nut_dn.count() == 0:
                            ok = True
                            break
            except Exception:
                break
            time.sleep(2)
        if ok:
            hm = _doc_hm()
            hm["da_dang_nhap_luc"] = dt.datetime.now().isoformat(timespec="seconds")
            _ghi_hm(hm)
            print("Da ghi nhan phien Gemini Pro! Co the dong trinh duyet.")
            time.sleep(2)
        else:
            print("Het thoi gian cho hoac cua so da dong truoc khi dang nhap xong.")
        try: ctx.close()
        except Exception: pass
        return ok


def _lay_tra_loi_cuoi(pg) -> str:
    # 18/12: JSON dai doi khi hien dang "cay" (JSON/Tree/Ma) → inner_text vo nat; lay chu goc trong code/pre neu co
    try:
        ma = pg.evaluate("""() => { const m=[...document.querySelectorAll('model-response message-content')].pop(); if(!m) return '';
            return [...m.querySelectorAll('pre, code')].map(e=>e.textContent||'').sort((a,b)=>b.length-a.length)[0] || '' }""")
        if ma and ma.strip()[:1] in "{[":
            return ma.strip()
    except Exception:
        pass
    for sel in ("model-response message-content", "message-content .markdown", "model-response"):
        loc = pg.locator(sel)
        n = loc.count()
        if n > 0:
            try: return (loc.nth(n - 1).inner_text(timeout=3000) or "").strip()
            except Exception: pass
    return ""


CHE_DO = "Hydrogen"   # 18/12: "Neon" (phan tich sau) mat ~150s chi de tra loi 1 cau "xin chao" → het gio, tra rong. Hydrogen = tro giup hang ngay, nhanh


def _chon_che_do(pg) -> None:
    """Chon che do Gemini nhanh cho cuoc tro chuyen nay (khong ep: loi thi giu che do dang co)."""
    try:
        for ten in (CHE_DO, "Neon", "Carbon", "Tự động", "Auto"):
            nut = pg.locator(f'button:has-text("{ten}")').last
            if nut.count() and nut.is_visible():
                if CHE_DO in (nut.inner_text() or ""):
                    return
                nut.click(); time.sleep(1.2)
                muc = pg.locator(f'gem-menu-item:has-text("{CHE_DO}"), [role=menuitem]:has-text("{CHE_DO}"), [role=menuitemradio]:has-text("{CHE_DO}")').first
                if muc.count():
                    muc.click(); time.sleep(1.0)
                else:
                    pg.keyboard.press("Escape")
                return
    except Exception:
        try: pg.keyboard.press("Escape")
        except Exception: pass


def hoi(prompt: str, youtube_url: str = "", timeout: int = 300) -> tuple[dict | list | None, str, str]:
    """Hoi Gemini Pro qua Chrome rieng. -> (kq_json, text_tho, trang_thai)."""
    st = trang_thai()
    if not st["da_dang_nhap"]:
        return None, "Chua dang nhap Chrome Gemini Pro. Chay: py -X utf8 scripts/gemini_web.py dang-nhap", "chua_dang_nhap"
    hm = _doc_hm()
    if int(hm.get("dem") or 0) >= TRAN_NGAY:
        return None, f"Da cham tran an toan {TRAN_NGAY} cau/ngay cho Chrome Gemini Pro.", "het_han_muc"
    lan_cuoi = float(hm.get("lan_cuoi_ts") or 0)
    con_cho = MIN_GIAN_CACH - (time.time() - lan_cuoi)
    if con_cho > 0:
        time.sleep(min(con_cho, 90))

    from playwright.sync_api import sync_playwright
    noi_dung = f"{youtube_url}\n\n{prompt}" if youtube_url else prompt
    if "JSON" in prompt:
        noi_dung += "\n\nWrite the JSON as plain text on one line. Do not use a code block, table or tree view."
    t0 = time.time()
    try:
        with sync_playwright() as p:
            ctx = _mo_context(p, headless=True)
            try:
                pg = ctx.pages[0] if ctx.pages else ctx.new_page()
                pg.goto("https://gemini.google.com/app", wait_until="domcontentloaded", timeout=45000)
                time.sleep(2.5)
                u = pg.url or ""
                if "accounts.google.com" in u or pg.locator('a:has-text("Sign in"), button:has-text("Sign in")').count() > 0:
                    _ghi_log({"ok": False, "ly_do": "can_dang_nhap_hoac_xac_minh", "url": u[:120]})
                    return None, "Phien Gemini Pro can dang nhap hoac xac minh lai.", "chan"
                if (pg.locator('iframe[src*="recaptcha"]').count() > 0 or pg.get_by_text(re.compile("verify you are human", re.I)).count() > 0):
                    _ghi_log({"ok": False, "ly_do": "gap_captcha"})
                    return None, "Gap kiem tra chong bot/CAPTCHA — dung ngay.", "chan"

                o = pg.locator('rich-textarea div[contenteditable="true"], div[contenteditable="true"][role="textbox"], textarea').first
                o.wait_for(state="visible", timeout=20000)
                _chon_che_do(pg)
                dem_cu = pg.locator("model-response").count()
                o.click()
                o.fill(noi_dung)
                time.sleep(0.6)
                nut_gui = pg.locator('button[aria-label*="Send"], button.send-button, button[mattooltip*="Send"]').first
                if nut_gui.count() > 0 and nut_gui.is_enabled():
                    nut_gui.click()
                else:
                    pg.keyboard.press("Enter")

                han = time.time() + timeout
                txt_cu, on_dinh = "", 0
                while time.time() < han:
                    # 18/12: "pending-response" con = Gemini dang nghi → chua doc (truoc day doc som / het gio khi chua tra loi)
                    if (pg.locator("model-response").count() > dem_cu and pg.locator("pending-response").count() == 0
                            and pg.locator('model-response [aria-busy="true"]').count() == 0):
                        txt = _lay_tra_loi_cuoi(pg)
                        if txt and txt == txt_cu:
                            on_dinh += 1
                            if on_dinh >= 3:
                                break
                        else:
                            txt_cu = txt
                            on_dinh = 0
                    time.sleep(1.0)
                tl = _lay_tra_loi_cuoi(pg)
            finally:
                ctx.close()
    except Exception as loi:
        _ghi_log({"ok": False, "giay": round(time.time() - t0, 1), "loi": str(loi)[:160]})
        return None, f"Loi Chrome Gemini Pro: {str(loi)[:150]}", "loi"

    hm = _doc_hm()
    hm["dem"] = int(hm.get("dem") or 0) + 1
    hm["lan_cuoi"] = dt.datetime.now().isoformat(timespec="seconds")
    hm["lan_cuoi_ts"] = time.time()
    _ghi_hm(hm)
    kq = _tach_json(tl)
    _ghi_log({"ok": bool(tl), "co_json": kq is not None, "giay": round(time.time() - t0, 1), "url_yt": bool(youtube_url)})
    if not tl:
        return None, "Gemini Pro web khong tra noi dung trong thoi gian cho.", "rong"
    return kq, tl, "ok"


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "trang-thai"
    if cmd == "trang-thai":
        print(json.dumps(trang_thai(), ensure_ascii=False, indent=2))
    elif cmd == "dang-nhap":
        sys.exit(0 if dang_nhap() else 1)
    elif cmd == "hoi" and len(a) >= 2:
        url = a[a.index("--url") + 1] if "--url" in a and a.index("--url") + 1 < len(a) else ""
        kq, tl, st = hoi(a[1], youtube_url=url)
        print("Trang thai:", st)
        print(json.dumps(kq, ensure_ascii=False, indent=2) if kq is not None else tl[:1500])
    else:
        sys.exit(__doc__)
