---
name: phien-phai-bao-da-chuan-chua
description: 05/12: người dùng muốn mọi phiên/báo cáo nói rõ cái gì đã kiểm chuẩn, cái gì nghi lỗi; không dời thí nghiệm, so theo lô ngày
metadata:
  type: feedback
---

Mọi phiên tự động và báo cáo phải nói rõ: đã kiểm gì (nguồn, phủ bao nhiêu nick), chưa kiểm được gì, nghi lỗi gì — chạy `scripts/tu_kiem.py` đầu/cuối phiên, ghi dòng "Tự kiểm". Thí nghiệm không dời ngày hẹn, đúng ngày cứ soi nhưng so trong cùng lô ngày và ghi độ tin.

**Why:** 04–05/12 phiên đánh giá gạt cảnh báo proxy là "giả" (đêm 124 bài lỗi), đề xuất đổi kênh nick đã chết, bỏ mặc 13 nick đổi hồ sơ hỏng; người dùng: "quét, đánh giá, test, chia chưa kĩ", "nên biết phiên làm việc thông báo các thứ đã chuẩn chưa và nghi lỗi".
**How to apply:** luật ở tai_lieu/luat_bao_cao.md mục 5; web có ô "🔍 Tự kiểm". Lỗi của phiên là việc cần đánh giá/nghiên cứu như mọi chỉ số khác. Liên quan [[ab-test-nuoi-profile]], [[web-bang-dieu-khien]].
