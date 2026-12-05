"""Bảng tổng hợp toàn bộ profile ra Excel (KHÔNG mật khẩu). CHỈ ĐỌC DB của app + file quét follower mới nhất.
Chạy được ở mọi máy. Dùng sau mỗi lần QUÉT HẰNG NGÀY để có 1 file xem nhanh / lọc / gửi nội bộ.

    python -X utf8 scripts/xuat_bang_tong.py                       # dùng quet_*.jsonl mới nhất
    python -X utf8 scripts/xuat_bang_tong.py data/sheet_tt_us/quet_2411.jsonl

Ra: Desktop\\bang_tong_<ddmm>.xlsx (ghi đè file cùng ngày; Excel đang mở file đó thì lỗi → đóng rồi chạy lại).
Cột: ID, tên profile, folder, @, follower, tăng (so lần quét trước, cùng nick), tim, video công khai, đã đăng OK (app),
     hụt (= đã đăng − công khai − đã xoá tay), lịch, giờ đăng, kênh nguồn, video chờ, bài OK cuối, đã bán, ghi chú app.
"""
import glob, json, os, sys, unicodedata
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
from db_app import ket_noi, luot_dang_thanh_cong
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def doc_quet(f):
    kq = {}
    for d in open(f, encoding="utf-8"):
        if d.strip():
            x = json.loads(d); kq[int(x["pid"])] = x
    return kq


quet = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
f_moi = sys.argv[1] if len(sys.argv) > 1 else (quet[-1] if quet else None)
moi = doc_quet(f_moi) if f_moi else {}
truoc = [f for f in quet if os.path.abspath(f) != os.path.abspath(f_moi or "") and os.path.getmtime(f) < os.path.getmtime(f_moi or quet[-1])]
cu = doc_quet(truoc[-1]) if truoc else {}
c = ket_noi()
fo = dict(c.execute("select id, name from folders"))
fb = {i for i, n in fo.items() if "BÁN" in unicodedata.normalize("NFC", n or "").upper()}
f_ban = os.path.join(DA, "data", "da_ban.json")
ban = {int(k) for k in json.load(open(f_ban, encoding="utf-8"))} if os.path.exists(f_ban) else set()
xoa = json.load(open(os.path.join(DA, "data", "xoa_tay.json"), encoding="utf-8")) if os.path.exists(os.path.join(DA, "data", "xoa_tay.json")) else {}
lich = {p: (en, url, ts) for p, en, url, ts in c.execute("select profile_id, enabled, youtube_url, time_slots from profile_schedules")}
cho = dict(c.execute("select profile_id, count(*) from channel_videos where status='pending' group by profile_id"))
ok_cuoi = dict(c.execute("select profile_id, max(posted_at) from post_history where result='success' group by profile_id"))
dang = luot_dang_thanh_cong(c)

wb = Workbook(); ws = wb.active; ws.title = "Tổng"
cot = ["ID", "Tên profile", "Folder", "@", "Follower", "Tăng", "Tim", "Video công khai", "Đã đăng OK", "Hụt",
       "Lịch", "Giờ đăng", "Kênh nguồn", "Video chờ", "Bài OK cuối", "Đã bán", "Ghi chú app"]
ws.append(cot)
for o in ws[1]: o.font = Font(bold=True, color="FFFFFF"); o.fill = PatternFill("solid", fgColor="305496")
n = 0
for p, ten, fid, ta, note in c.execute("select id, name, folder_id, tiktok_account, coalesce(note,'') from profiles where deleted_at is null order by id"):
    try: u = (json.loads(ta or "{}").get("user") or {}).get("uniqueId") or ""
    except ValueError: u = ""
    q, qc = moi.get(p, {}), cu.get(p, {})
    fl = q.get("fl"); tang = (fl - qc["fl"]) if isinstance(fl, int) and isinstance(qc.get("fl"), int) else None
    vid = q.get("vid")
    if q.get("luc"):   # cùng cách tính với soi_video_an.py: lượt OK tới 30 phút trước lúc đọc nick đó
        moc = (dt.datetime.fromisoformat(q["luc"].replace("Z", "+00:00")) - dt.timedelta(minutes=30)).isoformat()
        da = sum(1 for t in dang.get(p, []) if t < moc)
    else:
        da = len(dang.get(p, [])) if u else None
    hut = (da - vid - (xoa.get(str(p), {}).get("so", 0) or 0)) if isinstance(vid, int) and da is not None else None
    en, url, ts = lich.get(p, (None, "", "[]"))
    gio = ", ".join(json.loads(ts or "[]"))
    oc = dt.datetime.fromisoformat(ok_cuoi[p].replace("Z", "+00:00")).astimezone().strftime("%d/%m %H:%M") if p in ok_cuoi else ""
    ws.append([p, ten, fo.get(fid, fid), ("@" + u) if u else "", fl, tang, q.get("tim"), vid, da, hut,
               "bật" if en else ("tắt" if en is not None else "chưa có"), gio, url or "", cho.get(p, 0), oc,
               "ĐÃ BÁN" if (p in ban or fid in fb) else "", note[:200]])
    n += 1
for i, w in enumerate([6, 16, 16, 24, 10, 8, 10, 9, 9, 6, 8, 14, 45, 9, 12, 9, 40], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "B2"; ws.auto_filter.ref = ws.dimensions
ra = os.path.join(os.path.expanduser("~"), "Desktop", f"bang_tong_{dt.date.today():%d%m}.xlsx")
wb.save(ra)
print(f"{n} profile → {ra}\nFollower lấy từ: {f_moi or '(chưa có file quét)'}; so với: {truoc[-1] if truoc else '(không có lần trước)'}")
