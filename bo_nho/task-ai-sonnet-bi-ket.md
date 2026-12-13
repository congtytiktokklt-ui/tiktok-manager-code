---
name: task-ai-sonnet-bi-ket
description: 13/12 task AI hẹn giờ đặt model Sonnet bị kẹt chờ bấm cho phép (không có Auto mode) — dùng Opus cho task tự động
metadata:
  node_type: memory
  type: project
  originSessionId: 0aaa9a1c-eab1-4956-bc24-a518253df537
  modified: 2026-12-13T10:35:03.223Z
---

13/12/2026: task Bác sĩ điện thoại đặt model Sonnet → 5 ngày liền (09–13/12) đứng chờ người bấm "cho phép" ở lệnh đầu, ~50 phút tự dừng, không khám được. Người dùng duyệt đổi sang Opus → chạy xong ngay.

**Why:** Sonnet không có Auto mode nên task chạy ở chế độ thấp hơn, hỏi quyền mà không ai trả lời.
**How to apply:** task AI hẹn giờ cần chạy lệnh thì để Opus/Default, không đặt Sonnet/Haiku (dù [[model-opus-dau-oc-sonnet-tay-chan]] nói Sonnet làm tay chân — chỉ đúng cho subagent/phiên có người).
