---
name: cum-nhieu-may
description: Từ 02/12/2026 dự án chạy theo CỤM nhiều máy qua Tailscale; từ 06/12 các máy ngang hàng (xem hai-may-ngang-nhau)
metadata:
  node_type: memory
  type: project
  originSessionId: b59d1082-d4fd-48d8-a261-6dacacc3389a
  modified: 2026-12-05T18:35:43.600Z
---

**(06/12 trở đi) Các máy NGANG HÀNG, đồng bộ 30 phút/lần bằng `kho_chung.py`.** Đoạn dưới là cách cũ.

02/12/2026 người dùng: "tôi sẽ làm cụm vài máy, tối ưu đi". Đã dựng: máy này = M1 CHÍNH (192.168.1.105:8686). Mỗi máy phụ có Tiktok Manager + nick + acc Nord riêng; 6:00 tự `scripts/cum.py dong-bo --that` lấy code + tri thức (kênh đã chấm/duyệt, trọng số chủ đề, skill) từ máy chính. Thêm máy: `scripts/dong_goi_cum.py` → Desktop\goi_cum_may_moi → máy mới chạy `scripts/vao_cum.py`. Hướng dẫn: tai_lieu/cum/BAT_DAU_O_DAY.md.

03/12/2026: máy phụ của người dùng ở KHÁC MẠNG (không cùng wifi) → cụm nối qua Tailscale (IP 100.x, cùng 1 tài khoản mọi máy). Code đã hỗ trợ (`cum.py dia-chi`, `vao_cum.py --ip/--mo-cong`, web nhận 100.64.0.0/10). Đừng giả định các máy cùng mạng nhà.

**Why:** người dùng muốn nhân rộng (mục tiêu 2–3k nick cuối 12/2026, giới hạn là cấu hình máy) mà vẫn chỉ xem 1 web.
**How to apply:** (06/12 đổi: phần "máy chính/phụ, dong-bo" ở trên đã BỎ — xem [[hai-may-ngang-nhau]].) Sửa code ở máy nào cũng được, máy khác nhận trong 30 phút qua kho_chung. Sửa tac_vu_cum.json thì các máy khác chạy `vao_cum.py --tac-vu --that`. Có thêm script/task Windows mới → thêm vào scripts/tac_vu_cum.json; có thêm nhân viên AI lặp lại → thêm vào tac_vu_ai/. Báo cáo cả cụm: trang Cả cụm. Liên quan [[web-bang-dieu-khien]], [[muc-tieu-cong-ty]], [[claude-quan-ly-chinh]].
