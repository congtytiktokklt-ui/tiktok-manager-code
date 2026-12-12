---
name: chrome-test-da-dang
description: "06/12 người dùng chốt: mọi profile tạo MỚI dùng Chrome 158 (bỏ chia đôi 150/158); nick cũ giữ nguyên; không xoay thêm bản Chrome"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 9aa95365-7d9d-441f-a1bc-ae40f1604ba5
  modified: 2026-12-06T07:49:34.013Z
---

06/12/2026 15:05 người dùng chọn "Chuyển 100% 158" sau khi so cùng lô ngày: 158 view TV 622 / 0-view 1% / bóp 2,2% so với 150: 246 / 6,1% / 7%. Trước đó (05/12) người dùng dặn chỉ dùng 2 bản 150/158, không xoay 7 bản, và chia đôi nick mới để đo.

**Why:** 158 đã thắng rõ; người dùng ưu tiên ăn chắc tăng FL hơn giữ phép đo đối chứng.

**How to apply:** `scripts/tao_lo_3acc.py` có `CHROME_MOI = "158"` (đặt None thì quay lại chia đôi theo CHROME_AB). Nick/profile cũ GIỮ bản đang chạy: app không có lệnh đổi Chrome cho profile đã tạo (profiles_edit chỉ sửa email/mật khẩu), nên các profile trống tạo trước 06/12 (vd 562–566) vẫn là 150. Không thêm bản Chrome khác khi chưa hỏi. Liên quan [[chia-lo-nick-test-ngach-manh]], [[ab-test-nuoi-profile]].
