---
name: model-opus-dau-oc-sonnet-tay-chan
description: "08/12 người dùng chốt model — Opus làm đầu óc (nghiên cứu/đánh giá), Sonnet/Haiku làm tay chân (quét, chạy lại), KHÔNG dùng Fable"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0c881604-54ca-43aa-9874-25b2139b5562
  modified: 2026-12-08T04:07:30.059Z
---

08/12/2026 người dùng: "mấy cái quét dùng model rẻ như sonnet hoặc haiku, nghiên cứu đánh giá thì dùng opus — opus làm đầu óc, còn lại làm tay chân, không dùng fable".

**Why:** tối 07/12 nhân viên AI hết hạn mức tuần, ngừng cả đêm; việc tay chân không cần model đắt.
**(16/12) Task hẹn giờ: tất cả dùng Opus** vì Sonnet trong task tự động kẹt chờ bấm cho phép; chỉ còn 2 task (Vận hành, Tăng trưởng). Luật Sonnet/Haiku chỉ còn áp cho việc chạy/quét ngoài task.
**How to apply:** task AI lên lịch đặt model theo `tac_vu_ai/tac_vu_ai.json` "model" (Opus: Nghiên cứu, Nội dung, Tối ưu, Trưởng ca tối, tuần/tháng, so-ket-qua-*; Sonnet: Trưởng ca sáng, Kỹ thuật, Hồ sơ). Phiên con (start_session) chạy lại/quét → model Sonnet/Haiku. Model lưu trong app từng máy, không trong SKILL.md → máy mới phải tự đặt. Liên quan [[claude-quan-ly-chinh]], [[hai-may-ngang-nhau]].
