"""KENH CU CO THAT SU HET VIDEO KHONG (25/12/2026, nguoi dung: "kenh nguon them video nhung ban khong biet la quyet dinh doi kenh").
Truoc: luat het video chi nhin so video cho TRONG APP. Nap lai kenh cu bi loi, hoac app chua nap video dai (#328: 8 short cho, kenh con 588
video dai) → van tinh la het → doi kenh oan. Gio: doc THANG kenh tren YouTube roi moi cho doi. Chi doc, khong ghi gi vao app.

    py -X utf8 scripts/kenh_con_video.py 328 38        # xem ket luan tung nick
    from kenh_con_video import xem                     # → {"het": bool, "ly_do": str, ...}
GIU kenh (het=False) khi: khong doc duoc kenh | con du video app chua nap | kenh van ra deu (>= nua so bai nick dang moi ngay).
"""
import datetime as dt, json, os, re, subprocess, sys, time, urllib.request
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

DU = 9            # giong NGUONG cua doi_kenh_het_video
NHIP_GIU = 0.5    # kenh ra >= 50% so bai/ngay cua nick thi giu
TRONG_THAT = ("does not have a", "HTTP Error 404", "does not exist", "has been terminated", "This channel is not available")


def goc_kenh(url):
    m = re.search(r"youtube\.com/(@[^/?#]+|channel/[^/?#]+|c/[^/?#]+|user/[^/?#]+)", url or "")
    return f"https://www.youtube.com/{m[1]}" if m else None


def doc_tab(goc, tab):
    """→ (danh sach id, channel_id). None = KHONG doc duoc (mang, YouTube chan) — khac voi [] = kenh trong that."""
    from ap_dung_2110 import YT
    try:
        r = subprocess.run([YT, "--flat-playlist", "--print", "%(id)s %(playlist_channel_id)s", "--no-warnings", "-q", f"{goc}/{tab}"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, creationflags=0x08000000)
    except Exception:
        return None, None
    dong = [l.split() for l in r.stdout.splitlines() if l.strip()]
    if r.returncode != 0:   # doc do dang cung tinh la khong doc duoc, tru khi YouTube noi ro kenh/tab khong co
        return ([], None) if not dong and any(x in (r.stderr or "") for x in TRONG_THAT) else (None, None)
    return [d[0] for d in dong], next((d[1] for d in dong if len(d) > 1 and d[1].startswith("UC")), None)


def doc_kenh(goc, tabs, lan=2):
    """Doc 'lan' lan roi gop: YouTube co luc tra danh sach THIEU ma khong bao loi (25/12 @Army_Vibes_YT: 19 roi 49). Lan nao hong → None."""
    ids, cid = {}, None
    for i in range(lan):
        if i: time.sleep(3)
        for tab in tabs:
            them, k = doc_tab(goc, tab)
            if them is None: return None, None
            ids.update(dict.fromkeys(them)); cid = cid or k
    return list(ids), cid


def ngay_ra(cid):
    """[(id, ngay dang)] toi da 15 video moi nhat. None = khong doc duoc."""
    try:
        with urllib.request.urlopen(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", timeout=20) as r: x = r.read().decode("utf-8", "replace")
    except Exception:
        return None
    return [(a, dt.datetime.fromisoformat(b)) for a, b in
            re.findall(r"<entry>.*?<yt:videoId>(.*?)</yt:videoId>.*?<published>(.*?)</published>", x, re.S)]


def ngay_du_phong(ids):
    """29/12: trang RSS cua YouTube tra 503 ca buoi → nick het video bi 'giu kenh' mai (#255 #409). Doc ngay 3 Shorts dau tab (moi nhat) bang yt-dlp.
    Chi dung khi CA 3 doc duoc va deu cu hon 30 ngay (kenh nghi that). Con lai → None = chua ro, giu kenh nhu cu."""
    from ap_dung_2110 import YT
    ra = []
    for i in ids[:3]:
        try:
            r = subprocess.run([YT, "--print", "%(upload_date)s", "--no-warnings", "-q", "--skip-download", f"https://www.youtube.com/watch?v={i}"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, creationflags=0x08000000)
            ra.append((i, dt.datetime.strptime(r.stdout.strip(), "%Y%m%d").replace(tzinfo=dt.timezone.utc)))
        except Exception: return None
    gan = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)
    return ra if ra and all(n < gan for _, n in ra) else None


def nhip(ds, ids, bay=None):
    """So video/ngay kenh ra trong 30 ngay qua, chi tinh dung loai nick dang (co trong ids)."""
    bay = bay or dt.datetime.now(dt.timezone.utc)
    tuoi = [(bay - n).total_seconds() / 86400 for a, n in ds if a in ids]
    gan = [t for t in tuoi if t <= 30]
    if not gan: return 0.0
    return len(gan) / (max(max(gan), 1) if len(ds) >= 15 and len(gan) == len(tuoi) else 30)   # feed day 15 = chi thay mot doan ngan


def ket_luan(cho, bai_ngay, ids, biet, ds_ngay, DU=DU):
    chua = [i for i in ids if i not in biet]
    if cho >= DU: return {"het": False, "ly_do": f"nick còn {cho} video chờ trong app", "chua_nap": len(chua)}
    if chua and cho + len(chua) >= DU:
        return {"het": False, "ly_do": f"kênh cũ còn {len(chua)} video app chưa nạp", "chua_nap": len(chua)}
    if not ids: return {"het": True, "ly_do": "kênh cũ không còn video nào", "chua_nap": 0}
    if ds_ngay is None: return {"het": False, "ly_do": "không đọc được ngày ra video của kênh cũ, lượt sau xem lại", "chua_nap": len(chua)}
    n = nhip(ds_ngay, set(ids))
    if n >= NHIP_GIU * max(bai_ngay, 1):
        return {"het": False, "ly_do": f"kênh cũ vẫn ra đều {n:.1f} video/ngày", "chua_nap": len(chua), "nhip": round(n, 2)}
    return {"het": True, "ly_do": f"kênh cũ hết thật: {len(ids)} video, còn {cho + len(chua)} chưa đăng, ra {n:.1f} video/ngày", "chua_nap": len(chua), "nhip": round(n, 2)}


def dem_tep_san(c, pid, cho):
    """01/01: nick dang tu tep tai san con dong 'pending' cua video da dang (#427: 52 dong, that 21) → luon 'GIU KENH', khong bao gio doi. → (so video that, muc du)."""
    try: k = json.load(open(os.path.join(os.path.dirname(S), "data", "kenh_chi_dinh.json"), encoding="utf-8")).get(str(pid)) or {}
    except (OSError, ValueError): k = {}
    if k.get("dem_moi") and not k.get("xong"):
        import doi_kenh_het_video as hv
        return hv.video_moi(c, pid), max(DU, k.get("nguong", 5))
    t = c.execute("select video_source, folder_path from profile_schedules where profile_id=?", (pid,)).fetchone()
    if t[0] == "local" and "tai_san" in (t[1] or ""):
        import tai_san
        return tai_san.con_that(pid), DU
    return cho, DU


def xem(pid):
    import db_app
    c = db_app.ket_noi()
    try:
        r = c.execute("select youtube_url, content_type, time_slots from profile_schedules where profile_id=?", (pid,)).fetchone()
        if not r: return {"het": False, "ly_do": "không thấy lịch của nick"}
        cho = c.execute("select count(*) from channel_videos v join profile_schedules s on s.profile_id=v.profile_id where v.profile_id=? and v.auto=0 and v.status='pending' and (v.source='youtube' or s.video_source='local')", (pid,)).fetchone()[0]
        biet = {x[0] for x in c.execute("select video_id from channel_videos where profile_id=? union select video_id from post_history where profile_id=? and result='success'", (pid, pid))}
        cho, du = dem_tep_san(c, pid, cho)
    finally: c.close()
    goc = goc_kenh(r[0])
    if not goc: return {"het": False, "ly_do": f"không nhận ra link kênh cũ {r[0]!r}"} if r[0] else {"het": True, "ly_do": "nick chưa có kênh"}
    ids, cid = doc_kenh(goc, {"short": ("shorts",), "video": ("videos",)}.get(r[1], ("shorts", "videos")))
    if ids is None: return {"het": False, "ly_do": "không đọc được kênh cũ trên YouTube, lượt sau xem lại"}
    ds_ngay = ngay_ra(cid) if cid else None
    if ds_ngay is None and r[1] == "short" and cho + len([i for i in ids if i not in biet]) < du: ds_ngay = ngay_du_phong(ids)
    return ket_luan(cho, len(json.loads(r[2] or "[]")), ids, biet, ds_ngay, du)


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    for p in sys.argv[1:]:
        k = xem(int(p)); print(f"#{p}: {'HẾT' if k['het'] else 'GIỮ KÊNH'} — {k['ly_do']}")
