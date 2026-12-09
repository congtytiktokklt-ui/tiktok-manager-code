"""DIEN THOAI — loi tat cho AI vao khoa hoi suc dien thoai (app C:\\code\\phone_tiktok, 08/12).

    py -X utf8 scripts/dien_thoai.py trang-thai          # 10 giuong: nick, profile PC, suc khoe, IP, so le Nord, nuoi 7 ngay
    py -X utf8 scripts/dien_thoai.py giuong 03
    py -X utf8 scripts/dien_thoai.py nhat-ky --ngay 7
    py -X utf8 scripts/dien_thoai.py lenh nuoi --may 01,02 --phut 5 --that
Moi tham so chuyen nguyen sang C:\\code\\phone_tiktok\\ai.py (xem docstring o do). Lenh ghi mac dinh CHAY THU, --that moi lam.
May nay khong co app dien thoai -> bao ro, khong loi.
"""
import os
import subprocess
import sys

DUONG = [os.environ.get("PHONE_TIKTOK", ""), r"C:\code\phone_tiktok"]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ai = next((os.path.join(d, "ai.py") for d in DUONG if d and os.path.isfile(os.path.join(d, "ai.py"))), None)
    if not ai:
        print("Máy này không có app điện thoại (C:\\code\\phone_tiktok\\ai.py). Điện thoại hiện cắm ở M2.")
        sys.exit(0)
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", ai] + sys.argv[1:]))
