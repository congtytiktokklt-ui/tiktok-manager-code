"""22/12 (nguoi dung "duyet het"): #275 M1 @briggsyshorts het video → @thecatchlife (cau ca, 200 Shorts). Chay 1 lan bang task, cho khoa so kenh nha.
    py -X utf8 scripts/doi_kenh_275_2212.py          # THU: kiem dieu kien
    py -X utf8 scripts/doi_kenh_275_2212.py --that
"""
import json, os, subprocess, sys, threading, time
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import doi_kenh_1nick as d, khoa_viec as kv, kho_kenh, db_app
m = d.m
PID, H, CID = 275, "@thecatchlife", "UCBbXfVV-634rSy-LQHMTvxA"
PHIEN, VIEC = "chat-9e2c9b04cc2a", "Gan kenh #275"
TEPS = ["data/kenh_youtube.json", "data/doi_kenh_1nick_tt.json", "data/tim_link_2110/link_DA_DUNG.txt"]


def cho_duyet(*a): subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), *a, "--khong-day"], cwd=d.DA)


def kiem():
    n = d.nick(PID); k = m.kiem_truoc(db_app.ket_noi(), {"pid": PID}, m.da_ban())
    if not n or k.get("loi"): return n, "không thấy nick/lịch"
    if "briggsyshorts" not in (n["url_cu"] or ""): return n, f"kênh đã khác lúc duyệt: {n['url_cu']}"
    if k["canh"]: return n, "; ".join(k["canh"])
    if k["cho"]: return n, f"đã có lại {k['cho']} video chờ"
    app = kho_kenh.kenh_trong_app()
    if H in app or f"channel/{CID}".lower() in app: return n, "kênh vừa bị nick khác dùng"
    if d.dem_shorts(H) < d.IT_NHAT: return n, "kênh không đủ Shorts"
    ok, loi = d.thu_truoc(H)
    return n, "" if ok else f"thử tải lỗi: {loi}"


def main(that):
    if not that:
        n, loi = kiem(); print("THỬ:", n, loi or "ĐẠT → sẽ gắn " + H); return 0
    het = time.time() + 3 * 3600
    while not kv.giu(PHIEN, VIEC, [PID], TEPS, 1):
        if time.time() > het:
            cho_duyet("loai", "nguon_275_cau_ca_2212", "quyet"); print("Hết 3 giờ chờ khoá"); return 1
        time.sleep(60)
    kq = "lỗi giữa chừng"
    try:
        n, kq = kiem()
        if not kq:
            x = dict(pid=PID, tiktok=n["tiktok"], handle=H, kenh=f"https://www.youtube.com/{H}/shorts", chia=False, channel_id=CID,
                     ten_kenh="The Catch Life", sub=19100, quoc_gia="", chu_de=n["chu_de_cu"], muc="kho")
            tt = json.load(open(m.TT, encoding="utf-8")) if os.path.exists(m.TT) else {}
            tt.pop(str(PID), None)
            from mcp import may
            threading.Thread(target=m.nap68.diet_videos, daemon=True).start()
            try: m.mot_nick(x, tt, may)
            finally: m.nap68.dung.set()
            t = tt.get(str(PID), {})
            if t.get("luu") == "ok": d.ghi_so(x, t, "hết video, người dùng duyệt 22/12")
            m.luu_tt(tt)
            print(json.dumps(t, ensure_ascii=False))
            kq = "" if t.get("xong") else f"đổi chưa trọn: {t.get('loi') or t.get('canh')} (lịch có thể đang TẮT)"
    except Exception as e: kq = f"{type(e).__name__}: {e}"[:200]; print(kq)
    finally: kv.tha(PHIEN, VIEC)
    if not kq:
        cho_duyet("xong", "nguon_275_cau_ca_2212", f"Đã đổi #275 sang {H} (câu cá), lịch bật lại, thử tải được."); print("XONG"); return 0
    cho_duyet("them", "nguon_275_cau_ca_2212", f"M1 #275 (câu cá) chưa đổi được kênh: {kq}", f"Kiểm lỗi rồi gắn lại {H}, kiểm lịch đang bật hay tắt.")
    return 1


if __name__ == "__main__": sys.exit(main("--that" in sys.argv))
