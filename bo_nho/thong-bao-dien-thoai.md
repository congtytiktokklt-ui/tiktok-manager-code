---
name: thong-bao-dien-thoai
description: "24/12 danh sách thông báo đẩy đã duyệt; KHÔNG báo nick chạm 5k/10k, không báo lỗi tải lặt vặt; loại tin mới phải hỏi"
metadata:
  type: feedback
---

24/12/2026 người dùng duyệt: tổng kết sáng 7h15 gộp 2 máy, chat trả lời xong sau >3 phút, việc họ giao xong, nick ≥500 follow gặp chuyện, việc cần quyết, ngừng đăng ≥30 phút, máy/app chết. "Cái nick chạm không cần báo". Đồng ý đưa khoá gửi tin lên Cloudflare (Worker `canh-hai-may`, `scripts/canh_ngoai.py`) để báo khi cả hai máy mất điện.

**Why:** tin kỹ thuật kêu ~10 lần/ngày/máy mà máy tự xử lý được.
**How to apply:** muốn thêm loại tin → hỏi trước và đếm thử số tin/ngày trên dữ liệu cũ. Dùng `thong_bao.tin` (23h–7h giữ tới sáng); lời tin ở `scripts/loi_bao.py`: thân thiện, có số thật, nêu kết luận + câu cần trả lời. Liên quan [[tiet-kiem-luot-ai]].
