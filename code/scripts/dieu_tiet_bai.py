"""DIEU TIET SO BAI — nguoi dung chot 01/12: "nick nao dang bi chu y, bi bop thi up it video thoi, 1 ngay 1, con lai toi uu".
Windows task 10:45 + 13:10 moi ngay (sau buoi_sang do luot xem + soi Studio). Chi doi KHUNG GIO (timeSlots), giu nguyen moi field khac.

    py -X utf8 -u scripts/dieu_tiet_bai.py          # THU: in nick se giam / tra lai
    py -X utf8 -u scripts/dieu_tiet_bai.py --that   # lam that

GIAM 2 → 1 bai/ngay khi (doc data/luot_xem/<ddmm>.jsonl moi nhat + data/vi_pham_studio/studio_*.jsonl 7 ngay):
  - >= 2 trong 6 video gan nhat (dang sau ngay gan kenh, cong khai) co co bop (khong len FYP / penalty / riskWarn), HOAC
  - co video bi go (status 141) trong 7 ngay qua, HOAC
  - (04/12) nick MOI < 7 ngay: soft-start 1 bai/ngay tuan dau (kinh nghiem cong dong), >=7 ngay sach tu len 2.
  Giu lai khung gio TOT HON theo he so gio (xep_gio.he_so_gio, hien gio toi My = 00-03h VN tot nhat), bo khung kia.
TRA LAI 2 bai khi: da giam >= 7 ngay VA tu luc giam co >= 3 video moi, 0 co bop, khong 141. (Huong dan pho bien: giam/tam dung
  1-2 tuan roi tang dan — data/nghien_cuu/0112_nen_tang.md.) Tra lai dung khung gio cu da luu.
An toan: bo acc da ban + BETA; chi nick dang BAT lich; khong sua trong +-15 phut quanh gio dang (luot sau lam); doc lai DB sau khi luu.
Trang thai: data/dieu_tiet/trang_thai.json {pid: {giam_luc, slot_cu, slot_bo, ly_do}}; log data/dieu_tiet/log.txt.
"""
import sys, os, json, glob, time, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from mcp import call
from db_app import DB
import soi_studio as ss
from do_luot_xem import co_bop, chua_ro_bop, tep_do_xong
import xep_gio

OUT = os.path.join(DA, "data", "dieu_tiet"); os.makedirs(OUT, exist_ok=True)
TT, LOG = os.path.join(OUT, "trang_thai.json"), os.path.join(OUT, "log.txt")
NHAN = ["enabled", "youtubeUrl", "timeSlots", "caption", "hashtags", "contentType", "videoSource", "folderPath", "useAiContent",
        "aiTargetLang", "postOrder", "minViews", "maxViews", "splitEnabled", "splitMode", "splitPartCount", "splitOverMinutes",
        "splitPartMinutes", "forceMinDuration", "splitRandomOne"]
NGAY_GIAM_TOI_THIEU = 7
SOFT_START_NGAY = 7   # 04/12: nick moi < 7 ngay -> 1 bai/ngay (soft-start theo kinh nghiem cong dong), >=7 ngay sach thi tu len 2
try: MIEN_SOFT = set(json.load(open(os.path.join(DA, "data", "dieu_tiet", "mien_soft_start.json"), encoding="utf-8")))
except (OSError, ValueError): MIEN_SOFT = set()
SOFT_START_TU = dt.datetime(2026, 12, 4).timestamp()   # CHI ap cho nick GAN tu hom nay tro di; nick cu dang chay khoe thi KHONG dung ngay


def ghi(m):
    d = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def ngay_gan():
    k = json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))
    return {int(e["profile_id"]): dt.datetime.fromisoformat(e["ngay_gan"]).timestamp()
            for e in k.get("phan_cong", []) if e.get("profile_id") is not None and e.get("ngay_gan")}


def video_gan(tu):
    """pid -> danh sach video cong khai sau ngay gan kenh, moi nhat truoc (tu lan do luot xem moi nhat DA XONG)."""
    f = tep_do_xong(); ra = {}
    if not f: return ra, "(chưa có lượt đo xong trong 2 ngày)"
    for d in open(f, encoding="utf-8"):
        x = json.loads(d)
        if x.get("ok"):
            ra[x["pid"]] = sorted([a for a in x["video"] if (a.get("createTime") or 0) >= tu.get(x["pid"], 0) and not a.get("isPrivate")],
                                  key=lambda a: -(a.get("createTime") or 0))
    return ra, os.path.basename(f)


def bi_go_7_ngay():
    moc = time.time() - 7 * 86400; ra = set()
    for f in glob.glob(os.path.join(DA, "data", "vi_pham_studio", "studio_*.jsonl")):
        for d in open(f, encoding="utf-8"):
            x = json.loads(d)
            if any(b.get("status") == 141 and (b.get("t") or 0) >= moc for b in x.get("bai", [])): ra.add(x["pid"])
    try:
        for p, v in json.load(open(os.path.join(DA, "data", "xoa_tay.json"), encoding="utf-8")).items():
            if dt.datetime.fromisoformat(v["ngay"]).timestamp() >= moc: ra.add(int(p))
    except Exception: pass
    return ra


def diem_slot(s, hs):
    h, m = map(int, s.split(":")); return hs[xep_gio.gio_et_cua_phut_vn(h * 60 + m)]


def luu_slot(pid, slots):
    cfg = json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]
    p = {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}, "timeSlots": slots}
    call("schedule_save", p); time.sleep(0.5)
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    r = c.execute("select time_slots, content_type, split_enabled, post_order from profile_schedules where profile_id=?", (pid,)).fetchone()
    ok = json.loads(r[0]) == slots and r[1] == cfg.get("contentType") and r[3] == cfg.get("postOrder")
    return ok, r


def main():
    that = "--that" in sys.argv
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban, beta = ss.acc_da_ban(c), ss.acc_beta(c)
    lich = {p: json.loads(t or "[]") for p, t in c.execute("select profile_id, time_slots from profile_schedules where enabled=1")}
    tt = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}
    ng = ngay_gan(); vids, tep = video_gan(ng)
    go = bi_go_7_ngay()
    try: BAO_VE = set(json.load(open(os.path.join(DA, "data", "nick_bao_ve.json"), encoding="utf-8"))["nick"])
    except Exception: BAO_VE = set()
    hs, _, _ = xep_gio.he_so_gio()
    # 09/12 (bay giu 84 nick o 1 bai): soft-start CHI cho nick that su moi (bai dau thanh cong < 7 ngay), KHONG cho nick cu vua doi kenh
    bai_dau = {p: dt.datetime.fromisoformat(t[:19]).timestamp() for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id")}
    print(f"Nguồn: {tep}; nick có video 141 trong 7 ngày: {sorted(go)}; đang giảm: {sorted(map(int, tt))}")
    giam, tra = [], []
    for pid, slots in lich.items():
        if pid in ban or pid in beta: continue
        # chi xet video >= 24 gio tuoi (bai hoc 29/11: video moi / nick vua doi kenh hay bi gan co tam "khong len FYP")
        v6 = [a for a in vids.get(pid, []) if time.time() - (a.get("createTime") or 0) >= 86400][:6]
        n_bop = sum(1 for a in v6 if co_bop(a)); n_ngo = n_bop + sum(1 for a in v6 if chua_ro_bop(a))   # 22/12: mat co + it view = chua ro
        g_ts = ng.get(pid, 0)
        moi_toanh = g_ts >= SOFT_START_TU and (time.time() - g_ts) < SOFT_START_NGAY * 86400   # nick gán từ 04/12 & < 7 ngày
        if pid in bai_dau and time.time() - bai_dau[pid] >= SOFT_START_NGAY * 86400: moi_toanh = False   # 09/12: nick cu doi kenh khong phai nick moi
        if str(pid) in MIEN_SOFT: moi_toanh = False   # 09/12: nguoi dung cho 2 bai/ngay tu dau (data/dieu_tiet/mien_soft_start.json); bop/141 van giam
        if str(pid) in tt:
            e = tt[str(pid)]
            moi = [a for a in vids.get(pid, []) if (a.get("createTime") or 0) >= e["giam_luc"]]
            # 14/12 (nguoi dung: "de nick bi bop 10 ngay vay"): truoc doi 0 co tren MOI video tu luc giam + 0 video 141 → nick
            # quan su (hay bi go 1 video) ket mai du +32 fl/ngay. Nay: 3 video gan nhat (>=24h) sach; 141 khong chan nick bao ve (dang tang)
            moi3 = [a for a in moi if time.time() - (a.get("createTime") or 0) >= 86400][:3]
            if (time.time() - e["giam_luc"] >= NGAY_GIAM_TOI_THIEU * 86400 and len(moi3) >= 3
                    and not any(co_bop(a) or chua_ro_bop(a) for a in moi3) and (pid not in go or str(pid) in BAO_VE) and not moi_toanh):
                tra.append((pid, e))
            elif str(e.get("ly_do", "")).startswith("nick mới") and not moi_toanh and v6 and n_ngo < 2 and pid not in go:
                tra.append((pid, e))   # 09/12: giam vi soft-start ma nay het moi + khong bop → tra ngay (truoc doi 0 co → ket mai)
            continue
        if len(slots) >= 2 and (n_bop >= 2 or (pid in go and str(pid) not in BAO_VE) or moi_toanh):   # 14/12: nick bao ve khong giam chi vi 141
            ly = (f"{n_bop}/{len(v6)} video gần nhất bị bóp" if n_bop >= 2
                  else "có video bị gõ (141) trong 7 ngày" if pid in go
                  else "nick mới < 7 ngày (soft-start 1 bài/ngày)")
            giam.append((pid, slots, ly))
    print(f"Sẽ GIẢM về 1 bài/ngày: {len(giam)} nick; sẽ TRẢ LẠI 2 bài: {len(tra)} nick")
    for pid, slots, ly_do in giam:
        giu = max(slots, key=lambda s: diem_slot(s, hs))
        print(f"  #{pid}: {slots} → [{giu}] ({ly_do})")
    for pid, e in tra: print(f"  #{pid}: trả lại {e['slot_cu']}")
    if not that: print("THỬ — thêm --that để làm thật"); return

    for pid, slots, ly_do in giam:
        if ss.sat_gio_dang(slots, 15): ghi(f"#{pid}: hoãn (sát giờ đăng)"); continue
        giu = max(slots, key=lambda s: diem_slot(s, hs))
        ok, r = luu_slot(pid, [giu])
        if ok:
            tt[str(pid)] = {"giam_luc": time.time(), "ngay": f"{dt.date.today()}", "slot_cu": slots, "slot_giu": giu, "ly_do": ly_do}
            json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            ghi(f"#{pid}: GIẢM 2→1 bài/ngày, giữ {giu} ({ly_do})")
        else: ghi(f"#{pid}: LỖI lưu lịch, DB = {r}")
    for pid, e in tra:
        if ss.sat_gio_dang(lich[pid], 15): ghi(f"#{pid}: hoãn trả lại (sát giờ đăng)"); continue
        ok, r = luu_slot(pid, e["slot_cu"])
        if ok:
            tt.pop(str(pid)); json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            ghi(f"#{pid}: TRẢ LẠI 2 bài/ngày {e['slot_cu']} (đã sạch ≥ {NGAY_GIAM_TOI_THIEU} ngày)")
        else: ghi(f"#{pid}: LỖI trả lịch, DB = {r}")


if __name__ == "__main__":
    main()
    # 08/12 (nguoi dung duyet ke hoach 10k): sau dieu tiet -> luat tang bai (qua 7 ngay sach len 2, ngoi sao T len 3).
    # 19/12: BO doi_kenh_tu_dong khoi day (08:10 luot xem chua do xong → gan nhu 0 nick/ngay; task 20' cat giua chung)
    #        → task rieng "doi kenh nick cham 10h40 14h40" (scripts/tac_vu_cum.json). Loi o day khong lam hong dieu tiet.
    for _ten in ("tang_bai",):
        try:
            __import__(_ten).main("--that" in sys.argv)
        except Exception as _loi:
            ghi(f"{_ten} LỖI: {_loi!r}")
