---
name: ke-hoach-10k-luat-thuong-truc
description: "Luật thường trực đã duyệt: tăng số bài, đổi kênh nick chết view TẠM DỪNG từ 28/12, mọi nick đứng im phải có luật xử lý, chưa thử đổi chủ đề thì đừng đề xuất bỏ"
metadata:
  type: feedback
---

08/12/2026 người dùng thấy "kém thế", "duyệt hết":
- Nick qua 7 ngày sạch → 2 bài/ngày; nick ngôi sao thử 3 bài.
- 28/12/2026 người dùng "ok cả 3": TẠM DỪNG máy tự đổi kênh nick chết view (thử A/B chưa thấy lợi); nick hỏng kênh / hết video vẫn được thay. Muốn chạy lại phải hỏi. Vẫn hỏi với nick ≥100 follow, nick bảo vệ, acc bán.
- Hashtag chủ đề cho mọi lịch; chọn kênh nhỏ, chỉ Shorts.

19/12: "phải có biện pháp cho toàn bộ nick đứng im và lên chậm". 21/12 "duyệt hết làm đi": nick ≥14 ngày đứng phải có luật xử lý chạy được, không chỉ báo cáo; đổi tên/bio theo clip nổ. 23/12: KHÔNG đồng ý ngừng nuôi nick 0 follow khi chưa tối ưu → đổi chủ đề khác trước, quá mức mới đề xuất bỏ (`bo_nick_0fl`), tắt lịch vẫn phải duyệt.

**Why:** 10 ngày mở 11 thí nghiệm mà không áp gì thì mất đà; follow đến từ clip nổ. 19/12 lộ ra hai luật "đã duyệt" gần như không chạy vì kẹt.
**How to apply:** chốt dừng đổi kênh nằm ở `data/doi_kenh_tu_dong/TAM_DUNG.txt` từng máy; số A/B ở `tai_lieu/cong_ty/04_so_tri_thuc.md`. `soat_luat.py` 11:30 báo luật nào chạy mà không ra việc. Nick dưới ~10 ngày đứng im là thường. "Áp nhanh nửa máy" KHÔNG áp cho task nghiên cứu ([[nghien-cuu-chi-de-xuat]]). Liên quan [[nick-ngon-cam-doi-kenh]], [[hen-bat-lich-nick-moi]].
