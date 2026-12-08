# -*- coding: utf-8 -*-
"""DOI KENH LECH cho NICK MOI DANG CHO HEN BAT (08/12/2026) — di kem doi_kenh_lech_0812.py.
Nick moi gan kenh xong luu TAT, hen 2 ngay moi bat (data/hen_bat_lich.json). doi_kenh_1nick (mot_nick) se BAT lich khi xong
→ o day chan buoc bat (giu TAT) roi sua ke_hoach.json cua lan gan kenh (hen_bat_lich chi bat neu kenh trong app khop ke hoach).
    py -X utf8 scripts/doi_kenh_lech_chua_bat_0812.py 569,588 [--that]
"""
import json, os, sys
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import doi_kenh_1nick as d1
from mcp import may

_goc = may.json_tool
def _giu_tat(ten, tham=None, *a, **k):
    if ten == "schedule_save" and tham and tham.get("enabled"): tham = {**tham, "enabled": False}
    return _goc(ten, tham, *a, **k)


def sua_ke_hoach(pid, x):
    for h in json.load(open(os.path.join(DA, "data", "hen_bat_lich.json"), encoding="utf-8")):
        if h.get("xong") or pid not in h["pids"]: continue
        f = os.path.join(DA, h["thu_muc"], "ke_hoach.json"); kh = json.load(open(f, encoding="utf-8"))
        for g in kh["gan"]:
            if g.get("pid") == pid:
                g["cu_lech"] = g.get("handle"); g.update(handle=x["handle"], kenh=x["kenh"], cid=x["channel_id"], ten=x["ten_kenh"],
                                                         sub=x["sub"], chu_de=x["chu_de"], sua_luc="08/12 soat nhan kho kenh")
        json.dump(kh, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return f
    return None


def main():
    pids = [int(p) for p in sys.argv[1].split(",")]; that = "--that" in sys.argv
    for pid in pids:
        n = d1.nick(pid); ds = d1.ung_vien(n["chu_de_cu"], sys.argv[sys.argv.index("--kenh") + 1] if "--kenh" in sys.argv else None)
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
            d1.ghi_so(x, t, "08/12 soát nhãn: kênh cũ lệch chủ đề (nick mới chờ hẹn bật)")
            print(f"  lưu ok, nạp {t.get('nap')}, lịch enabled={en.get('enabled', en.get('config', {}).get('enabled'))}, kế hoạch: {sua_ke_hoach(pid, x)}")
        else: print("  LỖI:", t)


if __name__ == "__main__":
    main()
