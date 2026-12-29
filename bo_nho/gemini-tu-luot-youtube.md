---
name: gemini-tu-luot-youtube
description: "Gemini nghiên cứu YouTube: muốn ít luật, nhiều công cụ, tự lướt nhiều; hai máy chung một tài khoản Pro, 1 việc giao khoảng 5% hạn mức tuần"
metadata:
  type: feedback
---

25/12/2026 người dùng chê Gemini "nghiên cứu đểu": muốn cho đủ công cụ, dạy cách nghiên cứu, ít luật, tự lướt YouTube nhiều hơn. 21–22/12: đòi dùng Gemini 4; chê model Neon tốn.

**Why:** cho tự lướt thì cùng chủ đề "khoa học" 0 → 5 kênh.
**How to apply:** kết quả kém thì nới cách nghĩ/công cụ (`scripts/luot_youtube.py`, `CACH_LAM`) trước khi thêm luật cấm. Việc giao chạy qua `agy` (Pro), model `gemini-helium-*`; API miễn phí (`data/bi_mat/api_keys.json`) 20 lượt/ngày chỉ dự phòng, tự lùi model khi hết. Model theo việc: `MODEL_THEO_VIEC` trong `cau_hinh_ai`. Đo 25/12: ~210 lượt = 9,6% hạn mức tuần; tính tổng HAI máy trước khi nâng trần, xem bằng `agy usage --json`. Liên quan [[chu-de-lon-ngach-nho]].

26/12/2026: chê tiếp chat Gemini (chỉ trả lời chữ, không đo được, đòi vidIQ), muốn nó "ngon như Claude": tự đo, tự kiểm TikTok rồi mới đưa kênh. Đã nối công cụ chỉ đọc `scripts/gem_cong_cu.py`; thiếu gì thì thêm công cụ ở đó, việc ghi vào máy vẫn để Claude làm.

28/12/2026: người dùng bảo nối vidIQ cho Gemini (`scripts/vidiq.py`). Dùng gói miễn phí 150 điểm/tháng, 2 lần tìm/ngày; 20 điểm tặng/ngày phải bấm nhận tay. Người dùng hỏi xoay nhiều tài khoản miễn phí: không làm (lách hạn mức).

29/12/2026: chê "tìm kênh đểu", dặn "luật đừng căng quá và cho nó đủ công cụ". Việc người dùng giao dùng mức nới, thiếu nhẹ thì vẫn đưa ra kèm lưu ý để họ tự chọn, đừng loại lặng lẽ.
