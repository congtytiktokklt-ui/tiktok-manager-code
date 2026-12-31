# -*- coding: utf-8 -*-
"""NOI LUAT GIO CHO MOI NICK KET 1 KHUNG (31/12, nguoi dung "duyet ca 3", viec 2: chi mo neu nhom thu ngay 02/01 KHONG tang loi).
Nhom thu / doi chung: data/dieu_tiet/noi_khung.json, RIENG TUNG MAY (M1 6 va 11 nick, M2 14 va 25). Tu ngay 'xem', luot tang_bai.py dau tien du mau thi ket luan MOT lan:
  loi dang = bai failed (tru loi tai YouTube, khong do gio dang) / tong bai, tu 'bat_dau'. Thu <= doi chung → mo. Cao hon → giu luat cu, the cho nguoi dung.
Moi may tu ket luan cho nick cua minh (KQ). Mo dan MOI_LUOT nick/luot/may.
Tu dung rieng tung may: tu MAU_CANH bai cua nick da mo, loi cao hon nick con lai cung luc qua BIEN → khong mo them.
    py -X utf8 scripts/mo_khung.py     # chi xem
"""
import datetime as dt, json, os, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app
from so_an_toan import ghi

NOI = os.path.join(DA, "data", "dieu_tiet", "noi_khung.json")
KQ = os.path.join(DA, "data", "dieu_tiet", "noi_khung_kq.json")
SO = os.path.join(DA, "data", "dieu_tiet", "mo_khung.json")
MAU, MAU_CANH, BIEN, MOI_LUOT = 30, 60, .05, 40


def doc(p, md):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return md


def utc(s): return dt.datetime.fromisoformat(s).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")


def dem(tu: dict) -> tuple:
    """tu = {pid: moc UTC} → (loi, tong) cua cac bai sau moc, khong tinh loi tai video."""
    if not tu: return 0, 0
    loi = tong = 0
    for p, r, e, t in db_app.ket_noi().execute("select profile_id, result, error, posted_at from post_history where posted_at>=?", (min(tu.values()),)):
        if p not in tu or t < tu[p] or r != "success" and "tải video" in (e or ""): continue
        tong += 1; loi += r != "success"
    return loi, tong


def ket_luan(that, hom=None):
    """→ dict ket luan, hoac None khi chua toi ngay / chua du mau."""
    k = doc(KQ, None)
    if k: return k
    n = doc(NOI, None)
    if not n or not n.get("doi_chung") or (hom or f"{dt.date.today()}") < n["xem"]: return None
    moc = utc(n["bat_dau"]); (a, na), (b, nb) = (dem({int(p): moc for p in n[x]}) for x in ("thu", "doi_chung"))
    if min(na, nb) < MAU: print(f"nới khung: chưa đủ mẫu (thử {na}, đối chứng {nb} bài)"); return None
    k = {"mo": a / na <= b / nb, "luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "thu": [a, na], "doi_chung": [b, nb]}
    if that:
        ghi(KQ, k)
        if not k["mo"]: the("noi_khung_khong_dat", f"Nới luật giờ KHÔNG mở: nhóm thử lỗi {a}/{na} bài, nhóm giữ cũ {b}/{nb}", "Đang giữ luật cũ. Bấm duyệt nếu vẫn muốn mở, từ chối thì bỏ.")
    return k


def the(ma, ten, mo_ta, *them):
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", ma, ten, mo_ta, *them], cwd=DA, timeout=120, creationflags=0x08000000, capture_output=True)


def con_mo(that) -> int:
    """So nick duoc mo them trong luot nay (0 = giu luat cu)."""
    k = ket_luan(that)
    if not k or not k["mo"]: return 0
    s = doc(SO, {"nick": {}})
    if s.get("dung"): return 0
    mo = {int(p): t for p, t in s["nick"].items()}
    if mo:
        a, na = dem(mo); dau = min(mo.values())
        khac = {p: dau for (p,) in db_app.ket_noi().execute("select profile_id from profile_schedules where enabled=1") if p not in mo}
        b, nb = dem(khac)
        if na >= MAU_CANH and nb and a / na > b / nb + BIEN:
            print(f"nới khung DỪNG: nick đã mở lỗi {a}/{na}, còn lại {b}/{nb}")
            if that:
                ghi(SO, {**s, "dung": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "loi": [a, na, b, nb]})
                the("noi_khung_dung", f"Nới luật giờ đã tự dừng: nick mở lỗi {a}/{na} bài, nick khác {b}/{nb}", "Không mở thêm. AI Vận hành xem lại nick đã mở.", "--theo-doi")
            return 0
    return MOI_LUOT


def da_mo(pid):
    s = doc(SO, {"nick": {}}); s["nick"].setdefault(str(pid), dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")); ghi(SO, s)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    n = doc(NOI, None); s = doc(SO, {"nick": {}})
    if n and n.get("doi_chung"):
        for x in ("thu", "doi_chung"): print(x, "lỗi/bài", dem({int(p): utc(n["bat_dau"]) for p in n[x]}))
    print("kết luận:", doc(KQ, None) or f"chưa (xem {(n or {}).get('xem', '?')})", "| đã mở", len(s["nick"]), "nick | dừng:", s.get("dung"))
