---
name: nghien-cuu-chi-de-xuat
description: "Task Tăng trưởng 15:30 đánh giá + đề xuất; từ 30/12 được TỰ MỞ thử nghiệm trong giới hạn (mo_thu.py), nhân rộng vẫn phải hỏi"
metadata:
  type: feedback
---

20/12/2026 người dùng giao: mỗi ngày đánh giá thí nghiệm đang chạy (nhóm thử/đối chứng, tách máy, cỡ mẫu, % đủ dữ liệu, thiếu ≠ 0, cân bằng trước thử, nêu nhiễu) + đề xuất 1 thử nghiệm 1 yếu tố. Không tự đổi lịch, nguồn, bio, caption, nhóm; không gửi báo cáo ra ngoài.

**Why:** nghiên cứu cũ chấm sai chỉ số (view) và tự "áp nửa máy"; người dùng muốn thấy bằng chứng rồi tự duyệt.
**How to apply:** lời dặn `tac_vu_ai/phong-nghien-cuu.md`: khi sửa phải giữ chức năng, giờ 15:30, quyền; không chèn mã. Đề xuất vào `cho_duyet`. Liên quan [[ke-hoach-10k-luat-thuong-truc]], [[hashtag-su-kien]].

30/12/2026 người dùng duyệt cho AI TỰ MỞ thử nghiệm mới không cần hỏi: mỗi lần một cái, tối đa 200 nick, tự dừng khi xấu đi. Xoá, đổi kênh, tắt lịch, nick beta và nick đang mạnh vẫn phải hỏi.
**Why:** họ muốn AI agent tự ra quyết định và mỗi ngày tốt hơn, không phải chờ gật từng thử nghiệm.
**How to apply:** chỉ qua `scripts/mo_thu.py`; thử nghiệm thắng muốn nhân rộng vẫn đưa `cho_duyet`.
