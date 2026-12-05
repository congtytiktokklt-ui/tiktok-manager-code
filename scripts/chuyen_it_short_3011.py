# -*- coding: utf-8 -*-
"""Chuyen 18 nick IT SHORT (<9 short, sau khi don 30/11) tu content_type='short' sang
BOTH + cat 1 phut, roi nap lai 'both' (lay video dai lam nguon, cat 1p luc dang) de KHOI CAN.
Giu NGUYEN post_order (khong pha A/B newest) va moi field khac.

Moi nick:
  1. schedule_save: contentType='both', split 1 phut (splitEnabled, splitMode='minutes',
     splitOverMinutes=1, splitPartMinutes=1, splitRandomOne=True). Sao luu truoc khi ghi.
  2. clear hang cho -> nap68.nap 'both' (KHONG chay diet_videos -> lay ca video dai).
RAO: ne +-15p gio dang; lo tai >=6/20p -> nghi 15p; 3 nap loi lien tiep -> DUNG.

Chay THU:  py -3 -X utf8 scripts/chuyen_it_short_3011.py
Lam THAT:  py -3 -X utf8 scripts/chuyen_it_short_3011.py --that
1 nick:    py -3 -X utf8 scripts/chuyen_it_short_3011.py --that --chi 57
"""
import sys, os, json, time, sqlite3
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
from mcp import call, may
import nap68
from ap_dung_2110 import loi_tai_gan_day

DB = __import__("db_app").DB.replace(chr(92), "/")
SAO = os.path.join(DA, "data", "sao_luu_it_short_3011.json")
TT  = os.path.join(DA, "data", "ket_qua_it_short_3011.json")

# 18 nick it short tu ket qua don (sh < 9)
PIDS = [57, 63, 106, 111, 134, 144, 151, 158, 163, 169, 199, 237, 238, 307, 313, 322, 340, 342]

NHAN = ["enabled","youtubeUrl","timeSlots","caption","hashtags","contentType","videoSource",
        "folderPath","useAiContent","aiTargetLang","postOrder","minViews","maxViews",
        "splitEnabled","splitMode","splitPartCount","splitOverMinutes","splitPartMinutes",
        "forceMinDuration","splitRandomOne"]
MOI = {"contentType": "both", "splitEnabled": True, "splitMode": "minutes",
       "splitOverMinutes": 1, "splitPartMinutes": 1, "splitRandomOne": True}

def db(): return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

def cfg_cua(pid):
    kq = call("schedule_get", {"profile": pid})
    return json.loads(kq["result"]["content"][0]["text"])

def db_dong(pid):
    c = db()
    cols = [r[1] for r in c.execute("pragma table_info(profile_schedules)")]
    row = c.execute("select * from profile_schedules where profile_id=?", (pid,)).fetchone()
    c.close()
    return dict(zip(cols, row)) if row else None

def hang_cho(pid):
    c = db()
    d = dict(c.execute("select video_type,count(*) from channel_videos where profile_id=? and status='pending' group by video_type", (pid,)).fetchall())
    c.close(); return d

def slots(pid):
    c = db()
    r = c.execute("select time_slots from profile_schedules where profile_id=?", (pid,)).fetchone()
    c.close()
    try: return json.loads(r[0]) if r and r[0] else []
    except: return []

def gan_gio(sl, phut=15):
    from datetime import datetime
    now = datetime.now()
    for s in sl:
        try: hh, mm = map(int, s.split(":")[:2])
        except: continue
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if abs((now - t).total_seconds()) <= phut*60: return s
    return None

def main():
    that = "--that" in sys.argv
    chi = None
    if "--chi" in sys.argv:
        chi = set(int(x) for x in sys.argv[sys.argv.index("--chi")+1].split(","))
    pids = [p for p in PIDS if (chi is None or p in chi)]
    sao = json.load(open(SAO, encoding="utf-8")) if os.path.exists(SAO) else {}
    tt  = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}

    print(f"{'LAM THAT' if that else 'CHAY THU (chua ghi)'} | {len(pids)} nick it short\n")
    if not that:
        for pid in pids:
            g = cfg_cua(pid); cfg = g["config"]
            print(f"  {pid:>4} {g.get('name','?'):6} contentType {cfg.get('contentType')}->both, split {cfg.get('splitEnabled')}->True 1p, postOrder giu={cfg.get('postOrder')} | cho={hang_cho(pid)}")
        return

    lien_loi = 0; xong = 0
    for pid in pids:
        if tt.get(str(pid), {}).get('ok'):
            print(f"  {pid}: da xong truoc, bo qua"); continue
        while loi_tai_gan_day(20) >= 6:
            print(f"[{time.strftime('%H:%M:%S')}] loi tai >=6/20p -> nghi 15p", flush=True); time.sleep(900)
        sl = slots(pid); dem = 0
        while gan_gio(sl) and dem < 20:
            print(f"  {pid}: trong ±15p gio dang {gan_gio(sl)} -> cho 60s", flush=True); time.sleep(60); dem += 1

        g = cfg_cua(pid); cfg = g["config"]; ten = g.get("name","?")
        # 1) sao luu + doi config
        if str(pid) not in sao:
            sao[str(pid)] = cfg
            json.dump(sao, open(SAO,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        payload = {"profile": pid}
        for k in NHAN:
            if k in cfg: payload[k] = cfg[k]
        payload.update(MOI)
        call("schedule_save", payload); time.sleep(0.3)
        d = db_dong(pid)
        cfg_ok = (d["content_type"] == "both" and bool(d["split_enabled"]) and
                  d["split_over_minutes"] == 1 and float(d["split_part_minutes"]) == 1.0 and
                  bool(d["split_random_one"]) and d["post_order"] == cfg.get("postOrder"))
        if not cfg_ok:
            tt[str(pid)] = {"ten": ten, "cfg_ok": False, "err": "config sai", "ok": False,
                            "db": {"ct": d["content_type"], "se": d["split_enabled"], "po": d["post_order"]}}
            json.dump(tt, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
            lien_loi += 1
            print(f"[{time.strftime('%H:%M:%S')}] {pid} !! CONFIG SAI: {tt[str(pid)]['db']} (lien_loi={lien_loi})", flush=True)
            if lien_loi >= 3:
                print("\n!! DUNG: 3 loi lien tiep.", flush=True); break
            continue

        # 2) clear + nap 'both' (KHONG diet -> lay ca video dai lam nguon)
        truoc = hang_cho(pid)
        may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'})
        try:
            kq, n, by = nap68.nap(may, pid)
        except Exception as e:
            tt[str(pid)] = {"ten": ten, "cfg_ok": True, "err": f"nap loi: {e}", "ok": False}
            json.dump(tt, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
            lien_loi += 1
            print(f"[{time.strftime('%H:%M:%S')}] {pid} !! NAP LOI: {e} (lien_loi={lien_loi})", flush=True)
            if lien_loi >= 3:
                print("\n!! DUNG: 3 loi lien tiep.", flush=True); break
            continue
        sau = hang_cho(pid)
        sh, vi = sau.get('shorts', 0), sau.get('video', 0)
        tong = sh + vi
        ok = tong > 0
        rec = {"ten": ten, "cfg_ok": True, "truoc": truoc, "sau": sau,
               "tong_nguon": tong, "ok": ok, "luc": time.strftime("%H:%M:%S")}
        tt[str(pid)] = rec
        json.dump(tt, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        if ok:
            lien_loi = 0; xong += 1
            print(f"[{time.strftime('%H:%M:%S')}] {pid} OK: both+cat1p, nguon={tong} (shorts={sh}, video={vi})", flush=True)
        else:
            lien_loi += 1
            print(f"[{time.strftime('%H:%M:%S')}] {pid} !! NGUON RONG: {sau} (lien_loi={lien_loi})", flush=True)
            if lien_loi >= 3:
                print("\n!! DUNG: 3 loi lien tiep.", flush=True); break
        time.sleep(1)

    print(f"\nxong: {xong}/{len(pids)} | sao luu: {SAO} | ket qua: {TT}")

if __name__ == "__main__":
    main()
