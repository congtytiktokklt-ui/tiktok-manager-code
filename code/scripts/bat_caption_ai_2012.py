"""BAT CAPTION AI cho nick dang bat lich ma chua dung (20/12/2026, nguoi dung duyet sau danh gia doi).

Vi sao: thi nghiem ai0912 (chia ngau nhien md5, cung tuoi, cung 2 bai/ngay) — chap so TRUOC/SAU: nhom AI +7,1 fl/nick/ngay
vs nhom tat AI +0,3 (t=3,1; trung vi +0,70 vs +0,01). Truoc day bi cham "ngang" vi chi so chinh la view.
Lam: nick BAT lich + use_ai_content=0 → useAiContent=True, aiTargetLang=en (giu nguyen moi truong khac cua lich).
Giu DOI CHUNG 30 nick (md5 nho nhat) de do tiep → data/thi_nghiem/caption_ai_2012.json.
Ne: ±15 phut quanh khung dang cua chinh nick (lan sau chay lai se lam), nick phien khac dang giu (khoa_viec), folder BAN.

    py -X utf8 scripts/bat_caption_ai_2012.py           # THU: in ke hoach
    py -X utf8 scripts/bat_caption_ai_2012.py --that    # schedule_get → schedule_save → doc lai DB
"""
import datetime as dt
import hashlib, json, os, sys, time

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, khoa_viec
from mcp import call
from dieu_tiet_bai import NHAN

THAT = "--that" in sys.argv
SO_DOI_CHUNG = 30
TEP = os.path.join(DA, "data", "thi_nghiem", "caption_ai_2012.json")
c = db_app.ket_noi()


def gan_gio_dang(slots_json, phut=15):
    bay_gio = dt.datetime.now(); m = bay_gio.hour * 60 + bay_gio.minute
    try: slots = json.loads(slots_json or "[]")
    except ValueError: return True
    for s in slots:
        try: h, p = map(int, str(s).split(":")[:2])
        except ValueError: continue
        d = abs(m - (h * 60 + p)); d = min(d, 1440 - d)
        if d <= phut: return True
    return False


ds = c.execute("select s.profile_id, s.time_slots, coalesce(f.name,'') from profile_schedules s join profiles p on p.id=s.profile_id "
               "left join folders f on f.id=p.folder_id where s.enabled=1 and coalesce(s.use_ai_content,0)=0").fetchall()
ds = [(pid, sl) for pid, sl, fo in ds if "BÁN" not in fo.upper()]
ds.sort(key=lambda r: hashlib.md5(f"cap_ai_2012_{r[0]}".encode()).hexdigest())
cu = json.load(open(TEP, encoding="utf-8")) if os.path.exists(TEP) else {}
doi_chung = cu.get("C") or [pid for pid, _ in ds[:SO_DOI_CHUNG]]
lam = [(pid, sl) for pid, sl in ds if pid not in set(doi_chung)]
giu = {n for x in khoa_viec._doc() for n in x.get("nick", [])} if hasattr(khoa_viec, "_doc") else set()
bo_gio = [pid for pid, sl in lam if gan_gio_dang(sl)]
bo_khoa = [pid for pid, _ in lam if pid in giu]
lam = [(pid, sl) for pid, sl in lam if pid not in bo_gio and pid not in bo_khoa]
print(f"Nick bat lich chua AI: {len(ds)} | doi chung giu tat: {len(doi_chung)} | se bat: {len(lam)} | "
      f"bo vi sat gio dang: {len(bo_gio)} {bo_gio[:15]} | bo vi phien khac giu: {bo_khoa}")
if not THAT:
    print("THU — them --that de lam."); sys.exit()

ok, sai = [], []
for pid, _ in lam:
    try:
        cfg = json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]
        p = {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}, "useAiContent": True, "aiTargetLang": "en"}
        call("schedule_save", p); time.sleep(0.4)
        r = db_app.ket_noi().execute("select use_ai_content, enabled, time_slots from profile_schedules where profile_id=?", (pid,)).fetchone()
        (ok if r and r[0] == 1 and r[1] == 1 and json.loads(r[2]) == cfg.get("timeSlots") else sai).append(pid)
    except Exception as e:
        sai.append(pid); print(f"#{pid} loi: {e}")
T = sorted(set(cu.get("T", [])) | set(ok))
os.makedirs(os.path.dirname(TEP), exist_ok=True)
json.dump({"mo_ta": "Bat caption AI (ai0912 thang FL) — C giu tat AI de do tiep", "bat_dau": cu.get("bat_dau") or dt.date.today().isoformat(),
           "T": T, "C": doi_chung, "sai": sai}, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"XONG: bat AI {len(ok)} | sai {len(sai)} {sai[:20]} | ghi {TEP}")
