# -*- coding: utf-8 -*-
"""THI NGHIEM CAU MOI THEO DOI 50/50 (08/12/2026, cho_duyet nc_0812_cta_follow; nguoi dung 08/12 "cac thu nghiem bat dau ap dung
dan di, tang so test len 50/50"). Hashtag keo VIEW nhung khong keo FOLLOW → them cau moi theo chu de vao DAU o hashtag lich:
"Follow for daily <chu de> 👉 #a #b ...". Nhom: thi_nghiem.nhom("cta1208", pid) (= md5('cta1208-<id>') chan → THU).
Danh sach: lich BAT, folder nuoi, khong acc ban, khong nam trong thi nghiem khac (gio, 3 bai, hashtag cu/tran75, kenh nho, cdl).
Chi so: fl/1k view (chinh), +fl/nick/ngay, view TV 48h khong tut >15%. Thoi gian: thi_nghiem.py tu tinh (loai 'cham').
Khong dung o caption (co the thay mat tieu de YouTube). Sao luu data/sao_luu_0812_cta/, hoan tac --hoan-tac.
    py -X utf8 scripts/thi_nghiem_cta_0812.py                    # THU: in danh sach
    py -X utf8 scripts/thi_nghiem_cta_0812.py --that --chi 2     # ap 2 nick (gio dang gan nhat) de xem bai that truoc
    py -X utf8 scripts/thi_nghiem_cta_0812.py --that             # ap het nhom THU + dang ky so 50/50
"""
import json, os, re, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, thi_nghiem
from ap_dung_2110 import KHOA
from doi_kenh_2nick_0512 import gan_gio
from dien_hashtag_0812 import HT
from cau_hinh import doc as doc_cau_hinh

TEN = "cta1208"
SAO = os.path.join(DA, "data", "sao_luu_0812_cta")
KQ = os.path.join(DA, "data", "thi_nghiem_cta_0812.json")
TN = ["thi_nghiem_hashtag_cu_0612.json", "thi_nghiem_hashtag_tran75.json", "thi_nghiem_kenh_nho.json",
      "thi_nghiem_gio_0812.json", "thi_nghiem_chu_de_lon_0712.json", "thi_nghiem_3bai_0812.json", "doi_kenh_lech_0812.json"]
DANG_SUA = {569, 588, 596, 597, 633, 635, 651, 655, 661}   # dang doi kenh (doi_kenh_lech_chua_bat_0812) — khong dung cung luc
CHU = {"quan su - chien tranh": "military", "nau an - cong thuc": "cooking", "nau an short - asmr": "food ASMR",
       "meo vat - DIY": "DIY hacks", "thien nhien - sinh ton": "outdoor survival", "hai - fail": "funny fails",
       "ve - nghe thuat": "art", "the hinh - suc khoe": "fitness", "khoa hoc - su that": "science facts",
       "in 3D - che tao": "3D printing", "may cong trinh - xay dung": "heavy machinery", "pov - goc nhin thu nhat": "POV",
       "xep hang - ai hon ai": "ranking", "the thao - ky nang": "sports skills", "lich su - chuyen xua": "history",
       "nha cua - xay dung": "building", "game vui": "gaming", "nha may - san xuat": "factory", "thi nghiem - cai nao thang": "experiment",
       "ao thuat - mo hinh": "magic & models", "xe - may moc": "cars & machines", "thu cung - dong vat": "animal",
       "satisfying - phuc hoi": "satisfying", "hang khong - may bay": "aviation", "trang trai - nong trai": "farm life",
       "ren - thu cong": "craftsmanship", "tau bien - dai duong": "ocean & ships", "du lich - kham pha": "travel",
       "tre thu thach": "challenge", "tre gym - calisthenics": "calisthenics", "tre prank - troll": "prank",
       "hoat hinh giai thich": "explained", "hoat hinh 3D ke chuyen": "story"}


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def danh_sach():
    tn = set()
    for f in TN: tn |= {int(x) for x in re.findall(r'"pid": (\d+)', json.dumps(jl(os.path.join(DA, "data", f), {})))}
    tn |= {int(k) for k in (jl(os.path.join(DA, "data", "doi_kenh_lech_0812.json"), {}) or {})}
    ban = {int(k) for k in (jl(os.path.join(DA, "data", "da_ban.json"), {}) or {})}
    pc = {e["profile_id"]: e for e in jl(os.path.join(DA, "data", "kenh_youtube.json"))["phan_cong"] if e.get("profile_id")}
    c = db_app.ket_noi(); fid = c.execute("select id from folders where name=?", (doc_cau_hinh()["folder_chinh"],)).fetchone()[0]
    ds = [p for (p,) in c.execute("select s.profile_id from profile_schedules s join profiles p on p.id=s.profile_id "
                                  "where s.enabled=1 and p.folder_id=? and p.deleted_at is null order by 1", (fid,))]
    ds = [p for p in ds if p not in tn | ban | DANG_SUA and (pc.get(p, {}).get("chu_de") in CHU)]
    return ds, {p: pc[p]["chu_de"] for p in ds}


def cau_moi(chu_de, ht_cu):
    tag = (ht_cu or "").strip() or (HT.get(chu_de, "") + " #shorts #fyp").strip()
    return f"Follow for daily {CHU[chu_de]} 👉 {tag}"


def ap(pids, cd, hoan_tac=False):
    from mcp import may
    os.makedirs(SAO, exist_ok=True); kq = jl(KQ, {}) or {}
    hang = list(pids)
    while hang:
        p = hang.pop(0); f = os.path.join(SAO, f"lich_{p}_truoc.json")
        cfg0 = may.json_tool("schedule_get", {"profile": p}); cf = cfg0["config"]
        if cf.get("enabled") and gan_gio(cf.get("timeSlots") or []):
            print(f"  #{p}: gần giờ đăng → để lại sau"); hang.append(p)
            if all(gan_gio(may.json_tool("schedule_get", {"profile": q})["config"].get("timeSlots") or []) for q in hang[:3]): time.sleep(60)
            continue
        if hoan_tac:
            if not os.path.exists(f): continue
            moi = jl(f)["config"].get("hashtags", "") or ""
        else:
            if (cf.get("hashtags") or "").startswith("Follow for daily"): print(f"#{p}: đã có câu mời"); continue
            if not os.path.exists(f): json.dump(cfg0, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            moi = cau_moi(cd[p], cf.get("hashtags"))
        cau = {k: cf[k] for k in KHOA}; cau.update(hashtags=moi, profile=p, enabled=cf.get("enabled"))
        may.json_tool("schedule_save", cau); g = may.json_tool("schedule_get", {"profile": p})["config"]
        sai = [k for k in ("hashtags", "enabled", "youtubeUrl", "contentType", "timeSlots") if g.get(k) != cau.get(k)]
        kq[str(p)] = {"ok": not sai, "sai": sai, "hashtags": g.get("hashtags"), "luc": time.strftime("%Y-%m-%d %H:%M"), "hoan_tac": hoan_tac}
        json.dump(kq, open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"#{p}: {'OK' if not sai else 'LỆCH ' + str(sai)} {g.get('hashtags')!r}")


def gio_toi(p):
    """phut con lai toi gio dang gan nhat."""
    r = db_app.ket_noi().execute("select time_slots from profile_schedules where profile_id=?", (p,)).fetchone()
    now = time.localtime(); m = now.tm_hour * 60 + now.tm_min; best = 9999
    for s in re.findall(r"(\d{1,2}):(\d{2})", r[0] or ""):
        x = (int(s[0]) * 60 + int(s[1]) - m) % 1440
        best = min(best, x)
    return best


def main(a):
    if "--hoan-tac" in a:
        ap([int(re.findall(r"\d+", f)[0]) for f in os.listdir(SAO)], {}, hoan_tac=True); return
    ds, cd = danh_sach()
    t = [p for p in ds if thi_nghiem.nhom(TEN, p) == "T"]; c = [p for p in ds if thi_nghiem.nhom(TEN, p) == "C"]
    print(f"{len(ds)} nick đủ điều kiện → THỬ {len(t)} / ĐỐI CHỨNG {len(c)}")
    for p in t[:4]: print(f"  ví dụ #{p} {cd[p]}: {cau_moi(cd[p], '#a #b')}")
    if "--that" not in a: print("THỬ — thêm --that"); return
    if "--chi" in a:
        n = int(a[a.index("--chi") + 1])
        t = sorted([p for p in t if gio_toi(p) > 20], key=gio_toi)[:n]
        print("Áp trước:", [(p, f"{gio_toi(p)} phút nữa đăng") for p in t])
    else:
        r = thi_nghiem.dang_ky(TEN, "Câu mời theo dõi đầu ô hashtag vs giữ nguyên (fl/1k view)", "cham", ds)
        print(f"Đã ghi sổ 50/50: so ngày {r['ngay_so']} ({r['so_ngay']} ngày)")
    ap(t, cd)


if __name__ == "__main__":
    main(sys.argv[1:])
