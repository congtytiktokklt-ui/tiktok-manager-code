"""SOI 0-VIEW JAIL (04/12/2026) — nick dang deu dan ma video ~0 view => tam DUNG dang vai ngay roi tu bat lai.
Kinh nghiem cong dong (farm/clipper 2026): acc moi "0-view jail" thi NGUNG dang 2-3 ngay, nuoi lai (chi xem), roi dang tiep.
Bo sung cho dieu_tiet_bai.py: dieu_tiet chi bat khi TikTok GAN CO (shadow/penalty/141); con 0 view THUAN (chua gan co) thi truoc
day khong ai xu ly -> van dang deu, phi nick. Script nay bat ca truong hop do.

    py -X utf8 -u scripts/soi_0view.py          # THU: in nick se dung / se bat lai, KHONG dung app
    py -X utf8 -u scripts/soi_0view.py --that    # lam that
    them --nuoi-lai : khi bat lai thi nuoi (luot web) truoc roi moi bat (mac dinh: chi nghi roi bat)

BAT 0-VIEW JAIL (doc data/luot_xem/<ddmm>.jsonl moi nhat + ngay gan kenh):
  - Chi video CONG KHAI, chua xoa, dang sau ngay gan kenh, TUOI >= 48 gio (de video moi chua kip len FYP khong tinh).
  - Can >= 3 video du tuoi, va >= 80% so do co play < VIEW_TOI_THIEU (gan nhu bai nao cung ~0 view).
  - Proxy loi luc do luot xem -> nick do khong co trong file (chi nick ok=true) -> khong bi bat nham.
DUNG (--that): schedule_save enabled=false (giu nguyen slot), ghi mo_lai_luc = now + PAUSE_NGAY.
BAT LAI: moi lan chay, nick da dung qua mo_lai_luc -> (neu --nuoi-lai thi nuoi truoc) -> enabled=true, xoa khoi trang thai.
AN TOAN: bo acc da ban + BETA; chi nick dang BAT lich; khong dung neu so nick se dung > TRAN_DUNG (chong bat nham hang loat);
  khong dung trong +-15' quanh gio dang; doc lai DB sau khi luu. Trang thai: data/0view/trang_thai.json; log: data/0view/log.txt.
"""
import sys, os, json, glob, time, statistics, sqlite3, subprocess, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from mcp import call
from db_app import DB
import soi_studio as ss
from do_luot_xem import tep_do_xong, mat_co
import so_an_toan

OUT = os.path.join(DA, "data", "0view"); os.makedirs(OUT, exist_ok=True)
TT, LOG = os.path.join(OUT, "trang_thai.json"), os.path.join(OUT, "log.txt")
DDMM = dt.datetime.now().strftime("%d%m")
BAO_CAO = os.path.join(OUT, f"bao_cao_{DDMM}.md")
NHAN = ["enabled", "youtubeUrl", "timeSlots", "caption", "hashtags", "contentType", "videoSource", "folderPath", "useAiContent",
        "aiTargetLang", "postOrder", "minViews", "maxViews", "splitEnabled", "splitMode", "splitPartCount", "splitOverMinutes",
        "splitPartMinutes", "forceMinDuration", "splitRandomOne"]
VIEW_TOI_THIEU = 5       # video >= 48h ma play < 5 => coi nhu "0 view"
TUOI_GIO = 48
TOI_THIEU_BAI = 3        # can >= 3 video du tuoi moi ket luan
TY_LE_0VIEW = 0.8        # >= 80% video du tuoi ~0 view
PAUSE_NGAY = 3
# 06/12: LUAT CO SOM — nick it video (1-2 bai dau) bi gan co shadow "khong len FYP" ma luat jail o tren khong bat duoc (can >=3 video >=48h).
# Co gan RAT SOM (video <6h da co co) va khong tu go (0/450 video go duoc) => biet som thi dung som, do phi video nguon.
CO_SOM_TOI_THIEU = 2     # >= 2 video bi co
CO_SOM_TY_LE = 0.8       # va >= 80% video (du 6 gio tuoi, sau ngay gan kenh) bi co
CO_SOM_TUOI_GIO = 6
DUNG_NICK_CO_SOM = False # False = CHI BAO (mac dinh, luat "tat lich thi hoi nguoi dung"); True = tu dung PAUSE_NGAY ngay nhu jail
TRAN_DUNG = 20           # chong bat nham: 1 luot khong dung qua 20 nick
# 14/12 nguoi dung chot "cu dang di, theo doi" cho nick co som -> MIEN tam dung (jail + co som) den ngay ghi trong file:
# data/0view/mien_dung.json = {"<pid>": {"den": "YYYY-MM-DD", "ly_do": "..."}}
MIEN = os.path.join(OUT, "mien_dung.json")


def mien_dung():
    try: d = json.load(open(MIEN, encoding="utf-8"))
    except (OSError, ValueError): return set()
    hom_nay = f"{dt.date.today()}"
    return {int(p) for p, e in d.items() if e.get("den", "") >= hom_nay}


def ghi(m):
    d = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def db(sql, *a):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); r = c.execute(sql, a).fetchall(); c.close(); return r


def ngay_gan():
    try:
        k = json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {int(e["profile_id"]): dt.datetime.fromisoformat(e["ngay_gan"]).timestamp()
            for e in k.get("phan_cong", []) if e.get("profile_id") is not None and e.get("ngay_gan")}


def video_du_tuoi(tu):
    """pid -> list play (view) cua video cong khai, chua xoa, sau ngay gan, tuoi >= TUOI_GIO, co so play."""
    f = tep_do_xong()   # 22/12: chi tin tep da do XONG (truoc doc nham tep dang do do)
    if not f: return {}, ""
    moc = time.time() - TUOI_GIO * 3600; ra = {}
    for d in open(f, encoding="utf-8"):
        x = json.loads(d)
        if not x.get("ok"): continue   # proxy loi / khong doc duoc -> bo qua, khong bat nham
        plays = [a.get("play") for a in x["video"]
                 if not a.get("isPrivate") and not a.get("isDelete") and (a.get("createTime") or 0) >= tu.get(x["pid"], 0)
                 and (a.get("createTime") or 0) <= moc and a.get("play") is not None]
        if plays: ra[x["pid"]] = plays
    return ra, os.path.basename(f)


def nick_co_som(tu):
    """pid -> (so video xet, so video bi co shadow). Chi video cong khai, chua xoa, sau ngay gan kenh, tuoi >= CO_SOM_TUOI_GIO."""
    f = tep_do_xong()
    if not f: return {}
    moc = time.time() - CO_SOM_TUOI_GIO * 3600; ra = {}
    for d in open(f, encoding="utf-8"):
        x = json.loads(d)
        if not x.get("ok"): continue
        vs = [a for a in x["video"] if not a.get("isPrivate") and not a.get("isDelete")
              and tu.get(x["pid"], 0) <= (a.get("createTime") or 0) <= moc]
        if vs: ra[x["pid"]] = (len(vs), sum(1 for a in vs if a.get("shadow") == "yes"))
    return ra


def co_doc_duoc():
    """Tep do gan nhat co it nhat 1 video mang co bop that (app doc)? Doc trang cong khai thi khong co."""
    f = tep_do_xong()
    if not f: return False
    for d in open(f, encoding="utf-8"):
        x = json.loads(d)
        if x.get("ok") and any(not mat_co(a) for a in x["video"]): return True
    return False


def dat_bat(pid, bat):
    """schedule_save bat/tat lich, giu nguyen moi field khac. -> True neu DB khop."""
    cfg = json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]
    p = {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}, "enabled": bool(bat)}
    call("schedule_save", p); time.sleep(0.5)
    r = db("select enabled from profile_schedules where profile_id=?", pid)
    return bool(r and r[0][0]) == bool(bat)


def main():
    that = "--that" in sys.argv; nuoi_lai = "--nuoi-lai" in sys.argv
    ban, beta = ss.acc_da_ban(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)), ss.acc_beta(sqlite3.connect(f"file:{DB}?mode=ro", uri=True))
    lich = {p: json.loads(t or "[]") for p, t in db("select profile_id, time_slots from profile_schedules where enabled=1")}
    tt = json.load(open(TT, encoding="utf-8")) if os.path.exists(TT) else {}
    plays_cua, tep = video_du_tuoi(ngay_gan())
    mien = mien_dung()

    # 1) BAT LAI nick da nghi du
    bat_lai = [int(p) for p, e in tt.items() if time.time() >= e.get("mo_lai_luc", 0)]
    from hen_bat_lich import con_hop_le   # 26/12: nick da ban / chuyen folder / mat dang nhap trong luc nghi thi KHONG tu bat lai
    khong_bat = con_hop_le(bat_lai) if bat_lai else {}; bat_lai = [p for p in bat_lai if p not in khong_bat]
    if khong_bat: print(f"KHÔNG bật lại: {khong_bat}")
    # 2) BAT 0-view jail moi (chua dung)
    jail = []
    for pid, slots in lich.items():
        if pid in ban or pid in beta or str(pid) in tt or pid in mien: continue
        plays = plays_cua.get(pid, [])
        if len(plays) < TOI_THIEU_BAI: continue
        near0 = sum(1 for v in plays if v < VIEW_TOI_THIEU)
        if near0 / len(plays) >= TY_LE_0VIEW:
            jail.append((pid, len(plays), round(statistics.median(plays), 1), near0))

    # 2b) CO SOM (chua bi bat boi jail)
    jail_ids = {j[0] for j in jail}
    co_som = []
    if tep and not co_doc_duoc(): print("⚪ Lượt đo này KHÔNG có cờ bóp (đọc trang công khai) → cờ sớm: CHƯA RÕ, không phải 'sạch'")
    for pid, (n, y) in nick_co_som(ngay_gan()).items():
        if pid in lich and pid not in ban and pid not in beta and str(pid) not in tt and pid not in jail_ids and pid not in mien                 and y >= CO_SOM_TOI_THIEU and y / n >= CO_SOM_TY_LE:
            co_som.append((pid, n, y))
    print(f"Nguồn: {tep or '(không có file)'}; đang tạm dừng: {sorted(map(int, tt))}")
    if mien: print(f"Miễn tạm dừng (người dùng giữ đăng): {sorted(mien)}")
    print(f"Sẽ BẬT LẠI (nghỉ đủ {PAUSE_NGAY} ngày): {sorted(bat_lai)}")
    print(f"Phát hiện 0-view jail (≥{TOI_THIEU_BAI} video ≥{TUOI_GIO}h, ≥{int(TY_LE_0VIEW*100)}% có <{VIEW_TOI_THIEU} view): {len(jail)} nick")
    for pid, n, med, near0 in jail: print(f"  #{pid}: {near0}/{n} video ~0 view (trung vị {med})")

    print(f"Phát hiện CỜ SỚM (≥{CO_SOM_TOI_THIEU} video bị cờ shadow, ≥{int(CO_SOM_TY_LE*100)}% video ≥{CO_SOM_TUOI_GIO}h bị cờ): {len(co_som)} nick"
          + ("" if DUNG_NICK_CO_SOM else "  [chỉ báo, chưa tự dừng]"))
    for pid, n, y in co_som: print(f"  #{pid}: {y}/{n} video bị cờ")
    if len(co_som) > TRAN_DUNG: print(f"⚠ Quá {TRAN_DUNG} nick cờ sớm — nghi sự kiện chung (TikTok / proxy), KHÔNG tự dừng."); dung_co_som = False
    else: dung_co_som = DUNG_NICK_CO_SOM
    if len(jail) > TRAN_DUNG:
        print(f"⚠ Quá {TRAN_DUNG} nick ({len(jail)}) — nghi lỗi quét/proxy hàng loạt, KHÔNG tự dừng. Xem lại nguồn {tep}.")
        jail = []
    if not that:
        print("THỬ — thêm --that để làm thật"); return

    dong = [f"## {dt.datetime.now():%H:%M} 0-view jail + cờ sớm (nguồn {tep})"]
    if co_som:
        dong.append(f"- CỜ SỚM {len(co_som)} nick (≥{CO_SOM_TOI_THIEU} video bị cờ, ≥{int(CO_SOM_TY_LE*100)}%): " + ", ".join(f"#{p} ({y}/{n})" for p, n, y in co_som)
                    + ("" if dung_co_som else " — CHỈ BÁO, chưa dừng; cần người dùng quyết dừng hay không"))
    for pid, ly in khong_bat.items():
        if ly == "mất đăng nhập": continue   # dang nhap lai duoc thi van bat
        tt.pop(str(pid)); ghi(f"#{pid}: thôi hẹn bật lại — {ly}")
    for pid in bat_lai:
        if nuoi_lai:
            subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "nuoi_profile.py"), str(pid), "--that"], cwd=DA)
        if dat_bat(pid, True):
            e = tt.pop(str(pid)); ghi(f"#{pid}: BẬT LẠI lịch (đã nghỉ từ {e.get('ngay')}" + (", đã nuôi lại" if nuoi_lai else "") + ")")
            dong.append(f"- #{pid}: bật lại lịch sau nghỉ")
        else: ghi(f"#{pid}: LỖI bật lại lịch")
    so_an_toan.ghi(TT, tt)

    if dung_co_som:
        for pid, n, y in co_som: jail.append((pid, n, None, y))   # dung chung duong tam dung voi jail
    for pid, n, med, near0 in jail:
        if ss.sat_gio_dang(lich[pid], 15): ghi(f"#{pid}: hoãn dừng (sát giờ đăng)"); continue
        if dat_bat(pid, False):
            tt[str(pid)] = {"dung_luc": time.time(), "ngay": f"{dt.date.today()}", "mo_lai_luc": time.time() + PAUSE_NGAY * 86400,
                            "so_bai": n, "view_tv": med, "ly_do": f"{near0}/{n} video ~0 view"}
            so_an_toan.ghi(TT, tt)
            ghi(f"#{pid}: TẠM DỪNG {PAUSE_NGAY} ngày ({near0}/{n} video ~0 view, trung vị {med}) — sẽ tự bật lại {dt.date.today() + dt.timedelta(days=PAUSE_NGAY)}")
            dong.append(f"- #{pid}: tạm dừng {PAUSE_NGAY} ngày — {near0}/{n} video ~0 view")
        else: ghi(f"#{pid}: LỖI tạm dừng lịch")
    if len(dong) > 1:
        with open(BAO_CAO, "a", encoding="utf-8") as f: f.write("\n".join(dong) + "\n")


if __name__ == "__main__":
    main()
