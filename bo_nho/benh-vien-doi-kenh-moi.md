---
name: benh-vien-doi-kenh-moi
description: "Bệnh viện" = 10 điện thoại thật ở M2 (khoa hồi sức); nick tắt lịch đăng mồi, chưa ổn → chờ giường điện thoại (moi_benh_vien.py)
metadata:
  type: project
---

**(16/12) TẠM BỎ:** người dùng dặn bỏ qua mọi việc điện thoại ([[bo-qua-dien-thoai-tap-trung-nick-moi]]). Chỉ dùng tệp này khi họ tự nhắc tới điện thoại.

09/12: người dùng sửa — "bệnh viện" là dàn điện thoại thật ở M2 (`scripts/dien_thoai.py`, app C:\code\phone_tiktok), không phải folder "Bệnh viện" trên PC. `moi_benh_vien.py` đăng mồi 1 bài cho nick "Acc tắt lịch"; <100 view/24h → ghi chú "CHỜ vào viện (điện thoại M2)". Nhánh cũ (folder + đổi kênh PC) tắt bằng `TU_CHUA_PC = False`.

**Why:** người dùng đã có khoa hồi sức điện thoại; tôi tự dựng folder PC là hiểu sai.
**How to apply:** từ ngữ người dùng dùng như tên riêng → tìm trong code/sổ cả 2 máy trước. Đưa nick vào điện thoại theo quy trình M2 (người dùng login tay, `dien_thoai.py lenh ghi_acc`). Liên quan [[ghi-chu-profile-tu-dong]].
