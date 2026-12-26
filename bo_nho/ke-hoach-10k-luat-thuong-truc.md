---
name: ke-hoach-10k-luat-thuong-truc
description: "Luật thường trực đã duyệt: tăng số bài, tự đổi kênh nick chết view (A/B so 28/12), mọi nick đứng im phải có luật xử lý, chưa thử đổi chủ đề thì đừng đề xuất bỏ"
metadata:
  type: feedback
---

08/12/2026 người dùng thấy "kém thế", "duyệt hết":
- Nick qua 7 ngày sạch → 2 bài/ngày; nick ngôi sao thử 3 bài.
- Máy TỰ đổi kênh nick chết view, ≤25/ngày/máy, không hỏi từng lần. Vẫn hỏi với nick ≥100 follow, nick bảo vệ, acc bán.
- Hashtag chủ đề cho mọi lịch; chọn kênh nhỏ, chỉ Shorts.

19/12: "phải có biện pháp cho toàn bộ nick đứng im và lên chậm". 21/12 "duyệt hết làm đi": nick ≥14 ngày đứng phải có luật xử lý chạy được, không chỉ báo cáo; đổi tên/bio theo clip nổ. 23/12: KHÔNG đồng ý ngừng nuôi nick 0 follow khi chưa tối ưu → đổi chủ đề khác trước, quá mức mới đề xuất bỏ (`bo_nick_0fl`), tắt lịch vẫn phải duyệt.

**Why:** 10 ngày mở 11 thí nghiệm mà không áp gì thì mất đà; follow đến từ clip nổ. 19/12 lộ ra hai luật "đã duyệt" gần như không chạy vì kẹt.
**How to apply:** 28/12 so A/B đổi kênh (`data/thi_nghiem_doi_kenh_1912.json`, id lẻ đổi, chẵn giữ; hạn `AB_DEN`) rồi mới giữ/bỏ luật; tới 18/12 đo thấy đổi và không đổi tăng ngang nhau. `soat_luat.py` 11:30 báo luật nào chạy mà không ra việc. Nick dưới ~10 ngày đứng im là thường. "Áp nhanh nửa máy" KHÔNG áp cho task nghiên cứu ([[nghien-cuu-chi-de-xuat]]). Liên quan [[nick-ngon-cam-doi-kenh]], [[hen-bat-lich-nick-moi]].
