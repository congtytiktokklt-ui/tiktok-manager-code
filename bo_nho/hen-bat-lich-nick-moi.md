---
name: hen-bat-lich-nick-moi
description: "Từ 11/12 nick mới gán kênh xong chỉ ngâm 1 ngày (trước 2), sau đó 1 bài/ngày 7 ngày đầu rồi tự lên 2; cả M1 + M2"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2c7ddc0a-2840-4a33-8d1d-1e89de04e99b
  modified: 2026-12-11T06:53:29.065Z
---

05/12 người dùng chốt cho MỌI nick mới: chờ rồi mới bật, 1 bài/ngày. 11/12 người dùng đổi: "ngâm xuống 1 ngày thôi" (đã xác nhận áp cả 2 máy).

**Why:** nick vừa đăng nhập mà đăng ngay / đăng nhiều thì dễ bị bóp; 11/12 người dùng muốn rút ngắn thời gian chờ.

**How to apply:** `data/cau_hinh.json` nick_moi_cho_ngay=1, nick_moi_bai_ngay=1 → gan_kenh_moi.py tự áp (lưu lịch TẮT, hẹn trong data/hen_bat_lich.json); hen_bat_lich.py tới hạn thì bật. Từ 08/12: qua 7 ngày sạch máy tự lên 2 bài (tang_bai.py). Lô uk_vid_don468 là ngoại lệ bật ngay 2 bài ([[lo-131-bat-ngay-2-bai]]). Liên quan [[ke-hoach-10k-luat-thuong-truc]], [[dieu-tiet-nick-bi-bop]].
