# -*- coding: utf-8 -*-
"""BAT CARD DO HOA CHO APP (25/12/2026 nguoi dung duyet CA 2 MAY: het bai dang chay la tat mo app ngay, ke ca sat gio dang).
App tu do bang mau 0,1 giay nen chon nham CPU. Them DUNG 1 dong config encoder_override=nvenc luc app da dong.
App tu kiem khoa nay luc mo, card loi thi tu dung lai video do bang CPU → khong mat bai.

    card_do_hoa.py                       THU: ghi tren ban sao DB, khong dung app
    card_do_hoa.py --that [--cho 600]    canh luc khong co bai chay (toi da --cho phut) → tat, ghi, mo lai → theo doi 45 phut
                   [--go]                xoa dong do (quay lai dung CPU)
                   [--roi-toi M2]        may nay dat thi goi task cung ten o may kia
    card_do_hoa.py --xem                 dem lenh dung video dang chay bang card hay CPU (60 giay, chi doc)
Log: data/lam_moi_app/log.txt (dong [card]); ket qua: data/lam_moi_app/card.json
Chay bang task Windows kieu Interactive (qua SSH thi cua so app nam sai phien). Tien trinh CHO khong mang ten lam_moi_app
(ten do lam nick_moi/buoi_sang bo qua); chi buoc tat/mo ngan moi mang."""
import collections, datetime as dt, hashlib, json, os, sqlite3, subprocess, sys, time
import psutil
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S); os.chdir(DA)
import db_app, lam_moi_app as L

KHOA, GT = "encoder_override", "nvenc"
TASK = "TiktokManager - card do hoa 2512"
LUU = os.path.join(os.path.expanduser("~"), "SaoLuu_TiktokManager", "card_do_hoa_2512")
KQ = os.path.join(DA, "data", "lam_moi_app", "card.json")
GO = "--go" in sys.argv


def doi(ten, mac_dinh):
    return sys.argv[sys.argv.index(ten) + 1] if ten in sys.argv else mac_dinh


def cau_hinh():
    c = db_app.ket_noi()
    try: return dict(c.execute("select key,value from config where key like '%encoder%' or key like 'nvenc%'").fetchall())
    finally: c.close()


def xong_roi():
    return (KHOA not in cau_hinh()) if GO else cau_hinh().get(KHOA) == GT


def sao_luu(ten):
    os.makedirs(LUU, exist_ok=True); f = os.path.join(LUU, ten)
    a = db_app.ket_noi(); b = sqlite3.connect(f); a.backup(b); a.close()
    kt = b.execute("pragma quick_check").fetchone()[0]; n = b.execute("select count(*) from profiles").fetchone()[0]; b.close()
    if kt != "ok" or not n: raise RuntimeError("ban sao khong dat: " + str(kt))
    L.ghi(f"[card] sao luu OK {ten}: {os.path.getsize(f) // 2**20} MB, {n} profile"); return f


def dau_van(c):
    d = {}
    for (t,) in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
        q = (c.execute("select key,value from config where key<>? order by key", (KHOA,)) if t == "config"
             else c.execute(f'select * from "{t}" order by rowid'))
        h = hashlib.sha256(); n = 0
        for r in q: h.update(repr(r).encode("utf-8", "replace")); n += 1
        d[t] = (n, h.hexdigest())
    return d


def ghi_dong(tep):
    c = sqlite3.connect(tep, timeout=10, isolation_level=None)
    try:
        truoc = dau_van(c); c.execute("begin immediate")
        n = (c.execute("delete from config where key=?", (KHOA,)) if GO
             else c.execute("insert into config(key,value) values(?,?)", (KHOA, GT))).rowcount
        if n != 1 or dau_van(c) != truoc:
            c.execute("rollback"); raise RuntimeError(f"so dong doi = {n} hoac bang khac bi doi → da hoan lai")
        c.execute("commit"); L.ghi(f"[card] {'xoa' if GO else 'them'} 1 dong {KHOA}; moi bang khac giu nguyen")
    finally: c.close()


def mo_app():
    moc = time.time()
    try: subprocess.Popen([L.EXE], cwd=os.path.dirname(L.EXE), creationflags=0x00000008 | 0x01000000)   # tach khoi job cua chay_an.py
    except OSError: subprocess.Popen([L.EXE], cwd=os.path.dirname(L.EXE), creationflags=0x00000008)
    while time.time() - moc < 180:
        time.sleep(3)
        try:
            if os.path.getmtime(L.ENDPOINT) >= moc and L.tool("app_info").get("profiles"): return True
        except Exception: pass
    return False


def tat_ghi_mo():
    """Buoc ngan. Ma ra: 0 dat | 5 het khe | 2 app khong thoat (chua ghi) | 3 loi."""
    if not L.khe_trong(xet_gio=False)[0]: return 5
    if xong_roi(): L.ghi("[card] da co san, khong lam gi"); return 0
    bat = L.so_lich_bat(); t0 = time.time()
    L.ghi(f"[card] Dong app, lich bat {bat}")
    L.ps(f"Get-Process {L.TEN_TIEN_TRINH} | % {{ [void]$_.CloseMainWindow() }}")
    while L.pid_app() and time.time() - t0 < 90: time.sleep(0.5)
    if L.pid_app(): L.ghi("[card] DUNG: app khong thoat, khong giet, chua ghi gi"); return 2
    loi = None
    try:
        time.sleep(1); sao_luu("sau_khi_tat.db")
        if L.pid_app(): raise RuntimeError("app da bi mo lai, khong ghi")
        ghi_dong(db_app.DB)
    except Exception as e: loi = e; L.ghi(f"[card] LOI, khong doi gi: {e}")
    song = mo_app() if not L.pid_app() else True
    L.ghi(f"[card] {'App chay lai' if song else 'APP CHUA TRA LOI'} sau {time.time() - t0:.0f} giay; lich bat {bat} → {L.so_lich_bat()}; {cau_hinh()}")
    return 0 if song and not loi else 3


def dem(giay, dung_khi=None):
    """Dem lenh dung video moi thay: card / CPU."""
    thay = {}; het = time.time() + giay
    while time.time() < het:
        for p in psutil.process_iter(["pid", "name", "create_time"]):
            k = (p.info["pid"], p.info["create_time"])
            if (p.info["name"] or "").lower() != "ffmpeg.exe" or k in thay: continue
            try: a = " ".join(p.cmdline())
            except psutil.Error: continue
            if a: thay[k] = "card" if "h264_nvenc" in a else "cpu" if "libx264" in a else "khac"
        d = collections.Counter(thay.values())
        if dung_khi and dung_khi(d): break
        time.sleep(0.7)
    return dict(collections.Counter(thay.values()))


def bai_tu(moc):
    c = db_app.ket_noi()
    try: return dict(c.execute("select result,count(*) from post_history where posted_at>=? group by result", (moc,)).fetchall())
    finally: c.close()


def main():
    if "--xem" in sys.argv: print(cau_hinh(), dem(60)); return 0
    if "--buoc" in sys.argv: return tat_ghi_mo()
    if "--that" not in sys.argv:
        print("dang co:", cau_hinh(), "| khe:", L.khe_trong(xet_gio=False), "| viec khac:", L.viec_khac())
        if xong_roi(): print("da xong tu truoc"); return 0
        t = time.time(); f = sao_luu("thu.db"); ghi_dong(f); os.remove(f); print(f"THU tren ban sao OK, {time.time() - t:.1f} giay"); return 0
    if not xong_roi():
        het = time.time() + int(doi("--cho", 600)) * 60; khac, t_khac, t_bao, ly = [], 0, time.time(), ""
        L.ghi(f"[card] bat dau canh luc khong co bai chay, toi da {doi('--cho', 600)} phut")
        ma = 5
        while time.time() < het:
            if time.time() - t_khac > 20: khac = L.viec_khac(); t_khac = time.time()
            try: ok, ly = (False, f"viec khac: {khac[0][-60:]}") if khac else L.khe_trong(xet_gio=False)
            except Exception as e: ok, ly = False, "loi doc app: " + str(e)[:80]
            if time.time() - t_bao > 1800: L.ghi(f"[card] dang canh, {ly}"); t_bao = time.time()
            if ok:
                ma = subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.abspath(__file__), "--buoc", "lam_moi_app"] + (["--go"] if GO else [])).returncode
                if ma != 5: break
            time.sleep(1.5)
        if ma: L.ghi(f"[card] CHUA BAT DUOC, ma {ma} ({ly})"); return ma
    if GO: return 0
    moc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    d = dem(45 * 60, lambda d: d["card"] >= 8 and bai_tu(moc).get("success", 0) >= 8)
    b = bai_tu(moc); ch = cau_hinh(); streak = str(ch.get("nvenc_fail_streak") or "0")
    dat = d.get("card", 0) >= 5 and d.get("cpu", 0) <= d.get("card", 0) * 0.2 and b.get("success", 0) >= 5 and streak == "0"
    json.dump({"luc": f"{dt.datetime.now():%d/%m %H:%M}", "dat": dat, "dung_video": d, "bai": b, "cau_hinh": ch},
              open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L.ghi(f"[card] KIEM {'DAT' if dat else 'CHUA DAT'}: dung video {d}, bai {b}, {ch}")
    kia = doi("--roi-toi", "")
    if dat and kia:
        import may_kia
        kq = may_kia.chay(kia, f"Start-ScheduledTask -TaskName '{TASK}'; (Get-ScheduledTask -TaskName '{TASK}').State", 60)
        L.ghi(f"[card] goi {kia}: {kq}")
    return 0 if dat else 6


if __name__ == "__main__":
    sys.exit(main())
