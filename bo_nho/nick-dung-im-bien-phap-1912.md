---
name: nick-dung-im-bien-phap-1912
description: "19/12 người dùng: phải có biện pháp cho TOÀN BỘ nick đứng im/lên chậm — đã gỡ kẹt luật tăng bài + đổi kênh; đổi kênh A/B, ngày so 28/12 (người dùng lùi hôm 23/12)"
metadata:
  node_type: memory
  type: project
  originSessionId: 4eba61ff-1a6d-4bda-90d0-a89e79868131
  modified: 2026-12-21T12:26:32.122Z
---

19/12/2026 người dùng: "phải có biện pháp cho toàn bộ nick đứng im và lên chậm" (M1 591/976 nick đứng im, M2 166/760). Họ muốn biện pháp phủ HẾT các nick đó, không phải vài nick/ngày.

Đã làm: luật tăng bài (7 ngày sạch → 2 bài, ngôi sao 3) bị kẹt vì mọi lịch split bị tính chiếm 25' → gỡ (M1 71 nick lên bài từ 20/12). Luật đổi kênh chết view chuyển sang task 10:40+14:40, chạy khi đo view xong (trước đó gần như không chạy).

Người dùng thấy "quy trình hiện tại đang lỗi vô cùng" → muốn soát kỹ. Đã thả 152 nick M1 khỏi thí nghiệm đã chốt (tang_bai.tn_dang_chay) và thêm scripts/soat_luat.py (task 11:30, cảnh báo vào goi_so_ai → Vận hành 12:00) để luật nào chạy mà không làm được việc thì bị báo.

**Why:** Đo M1 09–18/12: 56 nick đã đổi kênh tăng ngang 56 nick không đổi được (+fl/ngày 0,93 vs 0,85) → đổi kênh chưa chứng minh có ích. Nghiên cứu nhóm 63 nick đứng im (12→19/12): nick chỉ thoát khi có video ≥1k view (41% so với 1,5%); đăng nhiều thì dễ có video đó (≥12 video/tuần: 40%); nick 7–10 ngày tuổi 0% thoát.

20/12 người dùng "đồng ý" cả gói: tăng bài 2/3 bài, đổi kênh nửa số nick chết view (≤25/ngày/máy), soát luật 11:30.

21/12 người dùng "duyệt hết làm đi" + hỏi "đội đánh giá/nghiên cứu làm kiểu gì": nick ≥14 ngày đứng thì PHẢI có luật xử lý chạy được, không chỉ báo cáo. Đã áp: đổi tên/bio theo clip nổ (A/B `data/thi_nghiem_ten_theo_clip_2112.json`, so 28/12), luật đổi kênh thêm nick ≥14 ngày chưa clip 1k, đổi kênh khác chủ đề → tự đổi tên. Nghẽn thật là kho kênh cạn (tìm kênh đêm lỗi), không phải thiếu luật → `nick_cu_dung.py` + `soat_luat.py` báo khi luật đứng.

21/12 chiều người dùng thấy "27/12 lâu quá" → dời so A/B về **24/12** (`AB_DEN` trong doi_kenh_tu_dong.py) và thêm 57 nick M1 ≥30 video <10 FL (lẻ đổi kênh, chẵn giữ). Bỏ ra: 3 nick bảo vệ, 1 nick tắt lịch, 4 nick đã ở nhóm C. Nổ đột ngột (+≥50 fl/1 ngày khi <20 fl, ≥20 video) chỉ 4/1.892 nick-ngày (~0,2%).
So nhóm M1 21/12 (≥20 video): nick <10 FL chỉ 3% có clip ≥10k và 0,4 fl/1000 view; nick 100–999 FL 65% có clip ≥10k, 2,0 fl/1000 view, đăng 16 bài/tuần vs 12; tuổi nick ngang nhau, không nick nào bị bóp (shadow 0%). → Khác biệt là clip nổ + tỉ lệ chuyển view→fl, không phải tuổi hay bị khoá.

**(23/12)** người dùng lùi ngày so A/B sang **28/12** (`AB_DEN`), vì nhóm đổi mới 21/50 nick có số.

**How to apply:** 28/12 so +fl/ngày T vs C trong data/thi_nghiem_doi_kenh_1912.json (id lẻ đổi, id chẵn giữ) rồi quyết giữ/bỏ luật đổi kênh. Nick đứng im mà <7 ngày từ bài đầu là bình thường (tuổi nick là yếu tố mạnh nhất), đừng tính là lỗi. Liên quan [[ke-hoach-10k-luat-thuong-truc]], [[nick-ngon-cam-doi-kenh]], [[muc-tieu-toi-cao-tang-fl]].
