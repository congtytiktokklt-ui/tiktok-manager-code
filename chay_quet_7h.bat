@echo off
rem Windows Task Scheduler goi file nay luc 07:00 moi ngay: QUET HANG NGAY, ghi them log vao nhat_ky\quet_7h.log
cd /d "C:\code\du-an-tool-profile v2"
echo ===== %date% %time% ===== >> "nhat_ky\quet_7h.log"
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -X utf8 -u scripts\quet_hang_ngay.py >> "nhat_ky\quet_7h.log" 2>&1
