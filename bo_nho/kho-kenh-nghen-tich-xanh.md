---
name: kho-kenh-nghen-tich-xanh
description: "20/12 kho kênh = 0 kênh gán được (đổi kênh 0/131, nick mới thiếu kênh) — gốc là ~2.000 kênh ≥100k sub chờ soát tích xanh, mỗi đêm chỉ soát 50"
metadata:
  type: project
---

20/12/2026: `kho_kenh.da_duyet()` trả 0 → luật đổi kênh nick chết view đổi 0/131 nick, 349 nick "chậm" + nick mới chưa setup không có kênh. Không phải lỗi code: trong 5.275 kênh chưa bị loại tay, 2.682 bị chặn vì ≥100k sub mà chưa soát tích xanh ("giu"), 1.927 đang dùng trong app. Soát bằng `kiem_tich_xanh.py --soat-kho` ~1,2 phút/kênh, ~47% GIU. Đã tăng task đêm 01:30 từ 50 → 200 kênh (giới hạn 300′) + chạy thêm 300 kênh tối 20/12.

**Why:** "hết kênh" làm tắc cả đổi kênh, gán kênh nick mới, thử chủ đề/ngách mới — một nút thắt chặn nhiều việc.
**How to apply:** thấy đổi kênh/gán kênh báo "không có kênh" → đếm rơi ở từng bộ lọc của `kho_kenh.kho()` trước khi nghĩ tới tìm kênh mới. Liên quan [[nick-dung-im-bien-phap-1912]], [[chu-de-lon-ngach-nho]].
