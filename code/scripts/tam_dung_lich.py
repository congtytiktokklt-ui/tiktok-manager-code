# -*- coding: utf-8 -*-
"""TAM DUNG LICH de tat mo app (25/12/2026 nguoi dung: "tu tam dung lich dang di roi bat").
Chi tat lich nick co gio dang trong SAP phut toi (cuon theo gio), giu cho nick co bai loi hom nay de dang_bu.py nhuong.
card_do_hoa.py --that dang canh se tu tat mo app khi het bai. Thay encoder_override (hoac het gio) → bat lai DUNG cac nick da tat.

    tam_dung_lich.py                    THU: in nick se tat
    tam_dung_lich.py --that [--phut 40] lam that
    tam_dung_lich.py --mot 123 --that   thu tat roi bat lai 1 nick, so ca dong DB
    tam_dung_lich.py --tra-lai          chi bat lai nick con ghi trong so (phien chet giua chung)
So: data/lam_moi_app/lich_tam_dung.json (ghi TRUOC khi tat; bat lai xong moi xoa khoi so)."""
import datetime as dt, json, os, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S); os.chdir(DA)
import db_app, khoa_viec, lam_moi_app as L
from dieu_tiet_bai import NHAN

SO = os.path.join(DA, "data", "lam_moi_app", "lich_tam_dung.json")
PHIEN, SAP = "tam_dung_lich", 12
THAT = "--that" in sys.argv


def ghi(m): L.ghi("[tam dung] " + m)


def hoi(sql, ts=()):
    c = db_app.ket_noi()
    try: return c.execute(sql, ts).fetchall()
    finally: c.close()


def doc():
    try: return json.load(open(SO, encoding="utf-8"))
    except FileNotFoundError: return {}


def luu(d):
    with open(SO + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(SO + ".tmp", SO)


def dong(pid):
    c = db_app.ket_noi()
    try:
        q = c.execute("select * from profile_schedules where profile_id=?", (pid,)); r = q.fetchone()
        return {k[0]: v for k, v in zip(q.description, r) if k[0] not in ("enabled", "last_fired")} | {"_bat": r[[k[0] for k in q.description].index("enabled")]}
    finally: c.close()


def dat(pid, bat):
    cfg = L.tool("schedule_get", {"profile": pid})["config"]
    L.tool("schedule_save", {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}, "enabled": bat})
    for _ in range(10):
        if dong(pid)["_bat"] == int(bat): return True
        time.sleep(0.3)
    return False


def tat(pid, so):
    cu = dong(pid)
    if cu["_bat"] != 1: return
    so[str(pid)] = cu; luu(so)
    if not dat(pid, False): ghi(f"#{pid} chua tat duoc")


def bat_lai(so):
    lech = []
    for vong in range(8):
        for pid in list(so):
            try:
                if not dat(int(pid), True): continue
                moi = dong(int(pid))
                if moi != so[pid]: lech.append((pid, [k for k in moi if moi[k] != so[pid][k]]))
                del so[pid]; luu(so)
            except Exception as e: ghi(f"#{pid} bat lai loi: {str(e)[:80]}"); time.sleep(5)
        if not so: break
        time.sleep(10)
    if lech: ghi(f"cau hinh khac truoc: {lech}")
    ghi("da bat lai HET" if not so else f"CON {len(so)} NICK CHUA BAT LAI: {list(so)}")
    return not so


def da_ban():
    from tinh_hinh_dang_bai import acc_da_ban
    c = db_app.ket_noi()
    try: return set(acc_da_ban(c))
    finally: c.close()


def sap_dang(bo):
    n = dt.datetime.now(); p = n.hour * 60 + n.minute
    return [q for q, s in hoi("select profile_id,time_slots from profile_schedules where enabled=1") if q not in bo
            and any(1 <= (int(x[:2]) * 60 + int(x[3:]) - p) % 1440 <= SAP for x in json.loads(s or "[]"))]


def giu_cho(viec, nick):
    """Giu cho cac nick chua ai giu; tra ve nick giu duoc."""
    ban = {n for x in khoa_viec.ai_giu(nick) if x["phien"] != PHIEN for n in x["nick"]}
    dc = [n for n in nick if n not in ban]
    return dc if dc and khoa_viec.giu(PHIEN, viec, nick=dc, gio=1.5) else []


def co_card():
    return bool(hoi("select 1 from config where key='encoder_override'"))


def main():
    so, bo = doc(), da_ban()
    if "--tra-lai" in sys.argv: return 0 if bat_lai(so) else 3
    if so: ghi(f"so cu con {len(so)} nick, bat lai truoc");  bat_lai(so)
    if "--mot" in sys.argv:
        pid = int(sys.argv[sys.argv.index("--mot") + 1])
        if not THAT: print(dong(pid)); return 0
        tat(pid, so); print("da tat:", dong(pid)["_bat"] == 0); return 0 if bat_lai(so) else 3
    if not THAT:
        print("se tat:", sap_dang(bo), "| co card:", co_card(), "| khe:", L.khe_trong(xet_gio=False), "| viec khac:", L.viec_khac()); return 0
    het = time.time() + 60 * int(sys.argv[sys.argv.index("--phut") + 1] if "--phut" in sys.argv else 40); t_loi = t_bao = 0
    ghi(f"bat dau, lich bat {L.so_lich_bat()}")
    try:
        while time.time() < het and not co_card():
            try:
                if time.time() - t_loi > 20:
                    hom_nay = dt.datetime.now().replace(hour=0, minute=0, second=0).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
                    giu_cho("nhuong dang bu", [r[0] for r in hoi("select distinct profile_id from post_history where result='failed' and posted_at>=?", (hom_nay,))])
                    t_loi = time.time()
                moi = [p for p in sap_dang(bo) if str(p) not in so]
                if moi:
                    dc = set(giu_cho("tam dung lich", moi + [int(x) for x in so]))
                    for p in moi:
                        if p in dc and L.pid_app(): tat(p, so)
                if time.time() - t_bao > 120: ghi(f"dang tam dung {len(so)} nick; {L.khe_trong(xet_gio=False)[1] or 'het bai'}; viec khac {[x[-40:] for x in L.viec_khac()][:1]}"); t_bao = time.time()
            except Exception as e: print("tam loi:", str(e)[:120], flush=True)
            time.sleep(3)
        ghi("da co dong card" if co_card() else "HET GIO, chua co dong card")
    finally:
        for _ in range(60):   # cho app mo lai xong
            try:
                if L.tool("app_info").get("profiles"): break
            except Exception: time.sleep(5)
        ok = bat_lai(so); khoa_viec.tha(PHIEN); ghi(f"xong, lich bat {L.so_lich_bat()}")
    return 0 if ok and co_card() else 3


if __name__ == "__main__":
    sys.exit(main())
