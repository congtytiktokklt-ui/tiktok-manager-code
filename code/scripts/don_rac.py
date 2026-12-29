"""DON RAC NHE hang tuan (02/12/2026) — CHI CHUYEN, KHONG XOA HAN. Mac dinh chay THU; lam that them --that.

Chuyen vao data/luu_tru/<YYYY-MM>/ cac file LE nam ngay o data/ (khong dung thu muc con) khi DU ca 4 dieu kien:
  1. cu hon --ngay ngay (mac dinh 14) tinh theo lan sua cuoi;
  2. khong co script / task AI / skill / tai lieu nao nhac toi ten file (ten day du hoac mau glob nhu 'loc_ngach_*.json');
  3. khong phai file quan trong (cau_hinh, kenh_youtube*, cho_duyet, kho_kenh_duyet, lo_* co mat khau, da_ban...);
  4. trong cung "ho" file (ten bo so, vd chay_lai_a_luong*_2911) van giu lai 3 file moi nhat.
Them: nhat_ky/<thu muc lan chay> cu hon --ngay ngay → luu_tru/<YYYY-MM>/nhat_ky/.
25/12: ban sao luu cu hon --ngay ngay (data/sao_luu_*, data/sao_luu/*, data/sao_luu_code/*) ma khong ai nhac ten → luu_tru/<YYYY-MM>/, giu duong cu.
Chi xoa tep .pyc va DB tam cu hon 24h khi khong co viec dang dung.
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


def chon(ngay: int) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    """→ ([(file data/ goc, ly do giu hoac '')], [thu muc nhat_ky cu], [ban sao luu cu])."""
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
    return ket, cu_nk, sao_luu_cu(ngay, vb)


def moi_nhat_trong(p: str) -> float:
    """Gio sua moi nhat cua tep / cua moi tep trong thu muc."""
    if os.path.isfile(p): return os.path.getmtime(p)
    return max([os.path.getmtime(os.path.join(g, f)) for g, _, ds in os.walk(p) for f in ds] or [os.path.getmtime(p)])


def sao_luu_cu(ngay: int, vb: str) -> list[str]:
    """→ duong (tu data/) cac ban sao luu cu, khong script / tai lieu nao nhac ten. DB va tep co mat khau (lo_*, *mail*) giu nguyen cho."""
    moc = time.time() - ngay * 86400
    ung = [d for d in os.listdir(DATA) if d.startswith("sao_luu_") and d != "sao_luu_code" and os.path.isdir(os.path.join(DATA, d))]
    for g in ("sao_luu", "sao_luu_code"):
        if os.path.isdir(os.path.join(DATA, g)): ung += [os.path.join(g, x) for x in os.listdir(os.path.join(DATA, g))]
    ra = []
    for r in sorted(ung):
        ten = os.path.basename(r); p = os.path.join(DATA, r)
        if os.path.islink(p) or ten in vb or "mail" in ten or any(fnmatch.fnmatch(ten, m) for m in ("*.db", "*.db-*", "lo_*", "*_lo", "kenh")): continue
        if moi_nhat_trong(p) < moc: ra.append(r)
    return ra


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

    ket, cu_nk, cu_sl = chon(a.ngay)
    chuyen = [f for f, ly in ket if not ly]
    thang = dt.date.today().strftime("%Y-%m")
    dich = os.path.join(DATA, "luu_tru", thang)
    from don_du_an import tep_tam, GOC
    tam = tep_tam(GOC, a.that)

    nhat = []
    if a.that:
        for f in chuyen:
            os.makedirs(dich, exist_ok=True)
            tu, toi = os.path.join(DATA, f), os.path.join(dich, f)
            shutil.move(tu, toi); nhat.append({"tu": tu, "toi": toi})
        for d in cu_nk:
            tu, toi = os.path.join(DA, "nhat_ky", d), os.path.join(dich, "nhat_ky", d)
            os.makedirs(os.path.dirname(toi), exist_ok=True); shutil.move(tu, toi); nhat.append({"tu": tu, "toi": toi})
        for r in cu_sl:
            tu, toi = os.path.join(DATA, r), os.path.join(dich, r)
            if os.path.exists(toi): continue   # trung ten lan truoc → de yen, khong de len
            os.makedirs(os.path.dirname(toi), exist_ok=True)
            try: shutil.move(tu, toi); nhat.append({"tu": tu, "toi": toi})
            except OSError as e: print(f"  chưa chuyển được {r}: {type(e).__name__}")
        os.makedirs(RA, exist_ok=True)
        if nhat:
            so = os.path.join(RA, f"chuyen_{dt.date.today():%Y%m%d}.json")
            if os.path.exists(so):   # chay 2 lan 1 ngay → noi tiep, khong mat duong hoan tac lan truoc
                with open(so, encoding="utf-8") as f: nhat = json.load(f)["chuyen"] + nhat
            with open(so, "w", encoding="utf-8") as f:
                json.dump({"luc": time.strftime("%Y-%m-%d %H:%M"), "chuyen": nhat}, f, ensure_ascii=False, indent=1)

    giu = [(f, ly) for f, ly in ket if ly]
    dem_ly: dict[str, int] = {}
    for _, ly in giu: dem_ly[ly] = dem_ly.get(ly, 0) + 1
    w = [f"# Dọn nhẹ {'(ĐÃ LÀM)' if a.that else '(CHẠY THỬ — chưa chuyển gì)'} — {time.strftime('%d/%m %H:%M')}",
         "", f"Chỉ CHUYỂN vào `data/luu_tru/{thang}/`, không xoá hẳn. Hoàn tác: `py -X utf8 scripts/don_rac.py --hoan-tac data/don_rac/chuyen_<ngày>.json`.", "",
         f"- File lẻ ở data/: {len(ket)} → chuyển **{len(chuyen)}**, giữ {len(giu)} (" + ", ".join(f"{k}: {v}" for k, v in dem_ly.items()) + ")",
         f"- Thư mục nhật ký cũ hơn {a.ngay} ngày: chuyển **{len(cu_nk)}**",
         f"- Bản sao lưu cũ hơn {a.ngay} ngày: chuyển **{len(cu_sl)}**",
         f"- Tệp tạm đủ điều kiện dọn gồm {tam['pyc']} tệp Python và {tam['db']} tệp DB cũ", ""]
    try:   # 29/12: xoa han ban sao luu qua cu (chi khi nguoi dung da gat: xoa_sao_luu_cu.TU_DONG)
        import xoa_sao_luu_cu
        if xoa_sao_luu_cu.TU_DONG: w += ["## Xoá hẳn bản sao lưu cũ"] + xoa_sao_luu_cu.chay(a.that) + [""]
    except Exception as loi: w += [f"- LỖI phần xoá bản sao lưu cũ: {loi!r}", ""]
    if chuyen: w += ["## File chuyển"] + [f"- {f}" for f in chuyen] + [""]
    if cu_nk: w += ["## Nhật ký chuyển"] + [f"- {d}" for d in cu_nk]
    os.makedirs(RA, exist_ok=True)
    with open(os.path.join(RA, f"bao_cao_{dt.date.today():%d%m}.md"), "w", encoding="utf-8") as f: f.write("\n".join(w) + "\n")
    print("\n".join(w))
    # Bo nho dem trinh duyet: task rieng 'don cache CN 15h10' (22/12 bo ban goi trung o day)


if __name__ == "__main__":
    main()
