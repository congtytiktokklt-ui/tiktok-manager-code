"""DON CACHE PROFILE (11/12/2026) — cuu o dia: xoa BO NHO DEM trinh duyet trong cac profile cua Tiktok Manager.

Do 11/12: 798 profile = 153 GB, trong do ~149 GB la bo nho dem (Cache 68, Code Cache 38, Service Worker/CacheStorage 36,
BrowserMetrics 5, ScriptCache 1,5). O C con 56 GB, mat ~10 GB/ngay.
CHI xoa thu muc bo nho dem (trinh duyet tu tao lai khi mo). KHONG dung: cookie (Default/Network), Local Storage, IndexedDB,
Login Data, Preferences, History... → dang nhap TikTok giu nguyen.
Bo qua profile DANG MO (browser_running cua app) va profile co file LOCK moi sua trong 10 phut.

    py -X utf8 scripts/don_cache.py            # THU: in se xoa bao nhieu GB, khong xoa
    py -X utf8 scripts/don_cache.py --that     # xoa that
    them --nhe : chi Cache + Code Cache + BrowserMetrics (khong dung Service Worker)
Nhat ky: data/don_cache/log.txt
"""
import datetime as dt
import json
import os
import re
import shutil
import sys
import time

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app  # noqa: E402

GOC = os.path.join(os.path.dirname(db_app.DB), "profiles")
LOAI_NHE = ["Default/Cache", "Default/Code Cache", "BrowserMetrics", "Default/GPUCache", "GrShaderCache", "ShaderCache", "Crashpad/reports"]
LOAI_DU = LOAI_NHE + ["Default/Service Worker/CacheStorage", "Default/Service Worker/ScriptCache"]
OUT = os.path.join(DA, "data", "don_cache"); os.makedirs(OUT, exist_ok=True)


def sz(p):
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try: t += os.path.getsize(os.path.join(r, f))
            except OSError: pass
    return t


def mo_theo_tien_trinh():
    """22/12: thu muc profile ma trinh duyet dang chay that su dung (app co the chua bao)."""
    import psutil
    ra = set()
    for p in psutil.process_iter(["name"]):
        try: c = " ".join(p.cmdline())
        except Exception: continue
        ra |= set(re.findall(r"tiktokmanager[\\/]+profiles[\\/]+([^\\/\" ]+)", c, re.I))
    return ra


def dang_mo():
    """profile_dir_id cac profile dang mo (theo app)."""
    try:
        from mcp import call
        t = call("browser_running", {}, timeout=60)["result"]["content"][0]["text"]
    except Exception as e:
        print("Không hỏi được app profile nào đang mở:", repr(e)[:120]); return None
    try: ids = {int(x) for x in json.loads(t).get("running", [])}
    except (ValueError, AttributeError): ids = {int(x) for x in re.findall(r"\d+", t)}
    c = db_app.ket_noi()
    return mo_theo_tien_trinh() | {str(c.execute("select profile_dir_id from profiles where id=?", (i,)).fetchone()[0]) for i in ids
            if c.execute("select 1 from profiles where id=?", (i,)).fetchone()}


def main():
    that = "--that" in sys.argv
    loai = LOAI_NHE if "--nhe" in sys.argv else LOAI_DU
    mo = dang_mo()
    if mo is None and that: print("DỪNG: không biết profile nào đang mở → không xoá"); return
    mo = mo or set()
    tong, n, bo = 0, 0, 0
    log = open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8") if that else None
    for i, d in enumerate(sorted(os.listdir(GOC))):
        if that and i % 20 == 0:   # hoi lai app moi 20 profile (nuoi/dang nhap co the vua mo profile moi)
            m2 = dang_mo()
            if m2 is None: print("DỪNG giữa chừng: mất kết nối app"); break
            mo = m2
        p = os.path.join(GOC, d)
        if not os.path.isdir(p): continue
        lock = os.path.join(p, "Default", "LOCK")
        if d in mo or (os.path.exists(lock) and time.time() - os.path.getmtime(lock) < 600 and os.path.exists(os.path.join(p, "lockfile"))):
            bo += 1; continue
        for l in loai:
            q = os.path.join(p, *l.split("/"))
            if not os.path.isdir(q): continue
            s = sz(q); tong += s
            if that:
                shutil.rmtree(q, ignore_errors=True)
        n += 1
    gb = round(tong / 2 ** 30, 1)
    print(f"{'ĐÃ XOÁ' if that else 'SẼ XOÁ'} {gb} GB bộ nhớ đệm trong {n} profile (bỏ qua {bo} profile đang mở). Loại: {', '.join(loai)}")
    if log: log.write(f"[{dt.datetime.now():%d/%m %H:%M}] xoá {gb} GB / {n} profile, bỏ {bo} đang mở, loại {loai}\n")
    if not that: print("(THỬ — chưa xoá. Thêm --that.)")


if __name__ == "__main__":
    main()
