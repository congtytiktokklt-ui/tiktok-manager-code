---
name: dien-thoai-tu-xu-ly-verify-email
description: "15/12 người dùng cho phép nick điện thoại gặp 'Verify it's really you' / 'No internet connection' thì TỰ xử lý, không đẩy Cần quyết"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0a1f2662-efb6-41ad-81a9-fe7199d80333
  modified: 2026-12-15T10:44:37.082Z
---

**(16/12) TẠM BỎ:** người dùng dặn bỏ qua mọi việc điện thoại ([[bo-qua-dien-thoai-tap-trung-nick-moi]]). Chỉ dùng tệp này khi họ tự nhắc tới điện thoại.


Nick đăng nhập trên điện thoại bị TikTok bắt "Verify it's really you" (mã gửi về Hotmail) → tự đọc mã trong hộp thư và nhập; "No internet connection" → xoá proxy global cũ, mở lại mạng, thử lại. Chỉ báo Cần quyết khi: Maximum attempts, banned/suspended, 2FA về email lạ.

**Why:** 15/12 người dùng thấy 8 mục Cần quyết (nick #62,68,72,81,82,90,91,92) và nói "tự lấy code rồi xác minh đi… từ sau gặp lỗi đó tự xử lý nhé".

**How to apply:** việc điện thoại giao opencode ([[dien-thoai-giao-opencode]]); luật đã ghi vào `C:\code\phone_tiktok\NHIEM_VU_OPENCODE.md` mục "LUAT 15/12 TU XU LY" (M2). Mật khẩu email ở data/lo_*.json, không in.
