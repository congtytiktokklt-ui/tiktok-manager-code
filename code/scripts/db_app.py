"""Đường dẫn profiles.db của Tiktok Manager, dùng chung cho mọi script, chạy được ở mọi máy.
- Có %APPDATA%\\tiktokmanager\\datadir.txt (app đã chuyển thư mục dữ liệu) -> <thư mục ghi trong đó>\\profiles.db
- Không có -> %APPDATA%\\tiktokmanager\\profiles.db (mặc định).
Luôn mở CHỈ ĐỌC (mode=ro): script quét không bao giờ ghi vào DB của app.
Dùng: from db_app import DB, ket_noi   ->   c = ket_noi()"""
import os, json, sqlite3, collections, datetime as dt

GOC =os.path.join(os.environ.get("APPDATA", ""), "tiktokmanager")


def thu_muc_du_lieu():
    f = os.path.join(GOC, "datadir.txt")
    if os.path.exists(f):
        with open(f, encoding="utf-8-sig") as fp:
            d = fp.readline().strip().strip('"').strip("'").strip()   # dòng đầu, bỏ BOM / ngoặc kép
        if d: return d
    return GOC


DB = os.path.join(thu_muc_du_lieu(), "profiles.db")


def ket_noi():
    if not os.path.exists(DB): raise SystemExit(f"KHÔNG thấy DB của app: {DB} (kiểm %APPDATA%\\tiktokmanager\\datadir.txt)")
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=15)
    con.execute("PRAGMA busy_timeout=15000")
    return con


def luot_dang_thanh_cong(c):
    """{pid: [giờ đăng UTC dạng '...+00:00']} các lượt đăng THÀNH CÔNG trong post_history, dùng tính HỤT.
    Profile đã bán được TÁI DÙNG cho nick mới (data/tai_dung.json, từ 14/11): chỉ tính từ 0h ngày tái dùng (giờ máy) —
    lượt đăng trước đó là của nick cũ đã bán, không có trên trang nick mới (15/11: 11 nick tái dùng bị báo hụt 26–52 sai)."""
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "tai_dung.json")
    tu = {}
    if os.path.exists(f):   # tuỳ chọn
        with open(f, encoding="utf-8") as fp:
            for k, v in json.load(fp).items():
                if v.get("ngay"): tu[int(k)] = dt.datetime.fromisoformat(v["ngay"]).astimezone(dt.timezone.utc).isoformat()
    ph = collections.defaultdict(list)
    for p, t in c.execute("select profile_id, posted_at from post_history where result = 'success'"):
        t = t.replace("Z", "+00:00")
        if t >= tu.get(p, ""): ph[p].append(t)
    return ph


if __name__ == "__main__":
    print("DB:", DB, "| có:", os.path.exists(DB))
