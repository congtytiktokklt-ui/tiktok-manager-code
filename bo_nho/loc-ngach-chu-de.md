---
name: loc-ngach-chu-de
description: Từ 01/12 lọc theo NGÁCH (từng kênh YouTube) trong chủ đề để bỏ ngách xấu; lỗi tải video KHÔNG tính là ngách xấu
metadata:
  node_type: memory
  type: project
  originSessionId: e1886dc0-6d54-429f-b530-de8a6e01b75e
  modified: 2026-12-01T09:41:48.622Z
---

Từ 01/12/2026 người dùng muốn không chỉ chấm chủ đề lớn mà **lọc sâu vào NGÁCH** (= 1 kênh YouTube = 1 nick) để **bỏ các ngách nhiều lỗi**. Công cụ: `scripts/loc_ngach.py` (chỉ đọc) — ghép view + bị bóp (diem_*.json 3 ngày) + tên kênh/chủ đề/ngày gắn (kenh_youtube.json phan_cong) + lỗi tải (post_history) + video gõ 141 (xoa_tay.json) theo từng nick. Ra `data/loc_ngach_<DDMM>.md/.json`.

**Luật gắn cờ ngách XẤU** (chỉ nick gắn kênh ≥2 ngày):
- Bị bóp nặng: co_bop ≥ 70% số video VÀ view_max (3 ngày) < 500.
- Kênh chết: ≥3 lỗi tải VÀ **0 bài đăng thành công** (ok=0). **Quan trọng:** nick vẫn có bài OK = kênh chạy tốt, lỗi tải chỉ là bóp tải tạm thời → KHÔNG tính xấu. (Tuần này nhiều lỗi tải do [[video-duoi-1-phut-uu-tien-short]] nạp lại ồ ạt 30/11.)
- Bị gõ lặp: ≥2 video 141.
- Thêm bậc "yếu — theo dõi": view_max<300 + có ≥1 bài bị bóp.

**Kết quả 01/12:** 1 ngách xấu (#68 Quick WW2 Facts, quân sự: bóp 6/7, max 1 view) + 2 yếu (#200, #115). Dữ liệu view còn mỏng (~2 ngày, quét 01/12 dừng sớm vì proxy) nên lọc ngách cần thêm ngày mới chắc — giống luật chấm chủ đề (≥3 ngày, ≥5 nick, xem [[thi-nghiem-newest-chong-trung]] về giữ post_order).

**01/12 ĐÃ GẮN** vào task `danh-gia-cuoi-ngay` (bước B): mỗi đêm 21:30 tự chạy loc_ngach → ngách XẤU vào danh sách "đề xuất đổi kênh" cho duyệt (không tự đổi — luật vàng). loc_ngach tự lấy 3 file diem mới nhất (theo mtime) nên tự cuộn ngày. #68 sẽ được đề xuất đổi kênh tối nay chứ chưa tự đổi.
