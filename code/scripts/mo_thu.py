# -*- coding: utf-8 -*-
"""AI TU MO THU NGHIEM (30/12/2026, nguoi dung "duyet AI tu thu"). Gioi han da duyet nam TRONG MA, loi dan AI khong noi rong duoc:
  - moi lan 1 thu nghiem tu mo; ca may toi da 2 cai cung chay; toi da 200 nick (100 thu + 100 giu); 1 yeu to
  - chi doi cach chon video trong CHINH kenh dang dung (DOI). KHONG xoa, doi kenh, tat lich, doi gio, doi so bai
  - bo nick beta, buff, da ban, bao ve, dang thu, nick manh (ngoi sao hoac tu 1.000 follow)
  - xau di ro → tu tra ve cu. Thang → KHONG tu nhan rong, phai hoi nguoi dung
De lay tu data/nghien_cuu/hang_thi_nghiem.json: muc "cho_cho" co them "doi": {"postOrder": "newest"}, "chinh", "so_ngay".

    py -X utf8 scripts/mo_thu.py                       # dang co gi
    py -X utf8 scripts/mo_thu.py mo <ma> [--that]      # chia nhom + doi nhom thu
    py -X utf8 scripts/mo_thu.py canh [--that]         # tai_san goi 6 gio/lan: xau thi dung, tra not nick chua tra duoc
    py -X utf8 scripts/mo_thu.py dung <ma> "<ly do>" [--chot da_chot_bo|da_chot_ngang|da_chot_thang] [--that]
"""
import datetime as dt, glob, json, os, random, re, statistics as st, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
from tai_truoc import doc, ghi, hoi
DOI = {"postOrder": ("post_order", ("popular", "newest", "oldest")), "minViews": ("min_views", int), "maxViews": ("max_views", int)}
MOI_BEN, CUNG_LUC, NGAY, MANH = 100, 2, (7, 14), 1000; XONG = ("da_chot", "huy")
HANG = os.path.join(DA, "data", "nghien_cuu", "hang_thi_nghiem.json"); MOC = os.path.join(DA, "data", "thi_nghiem", "mo_thu_canh.json"); PHIEN = "ai-tu-thu"


def tep(ma): return os.path.join(DA, "data", f"thi_nghiem_{ma}.json")


def tu_mo():
    """[(duong dan, noi dung)] thu nghiem do AI tu mo ma chua chot, hoac con nick chua tra ve cu."""
    ra = [(p, doc(p, {})) for p in glob.glob(os.path.join(DA, "data", "thi_nghiem_*.json"))]
    return [(p, d) for p, d in ra if isinstance(d, dict) and d.get("tu_mo") and (d.get("con_no") or not str(d.get("trang_thai")).startswith(XONG))]


def kiem_de(x):
    """→ loi (chuoi) | None"""
    import so_thi_nghiem as so
    d = x.get("doi")
    if not re.fullmatch(r"[a-z0-9_]{3,40}", str(x.get("ma"))): return "mã không hợp lệ"
    if x.get("trang_thai") != "cho_cho": return "đề không ở trạng thái chờ"
    if not isinstance(d, dict) or len(d) != 1 or next(iter(d)) not in DOI: return f"chỉ được đổi đúng 1 trong {list(DOI)}"
    k, v = next(iter(d.items())); kieu = DOI[k][1]
    if (type(v) is not int or v < 0) if kieu is int else v not in kieu: return "giá trị mới không hợp lệ"
    if x.get("chinh") not in so.CHINH: return "thiếu chỉ số chính"
    if type(x.get("so_ngay")) is not int or not NGAY[0] <= x["so_ngay"] <= NGAY[1]: return f"số ngày phải từ {NGAY[0]} tới {NGAY[1]}"
    if len(str(x.get("vi_sao") or "")) < 40: return "thiếu lý do có số"
    if tu_mo(): return "đang có một thử nghiệm tự mở chưa xong"
    ds, hong = so.doc()
    if hong: return "chưa đọc đủ danh sách thử nghiệm"
    chay = [t["ma"] for t in ds if not t["da_chot"]]
    if len(chay) >= CUNG_LUC: return f"máy đang chạy đủ {CUNG_LUC} thử nghiệm: {', '.join(chay)}"
    if os.path.exists(tep(x["ma"])): return "mã này đã dùng"
    return None


def ung_vien(k, moi):
    import db_app, nick_buff, soi_studio as ss, tai_truoc as tt, web_do as w
    from nhom_thu import tn_dang_chay
    from tinh_hinh_dang_bai import acc_da_ban
    from tool_profile import bao_ve_kenh
    c = db_app.ket_noi()
    cam = {int(x) for x in acc_da_ban(c) | ss.acc_beta(c) | tn_dang_chay() | set(bao_ve_kenh.danh_sach()) | set(nick_buff.ds()) | tt.nick_bai_dai()}; c.close()
    cam |= {int(x) for x in doc(os.path.join(DA, "data", "ngoi_sao_muc.json"), {}).get("muc", {})}
    kv, fl = w.kho_video(), w.fl_theo_ngay(); fl = fl[max(fl)]; tu = (dt.date.today() - dt.timedelta(days=12)).isoformat(); ra = []
    for p, slot, cu in hoi(f"select s.profile_id,s.time_slots,s.{DOI[k][0]} from profile_schedules s join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id "
                           "where s.enabled=1 and s.video_source='youtube' and p.deleted_at is null and f.name='Acc đang nuôi'"):
        if p in cam or cu == moi or not 0 <= fl.get(p, -1) < MANH: continue
        v = [z for r in kv.get(p, []) if (r.get("ngay") or "") >= tu and (z := w._view48(r)) is not None]
        if len(v) >= 4: ra.append({"pid": p, "slot": len(json.loads(slot or "[]")), "cu": cu, "fl": fl[p], "view": round(st.geometric_mean([z + 1 for z in v]))})
    return ra


def chia(ds, rd):
    """Cap cung so bai/ngay, cung gia tri cu, view gan nhau; tung cap boc tham T/C."""
    ds = sorted(ds, key=lambda x: (x["slot"], str(x["cu"]), x["view"])); cap = []; i = 0
    while i + 1 < len(ds):
        a, b = ds[i], ds[i + 1]
        if (a["slot"], a["cu"]) == (b["slot"], b["cu"]): cap.append([a, b]); i += 2
        else: i += 1
    cap = rd.sample(cap, min(MOI_BEN, len(cap))); ra = []
    for i, c in enumerate(cap):
        rd.shuffle(c); ra += [{**x, "nhom": n, "cap": i} for n, x in zip("TC", c)]
    return ra


def dat(p, k, gia_tri, chi_khi=None):
    """Doi 1 muc cua lich, giu nguyen moi muc khac, doc lai DB. → 'ok' | 'bo' (nguoi khac da doi, khong dung vao) | loi"""
    import nap_dung as nd, soi_studio as ss
    from mcp import call
    try:
        c = nd.cau_hinh(p)
        if chi_khi is not None and c.get(k) != chi_khi: return "bo"
        if ss.sat_gio_dang(c.get("timeSlots") or [], 5): return "sát giờ đăng"
        r = call("schedule_save", {"profile": p, **{a: c[a] for a in nd.NHAN if a in c}, k: gia_tri})
        if (r.get("result") or {}).get("isError"): return str(r)[:150]
        time.sleep(.4); s = nd.cau_hinh(p)
        return "ok" if s.get(k) == gia_tri and all(s.get(a) == c.get(a) for a in nd.NHAN if a != k) else "đọc lại không khớp"
    except Exception as e: return f"{type(e).__name__}: {str(e)[:120]}"


def dat_nhieu(viec, k):
    """viec [(pid, gia tri, chi_khi)] → {pid: ket qua}; sat gio / loi thi thu lai toi da 3 vong."""
    kq = {}
    for vong in range(3):
        con = [v for v in viec if kq.get(v[0]) not in ("ok", "bo")]
        if not con: break
        if vong: time.sleep(360)
        for p, g, cu in con: kq[p] = dat(p, k, g, cu)
    return kq


def mo(ma, that):
    h = doc(HANG, {"ds": []}); x = next((v for v in h["ds"] if v.get("ma") == ma), None)
    if not x: print("không có mã này trong hàng chờ"); return False
    if loi := kiem_de(x): print("KHÔNG MỞ:", loi); return False
    k, moi = next(iter(x["doi"].items())); uv = ung_vien(k, moi); nick = chia(uv, random.Random(ma)); T = [v for v in nick if v["nhom"] == "T"]
    print(f"đủ điều kiện {len(uv)} nick, chia được {len(T)} cặp")
    if len(T) < MOI_BEN: print(f"KHÔNG MỞ: cần {MOI_BEN} nick mỗi bên"); return False
    for g in "TC":
        n = [v for v in nick if v["nhom"] == g]; print(g, len(n), "nick | view trước, trung vị", st.median(v["view"] for v in n), "| follow, trung vị", st.median(v["fl"] for v in n))
    if not that: print("THỬ, chưa đổi gì"); return True
    import khoa_viec
    if not khoa_viec.giu(PHIEN, f"mo thu {ma}", nick=[v["pid"] for v in nick], gio=1.5): print("KHÔNG MỞ: có nick đang bị phiên khác giữ"); return False
    try:
        nay = dt.date.today(); vao = f"{nay + dt.timedelta(days=1)}"
        for v in nick: v["vao"] = vao
        d = {"ten": x["ten"], "bat_dau": f"{nay}", "bat_dau_luc": f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}", "so_ket_qua": f"{nay + dt.timedelta(days=x['so_ngay'] + 1)}", "trang_thai": "dang_chay",
             "tu_mo": True, "may": doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may"), "doi": x["doi"], "chinh": x["chinh"], "cach_so": x.get("chi_so", ""), "gia_thuyet": x["vi_sao"],
             "nguoi_dung": "30/12 duyệt AI tự mở thử nghiệm trong giới hạn của mo_thu.py", "hoan_tac": f'py -X utf8 scripts/mo_thu.py dung {ma} "ly do" --that', "nick": nick}
        ghi(tep(ma), d)   # ghi TRUOC khi doi: dut giua chung van biet gia tri cu de tra
        kq = dat_nhieu([(v["pid"], moi, v["cu"]) for v in T], k); hong = {v["cap"] for v in T if kq[v["pid"]] != "ok"}
        print("đổi được", len(T) - len(hong), "| bỏ cặp", len(hong), sorted({kq[v["pid"]] for v in T} - {"ok"})[:4])
        if hong:   # nick khong chac da doi hay chua → tra ve cu, bo ca cap
            d["bo_cap"] = [v for v in nick if v["cap"] in hong]; d["nick"] = [v for v in nick if v["cap"] not in hong]
            tra = dat_nhieu([(v["pid"], v["cu"], moi) for v in T if v["cap"] in hong], k); d["con_no"] = [p for p, t in tra.items() if t not in ("ok", "bo")]; ghi(tep(ma), d)
        x.update(trang_thai="da_mo", xem_lai=f"{nay}: AI tự mở, {len(T) - len(hong)} nick mỗi bên, chấm {d['so_ket_qua']}"); ghi(HANG, h)
        if len(hong) > .3 * len(T): _tra(tep(ma), d, "đổi hỏng quá nhiều nick", "huy"); return False
        return True
    finally: khoa_viec.tha(PHIEN)


def _tra(p, d, ly_do, chot):
    """Tra nhom thu ve gia tri cu. Nick da bi phien khac doi sang gia tri khac thi de yen."""
    k, moi = next(iter(d["doi"].items())); no = set(d.get("con_no") or []); tat = [*d["nick"], *d.get("bo_cap", [])]
    viec = [(v["pid"], v["cu"], moi) for v in tat if v["nhom"] == "T" and (not str(d["trang_thai"]).startswith(XONG) or v["pid"] in no)]
    kq = dat_nhieu(viec, k); d["con_no"] = [q for q, t in kq.items() if t not in ("ok", "bo")]
    if not str(d["trang_thai"]).startswith(XONG): d.update(trang_thai=chot, chot_luc=f"{dt.datetime.now():%Y-%m-%d %H:%M}", ly_do_dung=ly_do)
    ghi(p, d); print(f"trả về cũ {sum(t in ('ok', 'bo') for t in kq.values())}/{len(viec)} nick", "| còn nợ" if d["con_no"] else "", d["con_no"] or "")


def dung(ma, ly_do, chot, that):
    p = tep(ma); d = doc(p, {})
    if not d.get("tu_mo"): print("không phải thử nghiệm tự mở"); return
    if chot == "da_chot_thang":   # thang: 100 nick thu giu cach moi; nhan rong them phai hoi nguoi dung
        import so_thi_nghiem as so
        bao = so.bang()
        r = next((x for x in bao["ds"] if x["ma"]==ma and not x.get("da_chot")), None)
        if (bao.get("hong") or not r or not r.get("den_han") or r.get("ket_luan")!="thang"
                or r.get("con_thieu") or r.get("trung") or not any(c.isdigit() for c in ly_do)):
            print("Chưa thể ghi thắng. Kiểm ngày chốt, mẫu, giao nhóm, số liệu và lý do có số.")
            return False
        print("ghi thắng, nhóm thử giữ cách mới" if that else "THỬ: sẽ ghi thắng")
        if that: d.update(trang_thai=chot, chot_luc=f"{dt.datetime.now():%Y-%m-%d %H:%M}", ly_do_dung=ly_do); ghi(p, d)
        return
    if not that: print("THỬ: sẽ trả", sum(v["nhom"] == "T" for v in d["nick"]), "nick về cũ, ghi", chot); return
    import khoa_viec
    if not khoa_viec.giu(PHIEN, f"dung thu {ma}", nick=[v["pid"] for v in d["nick"]], gio=1.5): print("chưa dừng được: có nick đang bị phiên khác giữ"); return
    try: _tra(p, d, ly_do, chot)
    finally: khoa_viec.tha(PHIEN)


def xau(d, cb, trung):
    """cb = so_thi_nghiem.cong_bang; trung = {"T": (bai trung, bai), "C": …} → ly do dung | None"""
    v = (cb or {}).get("view")
    if v and v["cao"] < 0: return f"lượt xem thấp hơn rõ ({v['pt']}%, từ {v['thap']} tới {v['cao']}%)"
    (a, n), (b, m) = trung["T"], trung["C"]
    if min(n, m) >= 60 and a / n > b / m + .05: return f"bài bị Trùng nhiều hơn: {a}/{n} so với {b}/{m}"
    if dt.date.today() > dt.date.fromisoformat(d["so_ket_qua"]) + dt.timedelta(days=3): return "quá hạn chấm 3 ngày"
    return None


def canh(that, moi_gio=6):
    """Goi tu tai_san moi luot; tu gian cach, khong co thu nghiem tu mo thi thoat ngay."""
    ds = tu_mo()
    if not ds or (that and time.time() - doc(MOC, {}).get("luc", 0) < moi_gio * 3600): return
    if that: ghi(MOC, {"luc": time.time()})
    import so_thi_nghiem as so, web_do as w
    kv, fl = w.kho_video(), w.fl_theo_ngay()
    for p, d in ds:
        ma = os.path.basename(p)[len("thi_nghiem_"):-5]
        if str(d["trang_thai"]).startswith(XONG): dung(ma, "", "", that); continue   # con nick chua tra
        t = next((x for x in so.doc()[0] if x["ma"] == ma), None)
        if not t: continue
        trung = {g: (sum(bool(r["trung"]) for r in R), len(R)) for g in "TC" for R in [[r for q in t[g] for r in kv.get(q, []) if (r.get("ngay") or "") > t["vao"].get(q, t["bat_dau"]) and r.get("trung") is not None]]}
        ly = xau(d, so.cong_bang(t, w, kv, fl), trung); print(ma, "→", ly or "chưa có dấu hiệu xấu", trung)
        if not ly: continue
        dung(ma, ly, "da_chot_chua_ro" if ly.startswith("quá hạn") else "da_chot_bo", that)
        if that:
            import subprocess
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", f"thu_{ma}", f"AI đã tự dừng thử nghiệm: {d['ten']}. Lý do: {ly}", "Không cần làm gì, nhóm thử đã về cách cũ.", "--theo-doi"],
                           cwd=DA, timeout=120, creationflags=0x08000000, capture_output=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); a = sys.argv[1:]; that = "--that" in a
    if a[:1] == ["mo"]: sys.exit(0 if mo(a[1], that) else 1)
    elif a[:1] == ["canh"]: canh(that, 0 if not that else 6)
    elif a[:1] == ["dung"]:
        chot = a[a.index("--chot") + 1] if "--chot" in a else "da_chot_bo"
        if chot not in ("da_chot_bo", "da_chot_ngang", "da_chot_thang", "da_chot_chua_ro"): sys.exit("--chot sai")
        if dung(a[1], a[2], chot, that) is False: sys.exit(2)
    else:
        for p, d in tu_mo(): print(os.path.basename(p), d["trang_thai"], d["ten"], "| chấm", d["so_ket_qua"], "| còn nợ", d.get("con_no") or 0)
        if not tu_mo(): print("chưa có thử nghiệm AI tự mở")
