"""THI NGHIEM HASHTAG o M2 (06/12/2026, nguoi dung duyet "duyet ca 3").
Ly do: 100% bai M2 co 0 hashtag, caption = nguyen tieu de YouTube (AI caption khong chay: app chua co token DeepSeek).
  So tri thuc M1: 0 hashtag view TV 199 vs 3–5 hashtag 645. Thi nghiem 2x2 o M1 (thi_nghiem_ht_tran_0512.py) chay tren lo TEST M1.
Nick: moi nick PHAP dang bat lich o M2 (bo nick UK — dang cho doi kenh vi 0 view tu bai dau).
Chia: xep theo (niche, so sub kenh nguon, id) roi xen ke THU / DOI CHUNG → 2 nhom can chu de + co kenh.
THU = dien 4 hashtag theo niche vao o Hashtag cua lich; DOI CHUNG = de trong (nhu hien nay). Khong doi gi khac.

    py -X utf8 scripts/thi_nghiem_hashtag_m2.py              # THU: in ke hoach
    py -X utf8 scripts/thi_nghiem_hashtag_m2.py --that       # ap dung (sao luu lich cu data/sao_luu_0612/lich_<pid>_truoc_ht.json)
    py -X utf8 scripts/thi_nghiem_hashtag_m2.py --hoan-tac   # tra o Hashtag ve nhu cu
So ket qua 13/12: view 48h, % 0 view, % bi bop, % Trung, +fl/ngay — CHI video dang SAU ngay ap dung, so THU vs DOI CHUNG
  + so truoc/sau tren chinh tung nhom (luat_bao_cao muc 5). Kiem hashtag co that vao caption (post_history.caption).
"""
import json, os, sys, time, datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from ap_dung_2110 import KHOA
from doi_kenh_2nick_0512 import gan_gio

TEP = os.path.join(DA, "data", "thi_nghiem_hashtag_m2.json")
SAO = os.path.join(DA, "data", "sao_luu_0612")
HT = {
    "pets": "#pets #cuteanimals #funnypets #petsoftiktok",
    "animal rescue": "#animalrescue #rescue #animals #wholesome",
    "farm animals": "#farmanimals #farmlife #farm #animals",
    "wild animals": "#wildlife #wildanimals #nature #animals",
    "satisfying": "#satisfying #oddlysatisfying #relaxing #asmr",
    "oddly satisfying": "#oddlysatisfying #satisfying #relaxing #asmr",
    "asmr": "#asmr #asmrsounds #satisfying #relaxing",
    "slime": "#slime #slimeasmr #satisfying #asmr",
    "recipes": "#cooking #recipe #food #foodtok",
}


def ke_hoach():
    c = db_app.ket_noi()
    phan = {e["profile_id"]: e for e in json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))["phan_cong"] if e.get("profile_id")}
    ds = []
    for p, ten in c.execute("""select p.id, p.name from profiles p join profile_schedules s on s.profile_id = p.id
                               where p.deleted_at is null and s.enabled = 1 and p.name like 'FR %' order by p.id"""):
        e = phan.get(p, {})
        ds.append({"pid": p, "ten": ten, "niche": e.get("niche") or "?", "sub": e.get("sub") or 0})
    ds.sort(key=lambda x: (x["niche"], x["sub"], x["pid"]))
    # ghep cap trong tung niche (2 nick sub gan nhau); cap thu k: k chan → nick nho vao THU, k le → nick lon vao THU (can co kenh)
    k, le = 0, []
    for niche in sorted({x["niche"] for x in ds}):
        g = [x for x in ds if x["niche"] == niche]
        for i in range(0, len(g) - 1, 2):
            a, b = g[i], g[i + 1]
            a["nhom"], b["nhom"] = ("thu", "doi_chung") if k % 2 == 0 else ("doi_chung", "thu"); k += 1
        if len(g) % 2: le.append(g[-1])
    for j, x in enumerate(le): x["nhom"] = "thu" if j % 2 == 0 else "doi_chung"
    for x in ds:
        x["hashtags_chu"] = HT.get(x["niche"], "") if x["nhom"] == "thu" else ""
    return ds


def in_ke_hoach(ds):
    from collections import Counter
    print(f"{len(ds)} nick FR. THU {sum(x['nhom'] == 'thu' for x in ds)} / DOI CHUNG {sum(x['nhom'] == 'doi_chung' for x in ds)}")
    print("Cân niche:", dict(Counter((x["niche"], x["nhom"]) for x in ds)))
    for nh in ("thu", "doi_chung"):
        s = sorted(x["sub"] for x in ds if x["nhom"] == nh)
        print(f"  {nh}: sub trung vị {s[len(s) // 2]:,}, kênh <50k: {sum(v < 50000 for v in s)}")
    for x in ds:
        print(f"  #{x['pid']:<4} {x['ten']:6} {x['niche']:17} {x['sub']:>10,} {x['nhom']:9} {x['hashtags_chu']}")
    thieu = [x["pid"] for x in ds if x["nhom"] == "thu" and not x["hashtags_chu"]]
    if thieu: print("⚠ niche chưa có bộ hashtag:", thieu)


def ap_dung(ds, hoan_tac=False):
    from mcp import may
    os.makedirs(SAO, exist_ok=True)
    kq = []
    for x in ds:
        p = x["pid"]
        f_sao = os.path.join(SAO, f"lich_{p}_truoc_ht.json")
        if not hoan_tac and x["nhom"] != "thu": continue
        cfg0 = may.json_tool("schedule_get", {"profile": p})
        if hoan_tac:
            if not os.path.exists(f_sao): continue
            moi = {"hashtags": json.load(open(f_sao, encoding="utf-8"))["config"].get("hashtags", "")}
        else:
            if not os.path.exists(f_sao): json.dump(cfg0, open(f_sao, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            moi = {"hashtags": x["hashtags_chu"]}
        cf = cfg0["config"]
        if cf.get("enabled"):
            while gan_gio(cf.get("timeSlots") or []):
                print(f"  #{p}: đang gần giờ đăng → chờ 60s"); time.sleep(60)
        cau = {k: cf[k] for k in KHOA}; cau.update(moi); cau.update(profile=p, enabled=cf.get("enabled"))
        may.json_tool("schedule_save", cau)
        g = may.json_tool("schedule_get", {"profile": p})["config"]
        sai = [k for k in list(moi) + ["enabled", "youtubeUrl", "contentType", "timeSlots"] if g.get(k) != cau.get(k)]
        kq.append({"pid": p, "ok": not sai, "sai": sai})
        print(f"#{p}: {'OK' if not sai else 'LỆCH ' + str(sai)} hashtags={g.get('hashtags')!r} bật={g.get('enabled')}")
    return kq


if __name__ == "__main__":
    ds = ke_hoach()
    if "--hoan-tac" in sys.argv:
        ap_dung(ds, hoan_tac=True)
    elif "--that" in sys.argv:
        kq = ap_dung(ds)
        json.dump({"ten": "Hashtag theo niche vs để trống (M2, nick FR)", "bat_dau": dt.datetime.now().isoformat(timespec="minutes"),
                   "nguoi_dung": "06/12 'duyệt cả 3'", "cach_so": "chỉ video đăng SAU ngày áp dụng; THỬ vs ĐỐI CHỨNG + trước/sau từng nhóm; "
                   "chỉ số: view 48h, % 0 view, % bóp, % Trùng, +fl/ngày; độ tin theo luat_bao_cao mục 5",
                   "so_ket_qua": "2026-12-13", "hoan_tac": "py -X utf8 scripts/thi_nghiem_hashtag_m2.py --hoan-tac",
                   "nick": ds, "ket_qua_ap_dung": kq}, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Ghi", TEP, "| OK", sum(1 for k in kq if k["ok"]), "/", len(kq))
    else:
        in_ke_hoach(ds)
