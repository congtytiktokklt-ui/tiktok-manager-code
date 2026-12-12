---
name: dieu-tiet-nick-bi-bop
description: Từ 01/12 nick bị bóp/bị gõ tự giảm còn 1 bài/ngày (dieu_tiet_bai.py), sạch 7 ngày mới trả 2 bài; proxy nick là bắt buộc
metadata:
  type: project
---

01/12/2026 người dùng chốt: nick đang bị chú ý/bóp thì đăng ít (1 bài/ngày), còn lại tối ưu. Cài scripts/dieu_tiet_bai.py (Windows task 08:10 + 13:10): giảm khi ≥2/6 video gần nhất (≥24h) bị bóp hoặc có 141 trong 7 ngày; trả lại khi ≥7 ngày + ≥3 video mới sạch.

Cũng 01/12: người dùng định bỏ proxy chỗ không bắt buộc, nhưng nghiên cứu (data/nghien_cuu/0112_nen_tang.md) kết luận proxy Nord cho nick là bắt buộc (IP chung nối các nick) → không bật upload_bypass; proxy YouTube nên thay bằng loại đa dạng hơn chứ không bỏ.

**Why:** người dùng muốn tự tối ưu bằng số liệu, ít phải quan tâm.
**How to apply:** khi đổi lịch/slot của nick, kiểm data/dieu_tiet/trang_thai.json để không trả nhầm 2 slot cho nick đang bị giảm. Liên quan [[quy-trinh-tu-dong]], [[video-duoi-1-phut-uu-tien-short]].
