---
name: ghi-chu-profile-tu-dong
description: 09/12 người dùng xem tình hình nick ngay trong ô ghi chú profile của app; ghi_chu_tu_dong.py cập nhật mỗi giờ, giữ ghi tay sau ‖
metadata:
  type: feedback
---
Người dùng nắm tình hình từng nick qua Ô GHI CHÚ profile trong Tiktok Manager, không chỉ qua web. 09/12 họ trách: "không bổ sung thêm ghi chú à? nhiều cái không có ghi chú, tôi chẳng nắm được tình hình".

**Why:** thông tin chỉ nằm trong file data (suc_khoe_nick…) thì người dùng không thấy được.

**How to apply:** scripts/ghi_chu_tu_dong.py (chạy trong nick_moi.py mỗi giờ 08–22, cả 2 máy) ghi 1 dòng "🤖 …" lấy từ thẻ sức khoẻ. Ghi chú tay đặt sau " ‖ " và được giữ nguyên. Làm gì với nick (gán kênh, tắt/bật, ngâm) thì chạy `ghi_chu_tu_dong.py <pid> --that` ngay, không chờ lượt mỗi giờ. "Xử lý ghi chú" nghĩa là làm cho ghi chú đủ và đúng, không chỉ đọc. Liên quan [[web-bang-dieu-khien]].
