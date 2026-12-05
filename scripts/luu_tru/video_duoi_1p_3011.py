# -*- coding: utf-8 -*-
"""Chi up video DUOI 1 PHUT, uu tien Short (yeu cau nguoi dung 30/11).
Phan loai nick BAT theo hang cho:
  - CO short (shorts>=1): contentType='short' (chi lay short), splitEnabled=False.
  - KHONG short (chi video dai): giu nguon, cat khuc 1 phut + chi dang 1 khuc
    (splitEnabled=True, splitMode='minutes', splitOverMinutes=1, splitPartMinutes=1, splitRandomOne=True).
Giu NGUYEN moi field khac (doc qua schedule_get, luu lai het, chi sua phan can).
KHONG dong vao 10 nick vua thay kenh (51,60,61,62,66,69,80,84,92,101)? -> VAN sua (yeu cau ap dung ca may);
nhung KHONG dong post_order (de khong lam hong A/B newest).

Chay THU:  py -3 -X utf8 scripts/video_duoi_1p_3011.py
Lam THAT:  py -3 -X utf8 scripts/video_duoi_1p_3011.py --that
1 nick:    py -3 -X utf8 scripts/video_duoi_1p_3011.py --that --chi 6
"""
import sys, os, json, time, sqlite3, collections
sys.path.insert(0, os.path.dirname(__file__))
from mcp import call

DA = r"C:\code\du-an-tool-profile v2"
SAO = os.path.join(DA, "data", "sao_luu_video1p_3011.json")
TT  = os.path.join(DA, "data", "ket_qua_video1p_3011.json")
DB  = __import__("db_app").DB.replace(chr(92), "/")

NHAN = ["enabled","youtubeUrl","timeSlots","caption","hashtags","contentType","videoSource",
        "folderPath","useAiContent","aiTargetLang","postOrder","minViews","maxViews",
        "splitEnabled","splitMode","splitPartCount","splitOverMinutes","splitPartMinutes",
        "forceMinDuration","splitRandomOne"]

def cfg_cua(pid):
    kq = call("schedule_get", {"profile": pid})
    return json.loads(kq["result"]["content"][0]["text"])

def db_dong(pid):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    cols = [r[1] for r in c.execute("pragma table_info(profile_schedules)")]
    row = c.execute("select * from profile_schedules where profile_id=?", (pid,)).fetchone()
    c.close()
    return dict(zip(cols, row)) if row else None

def phan_loai():
    """tra ve dict pid -> 'co_short' | 'ko_short' cho nick BAT."""
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    per = collections.defaultdict(lambda: collections.Counter())
    for pid, t, n in c.execute("""select cv.profile_id, cv.video_type, count(*) from channel_videos cv
          join profile_schedules ps on ps.profile_id=cv.profile_id
          where ps.enabled=1 and cv.status='pending' group by cv.profile_id, cv.video_type"""):
        per[pid][t] = n
    bat = [r[0] for r in c.execute("select profile_id from profile_schedules where enabled=1")]
    c.close()
    loai = {}
    for pid in bat:
        loai[pid] = "co_short" if per[pid].get("shorts", 0) >= 1 else "ko_short"
    return loai

def main():
    that = "--that" in sys.argv
    chi = int(sys.argv[sys.argv.index("--chi")+1]) if "--chi" in sys.argv else None
    loai = phan_loai()
    pids = sorted(loai)
    if chi is not None:
        pids = [p for p in pids if p == chi]
    n_co = sum(1 for p in loai if loai[p]=="co_short")
    n_ko = sum(1 for p in loai if loai[p]=="ko_short")
    print(f"{'LAM THAT' if that else 'CHAY THU (chua ghi)'} | nick BAT: {len(loai)} (co_short {n_co}, ko_short {n_ko})\n")

    sao = json.load(open(SAO)) if os.path.exists(SAO) else {}
    kq = json.load(open(TT)) if os.path.exists(TT) else {}
    sua = 0; bo = 0; canh = []

    for pid in pids:
        g = cfg_cua(pid); cfg = g["config"]; ten = g.get("name","?")
        if not cfg.get("enabled"):
            bo += 1; continue
        lo = loai[pid]
        payload = {"profile": pid}
        for k in NHAN:
            if k in cfg: payload[k] = cfg[k]
        # GIU post_order nguyen (khong dung A/B newest)
        if lo == "co_short":
            moi = {"contentType": "short", "splitEnabled": False}
        else:  # ko_short: khong co short -> lay video (both) roi cat 1 phut, dang 1 khuc
            moi = {"contentType": "both", "splitEnabled": True, "splitMode": "minutes",
                   "splitOverMinutes": 1, "splitPartMinutes": 1, "splitRandomOne": True}
        # neu da dung het roi thi bo qua
        da_dung = all(cfg.get(k) == v for k, v in moi.items())
        if da_dung:
            print(f"  {pid:>4} {ten:6} [{lo}] da dung, bo qua"); bo += 1; continue
        payload.update(moi)

        if not that:
            print(f"  {pid:>4} {ten:6} [{lo}] contentType {cfg.get('contentType')}->{payload['contentType']} split {cfg.get('splitEnabled')}->{payload['splitEnabled']}"
                  + (f" part{payload.get('splitPartMinutes')}m randomOne={payload.get('splitRandomOne')}" if lo=='ko_short' else ""))
            sua += 1; continue

        if str(pid) not in sao:
            sao[str(pid)] = cfg
            json.dump(sao, open(SAO,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        call("schedule_save", payload); time.sleep(0.25)
        d = db_dong(pid)
        # kiem: dung field moi + post_order giu nguyen
        ok = (d["content_type"] == payload["contentType"] and
              bool(d["split_enabled"]) == bool(payload["splitEnabled"]) and
              d["post_order"] == cfg.get("postOrder"))
        if lo == "ko_short":
            ok = ok and bool(d["split_random_one"]) == True and float(d["split_part_minutes"]) == 1.0 and d["split_over_minutes"] == 1
        kq[str(pid)] = {"ten": ten, "loai": lo, "content_type": d["content_type"],
                        "split": d["split_enabled"], "post_order": d["post_order"], "ok": ok}
        json.dump(kq, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"  {pid:>4} {ten:6} [{lo}] {'OK' if ok else '!! KIEM TRA'} content={d['content_type']} split={d['split_enabled']} po={d['post_order']}")
        if not ok: canh.append(pid)
        sua += 1

    print(f"\n{'da sua' if that else 'se sua'}: {sua} | bo qua: {bo}")
    if canh: print("!! KIEM TRA:", canh)
    if that: print(f"sao luu: {SAO}\nket qua: {TT}")

if __name__ == "__main__":
    main()
