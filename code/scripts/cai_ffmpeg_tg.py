# -*- coding: utf-8 -*-
"""LAP / GO chuong trinh dung giua app va ffmpeg (25/12/2026 nguoi dung duyet cho M1). Ma nguon: scripts/ffmpeg_tg/ffmpeg_tg.cs.
Vi sao: app gui "-refs 1" khi dung card, GTX 10xx khong nhan → bo dung tham so do. App cap nhat ghi de ffmpeg.exe thi chi mat tac dung.
    cai_ffmpeg_tg.py              THU: kiem tep, in tinh trang
    cai_ffmpeg_tg.py --that [--phut 45]   tam dung lich nick sap dang → het bai → tat app, doi tep, mo app → bat lai lich
    ... --that --go               tra ffmpeg goc ve cho cu (cung cach)
    ... --go-ngay                 KHAN CAP: tra ffmpeg goc ngay, khong tat app
Log: data/lam_moi_app/log.txt [ffmpeg]; nhat ky lenh card: %APPDATA%/TiktokManager/bin/ffmpeg_tg.log"""
import filecmp, os, shutil, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S); os.chdir(DA)
import khoa_viec, lam_moi_app as L, tam_dung_lich as T

BIN = os.path.join(os.path.expandvars("%APPDATA%"), "TiktokManager", "bin")
FF, GOC, TG = os.path.join(BIN, "ffmpeg.exe"), os.path.join(BIN, "ffmpeg_goc.exe"), os.path.join(S, "ffmpeg_tg", "ffmpeg_tg.exe")
LUU = os.path.join(os.path.expanduser("~"), "SaoLuu_TiktokManager", "ffmpeg_goc_702.exe")
GO = "--go" in sys.argv
CARD = "-hide_banner -loglevel error -y -f lavfi -i testsrc2=s=1080x1920:r=60:d=0.5 -c:v h264_nvenc -preset p1 -rc vbr -b:v 14M -bf 1 -refs 1 -pix_fmt yuv420p -f null NUL".split()


def ghi(m): L.ghi("[ffmpeg] " + m)
def da_lap(): return os.path.getsize(FF) < 1_000_000
def chay(a): return subprocess.run([FF] + a, capture_output=True, timeout=30, creationflags=0x08000000).returncode


def go_tep():
    if not da_lap(): return
    os.replace(FF, FF + ".tg")          # doi ten duoc ca khi dang chay
    (os.rename(GOC, FF) if os.path.exists(GOC) else shutil.copy2(LUU, FF))
    os.remove(FF + ".tg") if not os.path.exists(GOC) else None


def lap_tep():
    if da_lap(): return
    if not os.path.exists(LUU): os.makedirs(os.path.dirname(LUU), exist_ok=True); shutil.copy2(FF, LUU)
    if not filecmp.cmp(FF, LUU, shallow=False): raise RuntimeError("ban sao ffmpeg khong khop")
    if os.path.exists(GOC): os.remove(GOC)
    os.rename(FF, GOC); shutil.copy2(TG, FF)
    try:
        if chay(["-version"]) or chay(CARD): raise RuntimeError("thu sau khi lap khong dat")
    except Exception: go_tep(); raise


def buoc():
    """Ma: 0 dat | 5 het khe | 2 app khong thoat | 3 loi."""
    if not L.khe_trong(xet_gio=False)[0]: return 5
    t0 = time.time(); ghi(f"dong app, lich bat {L.so_lich_bat()}")
    L.ps(f"Get-Process {L.TEN_TIEN_TRINH} | % {{ [void]$_.CloseMainWindow() }}")
    while L.pid_app() and time.time() - t0 < 90: time.sleep(0.5)
    if L.pid_app(): ghi("DUNG: app khong thoat, khong giet, chua doi gi"); return 2
    loi = None; import card_do_hoa as C
    try: go_tep() if GO else lap_tep()
    except Exception as e: loi = e; ghi(f"LOI, da tra tep goc: {e}")
    if not GO and not loi and C.KHOA not in C.cau_hinh():   # may chua co dong ep dung card: them dung 1 dong luc app dong
        try:
            C.sao_luu("sau_khi_tat.db")
            if L.pid_app(): raise RuntimeError("app da bi mo lai, khong ghi")
            C.ghi_dong(C.db_app.DB)
        except Exception as e: loi = e; ghi(f"LOI them dong cai dat, khong doi gi trong DB: {e}")
    song = True if L.pid_app() else C.mo_app()
    ghi(f"{'app chay lai' if song else 'APP CHUA TRA LOI'} sau {time.time() - t0:.0f} giay; dang lap: {da_lap()}; {C.cau_hinh()}")
    return 0 if song and not loi else 3


def ban():
    r = L.ps("Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % CommandLine")
    return L.viec_khac() or [d[-60:] for d in r.splitlines() if any(k in d for k in ("doi_kenh", "ten_theo_clip"))]


def main():
    if "--go-ngay" in sys.argv: go_tep(); print("dang lap:", da_lap(), "| version ma", chay(["-version"])); return 0
    if "--buoc" in sys.argv: return buoc()
    if "--that" not in sys.argv: print("dang lap:", da_lap(), "| khe:", L.khe_trong(xet_gio=False), "| ban:", ban(), "| sap dang:", len(T.sap_dang(T.da_ban()))); return 0
    if da_lap() != GO: print("da o dung trang thai"); return 0
    so, bo = T.doc(), T.da_ban()
    if so: T.bat_lai(so)
    het = time.time() + 60 * int(sys.argv[sys.argv.index("--phut") + 1] if "--phut" in sys.argv else 45); t_loi = t_ban = t_bao = 0; b = []; ma = 5
    ghi(f"bat dau, lich bat {L.so_lich_bat()}")
    try:
        while time.time() < het:
            try:
                if time.time() - t_ban > 15: b = ban(); t_ban = time.time()
                doi = any("doi_kenh" in x or "ten_theo" in x for x in b)
                if not doi and time.time() - t_loi > 20:
                    T.giu_cho("nhuong dang bu", [r[0] for r in T.hoi("select distinct profile_id from post_history where result='failed' and posted_at>=strftime('%Y-%m-%dT%H:%M:%S','now','-24 hours')")]); t_loi = time.time()
                moi = [] if doi else [p for p in T.sap_dang(bo) if str(p) not in so]
                if moi:
                    dc = set(T.giu_cho("tam dung lich", moi + [int(x) for x in so]))
                    for p in moi:
                        if p in dc: T.tat(p, so)
                ok, ly = L.khe_trong(xet_gio=False)
                if time.time() - t_bao > 120: ghi(f"tam dung {len(so)} nick; {ly or 'het bai'}; ban {b[:1]}"); t_bao = time.time()
                if ok and not b and not ban():
                    ma = subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.abspath(__file__), "--buoc", "lam_moi_app"] + (["--go"] if GO else [])).returncode
                    if ma != 5: break
            except Exception as e: print("tam loi:", str(e)[:150], flush=True)
            time.sleep(2)
    finally:
        for _ in range(60):
            try:
                if L.tool("app_info").get("profiles"): break
            except Exception: time.sleep(5)
        ok = T.bat_lai(so); khoa_viec.tha(T.PHIEN); ghi(f"xong ma {ma}, lich bat {L.so_lich_bat()}")
    return ma if ok else 3


if __name__ == "__main__":
    sys.exit(main())
