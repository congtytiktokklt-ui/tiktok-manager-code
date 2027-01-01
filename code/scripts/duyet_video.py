# -*- coding: utf-8 -*-
"""NUT DANG / BO / HUY CHO VIDEO TU LAM (01/01/2027, nguoi dung gat: "them nut Dang / Sua / Bo, chi dang khi ban bam").
Web admin (Nghien cuu → Lam video) goi qua web_key.luu. CHI ghi so data/m2_lich (hang_cho.json, bo.json), khong goi app.
Dang that: data/m2_lich/dang.py, task "dang video da duyet" phut 05 cac gio GIO. May tu chay (TTM_TU_DONG) bi tu choi: chi nguoi dung duoc gat.
"""
import contextlib, datetime as dt, json, os, re, shutil, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if DA not in sys.path: sys.path.insert(1, DA)
import video_tu_lam as v
from ghi_ben import ghi_json
LAU = 20 * 3600   # hai video cua mot nick cach nhau it nhat 20 gio
MUON = 240        # con duoi 4 phut thi khong huy nua: dang.py bat dau gui som 2 phut
LOI = {"cam": "TikTok đang cấm nick này đăng bài.", "loi": "Video chưa có tên bài và mô tả. Bấm Sửa để nhắn máy viết.", "tep": "Chưa thấy bản đủ nét để đăng. Bấm Sửa để nhắn máy kiểm.",
       "khac": "Bản để đăng không khớp bản bạn xem, có thể vừa dựng lại. Bấm Sửa để nhắn máy kiểm."}


@contextlib.contextmanager
def _khoa():
    """Web chinh va web phu la hai tien trinh: khoa ca doan doc + ghi so."""
    import msvcrt
    os.makedirs(v.LICH, exist_ok=True)
    with open(os.path.join(v.LICH, "duyet.lock"), "a+b") as f:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        try: yield
        finally: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def _nhat_ky(**k):
    with open(os.path.join(v.LICH, "duyet.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps({"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}", **k}, ensure_ascii=False) + "\n")


def _noi(luc): return f"{luc:%H:%M} ngày {luc:%d/%m}"


def _so():
    p = os.path.join(v.LICH, "hang_cho.json")
    with open(p, encoding="utf-8") as f: d = json.load(f)
    if not isinstance(d.get("ds"), list): raise ValueError("so dang sai dang")
    return p, d


def _dang(x, nay):
    if x["kt"]: return {"ok": False, "tb": LOI[x["kt"]]}
    p, d = _so(); thu = os.path.dirname(x["duong"]); ten = os.path.basename(thu)
    luc = v.gio_toi(x["nick"], d["ds"], nay)
    dich = os.path.join(thu, f"dang_{ten}.mp4"); tam = dich + ".tam"   # chep rieng: dung lai ra.mp4 sau khi gat cung khong doi ban se dang
    shutil.copyfile(os.path.join(thu, "ra.mp4"), tam); os.replace(tam, dich)
    d["ds"].append({"ma": f"{ten}_{x['ma']}", "nick": x["nick"], "luc": f"{luc:%Y-%m-%d %H:%M}", "duyet": True, "ghi_chu": f"nguoi dung bam Dang tren web {dt.datetime.now():%d/%m %H:%M}",
                    "tep": os.path.relpath(dich, DA).replace("\\", "/"), **x["loi"]})
    ghi_json(p, d, 10); return {"ok": True, "tb": f"Đã hẹn đăng lên #{x['nick']} lúc {_noi(luc)}. Đổi ý thì bấm Huỷ trước giờ đó."}


def _huy(ma, nay):
    p, d = _so(); x = next((y for y in d["ds"] if y.get("ma") == ma), None)
    if not x: return {"ok": False, "tb": "Bài này không còn trong danh sách hẹn."}
    luc = dt.datetime.strptime(x["luc"], "%Y-%m-%d %H:%M")
    if os.path.exists(os.path.join(v.LICH, "da_gui", ma + ".json")) or luc.timestamp() - nay < MUON: return {"ok": False, "tb": "Bài đã hoặc sắp gửi lên TikTok, không huỷ được nữa."}
    d["ds"].remove(x); ghi_json(p, d, 10); _nhat_ky(viec="bai_huy", bai=x); return {"ok": True, "tb": "Đã huỷ, bài sẽ không đăng."}


def lam(f: dict) -> dict:
    """f = {viec: vd_dang | vd_bo | vd_lay | vd_huy, ma, luc}. luc = ban nguoi dung dang nhin, khac ban hien co thi tu choi."""
    from tool_profile.bao_ve_kenh import kieu_tu_dong
    if kieu_tu_dong(): return {"ok": False, "tb": "Máy tự chạy không được duyệt video thay người dùng."}
    viec, ma, nay = f.get("viec", ""), f.get("ma", ""), time.time()
    if not re.fullmatch(r"[\w-]{1,80}", ma): return {"ok": False, "tb": "Không rõ video nào. Mở lại trang rồi thử lại."}
    try:
        with _khoa():
            if viec == "vd_huy": r = _huy(ma, nay)
            else:
                d = v.cho_web() or {}
                if d.get("loi"): return {"ok": False, "tb": "Chưa đọc được sổ đăng, chưa làm gì. Thử lại sau vài phút."}
                x = next((y for y in (d.get("cu") if viec == "vd_lay" else d.get("cho")) or [] if y["ma"] == ma), None)
                if not x or str(int(x["luc"])) != f.get("luc"): return {"ok": False, "tb": "Video này vừa đổi hoặc đã xử lý. Xem lại danh sách mới rồi bấm lại."}
                if viec == "vd_dang": r = _dang({**x, "duong": os.path.join(DA, x["tep"])}, nay)
                elif viec in ("vd_bo", "vd_lay"):
                    p = os.path.join(v.LICH, "bo.json"); bo = {k: y for k, y in v._doc(p, {}).items() if k != ma}
                    if viec == "vd_bo": bo[ma] = int(x["luc"])
                    ghi_json(p, bo, 10); r = {"ok": True, "tb": "Đã bỏ, video sẽ không đăng. Tệp vẫn còn, lấy lại được." if viec == "vd_bo" else "Đã đưa video về danh sách chờ bạn."}
                else: return {"ok": False, "tb": "Lệnh lạ."}
            if r["ok"]: _nhat_ky(viec=viec, ma=ma, tb=r["tb"])
            return r
    except (OSError, ValueError, KeyError) as e:
        print("duyet video:", type(e).__name__, e); return {"ok": False, "tb": "Chưa ghi được sổ đăng, chưa hẹn gì. Thử lại sau vài phút."}


if __name__ == "__main__": sys.exit(__doc__)
