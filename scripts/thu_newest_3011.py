# -*- coding: utf-8 -*-
"""Thu nghiem chong Trung (A/B 30/11): doi post_order 'popular' -> 'newest' tren 25 nick kenh tot.
Giu NGUYEN moi field khac (doc config qua schedule_get, luu lai het, chi sua postOrder).
10 nick vua thay kenh (51,60,61,62,66,69,80,84,92,101) va dai test nuoi (id>=398) KHONG dung -> de doi chung.

Chay THU (in ra se doi gi, khong ghi):  py -3 -X utf8 scripts/thu_newest_3011.py
Lam THAT:                               py -3 -X utf8 scripts/thu_newest_3011.py --that
Lam THAT 1 nick de kiem tra:            py -3 -X utf8 scripts/thu_newest_3011.py --that --chi 6
"""
import sys, os, json, time, sqlite3
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from mcp import call

DA = r"C:\code\du-an-tool-profile v2"
DS = os.path.join(DA, "data", "thu_newest_3011.json")     # danh sach 25 pid
SAO = os.path.join(DA, "data", "sao_luu_newest_3011.json")  # sao luu config goc
TT  = os.path.join(DA, "data", "ket_qua_newest_3011.json")  # ket qua chay
DB  = __import__("db_app").DB.replace(chr(92), "/")

# field schedule_save CHAP NHAN (giu nguyen tat ca, chi doi postOrder)
NHAN = ["enabled","youtubeUrl","timeSlots","caption","hashtags","contentType","videoSource",
        "folderPath","useAiContent","aiTargetLang","postOrder","minViews","maxViews",
        "splitEnabled","splitMode","splitPartCount","splitOverMinutes","splitPartMinutes",
        "forceMinDuration","splitRandomOne"]

def cfg_cua(pid):
    kq = call("schedule_get", {"profile": pid})
    txt = kq["result"]["content"][0]["text"]
    return json.loads(txt)  # {id,name,config,videoCount,byStatus}

def db_dong(pid):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    cols = [r[1] for r in c.execute("pragma table_info(profile_schedules)")]
    row = c.execute("select * from profile_schedules where profile_id=?", (pid,)).fetchone()
    c.close()
    return dict(zip(cols, row)) if row else None

def main():
    that = "--that" in sys.argv
    chi = None
    if "--chi" in sys.argv:
        chi = int(sys.argv[sys.argv.index("--chi")+1])

    pids = json.load(open(DS))
    if chi is not None:
        pids = [p for p in pids if p == chi]
    print(f"{'LAM THAT' if that else 'CHAY THU (chua ghi)'} | {len(pids)} nick: {pids}\n")

    sao = json.load(open(SAO)) if os.path.exists(SAO) else {}
    kq_all = json.load(open(TT)) if os.path.exists(TT) else {}
    doi = 0; bo = 0

    for pid in pids:
        g = cfg_cua(pid)
        cfg = g["config"]; ten = g.get("name","?")
        po = cfg.get("postOrder")
        en = cfg.get("enabled")
        # cua an toan: chi doi nick dang BAT + dang la 'popular'
        if not en:
            print(f"  {pid:>4} {ten:6} BO: lich dang TAT"); bo += 1; continue
        if po != "popular":
            print(f"  {pid:>4} {ten:6} BO: postOrder hien tai = {po!r} (khong phai popular)"); bo += 1; continue

        if not that:
            print(f"  {pid:>4} {ten:6} se doi popular -> newest | slot={cfg.get('timeSlots')} ai={cfg.get('useAiContent')} render={cfg.get('renderStyle')}")
            doi += 1; continue

        # sao luu config goc truoc khi ghi
        if str(pid) not in sao:
            sao[str(pid)] = cfg
            json.dump(sao, open(SAO,"w",encoding="utf-8"), ensure_ascii=False, indent=2)

        payload = {"profile": pid}
        for k in NHAN:
            if k in cfg: payload[k] = cfg[k]
        payload["postOrder"] = "newest"
        r = call("schedule_save", payload)
        time.sleep(0.3)
        # kiem tra lai qua DB: postOrder doi dung, field khac GIU NGUYEN
        d = db_dong(pid)
        ok_po = d["post_order"] == "newest"
        giu = (d["render_style"] == cfg.get("renderStyle") and
               d["folder_render_mode"] == cfg.get("folderRenderMode") and
               d["enabled"] == (1 if en else 0) and
               d["youtube_url"] == cfg.get("youtubeUrl") and
               json.loads(d["time_slots"]) == cfg.get("timeSlots") and
               bool(d["use_ai_content"]) == bool(cfg.get("useAiContent")))
        kq_all[str(pid)] = {"ten": ten, "cu": po, "moi": d["post_order"], "giu_nguyen": giu,
                            "render": d["render_style"], "slot": d["time_slots"]}
        json.dump(kq_all, open(TT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        flag = "OK" if (ok_po and giu) else "!! KIEM TRA"
        print(f"  {pid:>4} {ten:6} {flag} postOrder={d['post_order']} giu_nguyen={giu} render={d['render_style']}")
        doi += 1

    print(f"\n{'da doi' if that else 'se doi'}: {doi} | bo qua: {bo}")
    if that:
        print(f"sao luu config goc: {SAO}")
        print(f"ket qua: {TT}")

if __name__ == "__main__":
    main()
