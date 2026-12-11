# -*- coding: utf-8 -*-
"""DIEN HASHTAG CHU DE CHO CA MAY (08/12/2026, nguoi dung "Dong y dien" — de xuat A trong data/nghien_cuu/danh_gia_hieu_qua_0812.md).
Co so: bai 3-5 hashtag view TV 685 vs 0 hashtag 237 (cung nick 61/36 ung ho); 469/506 lich bat de trong o hashtag.
Lam: lich BAT, folder "Acc đang nuôi", o hashtag TRONG, khong acc ban, KHONG nam trong 2 thi nghiem hashtag (ca 2 nhom giu nguyen)
  -> hashtags = 4 tag theo chu de (kenh_youtube.json phan_cong) + "#shorts #fyp" (giong nhom THU cua thi nghiem). Chu de khong co trong bang -> bo qua.
Hoan tac: o hashtag ve rong (sao luu cau hinh tung nick o data/sao_luu_0812_hashtag/).
    py -X utf8 scripts/dien_hashtag_0812.py                 # THU: in danh sach
    py -X utf8 scripts/dien_hashtag_0812.py --that [--chi 5] # lam that (--chi N: chi N nick dau)
    py -X utf8 scripts/dien_hashtag_0812.py --ca-tat [--that]   # ca nick lich TAT (nick moi cho hen bat)
    py -X utf8 scripts/dien_hashtag_0812.py --hoan-tac       # tra o hashtag ve nhu truoc
"""
import collections, json, os, re, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from ap_dung_2110 import KHOA
from doi_kenh_2nick_0512 import gan_gio
from thi_nghiem_ht_tran_0512 import HT as HT0

HT = dict(HT0)
HT.update({
    "hai - fail": "#funny #fail #comedy #lol",
    "ve - nghe thuat": "#art #drawing #painting #artist",
    "the hinh - suc khoe": "#fitness #workout #gym #health",
    "khoa hoc - su that": "#science #facts #didyouknow #learn",
    "in 3D - che tao": "#3dprinting #3dprinted #maker #engineering",
    "may cong trinh - xay dung": "#construction #heavyequipment #excavator #machines",
    "pov - goc nhin thu nhat": "#pov #relatable #storytime #viral",
    "xep hang - ai hon ai": "#comparison #ranking #facts #top",
    "xep hang - quiz": "#quiz #ranking #trivia #challenge",   # 11/12: nick My moi 226-250 chu de xep hang-quiz
    "the thao - ky nang": "#sports #skills #athlete #highlights",
    "lich su - chuyen xua": "#history #historyfacts #past #story",
    "nha cua - xay dung": "#home #building #construction #renovation",
    "game vui": "#gaming #games #funny #gameplay",
    "nha may - san xuat": "#factory #howitsmade #manufacturing #satisfying",
    "thi nghiem - cai nao thang": "#experiment #science #satisfying #test",
})
SAO = os.path.join(DA, "data", "sao_luu_0812_hashtag")
KQ = os.path.join(DA, "data", "dien_hashtag_0812.json")
CA_TAT = "--ca-tat" in sys.argv   # 11/12: dien ca nick dang CHO HEN BAT (lich tat), de khi bat da co hashtag giong M1


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def ke_hoach():
    tn = set()
    for f in ("thi_nghiem_hashtag_cu_0612.json", "thi_nghiem_hashtag_tran75.json"):
        d = jl(os.path.join(DA, "data", f), {}) or {}
        tn |= {int(x["pid"]) for x in d.get("nick", []) if "pid" in x}
        for k in ("cap", "nhom", "ds"):
            for x in d.get(k, []) or []:
                if isinstance(x, dict) and "pid" in x: tn.add(int(x["pid"]))
    ban = {int(k) for k in (jl(os.path.join(DA, "data", "da_ban.json"), {}) or {})}
    cd = {e["profile_id"]: e.get("chu_de") for e in jl(os.path.join(DA, "data", "kenh_youtube.json"))["phan_cong"] if e.get("profile_id")}
    chet = {int(k) for k in (jl(os.path.join(DA, "data", "nick_chet", "trang_thai.json"), {}) or {})}
    c = db_app.ket_noi()
    nuoi = c.execute("select id from folders where name='Acc đang nuôi'").fetchone()[0]
    ds, bo = [], collections.Counter()
    for p, ht in c.execute("select p.id, s.hashtags from profiles p join profile_schedules s on s.profile_id=p.id "
                           "where p.deleted_at is null and (s.enabled=1 or ?) and p.folder_id=? order by p.id", (1 if CA_TAT else 0, nuoi)):
        if (ht or "").strip(): bo["đã có hashtag"] += 1; continue
        if p in tn: bo["thuộc thí nghiệm hashtag"] += 1; continue
        if p in ban: bo["acc bán"] += 1; continue
        if CA_TAT and p in chet: bo["nick chết (đã tắt lịch)"] += 1; continue
        if cd.get(p) not in HT: bo[f"chủ đề không có bộ tag: {cd.get(p)}"] += 1; continue
        ds.append({"pid": p, "chu_de": cd[p], "hashtags": HT[cd[p]] + " #shorts #fyp"})
    return ds, bo, len(tn)


def ap(ds, hoan_tac=False):
    from mcp import may
    os.makedirs(SAO, exist_ok=True); kq = jl(KQ, {}) or {}
    hang = list(ds); hoan = {}
    while hang:
        x = hang.pop(0)
        p = x["pid"]; f = os.path.join(SAO, f"lich_{p}_truoc.json")
        cfg0 = may.json_tool("schedule_get", {"profile": p}); cf = cfg0["config"]
        # 08/12: gan gio dang -> de lai cuoi hang lam sau (truoc: dung cho 60s/lan, ca hang dung theo)
        if cf.get("enabled") and gan_gio(cf.get("timeSlots") or []):
            hoan[p] = hoan.get(p, 0) + 1
            if len(hang) > 0 or hoan[p] < 40:
                print(f"  #{p}: gần giờ đăng → để lại sau"); hang.append(x)
                if not any(not (h["pid"] in hoan) for h in hang): time.sleep(60)
                continue
        if hoan_tac:
            if not os.path.exists(f): continue
            moi = jl(f)["config"].get("hashtags", "") or ""
        else:
            if (cf.get("hashtags") or "").strip(): print(f"#{p}: đã có hashtag {cf.get('hashtags')!r} → bỏ qua"); continue
            if not os.path.exists(f): json.dump(cfg0, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            moi = x["hashtags"]
        cau = {k: cf[k] for k in KHOA}; cau.update(hashtags=moi, profile=p, enabled=cf.get("enabled"))
        may.json_tool("schedule_save", cau); g = may.json_tool("schedule_get", {"profile": p})["config"]
        sai = [k for k in ("hashtags", "enabled", "youtubeUrl", "contentType", "timeSlots", "splitOverMinutes") if g.get(k) != cau.get(k)]
        kq[str(p)] = {"ok": not sai, "sai": sai, "hashtags": g.get("hashtags"), "luc": time.strftime("%Y-%m-%d %H:%M"), "hoan_tac": hoan_tac}
        json.dump(kq, open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"#{p}: {'OK' if not sai else 'LỆCH ' + str(sai)} {g.get('hashtags')!r}")
    return kq


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--hoan-tac" in a:
        ds = [{"pid": int(re.findall(r"\d+", f)[0])} for f in os.listdir(SAO)] if os.path.isdir(SAO) else []
        ap(ds, hoan_tac=True); sys.exit()
    ds, bo, ntn = ke_hoach()
    print(f"Sẽ điền hashtag cho {len(ds)} nick (loại {ntn} nick thí nghiệm hashtag). Bỏ: {dict(bo)}")
    print(" ", dict(collections.Counter(x["chu_de"] for x in ds)))
    if "--that" not in a:
        for x in ds[:8]: print(f"  #{x['pid']} {x['chu_de']}: {x['hashtags']}")
        print("THỬ — thêm --that để làm thật"); sys.exit()
    if "--chi" in a: ds = ds[:int(a[a.index("--chi") + 1])]
    kq = ap(ds)
    print(f"XONG: {sum(1 for x in ds if kq.get(str(x['pid']), {}).get('ok'))}/{len(ds)} OK")
