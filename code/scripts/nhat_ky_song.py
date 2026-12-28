"""NHAT KY SONG tren trang Hom nay (25/12/2026, nguoi dung: "cho tôi làm việc nắm thông tin từ xa qua web").
Ba phan cua MAY NAY: dang lam gi · hom nay da tu lam gi · dang ket gi. Chi doc tep ket qua that cua tung viec (khong tin ma thoat task), 0 luot AI.
Moi nguon hong thi bo rieng nguon do. Loi hien cho moi nguoi xem web → KHONG dua ten cuoc chat, mat khau, duong dan tep vao day.

    py -X utf8 scripts/nhat_ky_song.py        # in ra xem
"""
from __future__ import annotations

import datetime as dt, json, os, sys, time
from contextlib import closing
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
# ten phien / viec trong khoa_viec → loi de doc. Khong khop → "Claude đang làm việc được giao"
VIEC = (("dang-bu", "Đang đăng bù bài lỗi"), ("tai-san", "Đang tải sẵn video"), ("tai-truoc", "Đang tải sẵn video"), ("beta", "Đang ghép bài dài cho nick beta"),
        ("video-hot", "Đang nạp video nhiều lượt xem"), ("nick-moi", "Đang đăng nhập nick mới"), ("gemini", "Gemini đang soát kho kênh"), ("web_gemini", "Đang lưu kênh bạn chọn"),
        ("doi-kenh", "Đang đổi kênh cho nick đứng"), ("ho-so", "Đang đổi hồ sơ nick mới"), ("nang-cap", "Đang áp bản nâng cấp"))


def _json(*p, mac=None):
    try:
        with open(os.path.join(DA, "data", *p), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {} if mac is None else mac


def _gio(ts: float) -> str: return dt.datetime.fromtimestamp(ts).strftime("%H:%M")


def dang(luc: float) -> list[dict]:
    ra = []
    try:
        import db_app
        with closing(db_app.ket_noi()) as c: r = c.execute("select max(posted_at) from post_history where result='success'").fetchone()[0]
        t = dt.datetime.fromisoformat(r.replace("Z", "+00:00")).timestamp(); phut = int((luc - t) / 60)
        ra.append({"chu": "Đăng bài theo lịch" if phut < 30 else "Chưa lên được bài mới", "nho": f"Bài gần nhất lên lúc {_gio(t)}" + (f", {phut} phút trước" if phut >= 5 else ""), "xau": phut >= 30})
    except Exception: pass
    x = next((v for v in reversed(_json("tu_xu_ly", "so.json").get("viec") or []) if v.get("tt") == "dang"), None)
    if x: ra.append({"chu": "AI đang tự xử lý: " + x["ten"], "nho": "Từ " + _gio(x["luc"]), "chat": x.get("chat")})
    n = next((v for v in _json("nang_cap", "so.json").get("ds") or [] if v.get("tt") == "lam" and luc - v["luc"] < 4 * 3600), None)
    if n: ra.append({"chu": "AI đang soạn bản nâng cấp đêm", "nho": "Từ " + _gio(n["luc"])})
    g = next((v for v in _json("gemini_yt", "hang_doi.json").get("ds") or [] if v.get("trang_thai") == "dang_chay" and str(v.get("chay_luc") or "") > dt.datetime.fromtimestamp(luc - 5400).isoformat()), None)
    if g and os.path.exists(os.path.join(DA, "data", "gemini_yt", "hang_doi_dang_chay.json")): ra.append({"chu": "Gemini đang tìm kênh, ngách mới", "nho": str(g.get("noi_dung") or "")[:90]})
    hom = dt.datetime.fromtimestamp(luc).isoformat(timespec="seconds"); thay = set()
    for v in _json("khoa_viec.json", mac=[]):
        if str(v.get("het", "")) <= hom: continue
        ten = str(v.get("phien") or "")
        if ten.startswith("chat-") and x and ten[5:] == x.get("chat"): continue
        chu = next((c for k, c in VIEC if k in ten.lower()), "Claude đang làm việc được giao")
        if chu not in thay: thay.add(chu); ra.append({"chu": chu, "nho": ""})
    return ra


def xong(luc: float) -> list[dict]:
    """Viec may da tu lam HOM NAY, moi nhat truoc. Moi viec 1 dong (cong don), khong liet ke tung nick."""
    n = dt.datetime.fromtimestamp(luc); hom, dm, ra = n.date().isoformat(), f"{n:%d%m}", []
    def them(gio, chu, nho="", **k): ra.append({"gio": gio, "chu": chu, "nho": nho, **k})
    def thu(ham):
        try: ham()
        except Exception: pass
    def bu():
        d = [v for v in _json("dang_bu", dm + ".json").values() if isinstance(v, dict) and v.get("bu_luc")]
        ok = sum(v.get("ket_qua") == "success" for v in d)
        if d: them(max(v["bu_luc"] for v in d), f"Đăng bù được {ok}/{len(d)} bài lỗi")
    def proxy():
        d = _json("canh_app", "canh_dang.json")
        if d.get("ngay") == hom and d.get("so") and d.get("luc_bam"): them(_gio(d["luc_bam"]), f"Gỡ proxy YouTube bị chặn {d['so']} lần")
    def kenh():
        d = [v for v in _json("doi_kenh_tu_dong", dm + ".json").values() if isinstance(v, dict) and v.get("xong")]
        if d: them(max(v.get("luc") or "" for v in d), f"Đổi kênh cho {len(d)} nick không có lượt xem")
    def ho_so():
        d = []
        with open(os.path.join(DA, "data", f"doi_ho_so_{dm}.ket_qua.jsonl"), encoding="utf-8") as f:
            for l in f:
                try: d.append(json.loads(l))
                except ValueError: pass
        ok = {v.get("profile_id") for v in d if v.get("ok")}
        if ok: them(max(v.get("luc") or "" for v in d)[11:16], f"Đổi tên, ảnh cho {len(ok)} nick mới")
    def sua():
        for v in _json("tu_xu_ly", "so.json").get("viec") or []:
            if v.get("tt") == "da_sua" and dt.date.fromtimestamp(v["xong"]).isoformat() == hom:
                lai = {"ok": "Đã kiểm lại, hết cảnh báo", "loi": "Kiểm lại vẫn lỗi", "nghi": "Vẫn cần theo dõi"}.get(v.get("do_lai"), "Chưa có số kiểm lại")
                them(_gio(v["xong"]), "Tự sửa: " + v["ten"], lai + " " + v.get("moc_do", "")[11:16] + " · " + v.get("ket", ""), chat=v.get("chat"))
    def nang():
        for v in _json("nang_cap", "so.json").get("ds") or []:
            t = v.get("ap_luc") or 0
            if v.get("tt") in ("ap", "lui") and t and dt.date.fromtimestamp(t).isoformat() == hom: them(_gio(t), ("Đã áp nâng cấp: " if v["tt"] == "ap" else "Đã quay lại bản cũ: ") + v.get("ten", ""))
    for h in (bu, proxy, kenh, ho_so, sua, nang): thu(h)
    return sorted(ra, key=lambda x: x["gio"], reverse=True)


def ket(luc: float) -> list[dict]:
    """Muc dang do + vi sao chua xong. Viec can nguoi dung quyet da co o khung vang → khong nhac lai."""
    d = _json("tu_xu_ly", "so.json"); ra = []
    if luc - (os.path.getmtime(os.path.join(DA, "data", "tu_xu_ly", "so.json")) if d else 0) > 2 * 3600: return ra   # so cu → khong noi gi thay vi noi sai
    for k, v in (d.get("do") or {}).items():
        cu = next((x for x in reversed(d.get("viec") or []) if x["khoa"] == k), None)
        if v.get("biet"): nho = f"{v['biet']}. Máy vẫn tự gỡ proxy và đăng bù, muốn hết hẳn cần nguồn video bằng tệp."
        elif cu and cu["tt"] == "dang": continue
        elif cu and cu["tt"] == "can_ban": nho = "Đang chờ bạn quyết"
        elif cu and cu["tt"] == "chua_duoc": nho = "AI đã thử mà chưa được: " + cu.get("ket", "")
        elif v.get("dem", 0) < 2: nho = "Mới thấy, lượt kiểm sau còn lỗi thì gọi AI"
        else: nho = "Đang chờ tới lượt AI xử lý"
        ra.append({"chu": v["ten"].replace("Đăng bài: 3 giờ gần nhất", "Đăng bài 3 giờ gần nhất"), "ct": v["ct"].replace(" OK / ", " lên, "), "nho": nho[:300], "tu": _gio(v["tu"])})
    return ra


def du_lieu(luc: float | None = None) -> dict:
    luc = luc or time.time(); ra = {}
    for ten, ham in (("dang", dang), ("xong", xong), ("ket", ket)):
        try: ra[ten] = ham(luc)
        except Exception: ra[ten] = []
    return ra


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); print(json.dumps(du_lieu(), ensure_ascii=False, indent=1))
