"""DAT GIO DANG THEO GIO FOLLOWER HOAT DONG (07/12, nguoi dung: "gio dang theo khan gia thi lam luon di").

Nguon: data/khan_gia/khan_gia.jsonl (scripts/soi_khan_gia_studio.py doc Studio > Followers > gio hoat dong, da doi sang gio VN).
Moi nick co so lieu <= 14 ngay:
  - DIEM 1 khung gio x = TB muc hoat dong follower trong 2 gio KE TU x (dang truoc/dung luc dinh), chia cho gio cao nhat (0..1).
  - Giu nguyen SO BAI/NGAY dang co (1 hay 2; dieu_tiet_bai quyet so bai). 2 bai: 2 khung cach nhau >= 5 gio.
  - Giu luat gian cach cua xep_gio: cung server >= 20', cung thanh pho >= 5', profile chia phan chiem 25', <= bai_moi_phut bai/phut,
    khung 3 phut <= 6 bai.
  - Chi doi khi diem moi hon diem cu >= 0.10 (doi it cho dang ke).
An toan: chi nick dang BAT lich; bo acc da ban + BETA; bo nick dang trong thi nghiem con chay (data/thi_nghiem*.json, so_ket_qua >= hom nay);
  khong sua trong +-15 phut quanh gio dang; chi doi timeSlots (giu moi field khac); doc lai DB sau khi luu.
  Nick dang bi dieu_tiet_bai giam 1 bai: doi khung dang dung + sua luon slot_cu (de luc tra 2 bai dung gio khan gia).
Ghi: data/khan_gia/gio_dat.json {pid: [{luc, slot_cu, slot_moi, diem_cu, diem_moi}]} de so view/fl truoc-sau; log data/khan_gia/log_gio.txt

    py -X utf8 -u scripts/gio_theo_khan_gia.py          # THU
    py -X utf8 -u scripts/gio_theo_khan_gia.py --that   # lam that
"""
import sys, os, json, glob, time, shutil, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from db_app import DB
import soi_studio as ss
import xep_gio

OUT = os.path.join(DA, "data", "khan_gia")
KHO, DAT, LOG = os.path.join(OUT, "khan_gia.jsonl"), os.path.join(OUT, "gio_dat.json"), os.path.join(OUT, "log_gio.txt")
TT_DT = os.path.join(DA, "data", "dieu_tiet", "trang_thai.json")
NHAN = ["enabled", "youtubeUrl", "timeSlots", "caption", "hashtags", "contentType", "videoSource", "folderPath", "useAiContent",
        "aiTargetLang", "postOrder", "minViews", "maxViews", "splitEnabled", "splitMode", "splitPartCount", "splitOverMinutes",
        "splitPartMinutes", "forceMinDuration", "splitRandomOne"]
CUA_SO, CACH_2_BAI, NGUONG_DOI, TUOI_SO_LIEU = 120, 300, 0.10, 14


def ghi(m):
    d = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def khan_gia_moi_nhat():
    moc = (dt.datetime.now() - dt.timedelta(days=TUOI_SO_LIEU)).isoformat()
    ra = {}
    if not os.path.exists(KHO): return ra   # 09/12: chua soi khan gia nick nao -> chua co file, khong loi
    for l in open(KHO, encoding="utf-8"):
        r = json.loads(l)
        if r.get("luc", "") >= moc and r.get("gio_tb_vn") and max(r["gio_tb_vn"]) > 0: ra[r["pid"]] = r
    return ra


def nick_thi_nghiem():
    """pid dang trong thi nghiem chua so ket qua (doi gio se lam lech ket qua)."""
    hom_nay, ra = dt.date.today().isoformat(), set()
    for f in glob.glob(os.path.join(DA, "data", "thi_nghiem*.json")):
        try: d = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError): continue
        if not isinstance(d, dict) or not isinstance(d.get("nick"), list): continue
        if str(d.get("so_ket_qua") or "9999")[:10] < hom_nay: continue
        ra |= {int(n["pid"]) for n in d["nick"] if isinstance(n, dict) and n.get("pid") is not None}
    return ra


def diem_phut(curve):
    """curve 24 gio VN → diem moi phut (0..1): TB hoat dong 2 gio ke tu phut do."""
    mx = max(curve)
    return [sum(curve[((x + t) // 60) % 24] for t in range(0, CUA_SO, 10)) / (CUA_SO // 10) / mx for x in range(1440)]


def rang_buoc(c):
    host = {r[0]: (r[1] or "").split(".")[0] for r in c.execute("select id, proxy_host from profiles")}
    city = {}
    for ct, lst in json.load(open(os.path.join(DA, "data", "nord_thanh_pho_us.json"), encoding="utf-8")).items():
        for s in lst: city[s["hostname"].split(".")[0]] = ct
    try: city.update(json.load(open(os.path.join(DA, "data", "sheet_tt_us", "nord_host_city.json"), encoding="utf-8")))
    except OSError: pass
    lich = {}
    for pid, ts, sp, ct in c.execute("select s.profile_id, s.time_slots, s.split_enabled, s.content_type from profile_schedules s "
                                     "join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null"):
        # 19/12: 'chiem 25 phut' chi lich chia phan khong phai 'short' (xep_gio.chiem_25)
        lich[pid] = ([int(x[:2]) * 60 + int(x[3:5]) for x in json.loads(ts or "[]")], xep_gio.chiem_25(sp, ct))
    info = {pid: (host.get(pid), city.get(host.get(pid)), 25 if sp else 0) for pid, (_, sp) in lich.items()}
    return lich, info


def phut_hop_le(pid, lich, info, BMP):
    """Tap phut (0..1439) ma pid dat 1 bai vao van giu luat gian cach (bo lich cu cua chinh pid)."""
    dem = [0] * 1440
    for q, (ps, _) in lich.items():
        if q != pid:
            for x in ps: dem[x] += 1
    me = info[pid]
    lq = [(y, info[q]) for q, (ps, _) in lich.items() if q != pid for y in ps
          if (me[0] and info[q][0] == me[0]) or (me[1] and info[q][1] == me[1])]

    def can(a, b):
        sv = a[0] and a[0] == b[0]; ct = a[1] and a[1] == b[1]
        return max(20 if sv else 0, 5 if ct else 0, a[2] if (sv or ct) else 0)
    ok = []
    for x in range(1440):
        if dem[x] >= BMP: continue
        if any(((y - x) % 1440) < can(me, o) or (1440 - (y - x) % 1440) < can(o, me) for y, o in lq): continue
        if not all(dem[w % 1440] + dem[(w + 1) % 1440] + dem[(w + 2) % 1440] + 1 <= max(6, 3 * BMP) for w in range(x - 2, x + 1)): continue
        ok.append(x)
    return ok, dem


def chon(so_bai, diem, ok, dem):
    if not ok: return []   # 28/12: het phut hop le → max() rong lam ca luot dung giua chung (M2 sang 28/12)
    tai = lambda x: sum(dem[(x + i) % 1440] for i in range(-7, 8))
    gia = {x: diem[x] - 0.002 * tai(x) for x in ok}
    if so_bai == 1:
        x = max(ok, key=gia.get); return [x]
    tot = None
    for x in ok:
        for y in ok:
            if y <= x: continue
            k = y - x
            if k < CACH_2_BAI or 1440 - k < CACH_2_BAI: continue
            g = gia[x] + gia[y]
            if tot is None or g > tot[0]: tot = (g, [x, y])
    return tot[1] if tot else []


hhmm = lambda x: f"{x // 60:02d}:{x % 60:02d}"


def luu(pid, slots):
    from mcp import call
    cfg = json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]
    p = {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}, "timeSlots": slots}
    call("schedule_save", p); time.sleep(0.5)
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    r = c.execute("select time_slots, enabled, youtube_url, content_type, post_order from profile_schedules where profile_id=?", (pid,)).fetchone()
    return (json.loads(r[0]) == slots and bool(r[1]) == bool(cfg.get("enabled")) and r[2] == cfg.get("youtubeUrl")
            and r[3] == cfg.get("contentType") and r[4] == cfg.get("postOrder")), r


def main():
    that = "--that" in sys.argv
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban, beta, tn = ss.acc_da_ban(c), ss.acc_beta(c), nick_thi_nghiem()
    kg = khan_gia_moi_nhat()
    lich, info = rang_buoc(c)
    BMP = xep_gio.bai_moi_phut()
    tt = json.load(open(TT_DT, encoding="utf-8")) if os.path.exists(TT_DT) else {}
    print(f"Có số liệu khán giả ≤{TUOI_SO_LIEU} ngày: {len(kg)} nick")
    viec = []
    for pid, r in sorted(kg.items()):
        if pid not in lich: print(f"  #{pid}: bỏ (lịch đang tắt)"); continue
        if pid in ban or pid in beta: print(f"  #{pid}: bỏ (acc đã bán/BETA)"); continue
        if pid in tn: print(f"  #{pid}: bỏ (đang trong thí nghiệm chưa so kết quả)"); continue
        cu = lich[pid][0]
        if not cu: continue
        if len(cu) > 2: print(f"  #{pid}: giữ {len(cu)} khung (chỉ xếp được 1–2 khung)"); continue   # 24/12: chon() chi tra 2 khung → nick 3 bai bi cat con 2 (#444 M2, 12+ nick M1)
        diem = diem_phut(r["gio_tb_vn"])
        ok, dem = phut_hop_le(pid, lich, info, BMP)
        moi = chon(len(cu), diem, ok, dem)
        if not moi: print(f"  #{pid}: không tìm được giờ hợp lệ"); continue
        d_cu = sum(diem[x] for x in cu) / len(cu); d_moi = sum(diem[x] for x in moi) / len(moi)
        moi_s, cu_s = [hhmm(x) for x in moi], [hhmm(x) for x in cu]
        if d_moi - d_cu < NGUONG_DOI:
            print(f"  #{pid}: giữ {cu_s} (điểm {d_cu:.2f}, tốt nhất {d_moi:.2f} — chênh ít)"); continue
        # 2 bai cho dieu_tiet luc tra lai (nick dang bi giam 1 bai)
        tra = None
        if str(pid) in tt and len(cu) == 1:
            ok2 = [x for x in ok if x != moi[0]]
            tra = [hhmm(x) for x in sorted(set(chon(2, diem, ok2 + [moi[0]], dem)))] or None
        print(f"  #{pid}: {cu_s} (điểm {d_cu:.2f}) → {moi_s} (điểm {d_moi:.2f})" + (f"; lúc trả 2 bài: {tra}" if tra else "")
              + f" | follower {r['follower']}, Mỹ {r['my_pt']*100:.0f}%")
        viec.append((pid, cu_s, moi_s, d_cu, d_moi, tra))
        for x in cu: dem[x] -= 1
        lich[pid] = (moi, lich[pid][1])   # nick sau tinh rang buoc theo gio moi
    print(f"Sẽ đổi giờ: {len(viec)} nick")
    if not that: print("THỬ — thêm --that để làm thật"); return
    if viec:
        bk = os.path.join(DA, "data", "sao_luu_gio_khan_gia"); os.makedirs(bk, exist_ok=True)
        if os.path.exists(TT_DT): shutil.copy(TT_DT, os.path.join(bk, f"dieu_tiet_tt_{dt.datetime.now():%d%m_%H%M}.json"))
    dat = json.load(open(DAT, encoding="utf-8")) if os.path.exists(DAT) else {}
    for pid, cu_s, moi_s, d_cu, d_moi, tra in viec:
        if ss.sat_gio_dang(cu_s, 15) or ss.sat_gio_dang(moi_s, 15): ghi(f"#{pid}: hoãn (sát giờ đăng)"); continue
        ok, r = luu(pid, moi_s)
        if not ok: ghi(f"#{pid}: LỖI lưu lịch, DB = {r}"); continue
        dat.setdefault(str(pid), []).append({"luc": dt.datetime.now().isoformat(timespec="minutes"), "slot_cu": cu_s, "slot_moi": moi_s,
                                             "diem_cu": round(d_cu, 3), "diem_moi": round(d_moi, 3)})
        json.dump(dat, open(DAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if tra:
            tt = json.load(open(TT_DT, encoding="utf-8"))
            if str(pid) in tt:
                tt[str(pid)]["slot_cu"] = tra; tt[str(pid)]["slot_giu"] = moi_s[0]
                json.dump(tt, open(TT_DT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ghi(f"#{pid}: GIỜ THEO KHÁN GIẢ {cu_s} → {moi_s} (điểm {d_cu:.2f} → {d_moi:.2f})" + (f"; trả 2 bài sẽ là {tra}" if tra else ""))


if __name__ == "__main__":
    main()
