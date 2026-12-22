"""CANH APP — Windows task MOI GIO (01/12, nguoi dung duyet "vá lỗ hổng"). Ban NHE hon canh_gac.py (da bo 29/11):
chi lo 2 viec lam DUNG ca may ma khong ai biet (nhat la ban dem / sau khi Windows tu khoi dong lai).

    py -X utf8 -u scripts/canh_app.py           # THU: chi kiem, in ket qua
    py -X utf8 -u scripts/canh_app.py --that    # kiem + tu mo lai app neu app TAT

Kiem:
  1. App KHONG co tien trinh → TU MO LAI (an toan: app tat thi khong bai nao dang dang; app tu dang bu khi mo lai).
     Toi da 4 lan/ngay. App CO tien trinh nhung API khong tra loi → chi GHI CANH BAO, KHONG giet (tranh hong DB).
  2. Lich bat ma >= 90 phut khong co luot dang nao (OK hay loi) trong so dang → GHI CANH BAO (khong tu lam gi).
  4. (08/12) canh_ai.py: nhan vien AI qua han chua co bao cao / lenh cu cua phien Claude chay ngam > 24h → len web.
  3. (03/12) Proxy YouTube: >= 30% bi app ghi 'chet' hoac >= 8 loi tai video/60' → thu song + GHI CANH BAO (kiem_proxy_yt).
Khong chay khi lam_moi_app dang tat/mo app (06:10–06:58) hoac dang chay.
Ket qua: data/canh_app/log.txt; canh bao: data/canh_app/canh_bao_<ddmm>.md (bao cao 8:00 doc).
"""
import json, os, subprocess, sys, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

EXE = os.path.expandvars(r"%LOCALAPPDATA%\Tiktok Manager\TiktokManager2.exe")
TEN_TIEN_TRINH = "TiktokManager2"
OUT = os.path.join(DA, "data", "canh_app"); os.makedirs(OUT, exist_ok=True)
DDMM = dt.datetime.now().strftime("%d%m")
LOG, CB = os.path.join(OUT, "log.txt"), os.path.join(OUT, f"canh_bao_{DDMM}.md")
DEM = os.path.join(OUT, f"dem_{DDMM}.json")
TOI_DA_MO = 4
PHUT_IM = 90
PROXY_CHET_PT, LOI_TAI_GIO = 15, 5   # 14/12 ha 30/8 → 15/5 (lỗi tải ~12% suốt ngày, proxy thật ra sống 109/109); canh bao khi >=30% proxy YouTube bi ghi 'chet' HOAC >=8 loi tai video/60 phut


def ghi(msg, canh_bao=False):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"
    print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")
    if canh_bao:
        with open(CB, "a", encoding="utf-8") as f: f.write(f"- {d}\n")


def ps(lenh):
    return subprocess.run(["powershell", "-NoProfile", "-Command", lenh], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout.strip()


def co_tien_trinh():
    return bool(ps(f"(Get-Process {TEN_TIEN_TRINH} -ErrorAction SilentlyContinue).Id"))


def api_song():
    from mcp import call
    for lan in range(2):
        try:
            if json.loads(call("app_info", {}, timeout=30)["result"]["content"][0]["text"]).get("profiles"): return True
        except Exception: pass
        if lan == 0: time.sleep(30)
    return False


def lam_moi_dang_chay():
    gio = dt.datetime.now().hour * 60 + dt.datetime.now().minute
    if 6 * 60 + 10 <= gio <= 6 * 60 + 58: return True
    r = ps("Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % { $_.CommandLine }")
    return "lam_moi_app" in r


def phut_tu_luot_cuoi():
    c = db_app.ket_noi()
    if not c.execute("select count(*) from profile_schedules where enabled=1").fetchone()[0]: return None
    cuoi = c.execute("select max(posted_at) from post_history").fetchone()[0]
    if not cuoi: return None
    t = dt.datetime.fromisoformat(cuoi.replace("Z", "+00:00"))
    return (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 60


def so_slot_da_toi(p):
    """08/12: so slot lich (gio may) da toi han tu sau luot dang cuoi (+10') toi 45' truoc → 0 = im lang DUNG theo lich
    (vd M2 khong co slot 12-18h) → khong bao 'lich dung' gia."""
    c = db_app.ket_noi()
    bay_gio = dt.datetime.now()
    tu, den = bay_gio - dt.timedelta(minutes=p - 10), bay_gio - dt.timedelta(minutes=45)
    dem = 0
    for (s,) in c.execute("select time_slots from profile_schedules where enabled=1"):
        try: ds = json.loads(s or "[]")
        except ValueError: continue
        for g in ds:
            try: hh, mm = map(int, str(g)[:5].split(":"))
            except ValueError: continue
            for lui in (0, 1):
                t = (bay_gio - dt.timedelta(days=lui)).replace(hour=hh, minute=mm, second=0, microsecond=0)
                if tu <= t <= den: dem += 1
    return dem


def kiem_proxy_yt():
    """03/12 (nguoi dung "lam het di"): app danh dau proxy YouTube 'chet' roi KHONG tu thu lai → 39/42 'chet' (thuc ra
    song) → tai video bang IP may → YouTube chan → loi dang don 19-20h. App khong co lenh MCP sua danh sach, chi co nut
    'Kiem tra tat ca' trang Proxy YouTube → o day CHI DO + CANH BAO (hien web tab Bao cao). 04/12: nut 'Kiem tra' KHONG hoi sinh proxy chet — phai xoa dong roi dan lai (cat/dan ca o). Thu song = HTTPS generate_204
    qua proxy (nhe, toi da 10 cai, khong phai Nord)."""
    import urllib.request
    c = db_app.ket_noi()
    cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
    if cf.get("ytextract_proxy_enabled") != "1": return
    ds = [x.strip() for x in (cf.get("ytextract_proxy_list") or "").splitlines() if x.strip()]
    try: chet = set(json.loads(cf.get("ytextract_proxy_dead") or "[]"))
    except ValueError: chet = set()
    ds_chet = [x for x in ds if x.split("@")[-1] in chet]
    loi_tai = c.execute("select count(*) from post_history where result!='success' and error like '%tải video%' "
                        "and posted_at >= strftime('%Y-%m-%dT%H:%M:%S', 'now', '-60 minutes')").fetchone()[0]
    if not ds: return
    if len(ds_chet) * 100 < len(ds) * PROXY_CHET_PT and loi_tai < LOI_TAI_GIO:
        ghi(f"OK proxy YouTube: {len(ds) - len(ds_chet)}/{len(ds)} sống, lỗi tải 60' = {loi_tai}"); return
    if not ds_chet:
        from dieu_hanh import tin_hieu_tai
        ghi(f"🟡 Lỗi tải 60 phút = {loi_tai}, app không báo proxy chết. "
            f"Kiểm dịch vụ tải, dấu hiệu trong phần cuối nhật ký: {tin_hieu_tai()}", True)
        return
    song_that = 0
    for x in ds_chet[:10]:
        try:
            o = urllib.request.build_opener(urllib.request.ProxyHandler({"http": "http://" + x, "https": "http://" + x}))
            if o.open("https://www.youtube.com/generate_204", timeout=10).status == 204: song_that += 1
        except Exception: pass
    # 09/12: app nho vinh vien proxy chet, 'Kiem tra' khong thu lai → hoi_sinh_proxy_yt.py: bo dong chet → dan lai du → Kiem tra (UIA, toi da 24 lan/ngay)
    if song_that and "--that" in sys.argv:
        import hoi_sinh_proxy_yt
        if hoi_sinh_proxy_yt.chay(True, ep=True):
            ghi(f"🟡 Proxy YouTube: app ghi {len(ds_chet)}/{len(ds)} 'chết' (thử: {song_that} sống) → ĐÃ TỰ bỏ dòng chết + dán lại + 'Kiểm tra', lỗi tải 60' = {loi_tai}", True)
            return
    ghi(f"🔴 Proxy YouTube: app ghi {len(ds_chet)}/{len(ds)} proxy 'chết' (thử {min(10, len(ds_chet))} cái: {song_that} thực ra SỐNG), "
        f"lỗi tải video 60' qua = {loi_tai} → tự hồi sinh KHÔNG được: vào app trang 'Proxy YouTube' chép danh sách → xoá dòng chết → dán lại đủ → bấm 'Kiểm tra'", True)


def main():
    that = "--that" in sys.argv
    if lam_moi_dang_chay(): print("Bỏ qua: đang trong giờ làm mới app"); return
    dem = json.load(open(DEM, encoding="utf-8")) if os.path.exists(DEM) else {"mo_app": 0}

    if not co_tien_trinh():
        if not that: print("THỬ — app TẮT, sẽ mở lại"); return
        if dem["mo_app"] >= TOI_DA_MO:
            ghi(f"🔴 App TẮT nhưng đã tự mở {TOI_DA_MO} lần hôm nay — KHÔNG mở nữa, cần xem tay", True); return
        subprocess.Popen([EXE], cwd=os.path.dirname(EXE), creationflags=0x00000008)
        dem["mo_app"] += 1; json.dump(dem, open(DEM, "w", encoding="utf-8"))
        time.sleep(90)
        ghi(f"🟡 App đang TẮT → đã tự mở lại (lần {dem['mo_app']} hôm nay); API {'sống' if api_song() else 'CHƯA trả lời'}", True)
        return

    if not api_song():
        ghi("🔴 App có chạy nhưng KHÔNG trả lời (có thể treo) — không tự giết, cần xem tay", True); return

    import su_co_dang
    from contextlib import closing
    with closing(db_app.ket_noi()) as c:
        suc = su_co_dang.doc(c)
    if suc["cho"]:
        ghi(f"🔴 {su_co_dang.bao(suc)}. Đăng được gần nhất {suc['cuoi'] or 'chưa thấy trong 24 giờ'}. "
            "Giữ lượt đăng bù, lịch chính không đổi.", True)
        if suc["cho"] == "tai":   # 22/12: loi tai hang loat chinh la luc CAN hoi sinh proxy nhat (09:25 + 14:25 bo qua → M1 dung dang)
            try: kiem_proxy_yt()
            except Exception as e: ghi(f"kiem_proxy_yt lỗi: {e}")
            try: giet_ytdlp_treo(that)
            except Exception as e: ghi(f"giet_ytdlp_treo lỗi: {e}")
        return
    p =phut_tu_luot_cuoi()
    if p is not None and p >= PHUT_IM and not so_slot_da_toi(p):
        ghi(f"OK: app sống, {p:.0f} phút chưa đăng nhưng lịch không có giờ đăng nào trong khoảng này")
    elif p is not None and p >= PHUT_IM:
        ghi(f"🔴 Lịch đang bật nhưng {p:.0f} phút không có lượt đăng nào (OK hay lỗi) — có thể lịch bị đứng", True)
    else:
        ghi(f"OK: app sống, lượt đăng cuối {p:.0f} phút trước" if p is not None else "OK: app sống")
    try: kiem_proxy_yt()
    except Exception as e: ghi(f"kiem_proxy_yt lỗi: {e}")
    try: giet_ytdlp_treo(that)
    except Exception as e: ghi(f"giet_ytdlp_treo lỗi: {e}")
    try: chay_bu_buoi_sang(that, dem)
    except Exception as e: ghi(f"chay_bu_buoi_sang lỗi: {e}")


def chay_bu_buoi_sang(that, dem):
    """20/12: mat dien 2 may cung luc (~08:1x) giet buoi_sang giua chung → ca buoi sang thieu (luot xem, nick chet, soi Studio,
    tao/nuoi kho) ma khong ai biet. Moi gio: hom nay buoi_sang co khoa (pid da chet) + bao cao chua co BAO_CAO_XONG
    + task khong chay → tu chay lai task (cac buoc da xong tu bo qua / doc tiep). Toi da 2 lan/ngay."""
    bs = os.path.join(DA, "data", "buoi_sang")
    khoa, bc = os.path.join(bs, "dang_chay.lock"), os.path.join(bs, f"bao_cao_{DDMM}.md")
    if not (7 <= dt.datetime.now().hour < 20) or not os.path.exists(khoa) or not os.path.exists(bc): return
    if "BAO_CAO_XONG" in open(bc, encoding="utf-8", errors="replace").read(): return
    pid = open(khoa).read().strip()
    if pid.isdigit() and pid in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout: return
    ten = "TiktokManager - buoi sang 7h"
    if "Running" in ps(f"(Get-ScheduledTask -TaskName '{ten}').State"): return
    if dem.get("chay_bu_bs", 0) >= 2:
        ghi("🔴 Buổi sáng chết ngang lần 3 trong ngày — không tự chạy lại nữa, cần xem tay", True); return
    if not that: print("THỬ — buổi sáng hôm nay chết ngang, sẽ chạy lại task"); return
    ps(f"Start-ScheduledTask -TaskName '{ten}'")
    dem["chay_bu_bs"] = dem.get("chay_bu_bs", 0) + 1; json.dump(dem, open(DEM, "w", encoding="utf-8"))
    ghi(f"🟡 Buổi sáng hôm nay chết ngang (khoá pid {pid} không còn, báo cáo chưa xong — thường do mất điện) → đã tự chạy lại (lần {dem['chay_bu_bs']})", True)


YTDLP_TREO_PHUT = 30


def giet_ytdlp_treo(that):
    """14/12: yt-dlp cua app (cha = TiktokManager*.exe) chay > 30 phut = treo (thay 1 cai treo 12:07→13:20) → giu cho tai,
    bai do loi muon. Dung CHI tien trinh yt-dlp do (+ con cua no); app tu bao loi → video ve 'pending' → thu lai slot sau."""
    ps = r"""$n=Get-Date; Get-CimInstance Win32_Process -Filter "Name='yt-dlp.exe'" | ForEach-Object {
      $c=Get-CimInstance Win32_Process -Filter ("ProcessId="+$_.ParentProcessId); if ($c -and $c.Name -like 'TiktokManager*') {
      "{0} {1:N0}" -f $_.ProcessId, ($n-$_.CreationDate).TotalMinutes } }"""
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
    treo = [(int(a), float(b.replace(",", ""))) for a, b in (l.split() for l in out.splitlines() if l.strip())]
    treo = [(i, m) for i, m in treo if m >= YTDLP_TREO_PHUT]
    if not treo: return
    if not that: print(f"THỬ — sẽ dừng {len(treo)} yt-dlp treo: {treo}"); return
    for i, m in treo:
        subprocess.run(["taskkill", "/PID", str(i), "/T", "/F"], capture_output=True)
    ghi(f"🟡 Dừng {len(treo)} lượt tải yt-dlp của app bị treo ≥{YTDLP_TREO_PHUT} phút ({', '.join(f'{m:.0f}p' for _, m in treo)}) → app tự thử lại slot sau", True)


if __name__ == "__main__":
    main()
    if "--that" in sys.argv:   # 08/12: linh gac nhan vien AI + lenh cu chay ngam (scripts/canh_ai.py), khong ton model
        try:
            import canh_ai; canh_ai.main()
        except Exception as e: ghi(f"canh_ai lỗi: {e}")
