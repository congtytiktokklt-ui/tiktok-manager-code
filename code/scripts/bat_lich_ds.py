"""BAT LAI LICH theo danh sach nick (nguoi dung chot tung lan) — chieu nguoc cua tat_lich_ds.py (08/12/2026).
schedule_save giu nguyen MOI field cua cau hinh hien tai, chi enabled=True; ne +-15 phut quanh gio dang; doc lai DB.
Bo nick khoi data/nick_chet/trang_thai.json (de suc_khoe_nick / nick_chet khong coi la nick tat nua), ghi log nick_chet.

    py -X utf8 scripts/bat_lich_ds.py 57,66 "ly do"          # THU: in nick + trang thai
    py -X utf8 scripts/bat_lich_ds.py 57,66 "ly do" --that   # bat that
08/12: bat lai 10 nick FR da doi IP sang My (thi nghiem data/thi_nghiem_fr_sang_my_0812.json).
"""
import sys, os, json, sqlite3, time, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import nick_chet as nc
import soi_studio as ss
from mcp import call
from db_app import DB

ids = [int(x) for x in sys.argv[1].split(",")]; ly_do = sys.argv[2]; that = "--that" in sys.argv
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
ban = set(map(str, json.load(open(os.path.join(nc.DA, "data", "da_ban.json"), encoding="utf-8")) or [])) \
    if os.path.exists(os.path.join(nc.DA, "data", "da_ban.json")) else set()
for pid in ids:
    r = c.execute("select s.enabled, f.name from profiles p left join profile_schedules s on s.profile_id=p.id "
                  "left join folders f on f.id=p.folder_id where p.id=? and p.deleted_at is null", (pid,)).fetchone()
    if not r: print(f"#{pid}: khong co / chua co lich"); continue
    if "BÁN" in (r[1] or "").upper() or str(pid) in ban: print(f"#{pid}: ACC DA BAN — bo qua"); continue
    if r[0]: print(f"#{pid}: lich dang bat san"); continue
    cfg = json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]
    if not cfg.get("youtubeUrl") and not cfg.get("folderPath"): print(f"#{pid}: lich khong co nguon video — bo qua"); continue
    if ss.sat_gio_dang(cfg.get("timeSlots") or [], 15): print(f"#{pid}: hoan (sat gio dang)"); continue
    if not that: print(f"#{pid}: se bat (folder {r[1]}, gio {cfg.get('timeSlots')})"); continue
    call("schedule_save", {"profile": pid, **{k: cfg[k] for k in nc.NHAN if k in cfg}, "enabled": True}); time.sleep(0.5)
    r2 = sqlite3.connect(f"file:{DB}?mode=ro", uri=True).execute(
        "select enabled, time_slots from profile_schedules where profile_id=?", (pid,)).fetchone()
    kq = "ok" if r2 and r2[0] == 1 and json.loads(r2[1] or "[]") == cfg.get("timeSlots") else f"LOI DB {r2}"
    if kq == "ok":
        tt = json.load(open(nc.TT, encoding="utf-8")) if os.path.exists(nc.TT) else {}
        if tt.pop(str(pid), None) is not None:
            json.dump(tt, open(nc.TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        nc.ghi(f"BẬT LẠI LỊCH #{pid}: {ly_do}")
    print(f"#{pid}: {kq}")
