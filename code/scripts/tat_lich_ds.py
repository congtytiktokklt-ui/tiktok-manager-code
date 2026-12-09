"""TAT LICH theo danh sach nick (nguoi dung chot tung lan). Dung lai nick_chet.tat_lich (schedule_save enabled=False,
giu nguyen cau hinh, ne +-15 phut gio dang, doc lai DB). Ghi vao data/nick_chet/trang_thai.json de web hien + bat lai duoc.

    py -X utf8 scripts/tat_lich_ds.py 392,393 "ly do"          # THU: in nick + trang thai
    py -X utf8 scripts/tat_lich_ds.py 392,393 "ly do" --that   # tat that
07/12: tat 10 nick uk.* 0 view tuyet doi (nguoi dung: "tat lich 10 nick").
08/12: them --ngung = nick KHONG chet, nguoi dung chot ngung nuoi (vd bo FR/UK) → ghi loai="ngung", suc_khoe_nick xep "Ngừng nuôi".
"""
import sys, os, json, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import nick_chet as nc
from db_app import DB

ids = [int(x) for x in sys.argv[1].split(",")]; ly_do = sys.argv[2]; that = "--that" in sys.argv
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
ban = set(json.load(open(os.path.join(nc.DA, "data", "da_ban.json"), encoding="utf-8")) or []) if os.path.exists(os.path.join(nc.DA, "data", "da_ban.json")) else set()
tt = json.load(open(nc.TT, encoding="utf-8")) if os.path.exists(nc.TT) else {}
for pid in ids:
    r = c.execute("select s.enabled, f.name from profiles p left join profile_schedules s on s.profile_id=p.id left join folders f on f.id=p.folder_id where p.id=?", (pid,)).fetchone()
    if not r: print(f"#{pid}: khong co"); continue
    if "BÁN" in (r[1] or "").upper() or pid in ban or str(pid) in map(str, ban): print(f"#{pid}: ACC DA BAN — bo qua"); continue
    if not r[0]: print(f"#{pid}: lich da tat san"); continue
    if not that: print(f"#{pid}: se tat (folder {r[1]})"); continue
    kq, cfg = nc.tat_lich(pid)
    if kq == "ok":
        tt[str(pid)] = {"pid": pid, "ly_do": ly_do, "tat_luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "cau_hinh_cu": {k: cfg[k] for k in nc.NHAN if k in cfg}}
        if "--ngung" in sys.argv: tt[str(pid)].update(loai="ngung", da_xu_ly=True)   # da_xu_ly: nick_chet khong hoi lai
        json.dump(tt, open(nc.TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        nc.ghi(f"TẮT LỊCH #{pid}: {ly_do}")
    print(f"#{pid}: {kq}")
