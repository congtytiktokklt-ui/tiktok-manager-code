---
name: quy-uoc-ngay-vao-ghi-chu
description: "Ngày đăng nhập của profile ghi vào GHI CHÚ (note), không để trong tên profile"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 761ac6aa-7bf7-4db5-9914-d1afafa0b879
  modified: 2026-12-08T10:09:45.877Z
---

08/12/2026 người dùng đổi quy ước đặt tên profile: **ngày đăng nhập ghi vào GHI CHÚ (note), KHÔNG để trong tên**. Trước đó cùng hôm 08/12 người dùng từng bảo "thêm ngày đăng nhập ở cuối tên" (vd "US 1 0812"), rồi đổi ý sang để ngày ở ghi chú → tên trơn "US 1", note "0812".

**Why:** tên gọn hơn, ngày vẫn tra được ở ghi chú.

**How to apply:** khi tạo profile mới (profiles_create/profiles_import), đặt `name` = "<tiền tố> <số>" (vd "US 1"), rồi `profiles_set_note` note = ngày ddmm (vd "0812"). Lưu ý: app **KHÔNG có lệnh đổi tên profile qua MCP** (profiles_edit chỉ sửa email/mk/login; profiles_set_note chỉ sửa note; DB chỉ đọc) → tên phải đặt ĐÚNG ngay lúc tạo, không sửa sau được bằng tool. 25 profile US tạo 08/12 (id 226–250) lỡ mang tên "US N 0812" vì tạo trước khi người dùng đổi ý; đã set note "0812", tên có ngày để vậy (vô hại). Xem [[may-nay-la-m2-trong-cum]].
