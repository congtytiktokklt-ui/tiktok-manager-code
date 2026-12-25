---
name: de-y-han-nord
description: 25/12/2026 người dùng dặn để ý hạn tài khoản Nord; app không lưu ngày hết hạn, chỉ có ngày thêm vào app
metadata:
  type: project
---

25/12/2026 người dùng dặn: "để ý hạn tài khoản nord". Ngày hết hạn thật CHƯA biết (đã hỏi người dùng, chờ trả lời).

Ngày THÊM vào app (`nord_accounts.created_at`), không phải ngày mua hay hết hạn:
- M1: Acc 1 25/11, Acc 2 26/11, Acc 3 + 4 27/11, Acc 5 + 6 18/12.
- M2: Acc 1 28/11, Acc 2 + 3 + 4 09/12.

**Why:** mỗi acc Nord gánh khoảng 250 profile; hết hạn là cả nhóm ngừng đăng cùng lúc.
**How to apply:** khi có ngày hết hạn thì ghi vào đây và làm phần nhắc trước. 25/12 đã tìm hết tệp 2 máy, sổ, phiên chat cũ: KHÔNG có ngày hết hạn, đừng tìm lại; my.nordaccount.com trong trình duyệt của app Claude chưa đăng nhập. `scripts/canh_nord.py` (canh_app gọi mỗi giờ) chỉ báo SAU khi acc đã ngừng chạy, không báo trước hạn. Lỗi Nord thật trong `post_history` là "proxy authorization required", KHÔNG có số 407 (lọc "407" ra 0 là sai). Vài bài lỗi/ngày rải nhiều nick là bình thường. Thêm loại tin báo điện thoại phải hỏi trước: [[thong-bao-dien-thoai]].
