"""VIEC CHO NGUOI DUNG — data/cho_duyet.json (08/12/2026).

Truoc 08/12: viec chi duoc bo khi bao cao sang/toi chay (doc todo.md) → nguoi dung xu ly roi web van hien,
thi nghiem dang chay / viec AI tu theo doi cung nam chung muc "Can ban quyet" → danh sach dai, khong ai don.

Moi viec co "loai":
  "quyet"    = CAN NGUOI DUNG lam/quyet (duyet doi kenh, bao shop, gia han proxy...) → web dem + hien len dau
  "theo_doi" = AI dang lo / thi nghiem dang chay / chi de biet → web gap lai "AI dang theo doi", KHONG dem
  Khong ghi loai: co "da_duyet" hoac "so_ket_qua" → theo_doi, con lai → quyet.

LUAT (moi phien, moi nhan vien AI): xu ly xong / nguoi dung da quyet 1 viec → chay NGAY `xong`, dung de cho bao cao.
  py -X utf8 scripts/cho_duyet.py                          liet ke (2 nhom)
  py -X utf8 scripts/cho_duyet.py xong <ma> "<ket qua>"    bo khoi danh sach (luu lich su data/cho_duyet_xong.jsonl) + day web ngay
  py -X utf8 scripts/cho_duyet.py them <ma> "<viec>" "<de xuat>" [--theo-doi]
  py -X utf8 scripts/cho_duyet.py hoi <ma> "<viec>" "<de xuat>"   25/12: dang lam ma phai hoi lai → sua CHINH the do, KHONG them ma moi
  py -X utf8 scripts/cho_duyet.py loai <ma> quyet|theo_doi
  py -X utf8 scripts/cho_duyet.py han <ma> <yyyy-mm-dd> "<ly do>"   gia han viec theo doi (phai co ly do)
  22/12: viec theo_doi co HAN (--han=yyyy-mm-dd khi them, mac dinh tu_ngay + 3 ngay). Qua han → goi_so_ai bao tung viec
  cho phien Van hanh 12:00 (truoc do chi dua CON SO nen khong ai kiem, viec 09/12 nam toi 22/12).
  them --khong-day vao xong/them/loai neu khong muon day web (vd dang sua nhieu muc, day 1 lan cuoi).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
import so_an_toan  # noqa: E402
TEP = os.path.join(DA, "data", "cho_duyet.json")
TEP_XONG = os.path.join(DA, "data", "cho_duyet_xong.jsonl")


def doc() -> dict:
    """Chua co tep → {}. Tep dang ghi → cho. Tep HONG → bao loi, khong tra rong (26/12: tra rong roi ghi tiep la mat het the)."""
    d = so_an_toan.doc(TEP, {})
    return d if isinstance(d, dict) else {}


def ghi(d: dict) -> None:
    so_an_toan.ghi(TEP, d)


def loai(v: dict) -> str:
    if v.get("loai") in ("quyet", "theo_doi"): return v["loai"]
    return "theo_doi" if (v.get("da_duyet") or v.get("so_ket_qua")) else "quyet"


NGUON = re.compile(r"kênh|nguồn|hết video|video chờ|nạp thêm", re.I)


def gom(d: dict) -> dict[str, str]:
    """25/12 (nguoi dung: "moi van de chi con mot the"): {ma phu: ma chinh}. Cung 1 nick + cung chuyen nguon video → 1 the.
    The chinh = viec dang giao AI lam, khong co thi viec moi nhat. Viec nhieu nick hoac chuyen khac → khong gop."""
    nhom: dict = {}
    for k, v in d.items():
        if not isinstance(v, dict) or v.get("nc") or not (loai(v) == "quyet" or v.get("phien_giao")): continue
        chu = str(v.get("viec") or ""); p = set(re.findall(r"#(\d+)\b", chu))
        if len(p) == 1 and NGUON.search(chu): nhom.setdefault(p.pop(), []).append(k)
    ra = {}
    for ds in nhom.values():
        chinh = next((k for k in ds if d[k].get("phien_giao")), None) or max(ds, key=lambda k: (str(d[k].get("tu_ngay") or ""), list(d).index(k)))
        ra.update({k: chinh for k in ds if k != chinh and loai(d[k]) == "quyet"})
    return ra


def dong(ma: str, kq: str) -> bool:
    """Dong 1 viec tu trong ma (giong lenh `xong`, khong day web)."""
    with khoa_so():
        d = doc(); v = d.pop(ma, None)
        if v is None: return False
        with open(TEP_XONG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ma": ma, "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ket_qua": kq, **v}, ensure_ascii=False) + "\n")
        ghi(d)
    return True


def sua_the(sua: dict) -> None:
    """Script cap nhat the cua minh: {ma: noi dung | None (go the)}. Doc–sua–ghi trong 1 lan khoa (26/12)."""
    with khoa_so():
        d = doc()
        for ma, v in sua.items():
            if v is None: d.pop(ma, None)
            else: d[ma] = {**({} if "tu_ngay" in v else {"tu_ngay": dt.date.today().isoformat(), "da_nhac_qua_han": False, **(d.get(ma) or {})}), **v}
        ghi(d)


def dat_viec(ma: str, **v) -> None:
    """Them / cap nhat 1 viec tu trong ma, giu ngay mo dau tien."""
    with khoa_so():
        d = doc(); cu = d.get(ma) or {}
        d[ma] = {"loai": "quyet", "da_nhac_qua_han": False, **cu, "tu_ngay": cu.get("tu_ngay") or dt.date.today().isoformat(), **v}
        ghi(d)


def chia(d: dict | None = None) -> tuple[dict, dict]:
    """→ (can quyet, con lai). The phu da gop nam o nhom con lai."""
    d = doc() if d is None else d
    phu = gom(d)
    q = {k: v for k, v in d.items() if isinstance(v, dict) and loai(v) == "quyet" and k not in phu}
    return q, {k: v for k, v in d.items() if k not in q}


NGAY_THEO_DOI = 3


def _ngay(s) -> dt.date | None:
    s = str(s or "").strip()
    try: return dt.date.fromisoformat(s[:10])
    except ValueError: pass
    try:   # kieu cu "06/12"
        n = dt.datetime.strptime(f"{s[:5]}/{dt.date.today().year}", "%d/%m/%Y").date()
        return n if n <= dt.date.today() else n.replace(year=n.year - 1)
    except ValueError: return None


def qua_han(d: dict | None = None, nay: dt.date | None = None) -> list[tuple[str, int, dict]]:
    """→ [(ma, so ngay da mo, viec)] viec theo_doi den/qua han, cu nhat truoc. Khong doc duoc ngay → coi la qua han."""
    nay = nay or dt.date.today(); ra = []
    for k, v in chia(d)[1].items():
        if not isinstance(v, dict) or loai(v) == "quyet": continue   # quyet o day = the phu da gop
        tu = _ngay(v.get("tu_ngay"))
        han = _ngay(v.get("han")) or (tu + dt.timedelta(days=NGAY_THEO_DOI) if tu else nay)
        if han <= nay: ra.append((k, (nay - tu).days if tu else 999, v))
    return sorted(ra, key=lambda x: -x[1])


def day_web() -> None:
    """Day web ngay de nguoi dung thay danh sach moi (link_web --day: may khong day web thi nho may day web)."""
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "link_web.py"), "--day"],
                           cwd=DA, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
        dong = [x for x in (r.stdout or "").splitlines() if x.strip()]
        print(dong[-1] if dong else "(đẩy web: không có thông báo)")
    except Exception as loi: print(f"[!] không đẩy được web: {loi}")


from contextlib import contextmanager


@contextmanager
def khoa_so():
    import msvcrt
    with open(TEP + ".lock", "a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def giao(ma, viec, ghi_chu, gui):
    """Danh dau truoc khi giao. Chi xong khi co ket qua."""
    import uuid
    phien = uuid.uuid4().hex
    with khoa_so():
        d = doc()
        if d.get(ma) != viec or loai(viec) != "quyet":
            return {"ok": False, "tb": "Việc đã thay đổi hoặc đã được giao."}
        d[ma].update(loai="theo_doi", phien_giao=phien, da_duyet=ghi_chu,
                     giao_luc=dt.datetime.now().isoformat(timespec="minutes"))
        ghi(d)
    try:
        cid, tb = gui()
    except Exception:
        return {"ok": False, "tb": "Chưa rõ kết quả giao. Kiểm tra trong Chat trước khi thử lại."}
    with khoa_so():
        d = doc()
        if d.get(ma, {}).get("phien_giao") == phien:
            if tb == "ok":
                d[ma]["chat_giao"] = cid
            else:
                d[ma] = viec
            ghi(d)
    if tb != "ok":
        return {"ok": False, "tb": "Chưa giao được, đã giữ việc trong danh sách cần quyết."}
    return {"ok": True, "tb": "Đã giao, đang chờ kết quả.", "chat": cid}


def nha_viec_ket(gio: float = 2.0) -> list[str]:
    """22/12: bam Dong y → giao chat; chat tra loi xong ma viec chua dong sau `gio` gio (AI bi ket / hoi lai) → tra ve Can quyet
    kem cau tra loi cua AI. Truoc: nam im trong 'theo doi' (kho_3ngay_m1_1812 ket 4 ngay, web van bao 0 viec)."""
    import time
    def cau_cuoi(v):
        cid = str(v.get("chat_giao") or "")
        if not v.get("phien_giao") or not cid.isalnum(): return None
        try:
            with open(os.path.join(DA, "data", "web_chat", cid + ".json"), encoding="utf-8") as f: c = json.load(f)
        except (OSError, ValueError): return None
        m = next((x for x in reversed(c.get("tin") or []) if x.get("ai") == "ai"), None)
        if not m or not m.get("xong") or c.get("cho") or time.time() - (c.get("sua") or time.time()) < gio * 3600: return None
        return " ".join((m.get("chu") or "").split())[:400] or "(không có câu trả lời)"
    if not any(isinstance(v, dict) and cau_cuoi(v) for v in doc().values()): return []
    ra = []
    with khoa_so():
        d = doc()
        for ma, v in d.items():
            tl = cau_cuoi(v) if isinstance(v, dict) else None
            if not tl: continue
            v.update(loai="quyet", ai_tra_loi=tl, chat_cu=v.get("chat_giao"))
            for k in ("phien_giao", "chat_giao", "giao_luc", "da_duyet"): v.pop(k, None)
            ra.append(ma)
        if ra: ghi(d)
    return ra


def ten_nick(pids) -> dict[int, str]:
    """{id: @} doc tu app MAY NAY; app khong doc duoc → {}."""
    ra = {}
    try:
        sys.path.insert(0, os.path.join(DA, "scripts"))
        import db_app
        c = db_app.ket_noi()
        for p in pids:
            r = c.execute("select tiktok_account from profiles where id=?", (p,)).fetchone()
            u = (json.loads((r and r[0]) or "{}").get("user") or {}).get("uniqueId")
            if u: ra[p] = u
        c.close()
    except Exception: pass
    return ra


def gan_ten(chu: str, toi_da: int = 4) -> str:
    """'#299' → '#299 (M2 @abc)' o lan nhac dau (23/12: M1 va M2 trung so nick, o "#299" trong app lai la so thu tu → nguoi dung tuong tin sai).
    Tin nhac hon toi_da nick thi de nguyen cho gon."""
    mau = r"#(\d+)\b(?!\s*\()"
    pids = list(dict.fromkeys(int(x) for x in re.findall(mau, chu)))
    if not pids or len(pids) > toi_da: return chu
    ten = ten_nick(pids)
    try:
        with open(os.path.join(DA, "data", "may.json"), encoding="utf-8") as f: may = json.load(f).get("ma_may", "")
    except (OSError, ValueError): may = ""
    for p, u in ten.items(): chu = re.sub(rf"#{p}\b(?!\s*\()", f"#{p} ({may} @{u})".replace("( ", "("), chu, count=1)
    return chu


def main() -> int:
    with khoa_so():
        ma = xu_ly()
    if not ma and any(not a.startswith("--") for a in sys.argv[1:]) and "--khong-day" not in sys.argv:
        day_web()
    return ma


def xu_ly() -> int:
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    d = doc()
    if not a:
        q, t = chia(d)
        print(f"CẦN BẠN QUYẾT ({len(q)}):")
        for k, v in q.items(): print(f"  - {k}: {str(v.get('viec', ''))[:150]}")
        phu = gom(d); t = {k: v for k, v in t.items() if k not in phu}
        for k, c in phu.items(): print(f"    (gộp vào {c}: {k})")
        print(f"AI ĐANG THEO DÕI ({len(t)}):")
        for k, v in t.items(): print(f"  - {k}: {str(v.get('viec', ''))[:150]}")
        return 0
    lenh = a[0]
    if lenh == "xong" and len(a) >= 2:
        ma, kq = a[1], (a[2] if len(a) > 2 else "")
        if ma not in d: print(f"Không có việc '{ma}'. Đang có: {', '.join(d)}"); return 1
        if "--chi-cho-quyet" in sys.argv and loai(d[ma]) != "quyet":
            return 1
        v = d.pop(ma)
        with open(TEP_XONG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ma": ma, "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ket_qua": kq, **v}, ensure_ascii=False) + "\n")
        ghi(d); print(f"Đã bỏ '{ma}' khỏi danh sách (còn {len(d)}).")
    elif lenh == "them" and len(a) >= 3:
        ma = a[1]
        if (d.get(ma) or {}).get("phien_giao"):
            print("Việc đang chờ kết quả, giữ nguyên để tránh giao trùng. Cần hỏi lại người dùng: cho_duyet.py hoi <ma> \"<viec>\" \"<de_xuat>\"")
            return 1
        v = {"viec": gan_ten(a[2]), "de_xuat": a[3] if len(a) > 3 else "", "tu_ngay": dt.date.today().isoformat(),
             "loai": "theo_doi" if "--theo-doi" in sys.argv else "quyet", "da_nhac_qua_han": False}
        if (d.get(ma) or {}).get("tu_ngay"): v["tu_ngay"] = d[ma]["tu_ngay"]   # 22/12: ghi de khong duoc lam viec cu thanh moi
        han = next((x[6:] for x in sys.argv if x.startswith("--han=")), "")
        if han:
            if not _ngay(han): print("Hạn phải dạng yyyy-mm-dd"); return 2
            v["han"] = han
        for k in ("phu_trach","bang_chung","rui_ro","dieu_kien","buoc_tiep"):
            co = "--"+k.replace("_","-")+"="
            gt = next((x[len(co):].strip() for x in sys.argv if x.startswith(co)), "")
            if gt: v[k] = gt[:500]
        d[ma] = {**d.get(ma, {}), **v}; ghi(d); print(f"Đã ghi '{ma}' ({v['loai']}).")
    elif lenh == "hoi" and len(a) >= 4:   # 25/12: dang lam ma phai hoi lai → sua CHINH the do, khong mo the moi
        ma = a[1]
        if ma not in d: print(f"Không có việc '{ma}'"); return 1
        for k in ("phien_giao", "chat_giao", "giao_luc", "da_duyet", "ai_tra_loi"): d[ma].pop(k, None)
        d[ma].update(viec=gan_ten(a[2]), de_xuat=a[3], loai="quyet", da_nhac_qua_han=False)
        ghi(d); print(f"Đã hỏi lại trong thẻ '{ma}'.")
    elif lenh == "han" and len(a) >= 4:
        if a[1] not in d: print(f"Không có việc '{a[1]}'"); return 1
        if not _ngay(a[2]): print("Hạn phải dạng yyyy-mm-dd"); return 2
        d[a[1]].update(han=a[2], ly_do_han=a[3]); ghi(d); print(f"'{a[1]}' hạn mới {a[2]}")
    elif lenh == "loai" and len(a) >= 3 and a[2] in ("quyet", "theo_doi"):
        if a[1] not in d: print(f"Không có việc '{a[1]}'"); return 1
        if a[2] == "quyet":
            for k in ("phien_giao", "chat_giao", "giao_luc", "da_duyet"):
                d[a[1]].pop(k, None)
        d[a[1]]["loai"] = a[2]; ghi(d); print(f"'{a[1]}' → {a[2]}")
    else:
        print(__doc__); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
