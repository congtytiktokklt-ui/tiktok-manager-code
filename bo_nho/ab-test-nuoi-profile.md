---
name: ab-test-nuoi-profile
description: "Thí nghiệm A/B đang chạy để quyết định có cần \"nuôi profile\" trước khi đăng nhập không"
metadata:
  node_type: memory
  type: project
  originSessionId: e1886dc0-6d54-429f-b530-de8a6e01b75e
  modified: 2026-11-30T02:18:48.546Z
---

Từ 30/11/2026 chạy A/B test xem "nuôi profile" (lướt web trước khi login, `scripts/nuoi_profile.py`) có đáng không. Người dùng chốt: tự tối ưu bằng số liệu, không đoán.

- Chia nhóm: `scripts/ab_nuoi.py` — từ profile id **398 trở đi**, id **chẵn = A (nuôi)**, id **lẻ = B (không nuôi)**. Lô 348–397 đã nuôi hết trước khi chốt → ngoài thí nghiệm. Config: `data/ab_nuoi.json`.
- `scripts/buoi_sang.py` bước 6 đã sửa: chỉ nuôi nhóm A; nhóm B đánh dấu `da_nuoi.json` (sẵn sàng) nhưng không mở trình duyệt. Có fallback nuôi-hết nếu `ab_nuoi` lỗi.
- So sánh: `scripts/ab_nuoi_sanh.py` (chỉ đọc DB). Task hẹn `ab-nuoi-ket-qua` 09:00 09/12 (lùi từ 08/12 vì nhóm A lỡ nuôi 03/12) tự so + báo chat + hỏi giữ/bỏ nuôi. **Chưa tự đổi quy trình** — chờ người dùng quyết sau khi xem kết quả.

**Why:** lô đầu không nuôi vẫn chạy ổn vài ngày, nhưng ban/bóp thường lộ sau 1–2 tuần nên chưa thể kết luận.
**How to apply:** nếu người dùng bảo bỏ nuôi, sửa `buoi_sang.py` hoặc cho `ab_nuoi.nhom_cua` trả 'B' hết. Liên quan [[quy-trinh-tu-dong]].

05/12: người dùng giữ ngày 09/12 ("cứ soi không sao"), lô TEST mỗi ngày một khác → so A/B THEO LÔ NGÀY (ab_nuoi_sanh.py viết lại, thước đo view/0-view/bóp/fl, có độ tin đủ/sơ bộ/ít). Tới 05/12 mới 7/98 nick đăng.
