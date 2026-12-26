---
name: chu-dong-bao-ket-qua
description: "16/12 việc chạy nền/hẹn giờ thì Claude tự báo kết quả, không đợi người dùng hỏi"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0a1f2662-efb6-41ad-81a9-fe7199d80333
  modified: 2026-12-16T05:08:53.458Z
---

Việc chạy nền hoặc hẹn giờ (đăng nhập lô, tạo profile, giao opencode…) → tự báo kết quả khi tới mốc, không bảo người dùng "hỏi lại sau".

**Why:** 16/12 người dùng nói "chủ động báo kết quả nhé, không cần đợi tôi hỏi".

**How to apply:** đặt lệnh nền chờ tới mốc rồi đọc log (tự đánh thức phiên), trả lời ngắn. Phiên/app phải còn mở — nói rõ điều đó.

**Ngoại lệ (25/12): chat qua WEB** — trả lời xong là phiên kết thúc, KHÔNG được hứa "xong tôi báo". Chạy tách khỏi phiên, ghi dòng ĐANG CHẠY vào todo, chỉ chỗ xem trên web.
