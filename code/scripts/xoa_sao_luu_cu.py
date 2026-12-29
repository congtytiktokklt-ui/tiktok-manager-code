"""XOA HAN ban sao luu qua cu (29/12/2026, nguoi dung: "cac ban sao luu lau qua xoa bot di"). don_rac.py goi moi Chu nhat.

Truoc day don_rac chi CHUYEN cho → moi tuan them hang nghin tep. Chi xoa trong 3 noi:
  1. data/luu_tru/<yyyy-mm>/   tep cu hon NGAY_LUU_TRU ngay VA con y het (kich co + CRC) trong ban sao luu dem moi nhat
  2. data/sao_luu_code/        muc cu hon NGAY_CODE ngay (code con trong lich su kho chung)
  3. %USERPROFILE%/SaoLuu_TiktokManager/du_an_*.zip   giu GIU_DEM ban moi nhat
KHONG dung: tep co mat khau (lo_*, dn_ok*, da_ban*, *mail*), DB, video, data/luu_tru/ ngoai thu muc thang, data/sao_luu/.
Kho git cua kho chung: goi gon bang `git gc` (khong mat noi dung).

  py -X utf8 scripts/xoa_sao_luu_cu.py          # THU: in se xoa gi
  py -X utf8 scripts/xoa_sao_luu_cu.py --that
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import glob
import os
import re
import stat
import subprocess
import sys
import time
import zipfile
import zlib

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(DA, "data")
DEM = os.path.join(os.path.expanduser("~"), "SaoLuu_TiktokManager")
TU_DONG = True   # 29/12 nguoi dung: "Đồng ý, xoá đi" → don_rac.py tu xoa moi Chu nhat; False = tat
NGAY_LUU_TRU, NGAY_CODE, GIU_DEM = 14, 7, 7
GIU = ("lo_*", "*_lo", "dn_ok*", "da_ban*", "*mail*", "*.db", "*.db-*", "*.ttmbak", "*.mp4", "*.webm", "*.mkv")


def duoc_giu(rel: str) -> bool:
    return any(fnmatch.fnmatch(p.lower(), m) for p in rel.replace("\\", "/").split("/") for m in GIU)


def la_loi_tat(p: str) -> bool:
    return os.path.islink(p) or getattr(os.path, "isjunction", lambda _: False)(p)


def tep_trong(goc: str) -> list[str]:
    ra = []
    for r, d, f in os.walk(goc):
        d[:] = [x for x in d if not la_loi_tat(os.path.join(r, x))]
        ra += [os.path.join(r, x) for x in f if not la_loi_tat(os.path.join(r, x))]
    return ra


def crc(p: str) -> int:
    k = 0
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): k = zlib.crc32(b, k)
    return k


def ban_dem() -> list[str]:
    return sorted(p for p in glob.glob(os.path.join(DEM, "du_an_*.zip")) if re.fullmatch(r"du_an_\d{4}-\d\d-\d\d\.zip", os.path.basename(p)))


def luu_tru_cu() -> tuple[list[str], int]:
    """→ (tep xoa duoc, so tep bo qua vi khong co ban y het trong ban sao luu dem)."""
    ds = ban_dem()
    if not ds or time.time() - os.path.getmtime(ds[-1]) > 2 * 86400: return [], 0   # khong co ban dem moi → khong xoa
    moc = time.time() - NGAY_LUU_TRU * 86400; ung = []
    for thang in glob.glob(os.path.join(DATA, "luu_tru", "20[0-9][0-9]-[0-9][0-9]")):
        if la_loi_tat(thang): continue
        ung += [p for p in tep_trong(thang) if os.path.getmtime(p) < moc and not duoc_giu(os.path.relpath(p, thang))]
    if not ung: return [], 0
    with zipfile.ZipFile(ds[-1]) as z: co = {i.filename: (i.file_size, i.CRC) for i in z.infolist()}
    ra = [p for p in ung if co.get(os.path.relpath(p, DA).replace("\\", "/")) == (os.path.getsize(p), crc(p))]
    return ra, len(ung) - len(ra)


def code_cu() -> list[str]:
    goc = os.path.join(DATA, "sao_luu_code"); moc = time.time() - NGAY_CODE * 86400; ra = []
    for t in os.listdir(goc) if os.path.isdir(goc) else []:
        p = os.path.join(goc, t)
        if la_loi_tat(p): continue
        tep = tep_trong(p) if os.path.isdir(p) else [p]
        if any(duoc_giu(os.path.relpath(x, goc)) or os.path.getmtime(x) >= moc for x in tep): continue
        ra += tep
    return ra


def xoa_tep(p: str) -> None:
    try: os.remove(p)
    except PermissionError:   # git danh dau tep trong .git la chi doc
        if os.stat(p).st_mode & stat.S_IWRITE: raise
        os.chmod(p, stat.S_IWRITE); os.remove(p)


def don_thu_muc_rong(goc: str) -> None:
    for r, _, _ in os.walk(goc, topdown=False):
        if r != goc and not la_loi_tat(r) and not os.listdir(r): os.rmdir(r)


def goi_git(that: bool) -> str:
    kho = os.path.join(DATA, "kho_chung", "git")
    if not os.path.isdir(os.path.join(kho, ".git")): return "không có kho git"
    truoc = len(tep_trong(kho))
    if not that: return f"{truoc} tệp, sẽ gói gọn"
    from don_rac import dang_chay
    if dang_chay("kho_chung"): return "kho chung đang chạy, để lần sau"
    r = subprocess.run(["git", "-C", kho, "gc", "--quiet"], capture_output=True, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return f"{truoc} → {len(tep_trong(kho))} tệp" + (f" (lỗi {r.returncode})" if r.returncode else "")


def chay(that: bool) -> list[str]:
    lt, bo = luu_tru_cu(); nhom = {"Bản lưu cũ hơn %d ngày" % NGAY_LUU_TRU: lt, "Bản sao code cũ hơn %d ngày" % NGAY_CODE: code_cu(),
                                   "Bản sao lưu đêm (giữ %d bản mới nhất)" % GIU_DEM: ban_dem()[:-GIU_DEM]}
    dong, nhat = [], []
    for ten, ds in nhom.items():
        byte = n = hong = 0
        for p in ds:
            b = os.path.getsize(p)
            if that:
                try: xoa_tep(p)
                except OSError as e:
                    hong += 1
                    if hong <= 3: print(f"  chưa xoá được {p}: {type(e).__name__}")
                    continue
                nhat.append(p)
            byte += b; n += 1
        dong.append(f"- {ten}: {'đã xoá' if that else 'sẽ xoá'} **{n}** tệp, {byte / 1e6:.0f} MB" + (f", {hong} tệp chưa xoá được" if hong else ""))
    if bo: dong.append(f"- Giữ {bo} tệp cũ vì không có bản y hệt trong bản sao lưu đêm")
    if that:
        for g in glob.glob(os.path.join(DATA, "luu_tru", "20[0-9][0-9]-[0-9][0-9]")) + [os.path.join(DATA, "sao_luu_code")]:
            if os.path.isdir(g): don_thu_muc_rong(g)
        os.makedirs(os.path.join(DATA, "don_rac"), exist_ok=True)
        with open(os.path.join(DATA, "don_rac", "da_xoa.txt"), "a", encoding="utf-8") as f:
            f.write(f"# {dt.datetime.now():%Y-%m-%d %H:%M}\n" + "".join(x + "\n" for x in nhat))
    dong.append(f"- Kho git: {goi_git(that)}")
    return dong


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    that = "--that" in sys.argv
    print("ĐÃ XOÁ" if that else "CHẠY THỬ, chưa xoá gì"); print("\n".join(chay(that)))
