# -*- coding: utf-8 -*-
"""TRAN 3 PHUT cho MOI nick dang BAT (nguoi dung chot 01/12: nang tran tu 1 -> 3 phut).
  - Video (short hoac dai) <= 3 phut: dang NGUYEN (khong cat).
  - Video > 3 phut: cat khuc 3 phut, dang 1 khuc ngau nhien.
Ap cho CA nick 'short' (de short 2-3p dang tron ven) VA nick 'both' (video dai cat 3p thay vi 1p).
Chi doi split: splitEnabled=True, splitMode='minutes', splitOverMinutes=3, splitPartMinutes=3, splitRandomOne=True.
GIU NGUYEN contentType, postOrder (A/B newest), gio dang, AI, caption... Khong nap lai hang cho.
Loai acc da ban. Sao luu truoc khi ghi (hoan tac duoc). Ne +-15 phut gio dang.

Chay THU:  py -3 -X utf8 scripts/tran_3p.py
Lam THAT:  py -3 -X utf8 scripts/tran_3p.py --that [--chi 5,7]
"""
import sys, os, json, time, sqlite3, datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
from mcp import call

DB = __import__("db_app").DB.replace(chr(92), "/")
SAO = os.path.join(DA, "data", "sao_luu", "cfg_tran_video_0412.json")
TT  = os.path.join(DA, "data", "ket_qua_tran_video_0412.json")
# 04/12 nguoi dung chot: short -> >2p cat 1 khuc 1p30 (ngau nhien); kenh dai ('both') -> <=3p dang nguyen, >3p cat khuc 2p, dang LAN LUOT cac khuc
def moi_theo(ct):
    if ct == "both": return {"splitEnabled": True, "splitMode": "minutes", "splitOverMinutes": 3, "splitPartMinutes": 2, "splitRandomOne": False}
    return {"splitEnabled": True, "splitMode": "minutes", "splitOverMinutes": 2, "splitPartMinutes": 1.5, "splitRandomOne": True}
NHAN = ["enabled","youtubeUrl","timeSlots","caption","hashtags","contentType","videoSource",
        "folderPath","useAiContent","aiTargetLang","postOrder","minViews","maxViews",
        "splitEnabled","splitMode","splitPartCount","splitOverMinutes","splitPartMinutes",
        "forceMinDuration","splitRandomOne"]

def db(): return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

def acc_ban(c):
    try: dab = {int(x) for x in json.load(open(os.path.join(DA,"data","da_ban.json"), encoding="utf-8"))}
    except Exception: dab = set()
    ban_f = {r[0] for r in c.execute("select id from folders where name like '%BÁN%'")}
    them = {r[0] for r in c.execute("select id from profiles where folder_id in (select id from folders where name like '%BÁN%')")}
    return dab | them

def slots(pid):
    c = db(); r = c.execute("select time_slots from profile_schedules where profile_id=?", (pid,)).fetchone(); c.close()
    try: return json.loads(r[0]) if r and r[0] else []
    except: return []

def gan_gio(sl, phut=15):
    now = dt.datetime.now()
    for s in sl:
        try: hh, mm = map(int, s.split(":")[:2])
        except: continue
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if abs((now - t).total_seconds()) <= phut*60: return s
    return None

def cfg_cua(pid):
    return json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]

def db_dong(pid):
    c = db(); cols = [r[1] for r in c.execute("pragma table_info(profile_schedules)")]
    row = c.execute("select * from profile_schedules where profile_id=?", (pid,)).fetchone(); c.close()
    return dict(zip(cols, row)) if row else None

def main():
    that = "--that" in sys.argv
    c = db(); ban = acc_ban(c)
    pids = [p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1 order by profile_id") if p not in ban]
    c.close()
    if "--chi" in sys.argv:
        chi = {int(x) for x in sys.argv[sys.argv.index("--chi")+1].split(",")}; pids = [p for p in pids if p in chi]
    sao = json.load(open(SAO, encoding="utf-8")) if os.path.exists(SAO) else {}
    tt  = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}
    # dem can doi
    def dung(p):
        d = db_dong(p); m = moi_theo(d["content_type"])
        return bool(d["split_enabled"]) and d["split_over_minutes"] == m["splitOverMinutes"] and float(d["split_part_minutes"]) == m["splitPartMinutes"] and bool(d["split_random_one"]) == m["splitRandomOne"]
    can = [p for p in pids if not dung(p)]
    print(f"{'LAM THAT' if that else 'CHAY THU'} | {len(pids)} nick BAT | can doi tran video: {len(can)}")
    if not that:
        print("THU — them --that de lam that"); return

    os.makedirs(os.path.dirname(SAO), exist_ok=True)
    ok_n = sai = 0; sai_lien = 0; hang = list(pids)
    while hang:
        pid = hang.pop(0)
        if tt.get(str(pid), {}).get("ok"): continue
        sl = slots(pid)
        if gan_gio(sl):
            if not hang: time.sleep(60)
            hang.append(pid); continue
        cfg = cfg_cua(pid)
        if str(pid) not in sao:
            sao[str(pid)] = {k: cfg.get(k) for k in NHAN}; json.dump(sao, open(SAO,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
        payload = {"profile": pid}
        for k in NHAN:
            if k in cfg: payload[k] = cfg[k]
        payload.update(moi_theo(cfg.get("contentType")))
        call("schedule_save", payload); time.sleep(0.2)
        d = db_dong(pid)
        kiem = (dung(pid) and d["content_type"] == cfg.get("contentType") and d["post_order"] == cfg.get("postOrder"))
        tt[str(pid)] = {"ct": d["content_type"], "over": d["split_over_minutes"], "part": d["split_part_minutes"],
                        "po": d["post_order"], "ok": kiem}
        json.dump(tt, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=1)
        if kiem:
            ok_n += 1; sai_lien = 0
        else:
            sai += 1; sai_lien += 1
            print(f"  {pid} !! KIEM: over={d['split_over_minutes']} part={d['split_part_minutes']} ct={d['content_type']} po={d['post_order']}", flush=True)
            if sai_lien >= 3: print("!! DUNG: 3 nick sai lien tiep"); break
        if ok_n % 40 == 0 and kiem: print(f"  ...{ok_n} nick xong", flush=True)
    print(f"\nxong: {ok_n} | sai: {sai} | sao luu: {SAO}")

if __name__ == "__main__":
    main()
