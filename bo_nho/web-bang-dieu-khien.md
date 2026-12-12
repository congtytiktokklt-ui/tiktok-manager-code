---
name: web-bang-dieu-khien
description: "Người dùng xem MỌI THỨ qua 1 web — từ 08/12 link đưa cho họ là Cloudflare (link_web.py), không phải localhost"
metadata:
  node_type: memory
  type: feedback
  originSessionId: d681a194-d678-4e4a-b08f-8e503d151827
  modified: 2026-12-08T03:50:00.000Z
---

02/12/2026 người dùng: "tôi xem mọi cái là chỉ xem qua đấy thôi". 08/12 người dùng phàn nàn task tự động "vẫn chỉ biết localhost" → web người dùng xem là WEB CLOUDFLARE CHUNG (Cả cụm + `/may/<mã>/`); localhost:8686 (`scripts/web_bang.py`) chỉ là máy chủ nội bộ mà Cloudflare chụp lại.

**Why:** người dùng thấy mở file/tab rời "phiền quá", và xem từ điện thoại ở ngoài nên link localhost vô dụng.
**How to apply:** đưa link bằng `py -X utf8 scripts/link_web.py [tệp.md]` (`--day` đẩy ngay); báo cáo mới ghi .md vào thư mục có trong NHOM_BAO_CAO (hoặc thêm nhóm vào web_bang.py); ghi việc vào tasks/todo.md; tạo/sửa task AI → sửa tac_vu_ai/ (chung 2 máy) + cập nhật data/cong_ty/lich_ai.json. Liên quan [[web-cloudflare]], [[hai-may-ngang-nhau]], [[muc-tieu-cong-ty]].
