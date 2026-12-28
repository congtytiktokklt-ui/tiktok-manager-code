# -*- coding: utf-8 -*-
"""SOAT LUAT TU DONG — moi luat da duyet co LAM THAT khong (19/12/2026, nguoi dung: "quy trinh hien tai dang loi vo cung,
nghien cuu ki di"). Goc: tang_bai M1 'khong tim duoc khung gio' 70 nick/luot va doi_kenh_tu_dong ~2 nick/ngay suot ~10 ngay,
task Windows van bao 'chay OK' (exit 0) nen khong ai thay. Script nay DEM viec that/ngay cua tung luat + nick ket im lang.

    py -X utf8 scripts/soat_luat.py            # in bang 7 ngay + canh bao → data/soat_luat/<ddmm>.json (web doc)
CHI DOC (DB app + tep log/ket qua). Khong ghi app, khong mo trinh duyet.
"""
import collections, datetime as dt, glob, json, os, re, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "soat_luat"); os.makedirs(OUT, exist_ok=True)
SO_NGAY = 7
HOM = dt.date.today()
NGAYS = [HOM - dt.timedelta(days=i) for i in range(SO_NGAY - 1, -1, -1)]
DDMM = lambda d: f"{d:%d%m}"


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def dong(p):
    try: return open(p, encoding="utf-8", errors="replace").read().splitlines()
    except OSError: return []


def ngay_vn(iso):   # posted_at UTC 'Z' → ngay VN
    return (dt.datetime.fromisoformat(iso[:19]) + dt.timedelta(hours=7)).date()


def loai_loi(e):
    e = (e or "").lower()
    if "tải video" in e or "yt-dlp" in e or "dlsrv" in e: return "tai_video"
    if "407" in e or "proxy" in e or "timed out" in e or "timeout" in e or "kiểm tra phiên" in e: return "proxy_mang"
    if "ký" in e or "sign" in e or "x-bogus" in e: return "ky_web"
    return "khac"


def dang_bai(c, bat):
    """Theo ngay VN: tong bai, OK, loi theo loai, so nick co >= 1 bai OK."""
    moc = (dt.datetime.combine(NGAYS[0], dt.time()) - dt.timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M")
    ng = {d: {"tong": 0, "ok": 0, "loi": collections.Counter(), "nick_ok": set()} for d in NGAYS}
    for p, t, r, e in c.execute("select profile_id, posted_at, result, error from post_history where posted_at >= ?", (moc,)):
        d = ngay_vn(t)
        if d not in ng: continue
        x = ng[d]; x["tong"] += 1
        if r == "success": x["ok"] += 1; x["nick_ok"].add(p)
        else: x["loi"][loai_loi(e)] += 1
    return {DDMM(d): {"tong": x["tong"], "ok": x["ok"], "pt_loi": round(100 * (x["tong"] - x["ok"]) / x["tong"], 1) if x["tong"] else None,
                      "loi": dict(x["loi"]), "nick_co_bai": len(x["nick_ok"]), "nick_bat": len(bat) if d == HOM else None}
            for d, x in ng.items()}


def ket_im_lang(c, bat):
    """Nick lich BAT tu > 48h ma 0 bai OK trong 48h — ly do: loi cuoi + hang cho."""
    bay = dt.datetime.now(dt.timezone.utc)
    m48 = (bay - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M")
    ok48 = {p for (p,) in c.execute("select distinct profile_id from post_history where result='success' and posted_at >= ?", (m48,))}
    dau = {p: t for p, t in c.execute("select profile_id, min(posted_at) from post_history group by profile_id")}
    # nick vua duoc hen_bat_lich bat trong 48h thi chua tinh
    moi_bat = set()
    for e in jl(os.path.join(DA, "data", "hen_bat_lich.json"), []) or []:
        try:
            if dt.datetime.fromisoformat(e.get("bat_tu", "2000-01-01T00:00")) >= dt.datetime.now() - dt.timedelta(hours=48):
                moi_bat |= set(e.get("pids") or [])
        except ValueError: pass
    cuoi = {}
    for p, r, e, t in c.execute("select profile_id, result, error, posted_at from post_history where posted_at >= ? order by posted_at", (m48,)):
        cuoi[p] = (r, loai_loi(e) if r != "success" else "ok", t)
    cho = hang_cho(c)
    ra = []
    for p in bat:
        if p in ok48 or p in moi_bat or (dau.get(p) or "9") > m48 and p not in cuoi: continue
        ly = cuoi.get(p, (None, "khong_co_luot_dang", None))[1]
        if cho.get(p, 0) == 0: ly = "het_hang_cho"
        ra.append({"pid": p, "ly_do": ly, "hang_cho": cho.get(p, 0)})
    return ra


def hang_cho(c):
    return {p: n for p, n in c.execute("select profile_id, count(*) from channel_videos where status='pending' group by profile_id")}


def log_ngay(tep, mau):
    """Dem so pid khac nhau / ngay cho moi mau regex trong tep log 'dd/mm HH:MM ...'."""
    ra = {DDMM(d): {k: set() for k in mau} for d in NGAYS}
    for l in dong(tep):
        m = re.match(r"\[?(\d\d)/(\d\d) \d\d:\d\d\]? (.*)", l)
        if not m: continue
        k_ngay = m.group(1) + m.group(2)
        if k_ngay not in ra: continue
        pid = (re.findall(r"#(\d+)", m.group(3)) or [m.group(3)[:40]])[0]
        for k, rx in mau.items():
            if re.search(rx, m.group(3)): ra[k_ngay][k].add(pid)
    return {d: {k: len(v) for k, v in x.items()} for d, x in ra.items()}


def doi_kenh_ngay():
    ra = {}
    for d in NGAYS:
        x = jl(os.path.join(DA, "data", "doi_kenh_tu_dong", f"{DDMM(d)}.json"), None)
        ra[DDMM(d)] = None if x is None else {"thu": len(x), "xong": sum(1 for v in x.values() if isinstance(v, dict) and v.get("xong"))}
    return ra


def dang_bu_ngay():
    ra = {}
    for l in dong(os.path.join(DA, "data", "dang_bu", "log.txt")):
        m = re.match(r"\[(\d\d)/(\d\d) [\d:]+\] Hôm nay đã bù thành công (\d+)/(\d+)", l)
        if m: ra[m.group(1) + m.group(2)] = {"ok": int(m.group(3)), "tong": int(m.group(4))}
    return {DDMM(d): ra.get(DDMM(d)) for d in NGAYS}


def ho_so_ngay():
    ra = {}
    for d in NGAYS:
        f = os.path.join(DA, "data", f"doi_ho_so_{DDMM(d)}.ket_qua.jsonl")
        xs = []
        for l in dong(f):
            try: xs.append(json.loads(l))
            except ValueError: pass
        ra[DDMM(d)] = {"ok": sum(1 for x in xs if x.get("ok")), "tong": len(xs)} if xs else None
    return ra


def quet_do_ngay(bat):
    ra = {}
    for d in NGAYS:
        q = os.path.join(DA, "data", "sheet_tt_us", f"quet_{DDMM(d)}.jsonl")
        n_q = sum(1 for l in dong(q) if '"fl"' in l and '"fl": null' not in l)
        lx = os.path.join(DA, "data", "luot_xem", f"{DDMM(d)}.jsonl")
        n_lx = sum(1 for l in dong(lx) if '"ok": true' in l)
        diem = os.path.join(DA, "data", "luot_xem", f"diem_{DDMM(d)}.json")
        ra[DDMM(d)] = {"quet_fl": n_q, "do_view": n_lx,
                       "do_xong_luc": time.strftime("%H:%M", time.localtime(os.path.getmtime(diem))) if os.path.exists(diem) else None}
    return ra


def hen_bat_qua_han(c):
    bat_ngay = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")}
    ra = []
    for e in jl(os.path.join(DA, "data", "hen_bat_lich.json"), []) or []:
        if e.get("xong"): continue
        try: tu = dt.datetime.fromisoformat(e.get("bat_tu"))
        except (TypeError, ValueError): continue
        if tu < dt.datetime.now() - dt.timedelta(hours=3):
            ra += [p for p in e.get("pids") or [] if p not in bat_ngay and p not in (e.get("can_xem") or {})]
    return sorted(set(ra))


def thi_nghiem():
    """(so nick dang bi thi nghiem CON CHAY giu ngoai luat tang bai/doi kenh, {tep: ...} thi nghiem QUA HAN >= 2 ngay chua chot).
    19/12: truoc day nick o thi nghiem da chot van bi giu mai (M1 152 nick) → tang_bai.tn_dang_chay chi giu thi nghiem con chay."""
    try:
        from tang_bai import tn_dang_chay
        giu = len(tn_dang_chay())
    except Exception: giu = None
    # 22/12: doc chung so_thi_nghiem (truoc bo sot so_50_50.json va tep khong doc duoc nhom)
    import so_thi_nghiem as stn
    ds, hong = stn.doc()
    qua_han = {t["ma"]: {"trang_thai": t["trang_thai"], "so_ket_qua": t["ngay_so"]} for t in stn.qua_han(ds, 2)}
    qua_han |= {f: {"trang_thai": "khong doc duoc nhom", "so_ket_qua": ""} for f in hong}
    return giu, qua_han


def main():
    c = db_app.ket_noi()
    try:
        nuoi = c.execute("select id from folders where name='Acc đang nuôi'").fetchone()[0]
    except TypeError: nuoi = None
    bat = [p for p, f in c.execute("select s.profile_id, p.folder_id from profile_schedules s join profiles p on p.id=s.profile_id "
                                   "where s.enabled=1 and p.deleted_at is null") if nuoi is None or f == nuoi]
    kq = {"luc": dt.datetime.now().isoformat(timespec="minutes"), "nick_bat": len(bat)}
    kq["dang_bai"] = dang_bai(c, bat)
    kq["ket_im_lang"] = ket_im_lang(c, bat)
    cho = hang_cho(c)
    kq["hang_cho"] = {"0": sum(1 for p in bat if cho.get(p, 0) == 0), "1-2": sum(1 for p in bat if 1 <= cho.get(p, 0) <= 2),
                      "3-9": sum(1 for p in bat if 3 <= cho.get(p, 0) <= 9), ">=10": sum(1 for p in bat if cho.get(p, 0) >= 10)}
    kq["tang_bai"] = log_ngay(os.path.join(DA, "data", "dieu_tiet", "tang_bai_log.txt"),
                              {"them": r"THÊM", "ket_khung_gio": r"không tìm được khung giờ", "hoan": r"hoãn", "loi": r"LỖI"})
    kq["dieu_tiet"] = log_ngay(os.path.join(DA, "data", "dieu_tiet", "log.txt"), {"giam": r"GIẢM", "tra_lai": r"TRẢ LẠI", "loi": r"LỖI"})
    tt = jl(os.path.join(DA, "data", "dieu_tiet", "trang_thai.json"), {}) or {}
    tuoi = []
    for v in tt.values():
        try: tuoi.append((dt.datetime.now() - dt.datetime.fromisoformat(str(v.get("giam_luc"))[:16])).days)
        except ValueError: pass
    kq["dieu_tiet_dang_giam"] = {"so_nick": len(tt), "qua_14_ngay": sum(1 for t in tuoi if t > 14)}
    kq["doi_kenh_tu_dong"] = doi_kenh_ngay()
    kq["dang_bu"] = dang_bu_ngay()
    kq["ho_so"] = ho_so_ngay()
    kq["quet_do"] = quet_do_ngay(bat)
    kq["hen_bat_qua_han"] = hen_bat_qua_han(c)
    kq["nick_giu_thi_nghiem"], kq["thi_nghiem_qua_han"] = thi_nghiem()
    kq["soi_0view"] = log_ngay(os.path.join(DA, "data", "0view", "log.txt"), {"tam_dung": r"T[AẠ]M D[UỪ]NG", "hoan": r"hoãn", "bat_lai": r"BẬT LẠI|bật lại"})

    # ---- canh bao: luat co viec ma khong lam / loi lon
    canh = []
    hn = DDMM(HOM); hq = DDMM(HOM - dt.timedelta(days=1))
    for d in (hq, hn):
        t = kq["tang_bai"].get(d) or {}
        if t.get("ket_khung_gio", 0) > max(3, t.get("them", 0)):
            canh.append(f"Tăng bài {d[:2]}/{d[2:]}: {t['ket_khung_gio']} nick kẹt khung giờ, chỉ thêm được {t.get('them', 0)}")
    dk = [v for v in kq["doi_kenh_tu_dong"].values() if v]
    dung = os.path.exists(os.path.join(DA, "data", "doi_kenh_tu_dong", "TAM_DUNG.txt"))   # 28/12: nguoi dung cho tam dung → khong bao "luat khong chay"
    if not dung and len(dk) >= 3 and sum(v["xong"] for v in dk[-3:]) < 3:
        canh.append(f"Đổi kênh tự động 3 ngày gần nhất chỉ đổi {sum(v['xong'] for v in dk[-3:])} nick")
    if not dung and not dk: canh.append("Đổi kênh tự động: 7 ngày không có tệp kết quả nào (luật không chạy)")
    # 21/12: 20/12 thu 128 nick, doi 0 vi het kenh — khong canh bao vi chua du 3 ngay tep → bao ngay khi 1 ngay thu >= 5 ma doi 0
    if not dung and dk and dk[-1]["thu"] >= 5 and dk[-1]["xong"] == 0:
        try:
            import kho_kenh; n_kho = kho_kenh.dem(kho_kenh.kho())[0]
        except Exception: n_kho = "?"
        lt = jl(os.path.join(DA, "data", "gan_kenh", "lan_tim.json"), {}) or {}
        canh.append(f"Đổi kênh: thử {dk[-1]['thu']} nick mà đổi 0 — kho kênh còn {n_kho}; lượt tìm kênh đêm cuối xong lúc "
                    f"{lt.get('xong', 'KHÔNG XONG')} (luc bắt đầu {lt.get('luc', '?')}) → sửa kho/tìm kênh, không chờ")
    db = kq["dang_bai"].get(hq) or {}
    if db.get("pt_loi") and db["pt_loi"] > 10: canh.append(f"Lỗi đăng hôm qua {db['pt_loi']}% ({db['loi']})")
    if len(kq["ket_im_lang"]) > max(5, 0.03 * len(bat)):
        lydo = collections.Counter(x["ly_do"] for x in kq["ket_im_lang"])
        canh.append(f"{len(kq['ket_im_lang'])} nick bật lịch mà 48h không có bài OK ({dict(lydo)})")
    if kq["hang_cho"]["0"]: canh.append(f"{kq['hang_cho']['0']} nick bật lịch nhưng HẾT video chờ")
    if kq["hen_bat_qua_han"]: canh.append(f"{len(kq['hen_bat_qua_han'])} nick quá hạn hẹn bật lịch mà vẫn tắt: {kq['hen_bat_qua_han'][:10]}")
    if kq["thi_nghiem_qua_han"]:
        canh.append(f"Thí nghiệm quá hạn ≥2 ngày chưa chốt hoặc không đọc được nhóm: {list(kq['thi_nghiem_qua_han'])}")
    if kq["dieu_tiet_dang_giam"]["qua_14_ngay"]:
        canh.append(f"{kq['dieu_tiet_dang_giam']['qua_14_ngay']} nick bị giảm 1 bài/ngày quá 14 ngày chưa được trả")
    qd = kq["quet_do"].get(hn) or {}
    if qd.get("do_xong_luc") and qd["do_xong_luc"] > "09:30": canh.append(f"Đo view hôm nay xong muộn {qd['do_xong_luc']}")
    kq["canh_bao"] = canh
    json.dump(kq, open(os.path.join(OUT, f"{hn}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"SOÁT LUẬT TỰ ĐỘNG {kq['luc']} — {len(bat)} nick bật lịch")
    print("Ngày  | bài OK/tổng (lỗi%) | nick có bài | tăng bài thêm/kẹt | điều tiết giảm/trả | đổi kênh xong/thử | bù | hồ sơ | quét fl/đo view (xong lúc)")
    for d in NGAYS:
        k = DDMM(d); a = kq["dang_bai"][k]; tb = kq["tang_bai"][k]; dtt = kq["dieu_tiet"][k]; dk = kq["doi_kenh_tu_dong"][k]
        bu = kq["dang_bu"][k]; hs = kq["ho_so"][k]; qd = kq["quet_do"][k]
        print(f"{d:%d/%m} | {a['ok']}/{a['tong']} ({a['pt_loi']}%) | {a['nick_co_bai']} | {tb['them']}/{tb['ket_khung_gio']} | {dtt['giam']}/{dtt['tra_lai']} | "
              f"{(str(dk['xong']) + '/' + str(dk['thu'])) if dk else '—'} | {(str(bu['ok']) + '/' + str(bu['tong'])) if bu else '—'} | "
              f"{(str(hs['ok']) + '/' + str(hs['tong'])) if hs else '—'} | {qd['quet_fl']}/{qd['do_view']} ({qd['do_xong_luc'] or '—'})")
    print("Lỗi đăng theo loại (hôm qua):", (kq["dang_bai"].get(hq) or {}).get("loi"))
    print("Hàng chờ video:", kq["hang_cho"], "| đang bị giảm bài:", kq["dieu_tiet_dang_giam"])
    print("Kẹt im lặng 48h:", collections.Counter(x["ly_do"] for x in kq["ket_im_lang"]).most_common(), [x["pid"] for x in kq["ket_im_lang"]][:25])
    print("CẢNH BÁO:" if canh else "Không có cảnh báo.")
    for x in canh: print("  ⚠", x)


if __name__ == "__main__":
    main()
