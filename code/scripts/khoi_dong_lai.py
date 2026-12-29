"""TU KHOI DONG LAI APP (29/12, nguoi dung duyet the m2_dung_dang_2912). CHI may co "tu_khoi_dong_app": true trong data/may.json.

canh_dang.py goi canh() 5 phut/lan. Khoi dong lai app (KHONG khoi dong lai may) khi:
  a. app khong tra loi 2 lan kiem lien, hoac
  b. 60 phut khong bai nao len trong khi da toi >= 8 gio dang hoac >= 8 luot loi.
Chan: het ban quyen, gio lam moi app 06:10-06:58, vua mat dien, cach lan truoc < 2 gio, toi da 3 lan/ngay.
Dong nhe truoc; 60 giay khong thoat moi ep tat (app treo thi khong dong nhe duoc).
Nhat ky: data/canh_app/khoi_dong_lai.txt
"""
import datetime as dt, json, os, subprocess, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
LOG = os.path.join(DA, "data", "canh_app", "khoi_dong_lai.txt")
TEN = "TiktokManager2"
KHONG_TRA_LOI, PHUT_IM, CACH_GIAY, TOI_DA_NGAY = 2, 60, 2 * 3600, 3


def bat():
    try:
        with open(os.path.join(DA, "data", "may.json"), encoding="utf-8-sig") as f: return bool(json.load(f).get("tu_khoi_dong_app"))
    except (OSError, ValueError): return False


def ghi(msg):
    d = f"{dt.datetime.now():%d/%m %H:%M} {msg}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def ly_do(d, luc, hoi, het_bq, n):
    """Cap nhat bo dem trong d → ly do phai khoi dong lai, '' = khong. hoi: 'ok' | 'het' | 'khong_ro'."""
    lien = luc - d.get("kd_kiem", 0) < 15 * 60; d["kd_kiem"] = luc
    d["kd_im"] = (d.get("kd_im", 0) if lien else 0) + 1 if hoi == "khong_ro" else 0
    nay = dt.datetime.fromtimestamp(luc)
    if het_bq or hoi == "het" or 370 <= nay.hour * 60 + nay.minute <= 418 or luc < d.get("im_den", 0): return ""
    lan = [t for t in d.get("kd_lan", []) if dt.date.fromtimestamp(t) == nay.date() or luc - t < CACH_GIAY]
    d["kd_lan"] = lan
    if (lan and luc - lan[-1] < CACH_GIAY) or len([t for t in lan if dt.date.fromtimestamp(t) == nay.date()]) >= TOI_DA_NGAY: return ""
    if d["kd_im"] >= KHONG_TRA_LOI: return f"app không trả lời {d['kd_im']} lần kiểm liền"
    if n and n["phut"] >= PHUT_IM and max(n["hong"], n["slot"]) >= 8:
        return f"{n['phut']:.0f} phút không có bài nào lên ({n['hong']} lượt lỗi, {n['slot']} giờ đăng đã qua)"
    return ""


def khoi_dong(ly):
    """Tat roi mo lai app → True neu API song lai."""
    import ban_quyen, lam_moi_app as L
    ghi(f"Khởi động lại app: {ly}")
    L.ps(f"Get-Process {TEN} -ErrorAction SilentlyContinue | % {{ [void]$_.CloseMainWindow() }}")
    for _ in range(12):
        if not L.pid_app(): break
        time.sleep(5)
    if L.pid_app():
        ghi("App không tự thoát sau 60 giây → ép tắt")
        L.ps(f"Stop-Process -Name {TEN} -Force -ErrorAction SilentlyContinue")
        time.sleep(5)
        if L.pid_app(): ghi("LỖI: không tắt được app, cần xem tay"); return False
    time.sleep(5)
    try: subprocess.Popen([L.EXE], cwd=os.path.dirname(L.EXE), creationflags=0x00000008 | 0x01000000)
    except OSError: subprocess.Popen([L.EXE], cwd=os.path.dirname(L.EXE), creationflags=0x00000008)
    for _ in range(24):
        time.sleep(5)
        if ban_quyen.cong_song() and ban_quyen.hoi_app() == "ok": ghi("XONG: app trả lời lại"); return True
    ghi("LỖI: đã mở lại nhưng app chưa trả lời"); return False


def canh(d, luc, het_bq, n, luu):
    """luu(d) ghi bo nho TRUOC khi khoi dong: task bi ngat giua chung van khong khoi dong lap."""
    if not bat(): return
    import ban_quyen, lam_moi_app as L
    het_bq = het_bq or ban_quyen.het_han()[0]
    ly = ly_do(d, luc, ban_quyen.hoi_app(), het_bq, n)
    if ly:
        khac = L.viec_khac()
        # app treo thi viec mo profile cung dang ket; chi chua lam_moi_app. App con tra loi thi khong chen ngang viec khac.
        if any("lam_moi_app" in x for x in khac) or (khac and not d["kd_im"]): print("chưa khởi động lại: đang có việc khác"); ly = ""
    if ly: d["kd_lan"].append(luc); d["kd_im"] = 0
    luu(d)
    if ly: khoi_dong(ly)
