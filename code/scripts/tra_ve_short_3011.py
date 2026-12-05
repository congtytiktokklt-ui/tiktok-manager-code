# -*- coding: utf-8 -*-
"""TRA VE content_type='short' cho nick GIAU short (>=9 short) bi lenh nap 'both' luc don
   (30/11) lat nham sang 'both' split=False. CHI sua config (schedule_save), KHONG dong hang cho
   (hang cho da la shorts dung nhan). Giu NGUYEN post_order (A/B newest) va moi field khac.

Nick: tu data/don_video_dai_3011.json (ok=true, sau_short>=9) + 197,346 (sua tay truoc do).

Chay THU:  py -3 -X utf8 scripts/tra_ve_short_3011.py
Lam THAT:  py -3 -X utf8 scripts/tra_ve_short_3011.py --that
"""
import sys, os, json, time, sqlite3
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
from mcp import call

DB = __import__("db_app").DB.replace(chr(92), "/")
DON = os.path.join(DA, "data", "don_video_dai_3011.json")
SAO = os.path.join(DA, "data", "sao_luu_tra_short_3011.json")
TT  = os.path.join(DA, "data", "ket_qua_tra_short_3011.json")

NHAN = ["enabled","youtubeUrl","timeSlots","caption","hashtags","contentType","videoSource",
        "folderPath","useAiContent","aiTargetLang","postOrder","minViews","maxViews",
        "splitEnabled","splitMode","splitPartCount","splitOverMinutes","splitPartMinutes",
        "forceMinDuration","splitRandomOne"]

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

def ds_giau_short():
    don = json.load(open(DON, encoding="utf-8"))
    r = [int(p) for p, v in don.items() if v.get("ok") and v.get("sau_short", 0) >= 9]
    return sorted(set(r) | {197, 346})

def main():
    that = "--that" in sys.argv
    pids = ds_giau_short()
    sao = json.load(open(SAO, encoding="utf-8")) if os.path.exists(SAO) else {}
    tt  = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}
    print(f"{'LAM THAT' if that else 'CHAY THU (chua ghi)'} | {len(pids)} nick giau short -> content_type='short'\n")
    sua = 0; bo = 0; canh = []
    for pid in pids:
        g = cfg_cua(pid); cfg = g["config"]; ten = g.get("name","?")
        if cfg.get("contentType") == "short" and not cfg.get("splitEnabled"):
            print(f"  {pid:>4} {ten:6} da la short, bo qua"); bo += 1; continue
        if not that:
            print(f"  {pid:>4} {ten:6} {cfg.get('contentType')}->short, split {cfg.get('splitEnabled')}->False, po giu={cfg.get('postOrder')}")
            sua += 1; continue
        if str(pid) not in sao:
            sao[str(pid)] = cfg
            json.dump(sao, open(SAO,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        payload = {"profile": pid}
        for k in NHAN:
            if k in cfg: payload[k] = cfg[k]
        payload.update({"contentType": "short", "splitEnabled": False})
        call("schedule_save", payload); time.sleep(0.25)
        d = db_dong(pid)
        ok = (d["content_type"] == "short" and not bool(d["split_enabled"]) and
              d["post_order"] == cfg.get("postOrder"))
        tt[str(pid)] = {"ten": ten, "content_type": d["content_type"], "split": bool(d["split_enabled"]),
                        "post_order": d["post_order"], "ok": ok}
        json.dump(tt, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"  {pid:>4} {ten:6} {'OK' if ok else '!! KIEM'} content={d['content_type']} split={bool(d['split_enabled'])} po={d['post_order']}")
        if not ok: canh.append(pid)
        sua += 1
    print(f"\n{'da sua' if that else 'se sua'}: {sua} | bo qua: {bo}")
    if canh: print("!! KIEM TRA:", canh)
    if that: print(f"sao luu: {SAO}\nket qua: {TT}")

if __name__ == "__main__":
    main()
