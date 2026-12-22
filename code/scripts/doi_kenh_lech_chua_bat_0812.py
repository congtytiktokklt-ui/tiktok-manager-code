# -*- coding: utf-8 -*-
"""DOI KENH LECH cho NICK MOI DANG CHO HEN BAT (08/12/2026) — di kem doi_kenh_lech_0812.py.
Nick moi gan kenh xong luu TAT, hen 2 ngay moi bat (data/hen_bat_lich.json). doi_kenh_1nick (mot_nick) se BAT lich khi xong
→ o day chan buoc bat (giu TAT) roi sua ke_hoach.json cua lan gan kenh (hen_bat_lich chi bat neu kenh trong app khop ke hoach).
    py -X utf8 scripts/doi_kenh_lech_chua_bat_0812.py 569,588 [--that]
    py -X utf8 scripts/doi_kenh_lech_chua_bat_0812.py 1224=@KenhA,1257=@KenhB --ly-do "..." [--that]   # 22/12: moi nick 1 kenh chi dinh
    py -X utf8 scripts/doi_kenh_lech_chua_bat_0812.py 1257,1324 --nap-lai [--that]   # giu kenh, xoa hang cho roi nap lai chi Shorts
Nick dang BAT lich hoac da dang bai → bo qua (dung doi_kenh_1nick).
"""
import json, os, sys, threading
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import doi_kenh_1nick as d1
from mcp import may

_goc = may.json_tool
def _giu_tat(ten, tham=None, *a, **k):
    if ten == "schedule_save" and tham and tham.get("enabled"): tham = {**tham, "enabled": False}
    return _goc(ten, tham, *a, **k)


def ep_short(pid):
    """schedule_import_channel lat contentType -> 'both'; mot_nick chi ep lai khi BAT → nick giu TAT phai ep o day (23/12: #1257 #1324 #1402)."""
    cf = _goc("schedule_get", {"profile": pid})["config"]
    _goc("schedule_save", {"profile": pid, "enabled": False, **{k: cf[k] for k in d1.m.KHOA}, "contentType": "short"})
    g = _goc("schedule_get", {"profile": pid})["config"]
    c = d1.db_app.ket_noi(); rows, loai = d1.m.hang_doi(c, pid); c.close()
    print(f"  #{pid} trong app: {g['youtubeUrl']} | kiểu {g['contentType']} | bật={g['enabled']} | giờ {g['timeSlots']} | chờ {loai}")
    return g["contentType"] == "short" and not g["enabled"] and len(rows) >= d1.m.IT_NHAT and not loai.get("video")


def nap_lai(pid):
    _goc("schedule_videos", {"profile": pid, "action": "clear"})
    d1.m.nap68.nap(may, pid)
    print(f"  #{pid}: nạp lại {'ĐẠT' if ep_short(pid) else 'CHƯA ĐẠT'}")


def sua_ke_hoach(pid, x):
    for h in json.load(open(os.path.join(DA, "data", "hen_bat_lich.json"), encoding="utf-8")):
        if h.get("xong") or pid not in h["pids"]: continue
        f = os.path.join(DA, h["thu_muc"], "ke_hoach.json"); kh = json.load(open(f, encoding="utf-8"))
        for g in kh["gan"]:
            if g.get("pid") == pid:
                g["cu_lech"] = g.get("handle"); g.update(handle=x["handle"], kenh=x["kenh"], cid=x["channel_id"], ten=x["ten_kenh"],
                                                         sub=x["sub"], chu_de=x["chu_de"], sua_luc=f"{__import__('datetime').datetime.now():%d/%m %H:%M} doi kenh truoc khi bat")
        json.dump(kh, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return f
    return None


def main():
    cap = [p.split("=") for p in sys.argv[1].split(",")]; that = "--that" in sys.argv
    ly_do = sys.argv[sys.argv.index("--ly-do") + 1] if "--ly-do" in sys.argv else "kênh cũ lệch chủ đề (nick mới chờ hẹn bật)"
    chung = sys.argv[sys.argv.index("--kenh") + 1] if "--kenh" in sys.argv else None
    # PHAI chay luong diet tab /videos khi nap (nhu doi_kenh_1nick) — thieu thi video dai lot vao hang Shorts
    if that: threading.Thread(target=d1.m.nap68.diet_videos, daemon=True).start()
    for p in cap:
        pid = int(p[0]); n = d1.nick(pid)
        c = d1.db_app.ket_noi()
        bat = c.execute("select enabled from profile_schedules where profile_id=?", (pid,)).fetchone()
        dang = c.execute("select count(*) from post_history where profile_id=? and result='success'", (pid,)).fetchone()[0]
        c.close()
        if not n or not bat or bat[0] or dang: print(f"#{pid}: BỎ QUA (lịch={bat and bat[0]}, đã đăng {dang} bài)"); continue
        if "--nap-lai" in sys.argv:
            print(f"#{pid} nạp lại {n['url_cu']}")
            if that: nap_lai(pid)
            continue
        ds = d1.ung_vien(n["chu_de_cu"], p[1] if len(p) > 1 else chung)
        chon = next((x for x in ds[:6] if d1.dem_shorts(x["handle"]) >= d1.IT_NHAT), None)
        print(f"#{pid} {n['chu_de_cu']} | cũ {n['url_cu']} → {chon and chon['handle']}")
        if not chon or not that: continue
        x = dict(pid=pid, tiktok=n["tiktok"], handle=chon["handle"], kenh=f"https://www.youtube.com/{chon['handle']}/shorts", chia=False,
                 channel_id=chon["cid"], ten_kenh=chon.get("ten"), sub=chon.get("sub"), quoc_gia=chon.get("quoc_gia") or "",
                 chu_de=chon.get("chu_de"), muc="kho")
        tt = json.load(open(d1.m.TT, encoding="utf-8")) if os.path.exists(d1.m.TT) else {}
        tt.pop(str(pid), None)
        may.json_tool = _giu_tat
        try: d1.m.mot_nick(x, tt, may)
        finally: may.json_tool = _goc
        t = tt.get(str(pid), {}); d1.m.luu_tt(tt)
        en = _goc("schedule_get", {"profile": pid})
        if t.get("luu") == "ok":
            d1.ghi_so(x, t, ly_do)
            print(f"  lưu ok, nạp {t.get('nap')}, lịch enabled={en.get('enabled', en.get('config', {}).get('enabled'))}, kế hoạch: {sua_ke_hoach(pid, x)}")
            ep_short(pid)
        else: print("  LỖI:", t)


if __name__ == "__main__":
    main()
