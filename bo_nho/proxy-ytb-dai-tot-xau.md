---
name: proxy-ytb-dai-tot-xau
description: 25/12/2026 đo thật - proxy YouTube dải 160.187 tải được ~92%, 161.248 ~50–70%, 163.61 gần như 0; dùng khi gia hạn/mua proxy hoặc khi lỗi tải video tăng
metadata:
  type: project
---

Lỗi đăng bài của hai máy gần như toàn bộ là lỗi tải video YouTube, và chênh lệch nằm ở dải proxy: 160.187 (chỉ M1 có, 13 cái) tải được khoảng 92%; 161.248 khoảng 69% ở M1, 48% ở M2; 163.61 gần 0 (M1 37 cái, M2 25 cái).

25/12 02:45 đọc nhật ký app: khi mọi proxy đều chết/đang nghỉ, app TỰ tải bằng IP của chính máy (M1 281 lần, M2 975 lần trong nhật ký hiện có). M2 đăng được phần lớn là nhờ IP máy. Gỡ bớt proxy có thể làm app dùng IP máy nhiều hơn → đừng đề xuất gỡ dải xấu khi chưa có proxy tốt thay vào.

**Why:** M2 không có dải 160.187 nên chỉ 4/50 proxy làm được việc; video tải sẵn hỏng 1% so với ~15% khi app tự tải.
**How to apply:** đo lại bằng `scripts/do_proxy_yt_that.py` trước khi kết luận (YouTube đổi chặn theo ngày). Gỡ proxy vẫn phải hỏi trước, xem [[khong-tu-xoa-proxy]].

25/12 10:07 người dùng cho chia dải 160.187: M1 giữ 7 cái, M2 nhận 6 cái. Nhà cung cấp cho dùng ở cả hai mạng (thử thật từ 2 máy ra kết quả gần như nhau).
