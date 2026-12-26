---
name: web-cloudflare
description: "Web chính https://congty.kienhieu.id.vn (đường hầm Cloudflare ở M1 + M2), vào bằng xin–duyệt thiết bị; người dùng từ chối mã email/mật khẩu"
metadata:
  type: project
---

Từ 12/12/2026 web chính = https://congty.kienhieu.id.vn, đường hầm Cloudflare `cong-ty-tiktok` chạy ở CẢ hai máy (`scripts/duong_ham.py`), một máy tắt web vẫn sống. Domain và tài khoản Cloudflare (Qtu1053@gmail.com) của người dùng; admin.kienhieu.id.vn và giacong-vn là app khác, không đụng.
Người dùng TỪ CHỐI đăng nhập bằng mã email. Thiết bị lạ bấm "Xin vào", chủ duyệt ở /quyen, nhớ ~400 ngày (`scripts/web_quyen.py`). /api/* luôn chặn từ Internet. Bản Pages cũ chỉ dự phòng.

**Why:** muốn xem từ mọi nơi, chủ yếu trên điện thoại, không gõ mã/mật khẩu; mọi thứ bám theo web, không đẻ tệp rời.
**How to apply:** đưa link qua `scripts/link_web.py`. Đừng đề xuất lại mã email/mật khẩu. Thêm máy giữ web: chép `~/.cloudflared/<id>.json` (bí mật) + `duong_ham.py cai --that`. Sửa web xong chạy `thu_web.py`. Trang chính = số chính, xếp hạng, việc cần quyết; số chẩn đoán để ở /chi-tiet. Liên quan [[cum-nhieu-may]], [[tiet-kiem-luot-ai]].
