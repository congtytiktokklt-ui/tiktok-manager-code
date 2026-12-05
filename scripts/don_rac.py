"""DON RAC NHE hang tuan (02/12/2026) — CHI CHUYEN, KHONG XOA HAN. Mac dinh chay THU; lam that them --that.

Chuyen vao data/luu_tru/<YYYY-MM>/ cac file LE nam ngay o data/ (khong dung thu muc con) khi DU ca 4 dieu kien:
  1. cu hon --ngay ngay (mac dinh 14) tinh theo lan sua cuoi;
  2. khong co script / task AI / skill / tai lieu nao nhac toi ten file (ten day du hoac mau glob nhu 'loc_ngach_*.json');
  3. khong phai file quan trong (cau_hinh, kenh_youtube*, cho_duyet, kho_kenh_duyet, lo_* co mat khau, da_ban...);
  4. trong cung "ho" file (ten bo so, vd chay_lai_a_luong*_2911) van giu lai 3 file moi nhat.
Them: nhat_ky/<thu muc lan chay> cu hon --ngay ngay → luu_tru/<YYYY-MM>/nhat_ky/.
Chi XOA nhung thu tu sinh lai duoc: __pycache__, ban sao DB tam data/db_doi_hang_loat (co cookie, doi_hang_loat tu chep lai).
Moi lan chuyen ghi data/don_rac/chuyen_<ngay>.json → hoan tac: py -X utf8 scripts/don_rac.py --hoan-tac data/don_rac/chuyen_<ngay>.json
Bao cao: data/don_rac/bao_cao_<DDMM>.md (hien o tab Bao cao tren web).
Task Windows "TiktokManager - don rac CN 4h30" (sau sao luu 3:30).
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(DA, "data")
RA = os.path.join(DATA, "don_rac")
NHA = os.path.expanduser("~")
GIU_CO_DINH = ["cau_hinh.json", "kenh_youtube*.json", "cho_duyet.json", "kho_kenh_duyet.json", "danh_gia_chu_de.json",
               "thu_chu_de.json", "tu_khoa_tim_kenh.json", "lo_*", "da_ban*", "dn_ok_*", "nord_*", "may.json", "mau.json",
               "cum.json", "ab_nuoi.json", "*.db", "*.db-*"]


def van_ban_tham_chieu() -> str:
    """Gop noi dung moi noi co the nhac ten file: code, task AI, skill, tai lieu, CLAUDE.md, task Windows."""
    mau = [os.path.join(DA, "scripts", "**", "*.py"), os.path.join(DA, "tool_profile", "**", "*.py"),
           os.path.join(DA, "tai_lieu", "**", "*.md"), os.path.join(DA, "CLAUDE.md"),
           os.path.join(NHA, ".claude", "scheduled-tasks", "*", "SKILL.md"),
           os.path.join(NHA, ".claude", "skills", "tiktok-manager-van-hanh", "**", "*.md")]
    phan = []
    for m in mau:
        for f in glob.glob(m, recursive=True):
            if os.path.basename(f) in ("don_rac.py", "web_bang.py"): continue   # web chi hien bao cao, khong can giu file
            try:
                with open(f, encoding="utf-8", errors="ignore") as x: phan.append(x.read())
            except OSError: pass
    try:
        phan.append(subprocess.run(["powershell", "-NoProfile", "-Command",
                                    "Get-ScheduledTask -TaskName 'TiktokManager*' | % { $_.Actions.Arguments }"],
                                   capture_output=True, timeout=60, creationflags=0x08000000).stdout.decode("utf-8", "ignore"))
    except (OSError, subprocess.SubprocessError): pass
    return "\n".join(phan)


def mau_glob(vb: str) -> list[str]:
    """Lay cac mau co '*' trong chuoi (vd 'loc_ngach_*.json', f'quet_{x}.jsonl' → bo qua)."""
    ra = set()
    for s in re.findall(r"""["']([^"'\n]{2,120})["']""", vb):
        if "*" in s:
            ra.add(os.path.basename(s.replace("\\", "/")))
    # bo mau qua chung ('*.json', 's*'): phan chu truoc dau * phai >= 3 ky tu
    return [m for m in ra if len(m.split("*")[0]) >= 3]


def ho(ten: str) -> str:
    return re.sub(r"\d+", "#", ten)


def chon(ngay: int) -> tuple[list[tuple[str, str]], list[str]]:
    """→ ([(file data/ goc, ly do giu hoac '')], [thu muc nhat_ky cu])."""
    vb = van_ban_tham_chieu()
    gl = mau_glob(vb)
    moc = time.time() - ngay * 86400
    file = [f for f in os.listdir(DATA) if os.path.isfile(os.path.join(DATA, f))]
    theo_ho: dict[str, list[str]] = {}
    for f in file: theo_ho.setdefault(ho(f), []).append(f)
    moi_nhat = set()
    for ds in theo_ho.values():
        moi_nhat |= set(sorted(ds, key=lambda x: -os.path.getmtime(os.path.join(DATA, x)))[:3])
    ket = []
    for f in sorted(file):
        p = os.path.join(DATA, f)
        if os.path.getmtime(p) > moc: ly = f"mới (< {ngay} ngày)"
        elif any(fnmatch.fnmatch(f, m) for m in GIU_CO_DINH): ly = "file quan trọng"
        elif f in vb or os.path.splitext(f)[0] in vb: ly = "có script/tài liệu nhắc tên"
        elif any(fnmatch.fnmatch(f, m) for m in gl): ly = "khớp mẫu script đọc"
        elif f in moi_nhat: ly = "1 trong 3 file mới nhất cùng loại"
        else: ly = ""
        ket.append((f, ly))
    nk = os.path.join(DA, "nhat_ky")
    cu_nk = [d for d in (os.listdir(nk) if os.path.isdir(nk) else [])
             if os.path.isdir(os.path.join(nk, d)) and os.path.getmtime(os.path.join(nk, d)) < moc]
    return ket, cu_nk


def dang_chay(ten: str) -> bool:
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % CommandLine"],
                             capture_output=True, timeout=30, creationflags=0x08000000).stdout.decode("utf-8", "ignore")
        return ten in out
    except (OSError, subprocess.SubprocessError): return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--that", action="store_true", help="lam that (mac dinh chi in danh sach)")
    ap.add_argument("--ngay", type=int, default=14)
    ap.add_argument("--hoan-tac", metavar="FILE_JSON")
    a = ap.parse_args()
    if a.hoan_tac:
        ds = json.load(open(a.hoan_tac, encoding="utf-8"))
        for x in ds["chuyen"]:
            if os.path.exists(x["toi"]) and not os.path.exists(x["tu"]):
                os.makedirs(os.path.dirname(x["tu"]), exist_ok=True); shutil.move(x["toi"], x["tu"])
        print(f"Đã trả lại {len(ds['chuyen'])} mục"); return

    ket, cu_nk = chon(a.ngay)
    chuyen = [f for f, ly in ket if not ly]
    thang = dt.date.today().strftime("%Y-%m")
    dich = os.path.join(DATA, "luu_tru", thang)
    pyc = glob.glob(os.path.join(DA, "**", "__pycache__"), recursive=True)
    db_tam = os.path.join(DATA, "db_doi_hang_loat")
    xoa_db = os.path.isdir(db_tam) and time.time() - os.path.getmtime(db_tam) > 86400 and not dang_chay("doi_hang_loat")

    nhat = []
    if a.that:
        for f in chuyen:
            os.makedirs(dich, exist_ok=True)
            tu, toi = os.path.join(DATA, f), os.path.join(dich, f)
            shutil.move(tu, toi); nhat.append({"tu": tu, "toi": toi})
        for d in cu_nk:
            tu, toi = os.path.join(DA, "nhat_ky", d), os.path.join(dich, "nhat_ky", d)
            os.makedirs(os.path.dirname(toi), exist_ok=True); shutil.move(tu, toi); nhat.append({"tu": tu, "toi": toi})
        for d in pyc: shutil.rmtree(d, ignore_errors=True)
        if xoa_db: shutil.rmtree(db_tam, ignore_errors=True)
        os.makedirs(RA, exist_ok=True)
        if nhat:
            with open(os.path.join(RA, f"chuyen_{dt.date.today():%Y%m%d}.json"), "w", encoding="utf-8") as f:
                json.dump({"luc": time.strftime("%Y-%m-%d %H:%M"), "chuyen": nhat}, f, ensure_ascii=False, indent=1)

    giu = [(f, ly) for f, ly in ket if ly]
    dem_ly: dict[str, int] = {}
    for _, ly in giu: dem_ly[ly] = dem_ly.get(ly, 0) + 1
    w = [f"# Dọn nhẹ {'(ĐÃ LÀM)' if a.that else '(CHẠY THỬ — chưa chuyển gì)'} — {time.strftime('%d/%m %H:%M')}",
         "", f"Chỉ CHUYỂN vào `data/luu_tru/{thang}/`, không xoá hẳn. Hoàn tác: `py -X utf8 scripts/don_rac.py --hoan-tac data/don_rac/chuyen_<ngày>.json`.", "",
         f"- File lẻ ở data/: {len(ket)} → chuyển **{len(chuyen)}**, giữ {len(giu)} (" + ", ".join(f"{k}: {v}" for k, v in dem_ly.items()) + ")",
         f"- Thư mục nhật ký cũ hơn {a.ngay} ngày: chuyển **{len(cu_nk)}**",
         f"- Xoá thứ tự sinh lại: {len(pyc)} thư mục __pycache__" + (", bản sao DB tạm db_doi_hang_loat" if xoa_db else ""), ""]
    if chuyen: w += ["## File chuyển"] + [f"- {f}" for f in chuyen] + [""]
    if cu_nk: w += ["## Nhật ký chuyển"] + [f"- {d}" for d in cu_nk]
    os.makedirs(RA, exist_ok=True)
    with open(os.path.join(RA, f"bao_cao_{dt.date.today():%d%m}.md"), "w", encoding="utf-8") as f: f.write("\n".join(w) + "\n")
    print("\n".join(w))


if __name__ == "__main__":
    main()
