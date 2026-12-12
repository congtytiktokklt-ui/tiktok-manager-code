---
name: xu-ly-0view-shadowban
description: Cách tool xử lý nick 0 view / bị bóp / ban + gốc rễ reup
metadata:
  node_type: memory
  type: project
  originSessionId: bb573b69-4f68-4222-9e95-8d568261cf52
  modified: 2026-12-04T05:49:07.788Z
---

04/12/2026: cơ chế xử lý nick bị TikTok để ý / 0 view (tham khảo hội nhóm farm 2026):
- **Gốc 0 view của farm reup = nội dung không độc nhất.** TikTok bóp reup, sửa hời hợt (lật/crop/watermark) không qua được. App đã bù phần caption (use_ai_content=1, AI caption/hashtag mới mỗi bài) + cắt/re-encode (split_enabled=1); phần trùng còn lại là KHUNG HÌNH — trần của mô hình.
- **B soft-start** (`dieu_tiet_bai.py`): nick gán từ 04/12 & <7 ngày → 1 bài/ngày, ≥7 ngày sạch tự lên 2. `SOFT_START_TU` chặn áp ngược cho nick cũ đang chạy khoẻ. ĐÃ live (task 08:10/13:10).
- **A 0-view jail** (`scripts/soi_0view.py`, MỚI): ≥3 video ≥48h mà ≥80% <5 view → tạm dừng 3 ngày (tắt lịch) rồi tự bật lại. Trần 20 nick/lượt, bỏ nick proxy lỗi. Mặc định THỬ; tắt lịch nên cần người dùng đồng ý trước khi chạy --that tự động.

**Why:** người dùng hỏi cách xử lý 0 view/bị bóp/ban. Tool đã có dieu_tiet_bai (giảm bài khi bị gắn cờ) + tự tắt lịch nick chết; A/B lấp 2 lỗ hổng: 0 view thuần chưa gắn cờ, và soft-start tuần đầu.

**How to apply:** B tự chạy. A cần người dùng bật tự động (hỏi trước vì tắt lịch). Bài học: KHÔNG áp tối ưu ngược cho nick cũ đang chạy tốt (suýt cắt 277 nick). Liên quan [[dieu-tiet-nick-bi-bop]], [[quy-trinh-tu-dong]], [[ab-test-nuoi-profile]].
