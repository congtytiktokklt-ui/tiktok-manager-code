"""PHAN TICH DON BAY THEO NGAY (04/12, viet lai 05/12 tren kho_video.py) — cai gi lam view len/xuong. CHI DOC.
Phong Nghien cuu (15:30) + trưởng ca doc moi ngay. Web tab Tong quan hien "Đòn bẩy hôm nay".

    py -X utf8 scripts/phan_tich_don_bay.py           # chay kho_video.py truoc, ghi data/nghien_cuu/don_bay_<ddmm>.md + .json
    py -X utf8 scripts/phan_tich_don_bay.py --in      # in ra man hinh

CACH SO (05/12, nguoi dung: "lay duoc gi lay het de danh gia va test toi uu tung ngay"):
  - Chi so chinh = VIEW SAU 48 GIO (view_48h, lan do dau tien sau moc 48h) → video dang khac ngay so duoc voi nhau.
  - 2 cua so: "7 NGAY" (video tao 2–9 ngay truoc) va "LO MOI" (video tao dung 2 ngay truoc — vua du 48h): lo moi tot/xau hon
    7 ngay o nhom nao → thay doi trong ngay.
  - Moi nhom: so video, so nick, view TV, % >= 1k view, % 0 view (<= 10), % Trung (han de xuat), like/100 view, share/1000 view.
  - DO TIN: "đủ" (>= 30 video va >= 10 nick), "sơ bộ" (>= 12 video, >= 5 nick), con lai khong in.
  - Don bay co/khong: them so "CUNG NICK" (bo anh huong cua kenh/nick).
  - GIU CHAN (Studio, soi_chi_so_studio.py, cot st_*): video co so Studio trong 7 ngay → TV tung chi so o nhom view 48h >= 1k
    vs < 1k + tuong quan hang (Spearman) voi view 48h; it hon 12 video thi ghi "chua du".
LUU Y: TUONG QUAN, chua phai nhan qua — muon chac thi A/B (tai_lieu/cong_ty/03_so_thi_nghiem.md).
"""
import collections, datetime as dt, json, os, statistics as st, sys
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import kho_video

OUT = os.path.join(DA, "data", "nghien_cuu"); os.makedirs(OUT, exist_ok=True)


def bucket(x, cac):
    if x is None: return None
    for m, ten in cac:
        if x <= m: return ten
    return cac[-1][1] if cac[-1][0] == float("inf") else None


INF = float("inf")
DON_BAY = [
    ("Độ dài video", lambda h: h["nhom_do_dai"] if h["nhom_do_dai"] != "?" else None),
    ("Dạng nguồn (Shorts / video dài cắt khúc)", lambda h: {"shorts": "Shorts", "video": "video dài"}.get(h["nguon_dang"])),
    ("Chia phần (bài có 'Part N')", lambda h: "có Part" if h["co_part"] else "không"),
    ("Giờ đăng (giờ Mỹ miền Đông)", lambda h: f"{h['gio_my_et'] // 3 * 3:02d}–{h['gio_my_et'] // 3 * 3 + 2:02d}h"),
    ("Thứ (giờ VN)", lambda h: h["thu"]),
    ("Số hashtag", lambda h: bucket(h["so_hashtag"], [(0, "0"), (2, "1–2"), (5, "3–5"), (INF, "6+")])),
    ("Hashtag kiểu YouTube (#shorts…)", lambda h: "có" if h["hashtag_yt"] else "không"),
    ("Emoji trong caption", lambda h: "có" if h["emoji"] else "không"),
    ("Dấu hỏi trong caption", lambda h: "có" if h["cau_hoi"] else "không"),
    ("Độ dài caption (ký tự)", lambda h: bucket(h["so_chu"], [(40, "≤40"), (80, "41–80"), (INF, ">80")])),
    ("Chủ đề", lambda h: h["chu_de"]),
    ("View video nguồn trên YouTube", lambda h: bucket(h["yt_view"], [(10_000, "≤10k"), (100_000, "10k–100k"), (1_000_000, "100k–1M"), (INF, ">1M")])),
    ("Tuổi video nguồn (ngày)", lambda h: bucket(h["tuoi_nguon_ngay"], [(30, "≤30"), (180, "31–180"), (730, "0,5–2 năm"), (INF, ">2 năm")])),
    ("Sub kênh nguồn", lambda h: bucket(h["kenh_sub"], [(50_000, "<50k"), (200_000, "50k–200k"), (INF, "≥200k")])),
    ("Tuổi nick lúc đăng (ngày)", lambda h: bucket(h["tuoi_nick_luc_dang"], [(3, "0–3"), (7, "4–7"), (14, "8–14"), (INF, "≥15")])),
    ("Bài thứ mấy của nick", lambda h: bucket(h["bai_thu"], [(3, "1–3"), (10, "4–10"), (30, "11–30"), (INF, ">30")])),
    ("Thứ tự lấy video (post_order)", lambda h: h["post_order"]),
    ("Lô nick", lambda h: h["lo"]),
    ("Chrome", lambda h: h["chrome"]),
    ("Nguồn đăng (lịch / tự đăng kênh)", lambda h: h["source"]),
]
CO_KHONG = [("Có ≥3 hashtag", lambda h: h["so_hashtag"] >= 3), ("Có hashtag YouTube", lambda h: h["hashtag_yt"]),
            ("Có emoji", lambda h: h["emoji"]), ("Video > 60s", lambda h: (h["giay"] or 0) > 60), ("Có 'Part N'", lambda h: h["co_part"]),
            ("Nguồn video dài (cắt khúc)", lambda h: h["nguon_dang"] == "video")]


def tk(vs):
    v = [h["view_48h"] for h in vs]
    if not v: return None
    lk = [h["like"] / h["play"] * 100 for h in vs if h["play"]]
    sh = [h["share"] / h["play"] * 1000 for h in vs if h["play"]]
    return {"video": len(vs), "nick": len({h["pid"] for h in vs}), "view_tv": st.median(v),
            "pt_1k": round(100 * sum(1 for x in v if x >= 1000) / len(v), 1), "pt_0": round(100 * sum(1 for x in v if x <= 10) / len(v), 1),
            "pt_trung": round(100 * sum(1 for h in vs if h["trung"]) / len(vs), 1),
            "like_100": round(st.median(lk), 2) if lk else None, "share_1000": round(st.median(sh), 2) if sh else None}


def do_tin(r):
    if not r: return None
    if r["video"] >= 30 and r["nick"] >= 10: return "đủ"
    if r["video"] >= 12 and r["nick"] >= 5: return "sơ bộ"
    return None


def cung_nick(vs, f):
    theo = collections.defaultdict(lambda: ([], []))
    for h in vs: theo[h["pid"]][0 if f(h) else 1].append(h["view_48h"])
    hon = kem = 0
    for a, b in theo.values():
        if len(a) >= 2 and len(b) >= 2:
            if st.median(a) > st.median(b): hon += 1
            elif st.median(a) < st.median(b): kem += 1
    return hon + kem, hon, kem


GIU_CHAN = [("Xem TB (giây)", "st_xem_tb"), ("Xem TB / độ dài", "st_tl_xem_tb"), ("% xem hết", "st_xem_het"),
            ("% còn xem ở 3s", "st_giu_3s"), ("% còn xem giữa video", "st_giu_giua"), ("% view từ For You", "st_fy"),
            ("% view từ hồ sơ", "st_ho_so"), ("% view từ tìm kiếm", "st_tim_kiem"), ("% view từ theo dõi", "st_theo_doi")]


def hang_tb(x):
    """Hang trung binh (cho Spearman, chia deu khi bang nhau)."""
    th = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
    while i < len(th):
        j = i
        while j + 1 < len(th) and x[th[j + 1]] == x[th[i]]: j += 1
        for k in range(i, j + 1): r[th[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3: return None
    rx, ry = hang_tb(x), hang_tb(y)
    mx, my = st.mean(rx), st.mean(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry)); sx = sum((a - mx) ** 2 for a in rx) ** .5; sy = sum((b - my) ** 2 for b in ry) ** .5
    return round(sxy / (sx * sy), 2) if sx and sy else None


def giu_chan(w7, A, ket):
    co = [h for h in w7 if h.get("st_xem_het") is not None]
    A(""); A(f"## Giữ chân người xem (TikTok Studio) — {len(co)} video có số Studio trong 7 ngày")
    ket["giu_chan"] = {"video": len(co), "chi_so": []}
    if len(co) < 12:
        A(f"- Chưa đủ (cần ≥12 video, đang có {len(co)}) — soi thêm bằng scripts/soi_chi_so_studio.py"); return
    cao = [h for h in co if h["view_48h"] >= 1000]; thap = [h for h in co if h["view_48h"] < 1000]
    A(f"Nhóm view 48h ≥1k: {len(cao)} video; <1k: {len(thap)} video. Tương quan hạng với view 48h: +1 cùng chiều, −1 ngược, ~0 không liên quan.")
    A(""); A("| Chỉ số | TV nhóm ≥1k | TV nhóm <1k | Tương quan với view 48h |"); A("|---|---:|---:|---:|")
    for ten, k in GIU_CHAN:
        cs = [h for h in co if h.get(k) is not None]
        tv = lambda vs: round(st.median([h[k] for h in vs if h.get(k) is not None]), 3) if any(h.get(k) is not None for h in vs) else None
        r = spearman([h[k] for h in cs], [h["view_48h"] for h in cs])
        a, b = tv(cao), tv(thap)
        A(f"| {ten} | {a if a is not None else '-'} | {b if b is not None else '-'} | {r if r is not None else '-'} |")
        ket["giu_chan"]["chi_so"].append({"ten": ten, "cot": k, "tv_cao": a, "tv_thap": b, "spearman": r, "n": len(cs)})


def main():
    hang = kho_video.main()
    hom = dt.date.today()
    co48 = [h for h in hang if h["view_48h"] is not None and not h["da_xoa"] and h["folder"] not in (3, 4)]
    tu7, den7 = (hom - dt.timedelta(days=9)).isoformat(), (hom - dt.timedelta(days=2)).isoformat()
    w7 = [h for h in co48 if tu7 <= h["ngay"] <= den7]
    ngay_lo = max((h["ngay"] for h in co48), default=None)
    lo = [h for h in co48 if h["ngay"] == ngay_lo]
    ket = {"luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "lo_moi": ngay_lo, "tong_7": tk(w7), "tong_lo": tk(lo), "don_bay": [], "cung_nick": [], "noi_bat": []}
    w = []; A = w.append
    t7, tl = ket["tong_7"] or {}, ket["tong_lo"] or {}
    A(f"# Đòn bẩy theo ngày — {ket['luc']}")
    A(f"Chỉ số: VIEW SAU 48 GIỜ. 7 ngày ({tu7[5:]}→{den7[5:]}): {t7.get('video')} video/{t7.get('nick')} nick, view TV {t7.get('view_tv')}, "
      f"≥1k {t7.get('pt_1k')}%, 0 view {t7.get('pt_0')}%, Trùng {t7.get('pt_trung')}%. "
      f"LÔ MỚI {ngay_lo}: {tl.get('video')} video, view TV {tl.get('view_tv')}, ≥1k {tl.get('pt_1k')}%, 0 view {tl.get('pt_0')}%, Trùng {tl.get('pt_trung')}%.")
    A("TƯƠNG QUAN, chưa phải nhân quả. Chỉ in nhóm đủ độ tin (đủ ≥30 video & ≥10 nick; sơ bộ ≥12 & ≥5).")
    A(""); A("| Đòn bẩy | Nhóm | Video/nick (7 ngày) | View TV 48h | ≥1k | 0 view | Trùng | like/100 | Lô mới: view TV (video) | Độ tin |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    base = t7.get("view_tv") or 1
    for ten, f in DON_BAY:
        nhom = collections.defaultdict(list); nhom_lo = collections.defaultdict(list)
        for h in w7:
            k = f(h)
            if k is not None: nhom[k].append(h)
        for h in lo:
            k = f(h)
            if k is not None: nhom_lo[k].append(h)
        dong = []
        for k, vs in nhom.items():
            r = tk(vs); dt_ = do_tin(r)
            if not dt_: continue
            rl = tk(nhom_lo.get(k, []))
            dong.append((k, r, rl, dt_))
        dong.sort(key=lambda x: -x[1]["view_tv"])
        for i, (k, r, rl, dt_) in enumerate(dong):
            A(f"| {ten if i == 0 else ''} | {k} | {r['video']}/{r['nick']} | {r['view_tv']:g} | {r['pt_1k']}% | {r['pt_0']}% | {r['pt_trung']}% | "
              f"{r['like_100'] if r['like_100'] is not None else '-'} | {(str(rl['view_tv']) + ' (' + str(rl['video']) + ')') if rl else '-'} | {dt_} |")
            ket["don_bay"].append({"don_bay": ten, "nhom": k, **r, "do_tin": dt_, "lo_moi": rl})
        # noi bat: nhom du do tin, view TV >= 1,5x hoac <= 0,6x ca may
        for k, r, rl, dt_ in dong:
            if dt_ == "đủ" and (r["view_tv"] >= 1.5 * base or r["view_tv"] <= 0.6 * base):
                ket["noi_bat"].append(f"{ten} = {k}: view TV {r['view_tv']:g} ({'⬆' if r['view_tv'] >= base else '⬇'} {r['view_tv'] / base:.1f}× cả máy), "
                                      f"{r['video']} video/{r['nick']} nick")
    A(""); A("## So trong CÙNG nick (bỏ ảnh hưởng kênh/nick): số nick nhóm 'có' view 48h cao hơn / thấp hơn nhóm 'không'")
    for ten, f in CO_KHONG:
        n, hon, kem = cung_nick(w7, f)
        huong = "⬆ ủng hộ" if n >= 15 and hon >= 1.5 * max(kem, 1) else ("⬇ ngược" if n >= 15 and kem >= 1.5 * max(hon, 1) else ("chưa rõ" if n >= 15 else "ít nick"))
        A(f"- {ten}: {n} nick có đủ 2 loại → {hon} cao hơn / {kem} thấp hơn — {huong}")
        ket["cung_nick"].append({"ten": ten, "nick": n, "hon": hon, "kem": kem, "huong": huong})
    giu_chan(w7, A, ket)
    A(""); A("## Nổi bật (đủ độ tin, lệch ≥1,5× hoặc ≤0,6× cả máy)")
    for x in ket["noi_bat"] or ["(không có)"]: A(f"- {x}")
    ten_f = f"don_bay_{dt.datetime.now():%d%m}"
    open(os.path.join(OUT, ten_f + ".md"), "w", encoding="utf-8").write("\n".join(w) + "\n")
    json.dump(ket, open(os.path.join(OUT, ten_f + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(ket, open(os.path.join(OUT, "don_bay_moi_nhat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(w) if "--in" in sys.argv else f"Ghi: data/nghien_cuu/{ten_f}.md/.json")


if __name__ == "__main__":
    main()
