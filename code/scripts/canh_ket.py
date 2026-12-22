"""CANH NICK KET — tu bao nick bat lich dang KET (20/12/2026, doi danh gia + nguoi dung "lam not").

Vi sao: 18–20/12 11 nick nam tren server Nord DA BI GO (bao "Kiem tra phien: timeout" lien 1–4 ngay) va vai nick ket vi
1 video nguon chet chan dau hang (#952 #944 #356 #200 M1, #195 #747 M2) — khong ai thay vi chi la vai dong trong 160 loi/ngay.
CHI DOC DB app; ghi 1 muc "AI dang theo doi" (cho_duyet) + data/canh_ket/<ddmm>.json. Khong doi server/kenh tu dong:
22/12: them "nguon chet" — M2 #146 #195 #675 #747 hong 115/142 luot tai/ngay nhung moi luot 1 video khac nhau nen luat "ket 1 video" bo sot;
that ra chu kenh da xoa / khoa gan het video. Nick loi tai >= LIEN luot lien → hoi YouTube (oembed) MAU video dang cho; chet >= 80% tong mau = nguon chet; loi 401/403/429 va loi mang la chua ro.
doi server → `py -X utf8 scripts/chung_server_nord.py --id=<nick>` (THU truoc; >20 nick hoi nguoi dung).

    py -X utf8 scripts/canh_ket.py          # in danh sach
    py -X utf8 scripts/canh_ket.py --ghi    # + ghi cho_duyet / tep ket qua (task hang gio)
"""
import datetime as dt
import json, os, re, sys, urllib.error, urllib.request

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)

LIEN = 3   # so lan loi lien tiep gan nhat
RE_PHIEN = re.compile(r"Kiểm tra phiên|Proxy die|407|tunnel|authorization required", re.I)
RE_TAI = re.compile(r"Không thể tải video", re.I)
MAU, TI_LE_CHET = 12, 0.8   # so video cho hoi YouTube / nick; ti le chet de goi la "nguon chet"


def video_chet(vid):
    """True = oEmbed bao 404 cho ID hop le; False = truy cap duoc; None = chua ro."""
    if not isinstance(vid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
        return None
    try:
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={vid}", timeout=15):
            return False
    except urllib.error.HTTPError as e:
        return True if e.code == 404 else None
    except Exception:
        return None


def du_bang_chung_nguon_chet(chet, mau):
    return mau >= 5 and chet >= TI_LE_CHET * mau


def nguon_chet(c, pid):
    """→ (so 404, tong mau) tren video dang cho, lay rai deu ca hang."""
    ds = list(dict.fromkeys(r[0] for r in c.execute("select video_id from channel_videos where profile_id=? and auto=0 and status='pending'", (pid,))))
    kq = [video_chet(v) for v in ds[::max(1, -(-len(ds) // MAU))]]
    return sum(k is True for k in kq), len(kq)  # mau chua ro van nam trong mau so


def sap_gap_video_loi(c, bat, danh_dau):
    """Canh bao truoc khi clip tung mat, gioi han tuoi hoac trung bai toi dau hang."""
    ra = []
    for pid, ids in danh_dau.items():
        if pid not in bat or not ids:
            continue
        hang = c.execute("select video_id from channel_videos where profile_id=? and auto=0 "
                         "and status='pending' order by sort_seq,published_at,id limit 9", (pid,))
        for vi_tri, (vid,) in enumerate(hang, 1):
            if vid in ids:
                ra.append(dict(pid=pid, video=vid, vi_tri=vi_tri))
                break
    return ra


def chay():
    import db_app
    c = db_app.ket_noi()
    bat = {r[0]: r[1] for r in c.execute(
        "select s.profile_id, coalesce(p.proxy_host,'') from profile_schedules s join profiles p on p.id=s.profile_id "
        "where s.enabled=1 and p.deleted_at is null")}
    tu = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%S")
    lich = {}
    for pid, kq, loi, vid, luc in c.execute("select profile_id, result, coalesce(error,''), video_id, posted_at from post_history "
                                             "where posted_at > ? order by posted_at desc", (tu,)):
        if pid in bat: lich.setdefault(pid, []).append((kq, loi, vid, luc))

    phien, video, nguon = [], [], []
    for pid, ds in lich.items():
        gan = ds[:LIEN]
        if len(gan) < LIEN or any(k == "success" for k, *_ in gan): continue
        ok_cuoi = next((l[:16] for k, _, _, l in ds if k == "success"), "chưa từng (5 ngày)")
        if all(RE_PHIEN.search(l) for _, l, _, _ in gan):
            phien.append({"pid": pid, "server": bat[pid], "loi_lien": next((i for i, (k, l, _, _) in enumerate(ds) if k == "success" or not RE_PHIEN.search(l)), len(ds)),
                          "ok_cuoi": ok_cuoi})
        elif all(RE_TAI.search(l) for _, l, _, _ in gan):
            chet, hoi = nguon_chet(c, pid)
            if du_bang_chung_nguon_chet(chet, hoi): nguon.append({"pid": pid, "chet": chet, "hoi": hoi, "ok_cuoi": ok_cuoi})
            elif len({v for _, _, v, _ in gan}) == 1: video.append({"pid": pid, "video": gan[0][2], "ok_cuoi": ok_cuoi})

    from chan_reset_video import danh_dau
    sap_gap = sap_gap_video_loi(c, bat, danh_dau())
    c.close()
    for x in sap_gap:
        print(f"#{x['pid']} cần kiểm tra lại video thứ {x['vi_tri']} trong hàng chờ")
    print(f"Nick bật lịch kẹt lỗi phiên/proxy ≥{LIEN} lượt liền: {len(phien)}")
    for x in phien: print(f"  #{x['pid']} {x['server']} — {x['loi_lien']} lượt lỗi liền, OK cuối {x['ok_cuoi']}")
    print(f"Nick kẹt 1 video không tải được ≥{LIEN} lượt liền: {len(video)}")
    for x in video: print(f"  #{x['pid']} video {x['video']} — OK cuối {x['ok_cuoi']}")
    print(f"Nick nghi NGUỒN CHẾT (≥{TI_LE_CHET:.0%} mẫu trả 404): {len(nguon)}")
    for x in nguon: print(f"  #{x['pid']} trả 404 {x['chet']}/{x['hoi']} video mẫu — OK cuối {x['ok_cuoi']}")

    if "--ghi" in sys.argv:
        out = os.path.join(DA, "data", "canh_ket"); os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, f"{dt.datetime.now():%d%m}.json"), "w", encoding="utf-8") as f:
            json.dump({"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "phien": phien, "video": video, "nguon": nguon, "sap_gap": sap_gap}, f, ensure_ascii=False, indent=1)
        import cho_duyet as cd
        with cd.khoa_so():
            d = cd.doc()
            for ma, ds, viec, lam in (
                    ("canh_ket_sap_gap", sap_gap, "nick có video từng lỗi hoặc trùng trong 9 bài sắp tới",
                     "Kiểm tra lại video và lịch sử đã đăng trước khi nạp thêm cùng kênh. Giữ lịch cũ."),
                    ("canh_ket_server", phien, "nick kẹt lỗi phiên/proxy (nghi server Nord bị gỡ)",
                     "THỬ `chung_server_nord.py --id=<nick>` rồi --that (≤20 nick tự làm, >20 hỏi người dùng)"),
                    ("canh_ket_video", video, "nick kẹt 1 video nguồn không tải được",
                     "Kiểm tra lại video đang kẹt và kết nối trước khi bù."),
                    ("canh_ket_nguon", nguon, "nick nghi nguồn lỗi (ít nhất 80% video mẫu trả 404)",
                     "Kiểm tra lại video và kênh gốc trước khi đề xuất đổi. Phải hỏi người dùng trước khi đổi kênh.")):
                if ds:
                    d[ma] = {"viec": f"{len(ds)} {viec}: " + " ".join(f"#{x['pid']}" for x in ds[:30]),
                             "de_xuat": lam, "loai": "theo_doi",
                             # 22/12: con ket thi giu ngay bat dau, truoc ghi lai ngay moi moi luot nen khong thay ket bao lau
                             "tu_ngay": (d.get(ma) or {}).get("tu_ngay") or f"{dt.date.today()}"}
                else:
                    d.pop(ma, None)   # het ket → tu dong tin
            cd.ghi(d)
        print("đã ghi cho_duyet + data/canh_ket/")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    chay()
