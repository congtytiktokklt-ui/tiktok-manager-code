"""NICK CHET — nguoi dung chot 03/12: "sau theo doi may nick chet nhu nay phai xu ly luon".
Chay trong buoi_sang (sau do_luot_xem). Doc data/luot_xem/<ddmm>.jsonl moi nhat (check_post, khong mo trinh duyet).

    py -X utf8 -u scripts/nick_chet.py          # THU: in phan loai
    py -X utf8 -u scripts/nick_chet.py --that   # lam that: TAT LICH nick chet + ghi cho_duyet

Video "chet" = da >= 24 gio tuoi VA (bi co "khong len FYP"/penalty/riskWarn HOAC <= 10 view).
Phan loai (chi nick dang BAT lich, bo acc da ban + BETA):
  NICK CHET  = tu luot dang dau tien CHUA video nao qua 10 view, >= 8 video, DA doi kenh it nhat 1 lan
               va >= 3 video tren kenh moi cung chet → loi o TAI KHOAN (ca 03/12: 10 nick lo 26/11 chet tu bai dau,
               doi kenh tuoi 30/11 van 0 view) → TU TAT LICH (chi tat, KHONG chuyen folder — hoi nguoi dung).
  NGHI CHET  = chua video nao qua 10 view, >= 5 video, chua doi kenh → ghi cho_duyet de doi kenh 1 lan
               (doi kenh roi van chet thi lan sau thanh NICK CHET).
Tat lich: schedule_save giu nguyen moi field, enabled=False; khong sua trong +-15 phut quanh gio dang (lan sau lam);
doc lai DB xac nhan enabled=0. KHONG dung schedule_enable (lenh do tat ca may/ca folder).
Bat lai 1 nick: schedule_save enabled=True (cau hinh cu luu o data/nick_chet/trang_thai.json).
Trang thai: data/nick_chet/trang_thai.json; bao cao data/nick_chet/bao_cao_<ddmm>.md (hien tren web tab Bao cao).
"""
import sys, os, json, glob, time, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from mcp import call
from db_app import DB
import soi_studio as ss
from do_luot_xem import co_bop
from dieu_tiet_bai import NHAN, ngay_gan

OUT = os.path.join(DA, "data", "nick_chet"); os.makedirs(OUT, exist_ok=True)
TT, LOG = os.path.join(OUT, "trang_thai.json"), os.path.join(OUT, "log.txt")
CHO_DUYET = os.path.join(DA, "data", "cho_duyet.json")
VIEW_CHET, MIN_VIDEO_CHET, MIN_VIDEO_KENH_MOI, MIN_VIDEO_NGHI = 10, 8, 3, 5


def ghi(m):
    d = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def video_chet(v): return co_bop(v) or (v.get("play") or 0) <= VIEW_CHET


def phan_loai(c):
    f = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)[-1]
    dau = {p: dt.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
           for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id")}
    gan = ngay_gan()
    lich = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")}
    bo = ss.acc_da_ban(c) | ss.acc_beta(c)
    uid = {}
    for p, ta in c.execute("select id, tiktok_account from profiles"):
        try: uid[p] = (json.loads(ta or "{}").get("user") or {}).get("uniqueId")
        except ValueError: uid[p] = None
    chet, nghi = [], []
    for d in open(f, encoding="utf-8"):
        x = json.loads(d); pid = x["pid"]
        if not x.get("ok") or pid not in lich or pid in bo or pid not in dau: continue
        cu = [v for v in x["video"] if (v.get("createTime") or 0) >= dau[pid] - 3600 and not v.get("isDelete") and not v.get("isPrivate")
              and time.time() - (v.get("createTime") or 0) >= 86400]
        if not cu or max(v.get("play") or 0 for v in cu) > VIEW_CHET: continue
        if not all(video_chet(v) for v in cu): continue
        da_doi = gan.get(pid, 0) > dau[pid] + 86400
        kenh_moi = [v for v in cu if (v.get("createTime") or 0) >= gan.get(pid, 0)]
        tt = {"pid": pid, "uid": uid.get(pid), "so_video": len(cu), "max_view": max(v.get("play") or 0 for v in cu),
              "so_co": sum(1 for v in cu if co_bop(v)), "da_doi_kenh": da_doi, "video_kenh_moi": len(kenh_moi)}
        if da_doi and len(cu) >= MIN_VIDEO_CHET and len(kenh_moi) >= MIN_VIDEO_KENH_MOI: chet.append(tt)
        elif not da_doi and len(cu) >= MIN_VIDEO_NGHI: nghi.append(tt)
    return chet, nghi, os.path.basename(f)


def tat_lich(pid):
    cfg = json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]
    if ss.sat_gio_dang(cfg.get("timeSlots") or [], 15): return "hoan", cfg
    call("schedule_save", {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}, "enabled": False}); time.sleep(0.5)
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    r = c.execute("select enabled, youtube_url, time_slots from profile_schedules where profile_id=?", (pid,)).fetchone()
    return ("ok" if r and r[0] == 0 and json.loads(r[2] or "[]") == cfg.get("timeSlots") else f"LOI DB {r}"), cfg


def main():
    that = "--that" in sys.argv
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    chet, nghi, tep = phan_loai(c)
    tt = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}
    mo = lambda x: f"#{x['pid']} @{x['uid']}: {x['so_video']} video, max {x['max_view']} view, {x['so_co']} bị cờ"
    print(f"Nguồn {tep}: NICK CHẾT {len(chet)}, NGHI CHẾT {len(nghi)}")
    for x in chet: print("  CHẾT", mo(x), f"(đã đổi kênh, {x['video_kenh_moi']} video kênh mới vẫn chết)")
    for x in nghi: print("  NGHI", mo(x), "(chưa đổi kênh lần nào)")
    if not that: print("THỬ — thêm --that để tắt lịch thật"); return
    da_tat, hoan = [], []
    for x in chet:
        kq, cfg = tat_lich(x["pid"])
        if kq == "ok":
            tt[str(x["pid"])] = {**x, "tat_luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "cau_hinh_cu": {k: cfg[k] for k in NHAN if k in cfg}}
            json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            ghi(f"TẮT LỊCH {mo(x)}"); da_tat.append(x["pid"])
        elif kq == "hoan": ghi(f"#{x['pid']}: hoãn (sát giờ đăng) — lượt sau tắt"); hoan.append(x["pid"])
        else: ghi(f"#{x['pid']}: {kq}")
    cd = json.load(open(CHO_DUYET, encoding="utf-8")) if os.path.exists(CHO_DUYET) else {}
    tat_het = sorted(map(int, tt))
    can_hoi = sorted(int(k) for k, v in tt.items() if not v.get("da_xu_ly"))   # da chuyen folder/bao hanh thi thoi hoi
    if not can_hoi: cd.pop("nick_chet", None)
    else:
        cd.setdefault("nick_chet", {"tu_ngay": f"{dt.date.today()}", "da_nhac_qua_han": False})
        cd["nick_chet"].update({"viec": f"{len(can_hoi)} nick CHẾT (0 view từ bài đầu, đổi kênh vẫn chết) — máy đã TỰ TẮT LỊCH: {can_hoi}",
                                "de_xuat": "Chuyển sang folder 'Acc tắt lịch'? Báo shop bảo hành/đổi nick? (lịch đã tắt, chỉ còn 2 việc này)"})
    if nghi:
        cd.setdefault("nick_nghi_chet", {"tu_ngay": f"{dt.date.today()}", "da_nhac_qua_han": False})
        cd["nick_nghi_chet"].update({"viec": f"{len(nghi)} nick NGHI CHẾT (0 view, chưa đổi kênh): {[x['pid'] for x in nghi]}",
                                     "de_xuat": "Đổi kênh 1 lần sang kênh đã duyệt; đổi rồi vẫn chết thì máy tự tắt lịch"})
    else: cd.pop("nick_nghi_chet", None)
    json.dump(cd, open(CHO_DUYET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bc = [f"# Nick chết — {dt.datetime.now():%d/%m %H:%M} (nguồn {tep})", "",
          "Nick chết = từ bài đầu chưa video nào quá 10 view, mọi video bị TikTok gắn cờ / 0 view, đã đổi kênh mà vẫn vậy → lỗi ở TÀI KHOẢN, đăng thêm chỉ phí.", "",
          f"## Hôm nay tự tắt lịch: {len(da_tat)}", *[f"- {mo(x)}" for x in chet if x['pid'] in da_tat],
          *([f"- Hoãn (sát giờ đăng, lượt sau): {hoan}"] if hoan else []), "",
          f"## Tổng nick chết đã tắt lịch: {len(tat_het)} → {tat_het}", "",
          f"## Nghi chết (chưa đổi kênh, chờ đổi 1 lần): {len(nghi)}", *[f"- {mo(x)}" for x in nghi], ""]
    open(os.path.join(OUT, f"bao_cao_{dt.datetime.now():%d%m}.md"), "w", encoding="utf-8").write("\n".join(bc))
    print(f"XONG: tắt {len(da_tat)}, hoãn {len(hoan)}, nghi chết {len(nghi)}")


if __name__ == "__main__":
    main()
