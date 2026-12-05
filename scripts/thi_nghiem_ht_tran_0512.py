"""THI NGHIEM 2x2 tren LO TEST (05/12, nguoi dung: "Thu ca hai"):
  (1) HASHTAG: dien san 4 hashtag theo chu de vao o Hashtag cua lich  vs  de trong (nhu hien nay)
  (2) TRAN 75 GIAY: cat khuc ~75s (splitOverMinutes=1, splitPartMinutes=1.25 — van > 1 phut, giu dieu kien Creator Rewards)
      vs  tran 3 phut (nhu hien nay, splitOverMinutes=3, splitPartMinutes=3)
Ly do (data/nghien_cuu/don_bay_0512.md, view sau 48h): 3–5 hashtag 673 vs 0 hashtag 218 (cung nick thang 40/26);
  video > 60s thua 62/94 nick, 'Part N' view TV 78 vs 309 ca may.
Nick: MOI nick lo TEST (phan_lo.la_test, id >= 398) con lich. Chia 4 o can deu: xep theo (nhom kenh nho, contentType, chu de, id)
  roi xoay vong [HT+75s, HT+3p, khong HT+75s, khong HT+3p] → moi o ~9 nick, can theo thi nghiem kenh nho va loai video.
  Chong len thi nghiem kenh nho / A/B nuoi / Chrome = thiet ke giai thua (can deu), so tung yeu to rieng.
Giu nguyen 'enabled' (lo 6t0 van cho hen_bat_lich 06/12 18:11 — chuoi_89.bat giu cau hinh da luu).

    py -X utf8 scripts/thi_nghiem_ht_tran_0512.py              # THU: in ke hoach
    py -X utf8 scripts/thi_nghiem_ht_tran_0512.py --that       # ap dung (sao luu lich cu data/sao_luu_0512/lich_<pid>_truoc_ht.json)
    py -X utf8 scripts/thi_nghiem_ht_tran_0512.py --hoan-tac   # tra hashtag + chia phan ve nhu cu
So ket qua: theo LO ngay + do tin (luat_bao_cao muc 5); kho_video co cot so_hashtag / giay / co_part de doc.
"""
import json, os, sys, time, datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, phan_lo
from ap_dung_2110 import KHOA
from doi_kenh_2nick_0512 import gan_gio

TEP = os.path.join(DA, "data", "thi_nghiem_hashtag_tran75.json")
SAO = os.path.join(DA, "data", "sao_luu_0512")
HT = {
    "hang khong - may bay": "#aviation #airplane #pilot #avgeek",
    "tau bien - dai duong": "#ocean #ship #boat #sea",
    "xe - may moc": "#cars #trucks #machines #engine",
    "trang trai - nong trai": "#farm #farmlife #tractor #agriculture",
    "hoat hinh giai thich": "#animation #explained #storytime #facts",
    "hoat hinh 3D ke chuyen": "#animation #3danimation #story #cartoon",
    "quan su - chien tranh": "#military #army #history #soldier",
    "thien nhien - sinh ton": "#nature #survival #bushcraft #outdoors",
    "ren - thu cong": "#blacksmith #forging #handmade #craft",
    "ao thuat - mo hinh": "#magic #miniature #satisfying #art",
    "meo vat - DIY": "#diy #lifehacks #tips #howto",
    "nau an - cong thuc": "#cooking #recipe #food #foodtok",
    "satisfying - phuc hoi": "#satisfying #restoration #asmr #cleaning",
    "thu cung - dong vat": "#animals #pets #cute #wildlife",
}
TRAN75 = {"splitEnabled": True, "splitMode": "minutes", "splitOverMinutes": 1, "splitPartMinutes": 1.25, "splitRandomOne": True, "forceMinDuration": False}
TRAN3P = {"splitEnabled": True, "splitMode": "minutes", "splitOverMinutes": 3, "splitPartMinutes": 3, "splitRandomOne": True, "forceMinDuration": False}
O = [("co", "75s"), ("co", "3p"), ("khong", "75s"), ("khong", "3p")]


def ke_hoach():
    c = db_app.ket_noi()
    phan = {e["profile_id"]: e for e in json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))["phan_cong"] if e.get("profile_id")}
    try: kn = {x["pid"]: x["nhom"] for x in json.load(open(os.path.join(DA, "data", "thi_nghiem_kenh_nho.json"), encoding="utf-8"))["nick"]}
    except (OSError, ValueError, KeyError): kn = {}
    try: ban = {int(k) for k in json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8"))}
    except (OSError, ValueError): ban = set()
    ds = []
    for p, fo, en, ct in c.execute("select p.id, p.folder_id, s.enabled, s.content_type from profiles p join profile_schedules s on s.profile_id = p.id "
                                   "where p.deleted_at is null and p.id >= ?", (phan_lo.BAT_DAU_ID,)):
        if not phan_lo.la_test(p) or fo in (3, 4) or p in ban: continue
        cd = phan.get(p, {}).get("chu_de")
        ds.append({"pid": p, "bat": bool(en), "content_type": ct, "chu_de": cd, "kenh_nho": kn.get(p, "ngoai")})
    ds.sort(key=lambda x: (x["kenh_nho"], x["content_type"] or "", x["chu_de"] or "", x["pid"]))
    for i, x in enumerate(ds):
        x["hashtag"], x["tran"] = O[i % 4]
        x["hashtags_chu"] = HT.get(x["chu_de"], "") if x["hashtag"] == "co" else ""
    return ds


def in_ke_hoach(ds):
    from collections import Counter
    print(f"{len(ds)} nick TEST. Ô: " + ", ".join(f"{h}+{t}: {sum(1 for x in ds if (x['hashtag'], x['tran']) == (h, t))}" for h, t in O))
    print("Cân theo kênh nhỏ:", dict(Counter((x["kenh_nho"], x["hashtag"]) for x in ds)), "| loại video:", dict(Counter((x["content_type"], x["tran"]) for x in ds)))
    for x in ds:
        print(f"  #{x['pid']:<4} {'BẬT' if x['bat'] else 'tắt':4} {x['content_type'] or '':6} {x['kenh_nho']:8} {x['chu_de'] or '?':24} hashtag={x['hashtag']:6} trần={x['tran']:4} {x['hashtags_chu']}")
    thieu = [x["pid"] for x in ds if x["hashtag"] == "co" and not x["hashtags_chu"]]
    if thieu: print("⚠ chủ đề chưa có bộ hashtag:", thieu)


def ap_dung(ds, hoan_tac=False):
    from mcp import may
    os.makedirs(SAO, exist_ok=True)
    kq = []
    for x in ds:
        p = x["pid"]
        cfg0 = may.json_tool("schedule_get", {"profile": p})
        f_sao = os.path.join(SAO, f"lich_{p}_truoc_ht.json")
        if hoan_tac:
            if not os.path.exists(f_sao): print(f"#{p}: không có bản sao lưu, bỏ qua"); continue
            cu = json.load(open(f_sao, encoding="utf-8"))["config"]
            moi = {k: cu[k] for k in ("hashtags", "splitEnabled", "splitMode", "splitOverMinutes", "splitPartMinutes", "splitRandomOne", "forceMinDuration")}
        else:
            if not os.path.exists(f_sao): json.dump(cfg0, open(f_sao, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            moi = {"hashtags": x["hashtags_chu"], **(TRAN75 if x["tran"] == "75s" else TRAN3P)}
        cf = cfg0["config"]
        if cf.get("enabled"):
            while gan_gio(cf.get("timeSlots") or []):
                print(f"  #{p}: đang gần giờ đăng → chờ 60s"); time.sleep(60)
        cau = {k: cf[k] for k in KHOA}; cau.update(moi); cau.update(profile=p, enabled=cf.get("enabled"))
        may.json_tool("schedule_save", cau)
        g = may.json_tool("schedule_get", {"profile": p})["config"]
        sai = [k for k in list(moi) + ["enabled", "youtubeUrl", "contentType", "timeSlots"] if g.get(k) != cau.get(k)]
        kq.append({"pid": p, "ok": not sai, "sai": sai})
        print(f"#{p}: {'OK' if not sai else 'LỆCH ' + str(sai)} hashtags={g.get('hashtags')!r} split over={g.get('splitOverMinutes')} part={g.get('splitPartMinutes')} bật={g.get('enabled')}")
    return kq


if __name__ == "__main__":
    ds = ke_hoach()
    if "--hoan-tac" in sys.argv:
        ap_dung(ds, hoan_tac=True)
    elif "--that" in sys.argv:
        kq = ap_dung(ds)
        json.dump({"ten": "Hashtag chủ đề × trần 75 giây (2x2, lô TEST)", "bat_dau": dt.datetime.now().isoformat(timespec="minutes"),
                   "nguoi_dung": "05/12 'Thử cả hai'", "cach_so": "theo lô ngày (ngày bài đầu) + độ tin; so riêng từng yếu tố (hashtag có/không; trần 75s/3p); "
                   "chỉ số: view 48h, % 0 view, % ≥1k, % Trùng, +fl/ngày; kiểm hashtag có thật sự vào caption (kho_video so_hashtag)",
                   "so_ket_qua": "2026-12-14", "hoan_tac": "py -X utf8 scripts/thi_nghiem_ht_tran_0512.py --hoan-tac",
                   "nick": ds, "ket_qua_ap_dung": kq}, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Ghi", TEP, "| OK", sum(1 for k in kq if k["ok"]), "/", len(kq))
    else:
        in_ke_hoach(ds)
