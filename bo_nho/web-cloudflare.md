---
name: web-cloudflare
description: "12/12: web sống ở https://congty.kienhieu.id.vn (tunnel M1+M2), vào bằng xin–duyệt thiết bị, KHÔNG mã email; Pages cũ là dự phòng"
metadata:
  type: project
---

Từ 12/12/2026 web chính = https://congty.kienhieu.id.vn — Cloudflare Tunnel `cong-ty-tiktok` chạy trên CẢ M1 và M2 (scripts/duong_ham.py, task "TiktokManager - duong ham web"); máy nào tắt web vẫn sống. Domain kienhieu.id.vn của người dùng, tài khoản Cloudflare Qtu1053@gmail.com (có Zero Trust Free, team jolly-brook-7bc8; app khác admin.kienhieu.id.vn, giacong-vn — không đụng).

Người dùng TỪ CHỐI đăng nhập kiểu nhập mã email (Cloudflare Access OTP): muốn đơn giản, nhớ luôn, tự duyệt. → scripts/web_quyen.py: thiết bị lạ bấm "Xin vào", chủ duyệt ở /quyen (nút 🔑 góc phải), cookie ~400 ngày, đồng bộ M1↔M2. /api/* luôn chặn từ Internet.

Bản cũ https://cong-ty-tiktok-a8fa17.pages.dev (không mật khẩu, đẩy 2 tiếng) chỉ còn dự phòng, sẽ tắt khi người dùng vào được web mới.

Từ 12/12 web có: 💬 Chat Claude (scripts/web_chat.py, Claude Code CLI chạy nền mỗi máy bằng tài khoản Claude của máy đó, chế độ auto), 🖥 Màn hình (từng màn, chỉ admin), cài như app (PWA). Người dùng muốn MỌI THỨ bám theo web: số trực tiếp, báo cáo xem trong web (không đẻ tệp rời), giao diện tối ưu điện thoại.

**Why:** người dùng muốn xem từ mọi nơi, báo cáo hiện ngay, không gõ mã/mật khẩu.
**How to apply:** đưa link qua `scripts/link_web.py` (đã trỏ domain). Đừng đề xuất lại Access/OTP/mật khẩu. Thêm máy: chép ~/.cloudflared/<id>.json + `duong_ham.py cai --that`. Liên quan [[web-bang-dieu-khien]] [[cum-nhieu-may]].

12/12 tối: app web = 6 tab (Hôm nay, Nghiên cứu, Chat, Cần quyết, Màn hình, Thêm). Mục web cũ ở /muc/<tab>. Admin có nút Đồng ý/Không ở Cần quyết + Lệnh nhanh /lenh (web_lenh.py, danh sách trắng — không xoá/đổi kênh/bật-tắt lịch hàng loạt). Phòng Hồ sơ = script ho_so_tu_dong.py (DeepSeek), không còn task AI.
