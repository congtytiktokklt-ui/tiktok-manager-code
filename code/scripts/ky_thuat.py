"""SUC KHOE KY THUAT HANG NGAY (04/12/2026) — "con nao danh gia viec di xuong di len, loi kĩ thuat, shadowban, trung...".
CHI DOC (DB mode=ro + file da do), khong mo profile, khong goi TikTok. Phong Ky thuat (task AI 14:00) doc file nay truoc.

    py -X utf8 scripts/ky_thuat.py              # tinh lai 8 ngay gan nhat + 24h qua, ghi bao cao
    py -X utf8 scripts/ky_thuat.py --in         # them: in bao cao ra man hinh

So moi chi so 24h qua / lan do moi nhat voi TRUNG BINH 7 ngay truoc → mui ten len/xuong + den:
  DANG BAI (post_history): bai OK, % loi, tung nhom loi (tai YouTube, het phien, proxy Nord, cam dang...).
  NOI DUNG (data/luot_xem/<ddmm>.jsonl, do luc 07:00): video >= 24h tuoi —
     % "Trung"/han de xuat (shadow / shadowReason "khong len FYP" = cot "Trung" trong app), % riskWarn/penalty,
     % 0-view (<= 10 play), nick nghi 0-view jail (giong soi_0view: video sau ngay gan kenh, >= 48h, >= 80% < 5 view), nick do loi.
  STUDIO (data/vi_pham_studio/studio_<yyyy-mm-dd>.jsonl): video bi go 141, nick co 141, video 140.
  XU LY DANG CHAY: nick chet da tat lich, nick dang dieu tiet 1 bai, nick 0-view jail dang dung.
Ghi: data/ky_thuat/xu_huong.jsonl (1 dong/ngay, ghi de 8 ngay gan nhat), data/ky_thuat/suc_khoe_<ddmm>.md (<= 60 dong).
Den: xau hon TB 7 ngay >= 30% VA vuot nguong tuyet doi → 🔴/🟡; tot hon → 🟢. Chua du 3 ngay so lieu → ⚪.
"""
import argparse, collections, datetime as dt, glob, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from db_app import ket_noi
from tinh_hinh_dang_bai import nhom_loi, acc_da_ban

OUT = os.path.join(DA, "data", "ky_thuat"); os.makedirs(OUT, exist_ok=True)
BAY_GIO = dt.datetime.now().astimezone()
SO_NGAY = 7
# chi so: (khoa, ten, cao_la_xau, nguong_vang, nguong_do) — nguong tuyet doi de khong bao dong vi dao dong nho
CHI_SO = [
    ("ok", "Bài đăng OK", False, None, None),
    ("ty_loi", "% lỗi đăng", True, 10, 25),
    ("loi_tai", "Lỗi tải YouTube (bài)", True, 40, 100),
    ("loi_phien", "Hết phiên đăng nhập (bài)", True, 3, 10),
    ("loi_proxy", "Proxy Nord 407/aborted (bài)", True, 3, 10),
    ("loi_cam", "Bị cấm đăng / khoá (bài)", True, 1, 5),
    ("ty_trung", "% video Trùng / hạn đề xuất", True, 20, 35),
    ("ty_risk", "% video riskWarn / penalty", True, 3, 8),
    ("ty_0view", "% video 0 view (≤10)", True, 20, 35),
    ("nick_jail", "Nick nghi 0-view jail", True, 10, 25),
    ("nick_do_loi", "Nick đo view lỗi (proxy)", True, 15, 40),
    ("go_141_moi", "Video bị gõ 141 MỚI (lần đầu thấy)", True, 5, 15),
    ("go_141", "Video 141 còn trên nick đã soi (cộng dồn)", True, None, None),
    ("nick_141", "Nick có video 141 (cộng dồn)", True, None, None),
]
NHOM_KHOA = {"Lỗi tải video": "loi_tai", "Hết phiên": "loi_phien", "Proxy Nord": "loi_proxy", "Bị cấm đăng": "loi_cam", "Acc bị khoá": "loi_cam"}


def jload(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return mac


def utc(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def pct(a, b):
    return round(100.0 * a / b, 1) if b else None


def dang_bai(c, tu, den, ban):
    """post_history trong [tu, den) → ok, loi, ty_loi, cac nhom loi, dem loi theo nick."""
    ok = loi = 0; nhom = collections.Counter(); theo_nick = collections.Counter()
    for p, kq, e in c.execute("select profile_id, result, coalesce(error,'') from post_history where posted_at >= ? and posted_at < ?", (utc(tu), utc(den))):
        if p in ban: continue
        if kq == "success": ok += 1; continue
        loi += 1; n = nhom_loi(e); nhom[n] += 1; theo_nick[p] += 1
    r = {"ok": ok, "loi": loi, "ty_loi": pct(loi, ok + loi)}
    for k in set(NHOM_KHOA.values()): r[k] = 0
    for n, v in nhom.items():
        for dau, k in NHOM_KHOA.items():
            if n.startswith(dau): r[k] += v
    return r, nhom, theo_nick


def ngay_gan_kenh():
    """pid -> timestamp gan kenh hien tai (video truoc do la cua kenh cu, khong tinh jail)."""
    ra = {}
    for e in (jload(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}).get("phan_cong", []):
        try: ra[int(e["profile_id"])] = dt.datetime.fromisoformat(e["ngay_gan"]).timestamp()
        except (KeyError, TypeError, ValueError): pass
    return ra


def noi_dung(f, ban, gan=None):
    """1 file luot_xem/<ddmm>.jsonl → % Trung, % risk, % 0view, nick jail, nick do loi + danh sach nick jail.
    Jail tinh GIONG soi_0view.py: chi video sau ngay gan kenh hien tai, >= 48h, >= 80% co < 5 view (04/12: ban dau dung <= 10
    va tinh ca video kenh cu → bao nham 5 nick vua doi kenh 03/12)."""
    gan = gan or {}
    luc = dt.datetime.fromtimestamp(os.path.getmtime(f)).astimezone().timestamp()
    co_doc = 0   # 30/12: bai doc duoc co; doc trang cong khai khong co co → khong tinh la "khong trung"
    tong = trung = risk = khong = 0; jail = []; loi_pid, ok_pid = set(), set()   # 05/12: nick do lai OK thi khong tinh loi
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if not l: continue
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("pid") in ban: continue
        if not d.get("ok"): loi_pid.add(d.get("pid")); continue
        ok_pid.add(d.get("pid"))
        gia48 = []
        for v in d.get("video") or []:
            if v.get("isPrivate") or v.get("isDelete"): continue
            tuoi = luc - (v.get("createTime") or luc)
            if tuoi < 86400: continue
            tong += 1
            if v.get("shadow") not in (None, "") or v.get("shadowReason"): co_doc += 1
            if v.get("shadow") in (True, "yes") or v.get("shadowReason"): trung += 1
            if v.get("riskWarn") or v.get("penaltyFlag"): risk += 1
            if (v.get("play") or 0) <= 10: khong += 1
            if tuoi >= 2 * 86400 and (v.get("createTime") or 0) >= gan.get(d.get("pid"), 0): gia48.append(v.get("play") or 0)
        if len(gia48) >= 3 and sum(1 for x in gia48 if x < 5) >= 0.8 * len(gia48): jail.append(d.get("pid"))
    return {"so_video": tong, "ty_trung": pct(trung, co_doc), "ty_risk": pct(risk, tong), "ty_0view": pct(khong, tong),
            "nick_jail": len(jail), "nick_do_loi": len(loi_pid - ok_pid)}, jail


def da_go_truoc(f):
    """id video da thay status 141 o cac file studio NGAY TRUOC f."""
    ra = set()
    for t in glob.glob(os.path.join(os.path.dirname(f), "studio_????-??-??.jsonl")):
        if os.path.basename(t) >= os.path.basename(f): continue
        for l in open(t, encoding="utf-8"):
            try: d = json.loads(l)
            except ValueError: continue
            ra.update(b.get("id") for b in d.get("bai") or [] if b.get("status") == 141)
    return ra


def studio(f, ban):
    go = nick = c140 = 0
    cuoi = {}
    for l in open(f, encoding="utf-8"):
        l = l.strip()
        if not l: continue
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("pid") in ban: continue
        cuoi[d.get("pid")] = d  # 06/12: 1 nick soi 2 lan/ngay chi tinh lan cuoi (tranh dem gap doi)
    truoc = da_go_truoc(f); moi = set()  # 07/12: video 141 giu Only me nen con mai -> den chi tinh video MOI
    for d in cuoi.values():
        moi.update(b.get("id") for b in d.get("bai") or [] if b.get("status") == 141 and b.get("id") not in truoc)
        s = [b.get("status") for b in d.get("bai") or []]
        g = s.count(141); go += g; nick += 1 if g else 0; c140 += s.count(140)
    return {"go_141_moi": len(moi), "go_141": go, "nick_141": nick, "video_140": c140}


def file_ngay(ngay):
    lx = os.path.join(DA, "data", "luot_xem", f"{ngay:%d%m}.jsonl")
    st = os.path.join(DA, "data", "vi_pham_studio", f"studio_{ngay:%Y-%m-%d}.jsonl")
    return (lx if os.path.exists(lx) else None), (st if os.path.exists(st) else None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="in_ra", action="store_true"); a = ap.parse_args()
    c = ket_noi(); ban = acc_da_ban(c); gan = ngay_gan_kenh()
    hom_nay = BAY_GIO.date(); dong = []
    # ngay da qua: dang bai theo ngay day du (gio may); noi dung/studio theo file do cua ngay do
    for i in range(SO_NGAY, 0, -1):
        ngay = hom_nay - dt.timedelta(days=i)
        tu = dt.datetime.combine(ngay, dt.time()).astimezone(); r, _, _ = dang_bai(c, tu, tu + dt.timedelta(days=1), ban)
        lx, st = file_ngay(ngay)
        if lx: r.update(noi_dung(lx, ban, gan)[0])
        if st: r.update(studio(st, ban))
        r["ngay"] = str(ngay); dong.append(r)
    # hom nay: dang bai 24h qua; noi dung/studio = lan do sang nay
    r, nhom24, nick24 = dang_bai(c, BAY_GIO - dt.timedelta(hours=24), BAY_GIO, ban)
    lx, st = file_ngay(hom_nay); jail = []
    if lx: x, jail = noi_dung(lx, ban, gan); r.update(x)
    if st: r.update(studio(st, ban))
    r["ngay"] = str(hom_nay); r["luc"] = BAY_GIO.strftime("%H:%M")
    r["dang_xu_ly"] = {"nick_chet_tat_lich": len(jload(os.path.join(DA, "data", "nick_chet", "trang_thai.json"), {}) or {}),
                       "dieu_tiet_1_bai": len(jload(os.path.join(DA, "data", "dieu_tiet", "trang_thai.json"), {}) or {}),
                       "jail_dang_dung": len(jload(os.path.join(DA, "data", "0view", "trang_thai.json"), {}) or {})}
    # nhom loi 7 ngay de so
    tu7 = BAY_GIO - dt.timedelta(days=SO_NGAY + 1); _, nhom7, _ = dang_bai(c, tu7, BAY_GIO - dt.timedelta(hours=24), ban)
    with open(os.path.join(OUT, "xu_huong.jsonl"), "w", encoding="utf-8") as fo:
        for x in dong + [r]: fo.write(json.dumps(x, ensure_ascii=False) + "\n")

    # ---- bao cao
    w = []; A = w.append; xau = []
    A(f"# Sức khoẻ kỹ thuật — {BAY_GIO:%d/%m %H:%M} (24h qua / lần đo sáng nay so với TB {SO_NGAY} ngày trước)")
    A("| Chỉ số | Hôm nay | TB 7 ngày | Xu hướng | Đèn |"); A("|---|---:|---:|---|---|")
    for k, ten, cao_xau, vang, do in CHI_SO:
        v = r.get(k); cu = [x[k] for x in dong if x.get(k) is not None]
        tb = round(sum(cu) / len(cu), 1) if cu else None
        if v is None: A(f"| {ten} | chưa đo | {tb if tb is not None else '-'} | | ⚪ |"); continue
        if tb is None or len(cu) < 3: A(f"| {ten} | {v} | {tb if tb is not None else '-'} | chưa đủ số liệu | ⚪ |"); continue
        doi = (v - tb) / tb * 100 if tb else (100.0 if v else 0.0)
        mui = "↑" if doi > 5 else ("↓" if doi < -5 else "→")
        te = (doi >= 30) if cao_xau else (doi <= -30)
        tot = (doi <= -30) if cao_xau else (doi >= 30)
        den = "🟢" if tot else "⚪"
        if te and (vang is None or v >= vang): den = "🔴" if (do is not None and v >= do) else "🟡"
        if not cao_xau and te: den = "🟡"
        if k in ("go_141", "nick_141"): den = "⚪"  # so cong don, phu thuoc soi bao nhieu nick -> chi tham khao
        if den in ("🟡", "🔴"): xau.append(f"{den} {ten}: {v} (TB {tb}, {doi:+.0f}%)")
        A(f"| {ten} | {v} | {tb} | {mui} {doi:+.0f}% | {den} |")
    A(""); A("## Kết luận máy (để AI đọc trước)")
    A("- " + ("; ".join(xau) if xau else "Không chỉ số nào xấu đi rõ so với 7 ngày trước."))
    dx = r["dang_xu_ly"]
    A(f"- Đang tự xử lý: {dx['nick_chet_tat_lich']} nick chết đã tắt lịch · {dx['dieu_tiet_1_bai']} nick điều tiết 1 bài/ngày · {dx['jail_dang_dung']} nick 0-view jail đang dừng.")
    A(""); A("## Nhóm lỗi đăng 24h qua vs TB/ngày 7 ngày trước")
    for n, v in nhom24.most_common(8):
        tb = round(nhom7.get(n, 0) / SO_NGAY, 1)
        A(f"- {n}: {v} (TB {tb}){'  ⬆' if v >= 2 * max(tb, 1) else ''}")
    if not nhom24: A("- Không có lỗi.")
    A(""); A("## Nick cần xem (tối đa 10 mỗi loại)")
    A("- Lỗi đăng nhiều nhất 24h: " + (", ".join(f"#{p} ({v})" for p, v in nick24.most_common(10)) or "không"))
    A("- Nghi 0-view jail (sáng nay): " + (", ".join(f"#{p}" for p in jail[:10]) + (f" … (+{len(jail) - 10})" if len(jail) > 10 else "") if jail else "không"))
    f = os.path.join(OUT, f"suc_khoe_{BAY_GIO:%d%m}.md")
    open(f, "w", encoding="utf-8").write("\n".join(w) + "\n")
    print("\n".join(w) if a.in_ra else f"Ghi: {f} | chỉ số xấu đi: {len(xau)}")


if __name__ == "__main__":
    main()
