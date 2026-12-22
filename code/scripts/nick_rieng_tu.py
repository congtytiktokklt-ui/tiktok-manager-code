"""NICK RIENG TU (22/12): nick de "Private account" = BAT thi nguoi la khong xem duoc video → 0 view, 0 fl.

    py -X utf8 scripts/nick_rieng_tu.py                     # DO: doc DB app (isPrivate), in danh sach (khong mo nick)
    py -X utf8 scripts/nick_rieng_tu.py --bao               # DO + ghi/xoa muc "nick_rieng_tu" tren web (chay hang ngay)
    py -X utf8 scripts/nick_rieng_tu.py 148 146 --that      # mo tung nick, tat cong tac Private account, tai lai trang kiem

Chi dung cong tac Private account, khong doi gi khac. Ket qua: data/rieng_tu/ket_qua.json.
Sua xong goi check_info de DB app cap nhat isPrivate.
"""
import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
import time

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from db_app import DB
from mcp import call

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
OUT = os.path.join(DA, "data", "rieng_tu"); os.makedirs(OUT, exist_ok=True)
KQ = os.path.join(OUT, "ket_qua.json")
# tim dong co chu "Private account" roi leo len toi khi gap cong tac
JS_TIM = """(()=>{const n=[...document.querySelectorAll('*')].find(e=>!e.children.length&&e.textContent.trim()==='Private account');
if(!n)return null;let h=n,s=null;for(let i=0;i<7&&h&&!s;i++){h=h.parentElement;s=h&&h.querySelector('[role=switch],input[type=checkbox]')}
if(!s)return null;window.__ct=s;return s})()"""
JS_DOC = "(()=>{const s=" + JS_TIM + """;if(!s)return JSON.stringify({co:false,u:location.href});
s.scrollIntoView({block:'center'});let v=s;while(v&&v.getBoundingClientRect().width<20)v=v.parentElement;const r=v.getBoundingClientRect();
return JSON.stringify({co:true,bat:s.checked===true||s.getAttribute('aria-checked')==='true',khoa:!!s.disabled,x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height})})()"""

JS_XN = """(()=>{if(!document.body.innerText.includes('Switch to public account'))return 'null';
const b=[...document.querySelectorAll('button')].find(e=>e.textContent.trim()==='Confirm');if(!b)return 'null';
const r=b.getBoundingClientRect();return JSON.stringify({x:r.x+r.width/2,y:r.y+r.height/2})})()"""
JS_NGU = """(()=>{const b=[...document.querySelectorAll('button')].find(e=>e.textContent.trim()==='Return for now');if(!b)return 'null';
const r=b.getBoundingClientRect();return r.width?JSON.stringify({x:r.x+r.width/2,y:r.y+r.height/2}):'null'})()"""


def goi(ten, a, t=120):
    r = call(ten, a, t).get("result") or {}
    chu = " ".join(x.get("text", "") for x in r.get("content", []))
    if r.get("isError"): raise RuntimeError(f"{ten}: {chu[:200]}")
    try: return json.loads(chu)
    except ValueError: return {"text": chu}


def doc_kq():
    try: return json.load(open(KQ, encoding="utf-8"))
    except (OSError, ValueError): return {}


def do():
    """[(pid, bat_lich)] nick app ghi isPrivate."""
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); ra = []
    q = ("select p.id, p.tiktok_account, coalesce(s.enabled,0) from profiles p left join profile_schedules s on s.profile_id=p.id "
         "left join folders f on f.id=p.folder_id where p.deleted_at is null and coalesce(f.name,'')<>'Acc ĐÃ BÁN'")
    for p, t, e in c.execute(q):
        try: u = (json.loads(t or "{}") or {}).get("user") or {}
        except ValueError: continue
        if u.get("isPrivate"): ra.append((p, e))
    return ra


def qua_gio_ngu(p):
    """Man "Sleep hours" (nick khai tuoi teen) che trang → bam "Return for now"."""
    n = json.loads(goi("browser_eval", {"profile": p, "script": JS_NGU})["value"])
    if n: goi("browser_call", {"profile": p, "method": "click", "args": [n]}); print(f"  #{p}: qua man Sleep hours"); time.sleep(4)


def mo_trang(p):
    goi("browser_goto", {"profile": p, "url": "https://www.tiktok.com/setting", "waitUntil": "domcontentloaded"})
    for _ in range(12):
        time.sleep(3); qua_gio_ngu(p)
        d = json.loads(goi("browser_eval", {"profile": p, "script": JS_DOC})["value"])
        if d["co"]:
            time.sleep(4); qua_gio_ngu(p); return json.loads(goi("browser_eval", {"profile": p, "script": JS_DOC})["value"])
    raise RuntimeError(f"khong thay cong tac Private account ({d.get('u')})")


def chup(p, duoi):
    try: goi("browser_call", {"profile": p, "method": "screenshotToFile", "args": [os.path.join(OUT, f"{p}_{duoi}.png").replace("\\", "/")]})
    except Exception as e: print("  chup loi:", e)


def sua(p):
    goi("browser_open", {"profiles": [p]}, 180)
    try:
        time.sleep(4); d = mo_trang(p)
        if not d["bat"]: return "ok", "da cong khai san"
        if d["khoa"]: return "khoa", "TikTok khoa cong tac"
        goi("browser_call", {"profile": p, "method": "click", "args": [{"x": d["x"], "y": d["y"]}]})
        time.sleep(3)   # TikTok hoi "Switch to public account?" → bam Confirm
        n = json.loads(goi("browser_eval", {"profile": p, "script": JS_XN})["value"])
        if not n: chup(p, "sau_bam"); return "loi", "khong thay hop Switch to public account"
        goi("browser_call", {"profile": p, "method": "click", "args": [n]})
        time.sleep(4); chup(p, "sau_bam")
        d = mo_trang(p); chup(p, "tai_lai")   # tai lai trang: doc trang thai that tu TikTok
        return ("loi", "bam roi van rieng tu") if d["bat"] else ("ok", "da chuyen cong khai")
    finally: goi("browser_close", {"profiles": [p]})


def main():
    ds = [int(a) for a in sys.argv[1:] if a.isdigit()]
    if ds and "--that" in sys.argv:
        for p in ds:
            try: k, m = sua(p)
            except Exception as e: k, m = "loi", str(e)[:250]
            kq = doc_kq(); kq[str(p)] = {"kq": k, "mo_ta": m, "luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}"}
            json.dump(kq, open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"#{p}: {k} - {m}")
            if k == "ok":
                try: goi("check_info", {"profiles": [p]}, 180)
                except Exception as e: print("  check_info loi:", e)
        return
    r = do(); bat = [p for p, e in r if e]; tat = [p for p, e in r if not e]
    print(f"Riêng tư: {len(bat)} nick đang bật lịch {bat}, {len(tat)} nick tắt lịch {tat}")
    if "--bao" not in sys.argv: return
    cd = [sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py")]
    if r: subprocess.run(cd + ["them", "nick_rieng_tu", f"{len(r)} nick để RIÊNG TƯ, người lạ không xem được video: {[p for p, _ in r]}",
                               "Chuyển các nick này sang công khai? (chỉ tắt công tắc Private account)"])
    elif "nick_rieng_tu" in json.load(open(os.path.join(DA, "data", "cho_duyet.json"), encoding="utf-8")):
        subprocess.run(cd + ["xong", "nick_rieng_tu", "Không còn nick nào riêng tư"])


if __name__ == "__main__": main()
