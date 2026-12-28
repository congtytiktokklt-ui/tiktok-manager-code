# -*- coding: utf-8 -*-
"""SUC KHOE NICK — CHUYEN GIA SUC KHOE NICK (08/12/2026, nguoi dung: "chuyen gia danh gia suc khoe nick de biet nick nao
ngam bao lau, nen lam gi voi nick do; tra cuu nghien cuu rieng hang ngay").

Gom MOI tin hieu da co (DB app, luot xem 07:00, quet follower, trang thai nick_chet / soi_0view / dieu_tiet / quet_shadow /
hen_bat_lich, nick_bao_ve) thanh 1 the cho TUNG nick: giai doan, tinh trang, NGAM TU NGAY NAO + bao nhieu ngay, buoc tiep theo,
AI LO buoc do (script nao da tu lam / chuyen gia de xuat / nguoi dung quyet). Nguong nam o data/suc_khoe_nick/luat.json
(chuyen gia AI sua hang ngay theo nghien cuu, moi dong co "nguon" + muc tin ✅/🔶).

    py -X utf8 scripts/suc_khoe_nick.py               # CHAM (CHI DOC) → data/suc_khoe_nick/<ddmm>.json + bao_cao_<ddmm>.md + lich_su.jsonl
    py -X utf8 scripts/suc_khoe_nick.py --in          # them: in bao cao ra man hinh
    py -X utf8 scripts/suc_khoe_nick.py nick 177      # in the 1 nick (giai thich vi sao)
    py -X utf8 scripts/suc_khoe_nick.py hoi-suc       # 08/12: khoa hoi suc dien thoai — nick nam vien + ung vien nen vao vien
        # (doc app C:/code/phone_tiktok; may khong co dien thoai thi bo qua). Ghi them data/suc_khoe_nick/ung_vien_dien_thoai.json
    py -X utf8 -u scripts/suc_khoe_nick.py do-lai [--toi 40]
        # CHI DOC TikTok (check_post qua API app, KHONG mo trinh duyet): do lai view/co cua nick DANG NGAM toi moc "do lai"
        # → data/suc_khoe_nick/do_lai_<ddmm>.jsonl. Gap 407 / Proxy die → DUNG ngay (luat vang 2). Khong ghi gi vao app.

KHONG ghi vao app, KHONG bat/tat lich, KHONG chuyen folder. Hanh dong that van do script chuyen trach (nick_chet, soi_0view,
dieu_tiet_bai, doi_kenh_tu_dong, hen_bat_lich) hoac nguoi dung duyet qua cho_duyet.py.
"""
import sys, os, re, json, glob, time, statistics as st, datetime as dt, collections

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app, soi_studio as ss

OUT = os.path.join(DA, "data", "suc_khoe_nick"); os.makedirs(OUT, exist_ok=True)
TEP_LUAT = os.path.join(OUT, "luat.json")
BAY_GIO = time.time()

def ten_nick(acc) -> str:
    """12/12: ten @ gon. tiktok_account co the la JSON day du cua TikTok (web/bao cao tung in ca khoi JSON),
    app dien thoai luu kem '@' (hien '@@ten'). Tra ve ten khong co '@'."""
    s = str(acc or "").strip()
    if s.startswith("{"):
        try:
            d = json.loads(s); u = d.get("user", d)
            s = u.get("uniqueId") or u.get("unique_id") or u.get("nickName") or ""
        except ValueError:
            m = re.search(r'"uniqueId"\s*:\s*"([^"]+)"', s); s = m.group(1) if m else ""
    return s.lstrip("@")

DDMM = dt.datetime.now().strftime("%d%m")
NGAY = 86400

LUAT_MAC_DINH = {
    "ghi_chu": "Nguong cua chuyen gia suc khoe nick. Sua o day (khong sua code). Moi muc: gia tri + nguon + tin (✅ da chung minh tren may / 🔶 gia thuyet: cong dong, chua A/B). Doi muc nao → ghi 1 dong vao 'nhat_ky'.",
    "cho_bat_ngay": {"v": 2, "tin": "✅", "nguon": "nguoi dung 05/12: nick moi gan kenh cho 2 ngay moi bat"},
    "soft_start_ngay": {"v": 7, "tin": "🔶", "nguon": "dieu_tiet_bai 04/12: 1 bai/ngay tuan dau (cong dong)"},
    "jail_nghi_ngay": {"v": 3, "tin": "🔶", "nguon": "soi_0view 04/12: 0-view jail nghi 2-3 ngay (cong dong 2026)"},
    "bop_toi_thieu_ngay": {"v": 7, "tin": "🔶", "nguon": "dieu_tiet_bai: giam >=7 ngay, >=3 video sach thi tra 2 bai"},
    "ngam_do_lai_ngay": {"v": 7, "tin": "🔶", "nguon": "gia thuyet 08/12: shadowban thuong 7-14 ngay, ngam 7 ngay roi do lai"},
    "ngam_thu_lai_ngay": {"v": 14, "tin": "🔶", "nguon": "gia thuyet 08/12: >=14 ngay ma do lai het co → thu 1 bai/ngay kenh moi"},
    "ngam_bo_ngay": {"v": 30, "tin": "🔶", "nguon": "gia thuyet 08/12: >=30 ngay van co/0 view → het hy vong, de xuat loai khoi nuoi"},
    "do_lai_cach_ngay": {"v": 7, "tin": "🔶", "nguon": "khong do lai nick ngam qua 1 lan/7 ngay (it dong vao nick)"},
    "cham_tuoi_kenh_ngay": {"v": 7, "tin": "✅", "nguon": "luat thuong truc 08/12: 7 ngay khong ra view → doi_kenh_tu_dong"},
    "cham_view_tv": {"v": 150, "tin": "✅", "nguon": "doi_kenh_tu_dong 08/12"},
    "sao_fl_ngay": {"v": 10, "tin": "🔶", "nguon": "nhom ngoi sao 08/12 (+fl/nick/ngay cao)"},
    "sap_dat_fl": {"v": 500, "tin": "🔶", "nguon": "muc tieu 1k fl (gio hang)"},
    "thanh_pham_fl": {"v": 1000, "tin": "✅", "nguon": "muc tieu cong ty 01/12: ~1k fl = gio hang"},
    "hoi_suc_toi_thieu_ngay": {"v": 7, "tin": "🔶", "nguon": "gia thuyet 08/12: nam vien dien thoai >=7 ngay (luot xem nhu nguoi that) roi moi do lai"},
    "hoi_suc_bo_ngay": {"v": 30, "tin": "🔶", "nguon": "gia thuyet 08/12: hoi suc >=30 ngay van co → nhuong giuong cho nick khac"},
    "hoi_suc_bo_nuoi_ngay": {"v": 2, "tin": "🔶", "nguon": "08/12: nick nam vien ma >2 ngay khong duoc nuoi → bac si dien thoai kiem may"},
    "ung_vien_tu_ngay": {"v": 3, "tin": "🔶", "nguon": "08/12: nick ngam/chet >=3 ngay (khong phai jail ngan) moi xep hang vao vien"},
    "nhat_ky": []
}

# Tinh trang → (thu tu hien, nhom den, nhan)
NHAN = {
    "thanh_pham": (1, "🟢", "Thành phẩm ≥1k fl"), "sap_dat": (2, "🟢", "Sắp đạt"), "sao": (3, "🟢", "Ngôi sao (tăng nhanh)"),
    "khoe": (4, "🟢", "Khoẻ"), "cho_bat": (5, "⚪", "Nick mới chờ bật"), "soft_start": (6, "⚪", "Tuần đầu"),
    "chua_do": (7, "⚪", "Chưa đủ số đo"), "cham": (8, "🟡", "Chậm (view thấp)"), "bop": (9, "🟡", "Bị bóp — giảm 1 bài/ngày"),
    "jail": (10, "🟠", "0-view jail — đang ngâm ngắn"), "ngam": (11, "🔴", "Đang ngâm (shadowban/tắt lịch)"),
    "chet": (12, "🔴", "Nick chết — đang ngâm"), "tat_khong_ro": (13, "❓", "Tắt lịch không rõ lý do"),
    "chua_dang": (14, "⚪", "Bật lịch nhưng chưa đăng được bài nào"),
    # 08/12: tach khoi "tat_khong_ro" — nick tat lich vi chua setup xong / nguoi dung chot ngung nuoi (khong phai nick benh)
    "chua_setup": (15, "⚪", "Nick mới chưa setup (chưa đăng bài nào)"),
    "ngung": (16, "⚫", "Ngừng nuôi (người dùng chốt)"),
    # 08/12: nick dang nam vien o dien thoai that (app C:\code\phone_tiktok) — nuoi luot xem theo ngach, khong dang
    "hoi_suc": (11.5, "🏥", "Đang hồi sức ở điện thoại"),
}


def jl(f, mac=None):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return mac


def luat():
    l = jl(TEP_LUAT)
    if not l:
        json.dump(LUAT_MAC_DINH, open(TEP_LUAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1); l = LUAT_MAC_DINH
    return {k: (v["v"] if isinstance(v, dict) and "v" in v else v) for k, v in {**LUAT_MAC_DINH, **l}.items()}


def ts(s):
    """chuoi ngay/gio (ISO, 'Z', 'yyyy-mm-dd', 'yyyy-mm-dd HH:MM') → epoch; loi → None"""
    if not s: return None
    try:
        d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.astimezone()).timestamp()
    except ValueError: return None


def ngay(t): return dt.datetime.fromtimestamp(t).strftime("%d/%m") if t else "?"


def tep_quet():
    """[(epoch ngay, file)] quet follower, cu → moi (ten quet_DDMM.jsonl, nam suy tu mtime)."""
    ra = []
    for f in glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_[0-9]*.jsonl")):
        m = re.search(r"quet_(\d\d)(\d\d)\.jsonl$", f)
        if not m: continue
        y = dt.datetime.fromtimestamp(os.path.getmtime(f)).year
        try: d = dt.datetime(y, int(m.group(2)), int(m.group(1)))
        except ValueError: continue
        if d.timestamp() > BAY_GIO + NGAY: d = d.replace(year=y - 1)
        ra.append((d.timestamp(), f))
    return sorted(ra)


def doc_fl(f):
    fl = {}
    for d in open(f, encoding="utf-8"):
        try: x = json.loads(d)
        except ValueError: continue
        if x.get("fl") is not None and x.get("st", 200) == 200: fl[x["pid"]] = x["fl"]
    return fl


def luot_xem_moi():
    teps = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
    ra = {}
    for f in teps[-3:]:   # 3 file gan nhat, file moi ghi de → nick khong do hom nay van co so cu (ghi ngay do)
        for d in open(f, encoding="utf-8"):
            try: x = json.loads(d)
            except ValueError: continue
            if x.get("ok"): ra[x["pid"]] = (x.get("video") or [], os.path.getmtime(f))
    for f in sorted(glob.glob(os.path.join(OUT, "do_lai_*.jsonl")), key=os.path.getmtime)[-3:]:   # do lai nick ngam
        for d in open(f, encoding="utf-8"):
            try: x = json.loads(d)
            except ValueError: continue
            if x.get("ok") and (x["pid"] not in ra or ra[x["pid"]][1] < x.get("luc", 0)): ra[x["pid"]] = (x.get("video") or [], x.get("luc", 0))
    return ra


def ngay_ngam_shadow():
    """pid → epoch lan dau thay trong quet_shadow/ket_qua_*.json (moc bat dau ngam)."""
    ra = {}
    for f in sorted(glob.glob(os.path.join(DA, "data", "quet_shadow", "ket_qua_*.json"))):
        k = jl(f, {}) or {}; t = ts(k.get("luc")) or os.path.getmtime(f)
        for d in k.get("shadow", []): ra.setdefault(d["pid"], (t, d.get("ly_do", "")))
    return ra


def thu_muc_dien_thoai():
    """08/12: app dien thoai (khoa hoi suc) — chi co o may cam dien thoai (M2). Khong co → None (M1 bo qua).
    17/12 nguoi dung bo dien thoai: data/may.json "bo_dien_thoai": true → coi nhu khong co (nick tra ve may tinh)."""
    if (jl(os.path.join(DA, "data", "may.json"), {}) or {}).get("bo_dien_thoai"): return None
    for d in (os.environ.get("DIEN_THOAI_DIR"), r"C:\code\phone_tiktok", os.path.join(os.path.dirname(DA), "phone_tiktok")):
        if d and os.path.exists(os.path.join(d, "data", "du_lieu.json")): return d
    return None


def khoa_hoi_suc():
    """→ (giuong {pid: {...}}, so giuong trong, tong giuong, nick tren may chua noi pid). CHI DOC file app dien thoai."""
    d = thu_muc_dien_thoai()
    if not d: return {}, 0, 0, []
    du = jl(os.path.join(d, "data", "du_lieu.json"), {}) or {}
    may = du.get("may") or {}
    su_kien = collections.defaultdict(list)   # pid → su kien 14 ngay
    tu = (dt.datetime.now() - dt.timedelta(days=14)).strftime("%Y-%m-%d %H:%M:%S")
    try:
        for dong in open(os.path.join(d, "data", "nhat_ky_may.jsonl"), encoding="utf-8"):
            try: m = json.loads(dong)
            except ValueError: continue
            if m.get("pid_pc") and m.get("luc", "") >= tu: su_kien[int(m["pid_pc"])].append(m)
    except OSError: pass
    giuong, trong, chua_noi = {}, 0, []
    for sr, m in may.items():
        a = m.get("acc") or {}
        if not a.get("nick"): trong += 1; continue
        if not a.get("pid_pc"): chua_noi.append(f"{m.get('ten', sr)} @{ten_nick(a['nick'])}"); continue
        p = int(a["pid_pc"]); vao = ts(a.get("ngay_vao"))
        sk = [s for s in su_kien.get(p, []) if s.get("luc", "") >= (a.get("ngay_vao") or "")]
        nuoi = [s for s in sk if s.get("loai") == "nuoi"]
        n7 = [s for s in nuoi if (ts(s["luc"]) or 0) >= BAY_GIO - 7 * NGAY]
        la = [s for s in sk if s.get("loai") in ("man_la", "bi_dang_xuat", "vi_pham", "bo_luot")]
        giuong[p] = {"may": m.get("ten", sr), "so": m.get("so"), "serial": sr, "nick": ten_nick(a["nick"]), "che_do": a.get("che_do", ""),
                     "ngay_vao": ngay(vao), "vao_ts": vao, "so_ngay_vien": round((BAY_GIO - vao) / NGAY, 1) if vao else None,
                     "nuoi_7": {"luot": len(n7), "phut": round(sum(s.get("giay", 0) for s in n7) / 60, 1),
                                "video": sum(s.get("so_video", 0) for s in n7), "tim": sum(s.get("so_tim", 0) for s in n7)},
                     "nuoi_cuoi": nuoi[-1]["luc"][:16] if nuoi else "",
                     "ngay_nuoi_cuoi": round((BAY_GIO - (ts(nuoi[-1]["luc"]) or 0)) / NGAY, 1) if nuoi else None,
                     "su_co": [f"{s['luc'][5:16]} {s['loai']}: {s.get('ly_do') or s.get('man') or ''}".strip(": ") for s in la[-5:]],
                     "proxy": ((m.get("proxy") or {}).get("loai") or "").upper(), "ip_nuoc": (m.get("ip_cuoi") or {}).get("nuoc", "")}
    return giuong, trong, len(may), chua_noi


def cham(L=None, chi_buff=False):
    """chi_buff=True (28/12): CHI nick folder buff, cho o ghi chu (ghi_chu_tu_dong.py) — khong bao gio ghi vao <ddmm>.json/so chung."""
    L = L or luat()
    if chi_buff:
        import nick_buff
        buff = nick_buff.ds()
    giuong = khoa_hoi_suc()[0]
    c = db_app.ket_noi()
    ban, beta = ss.acc_da_ban(c), ss.acc_beta(c)
    fo = dict(c.execute("select id, name from folders"))
    prof = {p: (f, acc, tao) for p, f, acc, tao in c.execute(
        "select id, folder_id, tiktok_account, created_at from profiles where deleted_at is null")}
    lich = {p: (e, len(json.loads(t or "[]"))) for p, e, t in c.execute("select profile_id, enabled, time_slots from profile_schedules")}
    dau, cuoi, n_ok = {}, {}, collections.Counter()
    for p, a, b, n in c.execute("select profile_id, min(posted_at), max(posted_at), count(*) from post_history where result='success' group by profile_id"):
        dau[p], cuoi[p], n_ok[p] = ts(a), ts(b), n
    gan = {}
    for e in (jl(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}).get("phan_cong", []):
        if e.get("profile_id") is not None and e.get("ngay_gan"):
            t = ts(e["ngay_gan"])
            if t and t >= gan.get(int(e["profile_id"]), (0,))[0]: gan[int(e["profile_id"])] = (t, e.get("chu_de", ""), e.get("kenh", ""))
    qs = tep_quet()
    fl_nay = doc_fl(qs[-1][1]) if qs else {}
    fl_7 = {}
    if qs:
        cu = [q for q in qs if q[0] <= qs[-1][0] - 6.5 * NGAY] or qs[:1]
        fl_7 = doc_fl(cu[-1][1]); so_ngay_fl = max(1, round((qs[-1][0] - cu[-1][0]) / NGAY))
    lx = luot_xem_moi()
    chet = jl(os.path.join(DA, "data", "nick_chet", "trang_thai.json"), {}) or {}
    jail = jl(os.path.join(DA, "data", "0view", "trang_thai.json"), {}) or {}
    dtiet = jl(os.path.join(DA, "data", "dieu_tiet", "trang_thai.json"), {}) or {}
    shadow = ngay_ngam_shadow()
    bv = (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})
    hen = {}
    for h in jl(os.path.join(DA, "data", "hen_bat_lich.json"), []) or []:
        if h.get("xong"): continue
        for p in h.get("pids", []):
            if p not in (h.get("da_bat") or []): hen[p] = h
    tay = jl(os.path.join(OUT, "ly_do_tay.json"), {}) or {}   # chuyen gia tra tay: {pid: {loai: ngam|chet|giu_tat, ly_do, tu_ngay, nguon}}
    do_lai = {}   # pid → epoch lan do lai gan nhat
    for f in glob.glob(os.path.join(OUT, "do_lai_*.jsonl")):
        for d in open(f, encoding="utf-8"):
            try: x = json.loads(d); do_lai[x["pid"]] = max(do_lai.get(x["pid"], 0), x.get("luc", 0))
            except (ValueError, KeyError): pass

    the = []
    for p, (f, acc, tao) in sorted(prof.items()):
        ten_f = fo.get(f, "")
        if chi_buff:
            if p in ban or p not in buff or not acc: continue
        elif p in ban or p in beta or not acc: continue
        elif ten_f not in ("Acc đang nuôi", "Acc tắt lịch") and p not in giuong: continue   # nick nam vien: cham du o folder nao
        bat, so_slot = lich.get(p, (0, 0))
        g = gan.get(p, (None, "", ""))
        vids, luc_do = lx.get(p, ([], None))
        vg = [a for a in vids if not a.get("isPrivate") and not a.get("isDelete") and (a.get("createTime") or 0) >= (g[0] or 0)
              and BAY_GIO - (a.get("createTime") or 0) >= NGAY and a.get("play") is not None]
        vg.sort(key=lambda a: -(a.get("createTime") or 0))
        v6 = [a["play"] for a in vg[:6]]
        co = sum(1 for a in vg[:6] if a.get("shadow") == "yes" or a.get("penaltyFlag") or a.get("riskWarn"))
        x = {"pid": p, "folder": ten_f, "bat": bool(bat), "slot": so_slot, "chu_de": g[1], "kenh": g[2],
             "gan_kenh": ngay(g[0]), "tuoi_kenh": round((BAY_GIO - g[0]) / NGAY, 1) if g[0] else None,
             "bai_dau": ngay(dau.get(p)), "bai_cuoi": ngay(cuoi.get(p)), "so_bai": n_ok[p],
             "fl": fl_nay.get(p), "fl_ngay": round((fl_nay[p] - fl_7[p]) / so_ngay_fl, 1) if p in fl_nay and p in fl_7 else None,
             "view_tv": st.median(v6) if v6 else None, "view_max": max(v6) if v6 else None, "co": f"{co}/{len(v6)}" if v6 else "",
             "do_view": ngay(luc_do), "bao_ve": str(p) in bv}
        # --- tinh trang + moc ngam
        tt, tu, ly = None, None, ""
        if str(p) in chet and chet[str(p)].get("loai") == "ngung":   # tat_lich_ds.py --ngung: nguoi dung bo, khong phai nick chet
            tt, tu, ly = "ngung", ts(chet[str(p)].get("tat_luc")), chet[str(p)].get("ly_do", "người dùng chốt ngừng")
        elif str(p) in chet:
            tt, tu, ly = "chet", ts(chet[str(p)].get("tat_luc")), "nick chết (nick_chet)"
        elif str(p) in jail:
            j = jail[str(p)]; tt, tu, ly = "jail", j.get("dung_luc"), f"{j.get('ly_do','')}; mở lại {ngay(j.get('mo_lai_luc'))}"
        elif not bat:
            if p in hen and (ts(hen[p].get("bat_tu")) or 0) >= BAY_GIO - NGAY:
                tt, tu, ly = "cho_bat", g[0], f"hẹn bật {ngay(ts(hen[p].get('bat_tu')))}"
            elif p in shadow or ten_f == "Acc tắt lịch":
                tt = "ngam"; tu = shadow.get(p, (None,))[0] or cuoi.get(p); ly = shadow.get(p, (0, "tắt lịch"))[1]
            elif g[0] and BAY_GIO - g[0] < (L["cho_bat_ngay"] + 1) * NGAY and not n_ok[p]:
                tt, tu, ly = "cho_bat", g[0], "mới gắn kênh, chưa bật"
            elif str(p) in tay:
                t2 = tay[str(p)]; tt = t2.get("loai") if t2.get("loai") in ("ngam", "chet") else "ngam"
                tu, ly = ts(t2.get("tu_ngay")) or cuoi.get(p), f"{t2.get('ly_do', '')} (tra tay)"
            elif not n_ok[p]:   # 08/12: chua tung dang bai = nick chua setup xong (dang nhap/ho so/kenh), khong phai nick benh
                tt, tu = "chua_setup", g[0]
                ly = "lịch tắt, chưa từng đăng bài" + ("" if g[0] else ", chưa gắn kênh")
            else:
                tt, tu = "tat_khong_ro", cuoi.get(p) or g[0]
                ly = "lịch tắt, không file nào ghi lý do" + ("" if n_ok[p] else "; chưa từng đăng bài")
        elif str(p) in dtiet and "soft-start" not in (dtiet[str(p)].get("ly_do") or ""):   # soft-start nick moi KHONG phai bop
            d = dtiet[str(p)]; tt, tu, ly = "bop", d.get("giam_luc"), d.get("ly_do", "")
        elif not n_ok[p] and g[0] and BAY_GIO - g[0] < (L["cho_bat_ngay"] + 1.5) * NGAY:
            tt, tu, ly = "soft_start", g[0], "vừa bật, chờ bài đầu"
        elif not n_ok[p]:
            tt, tu, ly = "chua_dang", g[0], "bật > 1 ngày mà chưa có bài thành công"
        elif x["fl"] is not None and x["fl"] >= L["thanh_pham_fl"]:
            tt = "thanh_pham"
        elif x["fl"] is not None and x["fl"] >= L["sap_dat_fl"] and (x["fl_ngay"] or 0) > 0:
            tt = "sap_dat"
        elif (x["fl_ngay"] or 0) >= L["sao_fl_ngay"]:
            tt = "sao"
        elif x["tuoi_kenh"] is not None and x["tuoi_kenh"] < L["soft_start_ngay"]:
            tt, tu = "soft_start", g[0]
        elif not v6:
            tt = "chua_do"
        elif x["view_tv"] < L["cham_view_tv"] and (x["tuoi_kenh"] or 99) >= L["cham_tuoi_kenh_ngay"] and (x["fl_ngay"] or 0) < 1:
            tt = "cham"
        else:
            tt = "khoe"
        x["nick"] = ten_nick(acc)
        if p in giuong:   # 08/12: dang nam vien o dien thoai — tinh trang PC giu o "tt_pc", moc tinh tu ngay vao vien
            gv = giuong[p]; x["dien_thoai"] = gv; x["tt_pc"] = tt
            tt, tu = "hoi_suc", gv.get("vao_ts") or tu
            ly = f"{gv['may']} · trước khi vào: {NHAN[x['tt_pc']][2]}" + (f" ({ly[:40]})" if ly else "")
        x.update(tinh_trang=tt, nhan=NHAN[tt][2], den=NHAN[tt][1], ly_do=ly, ngam_tu=ngay(tu),
                 so_ngay=round((BAY_GIO - tu) / NGAY, 1) if tu else None, do_lai_luc=ngay(do_lai.get(p)))
        x["buoc"], x["ai_lo"] = buoc_tiep(x, L, do_lai.get(p))
        the.append(x)
    return the


def buoc_tiep(x, L, do_lai):
    """→ (buoc tiep theo, ai lo). Chi DE XUAT — khong lam."""
    tt, n = x["tinh_trang"], x["so_ngay"] or 0
    da_do_gan = do_lai and BAY_GIO - do_lai < L["do_lai_cach_ngay"] * NGAY
    if tt == "hoi_suc":
        gv = x["dien_thoai"]; o = gv["may"]
        if x["bat"]: return f"Đang nằm viện ở {o} mà lịch PC vẫn BẬT → 2 nơi cùng dùng nick, tắt lịch PC", "chuyên gia → người dùng duyệt"
        if gv["ngay_nuoi_cuoi"] is None and n >= 1 or (gv["ngay_nuoi_cuoi"] or 0) > L["hoi_suc_bo_nuoi_ngay"]:
            bao_lau = "chưa được nuôi lần nào" if gv["ngay_nuoi_cuoi"] is None else "%g ngày chưa nuôi" % gv["ngay_nuoi_cuoi"]
            return f"{o}: {bao_lau} → kiểm máy, cho nuôi", "bác sĩ điện thoại (AI)"
        if n < L["hoi_suc_toi_thieu_ngay"]:
            return f"Nuôi lướt xem theo ngách ở {o} (ngày {n:.0f}/{L['hoi_suc_toi_thieu_ngay']}), không đăng", "bác sĩ điện thoại (AI)"
        if not da_do_gan: return "Tới mốc ĐO LẠI (suc_khoe_nick.py do-lai): cờ còn không", "chuyên gia sức khoẻ"
        if x["co"] and x["co"].split("/")[0] == "0":
            return f"Đo lại hết cờ → đề xuất RA VIỆN: thử 1 bài/ngày (trên {o} hoặc trả về PC)", "chuyên gia → người dùng duyệt"
        if n >= L["hoi_suc_bo_ngay"]:
            return f"Hồi sức ≥{L['hoi_suc_bo_ngay']} ngày vẫn xấu → đề xuất cho ra viện, nhường giường", "chuyên gia → người dùng duyệt"
        return f"Còn cờ → nuôi tiếp ở {o}, đo lại sau {L['do_lai_cach_ngay']} ngày", "bác sĩ điện thoại (AI)"
    if tt == "thanh_pham": return "Giữ nguyên, không đổi kênh/hồ sơ; xem bán hoặc gắn giỏ", "người dùng"
    if tt == "sap_dat": return "Giữ nguyên mọi thứ (nick bảo vệ), theo dõi tới 1k", "script (nick_bao_ve)"
    if tt == "sao": return "Giữ kênh; đủ 7 ngày sạch → 2–3 bài/ngày", "script (tang_bai / thí nghiệm 3 bài)"
    if tt == "khoe": return "Giữ nguyên", "—"
    if tt == "cho_bat": return f"Chờ bật (hẹn {L['cho_bat_ngay']} ngày sau gắn kênh)", "script (hen_bat_lich)"
    if tt == "soft_start":   # 10/12: so bai lay theo lich that (co nick duoc 2 bai tu dau — mien_soft_start)
        return f"{x['slot'] or 1} bài/ngày tới ngày {L['soft_start_ngay']}, theo dõi bài đầu", "script (dieu_tiet_bai)"
    if tt == "chua_do": return "Chờ lượt đo view buổi sáng", "script (do_luot_xem)"
    if tt == "chua_dang": return "Bật mà chưa đăng được bài nào → xem lỗi đăng", "Phòng Kỹ thuật"
    if tt == "cham": return "Đổi kênh (luật thường trực ≤25/ngày)" if not x["bao_ve"] else "Nick bảo vệ: không đổi kênh, xem lại", "script (doi_kenh_tu_dong)"
    if tt == "bop":
        return ("Còn giảm 1 bài/ngày" if n < L["bop_toi_thieu_ngay"] else "Đủ ngày → trả 2 bài nếu ≥3 video sạch"), "script (dieu_tiet_bai)"
    if tt == "jail": return f"Ngâm ngày {n:.0f}/{L['jail_nghi_ngay']}, tự bật lại", "script (soi_0view)"
    if tt in ("ngam", "chet"):
        if n < L["ngam_do_lai_ngay"]: return f"Để yên (ngâm ngày {n:.0f}/{L['ngam_do_lai_ngay']}), không đăng, không mở", "—"
        if not da_do_gan: return "Tới mốc ĐO LẠI (suc_khoe_nick.py do-lai): cờ còn không", "chuyên gia sức khoẻ"
        if x["co"] and x["co"].split("/")[0] == "0" and n >= L["ngam_thu_lai_ngay"]:
            return "Đo lại hết cờ → đề xuất thử lại 1 bài/ngày, kênh mới", "chuyên gia → người dùng duyệt"
        if n >= L["ngam_bo_ngay"]: return f"Ngâm ≥{L['ngam_bo_ngay']} ngày vẫn xấu → đề xuất loại khỏi nuôi", "chuyên gia → người dùng duyệt"
        return "Đã đo lại, vẫn xấu → ngâm tiếp, đo lại sau 7 ngày", "chuyên gia sức khoẻ"
    if tt == "tat_khong_ro": return "Tra lý do tắt (ai tắt, khi nào) → xếp vào nhóm đúng", "chuyên gia sức khoẻ"
    if tt == "chua_setup":
        return ("Gắn kênh → hẹn bật" if not x["gan_kenh"] or x["gan_kenh"] == "?" else "Có kênh mà chưa bật → xem vì sao"), "quy trình nick mới"
    if tt == "ngung": return "Đã ngừng nuôi, không đăng; bán/xoá/dùng lại do người dùng quyết", "người dùng"
    return "?", "?"


def ung_vien(the, L, toi=20):
    """08/12: nick NEN dua vao khoa hoi suc dien thoai — ngam/chet >= ung_vien_tu_ngay, chua nam vien, lich PC tat.
    Xep: nick nhieu fl truoc (dang cuu nhat), roi ngam lau truoc. Nick bao ve / ngung / acc ban da bi loai tu cham()."""
    ds = [x for x in the if x["tinh_trang"] in ("ngam", "chet") and not x["bat"] and (x["so_ngay"] or 0) >= L["ung_vien_tu_ngay"]]
    ds.sort(key=lambda x: (-(x["fl"] or 0), -(x["so_ngay"] or 0)))
    return [{"pid": x["pid"], "nick": x.get("nick", ""), "fl": x["fl"], "tinh_trang": x["nhan"], "so_ngay": x["so_ngay"],
             "ly_do": x["ly_do"][:60], "chu_de": x["chu_de"], "co": x["co"], "view_tv": x["view_tv"]} for x in ds[:toi]]


def bao_cao_hoi_suc(the, L):
    """Muc "Khoa hoi suc dien thoai" (rong neu may nay khong co app dien thoai)."""
    giuong, trong, tong, chua_noi = khoa_hoi_suc()
    if not tong: return []
    vien = sorted([x for x in the if x["tinh_trang"] == "hoi_suc"], key=lambda x: x["dien_thoai"]["so"] or 0)
    uv = ung_vien(the, L)
    d = ["", f"## 🏥 Khoa hồi sức điện thoại — {len(giuong)}/{tong} giường có nick, {trong} giường trống", ""]
    if chua_noi: d += [f"- ⚠ Nick trên máy chưa nối với profile PC (không theo dõi được sức khoẻ): {', '.join(chua_noi)}", ""]
    if vien:
        d += ["| Máy | Nick | Vào viện | Ngày | Trước khi vào | Nuôi 7 ngày (lượt · phút · tim) | Nuôi gần nhất | View TV · cờ | Bước tiếp |", "|---|---|---|---|---|---|---|---|---|"]
        for x in vien:
            g = x["dien_thoai"]; n7 = g["nuoi_7"]
            d.append(f"| {g['may']} | #{x['pid']} @{g['nick']} | {g['ngay_vao']} | {x['so_ngay']} | {NHAN[x['tt_pc']][2]} | {n7['luot']} · {n7['phut']:g} · {n7['tim']} | "
                     f"{g['nuoi_cuoi'] or 'chưa'} | {'—' if x['view_tv'] is None else '%g · cờ %s' % (x['view_tv'], x['co'])} | {x['buoc']} |")
            if g["su_co"]: d.append(f"|  | ↳ sự cố: {'; '.join(g['su_co'][-3:])} | | | | | | | |")
    else:
        d.append("- Chưa có nick nào nằm viện.")
    d += ["", f"**Ứng viên nên vào viện** (ngâm/chết ≥{L['ung_vien_tu_ngay']} ngày, lịch PC tắt, nhiều fl trước) — {len(uv)} nick"
          + (f", còn {trong} giường trống:" if trong else " (hết giường — phải cho nick khác ra viện trước):"), ""]
    for u in uv[:10]:
        d.append(f"- #{u['pid']} @{u['nick']} · {u['fl'] if u['fl'] is not None else '?'} fl · {u['tinh_trang']} {u['so_ngay']} ngày · {u['ly_do']}")
    if not uv: d.append("- (không có)")
    d.append("- Đưa nick vào viện = đăng nhập nick trên điện thoại (Vào acc mới) — người dùng duyệt qua cho_duyet, không tự làm.")
    return d


def bao_cao(the, L):
    dem = collections.Counter(x["tinh_trang"] for x in the)
    dong = [f"# Sức khoẻ nick — {dt.datetime.now():%d/%m/%Y %H:%M} (máy {(jl(os.path.join(DA, 'data', 'may.json'), {}) or {}).get('ma_may', '?')})", "",
            f"{len(the)} nick (Acc đang nuôi + Acc tắt lịch, bỏ acc bán/BETA). Ngưỡng: data/suc_khoe_nick/luat.json", "",
            "| Tình trạng | Số nick | Ngâm TB (ngày) | Bước tiếp | Ai lo |", "|---|---|---|---|---|"]
    for tt in sorted(dem, key=lambda k: NHAN[k][0]):
        ds = [x for x in the if x["tinh_trang"] == tt]
        ng = [x["so_ngay"] for x in ds if x["so_ngay"] is not None]
        buoc = collections.Counter((x["buoc"], x["ai_lo"]) for x in ds).most_common(1)[0][0]
        dong.append(f"| {NHAN[tt][1]} {NHAN[tt][2]} | {len(ds)} | {round(st.mean(ng), 1) if ng else '—'} | {buoc[0]} | {buoc[1]} |")
    can = [x for x in the if x["ai_lo"].startswith("chuyên gia")]
    dong += ["", f"## Việc của chuyên gia hôm nay ({len(can)} nick)", ""]
    for b, ds in collections.Counter(x["buoc"] for x in can).most_common():
        ids = [x["pid"] for x in can if x["buoc"] == b]
        dong.append(f"- {b}: {ds} nick — {', '.join('#%d' % i for i in ids[:25])}{' …' if len(ids) > 25 else ''}")
    ngam = sorted([x for x in the if x["tinh_trang"] in ("ngam", "chet", "jail", "tat_khong_ro")], key=lambda x: -(x["so_ngay"] or 0))
    dong += ["", "## Nick đang ngâm (lâu nhất trước, 30 dòng)", "", "| Nick | Tình trạng | Ngâm từ | Ngày | Lý do | View trung vị · cờ (ngày đo) | Bước tiếp |", "|---|---|---|---|---|---|---|"]
    for x in ngam[:30]:
        dong.append(f"| #{x['pid']} | {x['nhan']} | {x['ngam_tu']} | {x['so_ngay']} | {x['ly_do'][:40]} | {'—' if x['view_tv'] is None else f"{x['view_tv']:g} · cờ {x['co']} ({x['do_view']})"} | {x['buoc']} |")
    dong += bao_cao_hoi_suc(the, L)
    return "\n".join(dong) + "\n"


def ghi(the, L):
    json.dump({"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "the": the}, open(os.path.join(OUT, f"{DDMM}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    md = bao_cao(the, L)
    open(os.path.join(OUT, f"bao_cao_{DDMM}.md"), "w", encoding="utf-8").write(md)
    # lich su gon: 1 dong/ngay (ghi de dong cung ngay) → do "ngam xong co hoi lai khong"
    f = os.path.join(OUT, "lich_su.jsonl"); cu = []
    if os.path.exists(f): cu = [d for d in open(f, encoding="utf-8") if not d.startswith(f'{{"ngay": "{dt.date.today()}"')]
    cu.append(json.dumps({"ngay": str(dt.date.today()), "tt": {x["pid"]: [x["tinh_trang"], x["so_ngay"], x["fl"], x["view_tv"]] for x in the}},
                         ensure_ascii=False) + "\n")
    open(f, "w", encoding="utf-8").writelines(cu[-60:])
    giuong, trong, tong, chua_noi = khoa_hoi_suc()
    if tong:   # 08/12: cho app dien thoai / bac si AI doc (ai.py ung-vien)
        json.dump({"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "giuong_trong": trong, "tong_giuong": tong, "chua_noi_pid": chua_noi,
                   "dang_nam_vien": [{"pid": x["pid"], "may": x["dien_thoai"]["may"], "nick": x["dien_thoai"]["nick"], "so_ngay": x["so_ngay"],
                                      "buoc": x["buoc"], "ai_lo": x["ai_lo"], "co": x["co"], "view_tv": x["view_tv"], "chu_de": x["chu_de"]}
                                     for x in the if x["tinh_trang"] == "hoi_suc"],
                   "ung_vien": ung_vien(the, L)},
                  open(os.path.join(OUT, "ung_vien_dien_thoai.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return md


def do_lai(toi):
    """check_post cho nick ngam toi moc do lai. CHI DOC."""
    from mcp import call
    import do_luot_xem as dlx
    L = luat(); the = cham(L)
    ds = [x["pid"] for x in the if x["buoc"].startswith("Tới mốc ĐO LẠI")][:toi]
    tep = os.path.join(OUT, f"do_lai_{DDMM}.jsonl")
    print(f"Đo lại {len(ds)} nick đang ngâm: {ds}")
    with open(tep, "a", encoding="utf-8") as f:
        for i, pid in enumerate(ds, 1):
            try: t = call("check_post", {"profile": pid, "count": 30}, timeout=90)["result"]["content"][0]["text"]
            except Exception as e: t = f"loi {e!r}"
            try: r = json.loads(t).get("result") or {}
            except (ValueError, AttributeError): r = {}
            ok = bool(r.get("success"))
            vids = [{k: v.get(k) for k in dlx.GIU} for v in r.get("awemeList") or []] if ok else []
            if not ok and re.search(r"\b407\b|Proxy die|aborted", t):
                print(f"#{pid}: gặp 407/Proxy die → DỪNG (chờ 15 phút)"); f.write(json.dumps({"pid": pid, "ok": False, "loi": t[:200], "luc": time.time()}) + "\n"); return
            f.write(json.dumps({"pid": pid, "ok": ok, "video": vids if ok else [], "loi": "" if ok else t[:200], "luc": time.time()}, ensure_ascii=False) + "\n")
            print(f"{i}/{len(ds)} #{pid}: {'ok ' + str(len(vids)) + ' video' if ok else 'LỖI ' + t[:80]}"); time.sleep(3)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "do-lai":
        do_lai(int(a[a.index("--toi") + 1]) if "--toi" in a else 40)
    elif a and a[0] == "hoi-suc":   # 08/12: chi in muc khoa hoi suc dien thoai (giuong + ung vien)
        L = luat(); print("\n".join(bao_cao_hoi_suc(cham(L), L)) or "Máy này không có app điện thoại.")
    elif a and a[0] == "nick":
        L = luat()
        for x in cham(L):
            if x["pid"] == int(a[1]): print(json.dumps(x, ensure_ascii=False, indent=1))
    else:
        L = luat(); md = ghi(cham(L), L)
        print(md if "--in" in a else md.split("## Việc")[0])
