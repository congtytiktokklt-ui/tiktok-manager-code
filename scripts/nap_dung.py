"""NAP VIDEO DUNG CACH + GIU NGUYEN CAU HINH LICH (01/12). Dung chung cho buoi_sang 1c va uu_tien_short.py.

Bai hoc da gom vao day:
  - Muon nap SHORTS-ONLY phai import contentType='both' + luong nap68.diet_videos giet yt-dlp doc tab /videos
    (import contentType='short' ra 0 short, gan nhan sai — lessons 30/11).
  - Moi lan import 'both' app LAT content_type cua lich sang 'both' split=False → PHAI luu lai cau hinh cu ngay sau do (lessons 01/12).
  - Import sap xep LAI ca hang cho theo postOrder (popular/newest) → khong the nap short truoc roi them video dai sau ma giu short
    dung dau. Muon "short truoc" thi hang cho chi gom short cho toi khi gan het (xem uu_tien_short.py).

    from nap_dung import nap
    nap(pid, "short")   # chi short (giet /videos)
    nap(pid, "both")    # short + video dai
"""
import json, os, sys, threading, time
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
from mcp import call, may
import db_app
import nap68

NHAN = ["enabled", "youtubeUrl", "timeSlots", "caption", "hashtags", "contentType", "videoSource", "folderPath", "useAiContent",
        "aiTargetLang", "postOrder", "minViews", "maxViews", "splitEnabled", "splitMode", "splitPartCount", "splitOverMinutes",
        "splitPartMinutes", "forceMinDuration", "splitRandomOne"]
_khoa = threading.Lock()


def cau_hinh(pid):
    return json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]


def hang_cho(pid):
    c = db_app.ket_noi()
    return dict(c.execute("select video_type, count(*) from channel_videos where profile_id=? and auto=0 and status='pending' group by 1",
                          (pid,)).fetchall())


def tra_cau_hinh(pid, cfg):
    call("schedule_save", {"profile": pid, **{k: cfg[k] for k in NHAN if k in cfg}}); time.sleep(0.5)
    r = db_app.ket_noi().execute("select content_type, split_enabled, split_random_one, post_order, time_slots from profile_schedules where profile_id=?",
                                 (pid,)).fetchone()
    ok = (r[0] == cfg.get("contentType") and bool(r[1]) == bool(cfg.get("splitEnabled")) and r[3] == cfg.get("postOrder")
          and json.loads(r[4] or "[]") == cfg.get("timeSlots"))
    return ok, r


def nap(pid, kieu, xoa_truoc=False):
    """→ dict(truoc, sau, cau_hinh_ok). kieu: 'short' | 'both'."""
    with _khoa:
        cfg = cau_hinh(pid); truoc = hang_cho(pid)
        if xoa_truoc: may.json_tool("schedule_videos", {"profile": pid, "action": "clear"}); time.sleep(2)
        if kieu == "short":
            nap68.dung.clear(); t = threading.Thread(target=nap68.diet_videos, daemon=True); t.start()
            try: nap68.nap(may, pid)
            finally: nap68.dung.set(); time.sleep(0.5)
        else:
            nap68.nap(may, pid)
        ok, r = tra_cau_hinh(pid, cfg)
        return {"truoc": truoc, "sau": hang_cho(pid), "cau_hinh_ok": ok, "db": r}
