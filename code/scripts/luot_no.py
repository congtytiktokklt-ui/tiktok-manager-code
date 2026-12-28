"""TU LUOT TU VIDEO DANG NO (28/12/2026, nguoi dung: "Lam di" sau khi so 4 cach tim kenh).
Do 28/12: vuot bang tin Shorts bat dau tu video dang no tren nick minh → 11/45 kenh moi qua bo loc (24%); vidIQ 12/90, tu khoa 5/45.
Moi dem may phu trach nghien cuu giao 1 viec vao hang doi Gemini; gemini_youtube.nghien_cuu_chu_de lo phan con lai:
loc view → loc nguon (TikTok, Nam A, it video) → Gemini xem → kenh dat cho nguoi dung bam Dung / Bo tren web. KHONG tu gan kenh, khong doi lich.

    py -X utf8 scripts/luot_no.py                # dem nay se luot tu video nao
    py -X utf8 scripts/luot_no.py giao --that    # giao viec (gemini_youtube.py dem tu goi)
    py -X utf8 scripts/luot_no.py lam [--that]   # chay thang 1 luot ngay bay gio
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import os
import re
import sys
import time

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
SO_MAM = 9              # so video bat dau
NGHI_MAM = 14           # video / kenh nguon vua dung lam mam thi nghi chung nay ngay → moi dem ra kenh khac
SO_NGAY = 3             # gop video len view manh cua may ngay gan nhat
TEN = "Lướt từ video đang nổ"


def la_viec(muc: str) -> bool:
    return bool(re.match(r"\s*(tự )?lướt từ (các )?video (đang )?nổ\b", muc or "", re.I))


def _da_dung(ds: list[dict], nay: dt.date) -> set:
    moc = (nay - dt.timedelta(days=NGHI_MAM)).isoformat()
    return {y for x in ds if (x.get("luc") or "")[:10] >= moc for m in x.get("mam_no") or [] for y in (m.get("yt"), m.get("kenh")) if y}


def chon_mam(top: list, theo_ma: dict, nick_that, bo: set, so: int = SO_MAM) -> list[dict]:
    """top = [[pid, ma bai, view tang, ...]] → video goc, moi kenh nguon 1 video, bo nick buff / bai da xoa / video dai."""
    ra, kenh = [], set()
    for d in sorted(top, key=lambda d: -(d[2] or 0)):
        v = theo_ma.get(str(d[1])) or {}
        yt, k = v.get("yt_id") or "", str(v.get("kenh") or "").lower()
        if d[0] not in nick_that or not re.fullmatch(r"[\w-]{11}", yt) or v.get("da_xoa") or v.get("rieng_tu") or (v.get("yt_giay") or 0) > 180: continue
        if yt in bo or k in bo or k in kenh or any(yt == x["yt"] for x in ra): continue
        if k: kenh.add(k)
        ra.append({"yt": yt, "kenh": k, "tang": d[2], "ten": str(v.get("yt_title") or "")[:80]})
        if len(ra) >= so: break
    return ra


def mam_dem_nay() -> list[dict]:
    import gemini_youtube as g, nick_buff, view_ngay, web_do
    vt, kv = view_ngay.doc(), web_do.kho_video()
    top = {}
    for ngay in sorted(vt)[-SO_NGAY:]:
        for d in vt[ngay].get("top") or []:
            if str(d[1]) not in top or (d[2] or 0) > (top[str(d[1])][2] or 0): top[str(d[1])] = d
    return chon_mam(list(top.values()), {str(x["aweme"]): x for l in kv.values() for x in l},
                    set(nick_buff.bo({p: 1 for p in kv}, nick_buff.ds())), _da_dung((g._doc_json(g.HANG_DOI, {}) or {}).get("ds") or [], dt.date.today()))


def kenh(mam: list[dict]) -> list[dict]:
    """Vuot bang tin tu tung mam → kenh, xen ke cac mam de khong mam nao chiem het luot xem."""
    import itertools
    import luot_youtube as ly
    def mot(m):
        try: vs = ly.luot_bang_tin(m["yt"])
        except Exception as loi: print(f"  loi luot tu {m['yt']}: {type(loi).__name__}"); return []
        return list({v["cid"]: {"cid": v["cid"], "handle": v.get("handle") or "", "ten": v.get("kenh") or "", "key": "luot no: " + m["ten"][:50]}
                     for v in vs if v.get("cid") and v.get("tieng") in (None, "", "en")}.values())
    with cf.ThreadPoolExecutor(3) as nhom: ds = list(nhom.map(mot, mam))
    ra = {}
    for hang in itertools.zip_longest(*ds):
        for k in hang:
            if k: ra.setdefault(k["cid"], k)
    return list(ra.values())


def hieu(muc: str) -> dict | None:
    mam = mam_dem_nay()
    if not mam: return None
    return {"ten_gon": muc.strip()[:60], "hop_luat": True, "nhan_xet": "Bắt đầu từ video đang lên view: " + " · ".join(m["ten"][:45] for m in mam[:4]),
            "tu_khoa": [], "tu_do": True, "so_dot": 1, "mam_no": mam,
            "de_bai": "Các kiểu Shorts mà YouTube đưa cho người xem Mỹ ngay sau những video đang nổ trên nick của mình. Chủ đề nào cũng được, "
                      "xem hiểu bằng hình hoặc tiếng Anh."}


def giao(that: bool = False) -> bool:
    """1 viec/dem cho ca cum. Gemini xem bang goi mien phi (~30 luot/dem) nen khong dung toi han muc tuan."""
    import cum, gemini_youtube as g
    if not cum.phu_trach("phong_nghien_cuu"): print("may khac phu trach"); return False
    ten = f"{TEN} {dt.date.today():%d/%m}"; mam = mam_dem_nay()
    print(f"{ten}: {len(mam)} video")
    for m in mam: print(f"  +{m['tang']:,} view | {m['kenh']} | {m['ten']}")
    if not that or not mam: return False
    with g.khoa_hang_doi():
        hd = g._doc_json(g.HANG_DOI, {"ds": []}) or {"ds": []}
        if any(x.get("noi_dung") == ten for x in hd.setdefault("ds", [])): print("dem nay da giao"); return False
        hd["ds"].append({"kieu": "chu_de", "noi_dung": ten, "trang_thai": "cho", "luc": time.strftime("%Y-%m-%d %H:%M:%S")})
        g._ghi_json(g.HANG_DOI, hd)
    return True


def lam(that: bool = False) -> int:
    """Chay thang 1 luot, khong qua hang doi (khi hang doi dang ban). Xong moi ghi vao hang doi de web hien."""
    import gemini_youtube as g
    ten = f"{TEN} {dt.date.today():%d/%m}"; bat_dau = dt.datetime.now(); h = hieu(ten)
    if not h: print("khong co video nao du manh"); return 1
    r = g.nghien_cuu_chu_de(ten, h, that=that); print(r["ket_qua"])
    for k in r["kenh_dat"]: print("  DAT", k["handle"], k["sub"], k["trung_vi"], k["ngach"], k.get("nghi_tiktok") or "")
    for k in r["tham_khao"] + r["bo_vi"]: print("  bo ", k["handle"], "|", k["ly_do"][:110])
    if that:
        with g.khoa_hang_doi():
            hd = g._doc_json(g.HANG_DOI, {"ds": []}) or {"ds": []}
            hd.setdefault("ds", []).append({"kieu": "chu_de", "noi_dung": ten, "trang_thai": "xong", "luc": f"{bat_dau:%Y-%m-%d %H:%M:%S}", **r,
                                           "chay_luc": bat_dau.isoformat(timespec="seconds"), "xong_luc": dt.datetime.now().isoformat(timespec="seconds")})
            g._ghi_json(g.HANG_DOI, hd)
    return 0


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
    if "lam" in sys.argv: sys.exit(lam("--that" in sys.argv))
    giao("giao" in sys.argv and "--that" in sys.argv)
