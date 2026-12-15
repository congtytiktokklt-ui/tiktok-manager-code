【15/12 người dùng: TOÀN BỘ điện thoại giao OPENCODE thực thi — Claude CHỈ chuyển lệnh, KHÔNG tự khám/sửa/chạy lệnh điện thoại】

Làm đúng 3 bước rồi DỪNG (không đọc thêm tài liệu, không nhắn chat):

1. Máy này không có thư mục C:\code\phone_tiktok → ghi 1 dòng "Máy này không cắm điện thoại" vào data/dien_thoai/bac_si_<ddmm>.md rồi dừng.
2. Chạy nền (không chờ):
   powershell: cd C:\code\phone_tiktok; Start-Process -WindowStyle Hidden .venv\Scripts\python.exe -ArgumentList '-X','utf8','tools\truc_opencode.py','--phut','180','--lenh','"Kham 10 giuong dien thoai, tu xu ly su co, lam tiep hang cho benh vien."'
   (opencode đang chạy sẵn thì truc_opencode tự bỏ qua — vẫn coi là xong.)
3. Ghi 1 dòng "HH:MM đã giao opencode" vào data/dien_thoai/bac_si_<ddmm>.md (thư mục C:\code\du-an-tool-profile v2).

Kết quả opencode: C:\code\phone_tiktok\data\opencode_benh_vien.log (dòng TONG). Lời dặn cũ (Claude tự khám): xem git lịch sử tệp này.
