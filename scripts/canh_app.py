"""CANH APP — Windows task MOI GIO (01/12, nguoi dung duyet "vá lỗ hổng"). Ban NHE hon canh_gac.py (da bo 29/11):
chi lo 2 viec lam DUNG ca may ma khong ai biet (nhat la ban dem / sau khi Windows tu khoi dong lai).

    py -X utf8 -u scripts/canh_app.py           # THU: chi kiem, in ket qua
    py -X utf8 -u scripts/canh_app.py --that    # kiem + tu mo lai app neu app TAT

Kiem:
  1. App KHONG co tien trinh → TU MO LAI (an toan: app tat thi khong bai nao dang dang; app tu dang bu khi mo lai).
     Toi da 4 lan/ngay. App CO tien trinh nhung API khong tra loi → chi GHI CANH BAO, KHONG giet (tranh hong DB).
  2. Lich bat ma >= 90 phut khong co luot dang nao (OK hay loi) trong so dang → GHI CANH BAO (khong tu lam gi).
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

    p = phut_tu_luot_cuoi()
    if p is not None and p >= PHUT_IM:
        ghi(f"🔴 Lịch đang bật nhưng {p:.0f} phút không có lượt đăng nào (OK hay lỗi) — có thể lịch bị đứng", True)
    else:
        ghi(f"OK: app sống, lượt đăng cuối {p:.0f} phút trước" if p is not None else "OK: app sống")


if __name__ == "__main__":
    main()
