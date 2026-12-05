"""BAT CAT 1 PHUT cho nick 'short' (nguoi dung chot 01/12: video DANG len TikTok <= 1 phut; YouTube Short co the dai toi 3 phut).
Chi doi split: splitEnabled=True, splitMode='minutes', splitOverMinutes=1, splitPartMinutes=1, splitRandomOne=True
(short <= 1 phut khong bi dung; short dai hon → dang NGAU NHIEN 1 khuc ~1 phut, khong dang don). GIU NGUYEN contentType='short',
postOrder (thi nghiem newest), gio dang (ke ca nick dang bi dieu_tiet giam 1 bai), AI, caption... Khong nap lai hang cho.

    py -X utf8 -u scripts/cat_1p_nick_short.py                 # THU
    py -X utf8 -u scripts/cat_1p_nick_short.py --that [--chi 5,7]
An toan: ne +-15 phut gio dang (de cuoi hang lam sau); doc lai DB tung nick; 3 nick sai lien → DUNG. Sao luu cau hinh truoc khi ghi.
Hoan tac: data/sao_luu/cfg_cat_1p_short_0112.json (luu lai splitEnabled=False...).
"""
import sys, os, json, time, sqlite3
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
from mcp import call
from db_app import DB
import nap_dung, soi_studio as ss

SAO = os.path.join(DA, "data", "sao_luu", "cfg_cat_1p_short_0112.json")
# 01/12: nguoi dung nang tran 1 -> 3 phut. Dung tran_3p.py (ap cho MOI nick). Giu bien nay = 3p cho khoi lech.
MOI = {"splitEnabled": True, "splitMode": "minutes", "splitOverMinutes": 3, "splitPartMinutes": 3, "splitRandomOne": True}


def main():
    that = "--that" in sys.argv
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban = ss.acc_da_ban(c)
    ds = [(p, json.loads(t or "[]")) for p, t in c.execute(
        "select profile_id, time_slots from profile_schedules where enabled=1 and content_type='short' and coalesce(split_enabled,0)=0")
        if p not in ban]
    if "--chi" in sys.argv:
        chi = {int(x) for x in sys.argv[sys.argv.index("--chi") + 1].split(",")}; ds = [x for x in ds if x[0] in chi]
    print(f"{len(ds)} nick 'short' chưa cắt 1 phút")
    if not that: print("THỬ — thêm --that để làm thật"); return
    sao = json.load(open(SAO, encoding="utf-8")) if os.path.exists(SAO) else {}
    ok_n, sai_lien, hang = 0, 0, list(ds)
    while hang:
        pid, slots = hang.pop(0)
        if ss.sat_gio_dang(slots, 15):
            if len(hang) == 0: time.sleep(60)
            hang.append((pid, slots)); continue
        cfg = nap_dung.cau_hinh(pid)
        if str(pid) not in sao:
            sao[str(pid)] = cfg; json.dump(sao, open(SAO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        call("schedule_save", {"profile": pid, **{k: cfg[k] for k in nap_dung.NHAN if k in cfg}, **MOI}); time.sleep(0.3)
        r = sqlite3.connect(f"file:{DB}?mode=ro", uri=True).execute(
            "select content_type, split_enabled, split_mode, split_over_minutes, split_part_minutes, split_random_one, post_order, time_slots "
            "from profile_schedules where profile_id=?", (pid,)).fetchone()
        dung = (r[0] == "short" and r[1] and r[2] == "minutes" and r[3] == 1 and float(r[4]) == 1.0 and r[5]
                and r[6] == cfg.get("postOrder") and json.loads(r[7]) == cfg.get("timeSlots"))
        if dung: ok_n += 1; sai_lien = 0
        else:
            sai_lien += 1; print(f"#{pid}: SAI {r}")
            if sai_lien >= 3: print("DỪNG: 3 nick sai liền"); break
    print(f"XONG: {ok_n}/{len(ds)} nick đã cắt 1 phút")


if __name__ == "__main__":
    main()
