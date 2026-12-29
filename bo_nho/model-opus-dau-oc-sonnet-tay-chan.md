---
name: model-opus-dau-oc-sonnet-tay-chan
description: "Opus nghĩ/quyết, Sonnet/Haiku chạy/quét, không Fable; task hẹn giờ đều Opus; từ 29/12 dùng bản 5.6 cả 2 máy"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6e421f75-1a87-4502-8535-20c59acbd85b
  modified: 2026-12-29T03:51:59.498Z
---

08/12/2026 người dùng: "mấy cái quét dùng model rẻ như sonnet hoặc haiku, nghiên cứu đánh giá thì dùng opus… không dùng fable".

**Why:** tối 07/12 nhân viên AI hết hạn mức tuần, ngừng cả đêm.
**How to apply:** phiên con chạy lại/quét → Sonnet/Haiku. Task hẹn giờ (Vận hành, Tăng trưởng) đều Opus vì Sonnet trong task tự động kẹt chờ bấm cho phép (16/12). Model lưu trong app từng máy → máy mới phải tự đặt theo `tac_vu_ai/tac_vu_ai.json`. Liên quan [[tiet-kiem-luot-ai]].
29/12/2026 người dùng: mọi lịch + tự động ở cả 2 máy dùng bản 5.6 (Opus 5.6, Sonnet 5.6); Haiku chưa có 5.6 thì giữ 5.5. Code đọc từ `MA_MO_HINH` trong `scripts/web_chat.py`; task hẹn giờ phải do người dùng đổi hoặc bấm cho phép trong app của đúng máy đó (phiên auto/SSH bị chặn); 29/12 đã đổi xong M1, M2 để Default đang chạy Opus 5.6.
