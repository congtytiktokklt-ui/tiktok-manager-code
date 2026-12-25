# -*- coding: utf-8 -*-
"""TRAN NICK THEO CAU HINH MAY (22/12/2026 nguoi dung chot: tran = chi suc may, KHONG tinh Nord / proxy / luat gio dang). CHI DOC.
Lay so NHO NHAT trong CPU, RAM, o dia. Tinh 1 lan/ngay, nho o data/cong_ty/tran_may.json (--lai: tinh lai ngay).

    py -X utf8 scripts/tran_may.py [--lai]

He so do that 20-25/12 (2x Xeon E5-2680 v4, 64 GB, card GTX 1050 Ti), la UOC TINH tu mau ngan → do lai bang do_muot.py khi so nick tang:
  CPU  : 262 giay-luong/bai dang duoc (25/12 dung video bang card: M1 262, M2 230, gom moi thu dang chay; truoc khi co card 472), dung toi da 70%, gio cao diem = 1,65 x TB
  RAM  : ~20 MB/nick (M1 dang dung 23 GB cho 1.130 nick, gom ca Windows va app khac), dung toi da 85%
  O dia: ~60 MB/nick khi don cache 2 lan/tuan (task 'don cache CN 15h10' + 'don cache T4 15h10'; M1 25/12 ~13 MB/nick/ngay, don 1 lan/tuan thi ~100 MB/nick), chua lai 25 GB
"""
import datetime as dt, json, os, random, shutil, sys, time
import psutil
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app

TEP = os.path.join(DA, "data", "cong_ty", "tran_may.json")
CPU_BAI, CPU_DUNG, HE_SO_DINH = 262, 0.70, 1.65
RAM_NICK_GB, RAM_DUNG = 0.020, 0.85
DIA_NICK_GB, DIA_CHUA_GB = 0.060, 25


def tinh(luong, ram_gb, dia_gb, so_bai=2):
    """dia_gb = o trong + phan profile dang chiem. → (tran lam tron xuong 50, phan vuong, tung phan)."""
    phan = {"CPU": luong * CPU_DUNG * 3600 / CPU_BAI * 24 / HE_SO_DINH / max(so_bai, 1),
            "RAM": ram_gb * RAM_DUNG / RAM_NICK_GB,
            "ổ đĩa": max(0, dia_gb - DIA_CHUA_GB) / DIA_NICK_GB}
    phan = {k: int(v // 50 * 50) for k, v in phan.items()}
    vuong = min(phan, key=phan.get)
    return phan[vuong], vuong, phan


def _co(p):
    t, st = 0, [p]
    while st:
        try:
            for e in os.scandir(st.pop()):
                if e.is_dir(follow_symlinks=False): st.append(e.path)
                else: t += e.stat(follow_symlinks=False).st_size
        except OSError: pass
    return t


def profile_gb(goc, giay=20):
    """Uoc dung luong thu muc profile tu mau ngau nhien (toi da 60 profile / `giay` giay)."""
    ds = [e.path for e in os.scandir(goc) if e.is_dir()] if os.path.isdir(goc) else []
    mau, t0 = [], time.time()
    for p in random.sample(ds, min(60, len(ds))):
        mau.append(_co(p))
        if time.time() - t0 > giay: break
    return sum(mau) / len(mau) * len(ds) / 1e9 if mau else 0.0


def lay(so_bai=2, lai=False):
    hom_nay = dt.date.today().isoformat()
    try:
        with open(TEP, encoding="utf-8") as f: cu = json.load(f)
        if not lai and cu.get("ngay") == hom_nay and cu.get("so_bai") == so_bai: return cu
    except (OSError, ValueError): pass
    goc = os.path.join(db_app.thu_muc_du_lieu(), "profiles")
    trong = shutil.disk_usage(os.path.dirname(goc)).free / 1e9
    chiem = profile_gb(goc)
    luong, ram = psutil.cpu_count(), psutil.virtual_memory().total / 2**30
    tran, vuong, phan = tinh(luong, ram, trong + chiem, so_bai)
    kq = {"ngay": hom_nay, "so_bai": so_bai, "tran": tran, "vuong": vuong, "phan": phan,
          "luong": luong, "ram_gb": round(ram), "dia_trong_gb": round(trong), "profile_gb": round(chiem)}
    os.makedirs(os.path.dirname(TEP), exist_ok=True)
    with open(TEP + ".tmp", "w", encoding="utf-8") as f: json.dump(kq, f, ensure_ascii=False, indent=1)
    os.replace(TEP + ".tmp", TEP)
    return kq


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(lay(lai="--lai" in sys.argv), ensure_ascii=False))
