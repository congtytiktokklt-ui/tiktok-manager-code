"""NICK CHET — nguoi dung chot 03/12: "sau theo doi may nick chet nhu nay phai xu ly luon".
Chay trong buoi_sang (sau do_luot_xem). Doc data/luot_xem/<ddmm>.jsonl moi nhat (check_post, khong mo trinh duyet).

    py -X utf8 -u scripts/nick_chet.py          # THU: in phan loai
    py -X utf8 -u scripts/nick_chet.py --that   # lam that: TAT LICH nick chet + ghi cho_duyet

Video "chet" = da >= 24 gio tuoi VA (bi co "khong len FYP"/penalty/riskWarn HOAC <= 10 view).
Phan loai (chi nick dang BAT lich, bo acc da ban + BETA):
  NICK CHET  = tu luot dang dau tien CHUA video nao qua 10 view, >= 8 video, DA doi kenh it nhat 1 lan
               va >= 3 video tren kenh moi cung chet → loi o TAI KHOAN (ca 03/12: 10 nick lo 26/11 chet tu bai dau,
               doi kenh tuoi 30/11 van 0 view) → TU TAT LICH roi TU CHUYEN sang folder 'Acc tắt lịch' (02/01).
  NGHI CHET  = chua video nao qua 10 view, >= 5 video, chua doi kenh → TU DOI KENH 1 LAN (02/01, toi da 3 nick/luot)
               (doi kenh roi van chet thi lan sau thanh NICK CHET).
02/01/2027 nguoi dung: "duyet het di, sau nhung cai nay ban tu quyet het" → chuyen folder va doi kenh 1 lan khong hoi nua.
  Chi len the Can quyet khi may lam KHONG duoc 3 luot lien. Nick bao ve / dang thi nghiem: khong dung, khong doi kenh.
Tat lich: schedule_save giu nguyen moi field, enabled=False; khong sua trong +-15 phut quanh gio dang (lan sau lam);
doc lai DB xac nhan enabled=0. KHONG dung schedule_enable (lenh do tat ca may/ca folder).
Bat lai 1 nick: schedule_save enabled=True (cau hinh cu luu o data/nick_chet/trang_thai.json).
Trang thai: data/nick_chet/trang_thai.json; bao cao data/nick_chet/bao_cao_<ddmm>.md (hien tren web tab Bao cao).
"""
import sys, os, json, glob, time, sqlite3, subprocess, datetime as dt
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
TT_NGHI = os.path.join(OUT, "nghi_chet.json")   # so lan may tu doi kenh / lam hong
MAX_DOI, MAX_CHUYEN, HONG_BAO = 3, 20, 3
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


def noi_o(ids):
    """→ {pid: (ten folder, lich bat?)} doc thang DB."""
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        return {i: c.execute("select f.name, coalesce(s.enabled,0) from profiles p left join folders f on f.id=p.folder_id "
                             "left join profile_schedules s on s.profile_id=p.id where p.id=? and p.deleted_at is null", (i,)).fetchone() for i in ids}
    finally: c.close()


def chuyen_folder(ids):
    """Nick chet da tat lich → folder 'Acc tắt lịch'. → (xong, chua). Chi dung nick con o 'Acc đang nuôi' va lich DA tat;
    nick da xoa / nguoi dung tu dua sang folder khac / tu bat lai lich = da xu ly."""
    o = noi_o(ids)
    xong = [i for i in ids if not o[i] or o[i][0] != "Acc đang nuôi" or o[i][1]]
    can = [i for i in ids if i not in xong]
    if not can: return xong, []
    import khoa_viec
    can = [i for i in can if not khoa_viec.ai_giu([i])][:MAX_CHUYEN]
    if can:
        try:
            c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
            r = c.execute("select id from folders where name='Acc tắt lịch'").fetchone(); c.close()
            if r: call("profiles_move_folder", {"profiles": can, "folderId": r[0]}); time.sleep(0.5)
            else: ghi("Không thấy folder 'Acc tắt lịch'")
        except Exception as loi: ghi(f"chuyển folder lỗi {loi!r}"[:200])   # app dong: giu nguyen, luot sau lam tiep
        sau = noi_o(can)
        da = [i for i in can if sau[i] and sau[i][0] == "Acc tắt lịch"]
        if da: ghi(f"CHUYỂN sang 'Acc tắt lịch': {da}")
        xong += da
    return xong, [i for i in ids if i not in xong]


def doc_json(tep):
    try:
        with open(tep, encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError: return {}


def doi_kenh_nghi(nghi):
    """Nick nghi chet → doi kenh 1 lan bang doi_kenh_1nick (cung chu de, thu tai truoc khi doi). → (da doi, can bao nguoi dung)."""
    from nhom_thu import tn_dang_chay
    import khoa_viec
    so = doc_json(TT_NGHI)
    try: bv = {int(k) for k in doc_json(os.path.join(DA, "data", "nick_bao_ve.json"))["nick"]}
    except (ValueError, KeyError): ghi("danh sách nick bảo vệ thiếu / hỏng → không đổi kênh nick nào"); return [], []
    tn, da, bao, lam = tn_dang_chay(), [], [], 0
    for x in nghi:
        p = x["pid"]; s = so.setdefault(str(p), {})
        if p in bv or p in tn or s.get("doi_luc"): continue   # da doi 1 lan roi: cho phan_loai xep thanh NICK CHET, khong doi tiep
        if lam >= MAX_DOI: continue
        if not khoa_viec.giu("nick_chet", f"đổi kênh nick nghi chết #{p}", nick=[p], gio=1): continue
        lam += 1
        try:
            r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(p), "--that",
                                "--ly-do", "nghi chết: 0 view từ bài đầu, máy tự đổi 1 lần"], cwd=DA, timeout=1800,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            ma, cuoi = r.returncode, next((d for d in reversed((r.stdout + r.stderr).splitlines()) if d.strip()), "")
        except subprocess.TimeoutExpired: ma, cuoi = 2, "quá 30 phút"
        finally: khoa_viec.tha("nick_chet")
        if ma == 0:
            s.update(doi_luc=f"{dt.datetime.now():%Y-%m-%d %H:%M}", hong=0); da.append(p); ghi(f"ĐỔI KÊNH nghi chết #{p}")
        else:
            s.update(hong=s.get("hong", 0) + 1, loi=cuoi[:160]); ghi(f"#{p}: đổi kênh chưa được (lần {s['hong']}) {cuoi[:160]}")
            # ma 2 = da luu kenh moi nhung lich con TAT → phai bao ngay, khong thi nick nam im
            if ma == 2: s["tat"] = True
        import so_an_toan
        so_an_toan.ghi(TT_NGHI, so, 1)
    bao = [int(k) for k, s in so.items() if s.get("tat") or (s.get("hong", 0) >= HONG_BAO and any(x["pid"] == int(k) for x in nghi))]
    bat = noi_o(bao)
    return da, sorted(p for p in bao if not (so[str(p)].get("tat") and (not bat[p] or bat[p][1])))   # lich da bat lai = het viec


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
    cd = {"nick_chet": None, "nick_nghi_chet": None}   # None = go the
    # 31/12: so nay chung voi tat_lich_ds (nguoi dung chot tat tam, co "ly_do") → chi nick may TU phat hien moi la chet
    tat_het = sorted(int(k) for k, v in tt.items() if "ly_do" not in v)
    # 22/12 nguoi dung: shop chi bao hanh nick trong 3 ngay gan day; nick chet can >= 8 video nen da qua han → khong hoi bao hanh
    can_hoi = sorted(k for k in tat_het if not tt[str(k)].get("da_xu_ly"))   # da chuyen folder/bao hanh thi thoi hoi
    da_chuyen, chua = chuyen_folder(can_hoi)
    for k in chua: tt[str(k)]["chuyen_hong"] = tt[str(k)].get("chuyen_hong", 0) + 1
    for k in da_chuyen: tt[str(k)]["da_xu_ly"] = True
    if can_hoi: json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ket = [k for k in chua if tt[str(k)]["chuyen_hong"] >= HONG_BAO]
    if ket:
        cd["nick_chet"] = {"viec": f"{len(ket)} nick CHẾT đã tắt lịch nhưng máy chuyển folder không được {HONG_BAO} lượt liền: {ket}",
                           "de_xuat": "Xem app có đang mở không; folder 'Acc tắt lịch' còn không"}
    da_doi, can_bao = doi_kenh_nghi(nghi)
    if can_bao:
        cd["nick_nghi_chet"] = {"viec": f"{len(can_bao)} nick NGHI CHẾT máy tự đổi kênh không xong: {can_bao}",
                                "de_xuat": "Nhắn chat 'xem nick nghi chết' để AI chọn kênh khác cho các nick này"}
    import cho_duyet
    cho_duyet.sua_the(cd)
    bc = [f"# Nick chết — {dt.datetime.now():%d/%m %H:%M} (nguồn {tep})", "",
          "Nick chết = từ bài đầu chưa video nào quá 10 view, mọi video bị TikTok gắn cờ / 0 view, đã đổi kênh mà vẫn vậy → lỗi ở TÀI KHOẢN, đăng thêm chỉ phí.", "",
          f"## Hôm nay tự tắt lịch: {len(da_tat)}", *[f"- {mo(x)}" for x in chet if x['pid'] in da_tat],
          *([f"- Hoãn (sát giờ đăng, lượt sau): {hoan}"] if hoan else []), "",
          f"## Tổng nick chết đã tắt lịch: {len(tat_het)} → {tat_het}", "",
          f"## Đã chuyển sang 'Acc tắt lịch': {da_chuyen}; tự đổi kênh nick nghi chết: {da_doi}", "",
          f"## Nghi chết (0 view, chưa đổi kênh lúc đo): {len(nghi)}", *[f"- {mo(x)}" for x in nghi], ""]
    open(os.path.join(OUT, f"bao_cao_{dt.datetime.now():%d%m}.md"), "w", encoding="utf-8").write("\n".join(bc))
    print(f"XONG: tắt {len(da_tat)}, hoãn {len(hoan)}, nghi chết {len(nghi)}")


if __name__ == "__main__":
    main()
