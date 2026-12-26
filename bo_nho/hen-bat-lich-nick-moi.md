---
name: hen-bat-lich-nick-moi
description: "Nick mới: ngâm 1 ngày sau gán kênh, 1 bài/ngày 7 ngày đầu; cờ sớm vẫn đăng, nhưng 0 view từ bài đầu thì tắt lịch (nick_chet.py lo)"
metadata:
  type: feedback
---

05/12/2026 người dùng chốt: mọi nick mới chờ rồi mới bật, 1 bài/ngày. 11/12: "ngâm xuống 1 ngày thôi", cả hai máy. Bỏ nuôi profile.
14/12 nick bị cờ sớm: "cứ đăng đi, theo dõi". 17/12 đổi ý với nick 0 view từ bài đầu: "đừng đăng nữa, mất thời gian" → tắt lịch.

**Why:** đăng ngay/đăng nhiều dễ bị bóp; tạm dừng 3 ngày không cứu được nick nào (18 nick, 0 hồi).
**How to apply:** `cau_hinh.json` nick_moi_cho_ngay=1, nick_moi_bai_ngay=1; `gan_kenh_moi.py` lưu lịch TẮT, `hen_bat_lich.py` bật khi tới hạn, `tang_bai.py` lên 2 bài. Cờ sớm: không tự tắt tay, `nick_chet.py` lo theo luật. Liên quan [[ke-hoach-10k-luat-thuong-truc]].
