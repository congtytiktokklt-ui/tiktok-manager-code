---
name: thong-bao-dien-thoai
description: 24/12/2026 người dùng duyệt danh sách thông báo đẩy; KHÔNG báo nick chạm mốc 5k/10k, không báo lỗi tải lặt vặt
metadata:
  type: feedback
---

Thông báo đẩy điện thoại (24/12/2026 người dùng duyệt): tổng kết sáng 7h15 gộp 2 máy, chat trả lời xong sau >3 phút, việc họ giao xong (Gemini, đăng nhập lô), nick ≥500 follow gặp chuyện, việc cần quyết, ngừng đăng ≥30 phút, máy/app chết. Họ nói rõ "cái nick chạm không cần báo" → không gửi tin nick chạm 5.000/10.000 follow.

**Why:** tin kỹ thuật (lỗi tải/đã giảm) kêu ~10 lần/ngày/máy mà máy tự xử lý được; người dùng chỉ cần tin mình đang chờ hoặc phải làm gì.
**How to apply:** muốn thêm loại tin mới → hỏi trước và đếm thử số tin/ngày trên dữ liệu cũ. Tin thường dùng `thong_bao.tin` (23h–7h tự giữ tới sáng). Liên quan [[chu-dong-bao-ket-qua]], [[tiet-kiem-luot-ai]].

24/12 chiều: người dùng duyệt đưa khóa gửi tin + địa chỉ nhận tin của điện thoại lên Cloudflare (Worker `canh-hai-may`, `scripts/canh_ngoai.py`) để báo khi cả 2 máy cùng mất điện. Lời mọi tin nằm ở `scripts/loi_bao.py`: thân thiện, có số thật, tin Claude nêu kết luận + câu cần trả lời.
