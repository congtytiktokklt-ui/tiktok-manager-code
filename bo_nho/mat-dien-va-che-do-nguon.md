---
name: mat-dien-va-che-do-nguon
description: "Hai máy tắt cùng lúc = mất điện (15, 19, 20/12), UPS chưa mua; trần số nick chỉ tính sức máy; mạng M2 đã đạt 1 Gbps"
metadata:
  type: project
---

20/12/2026: M1 và M2 tắt đột ngột cùng lúc 15/12, 19/12, 20/12 (Kernel-Power 41 ở cả hai) = mất điện, không phải máy yếu hay lỗi code. Cả hai máy đã High performance, không ngủ. Đã đề xuất mua UPS, chưa quyết.
22/12 người dùng: "trần số lượng tài khoản nghĩa là lo cấu hình của máy thôi", Nord/proxy "vô tư đi".
25/12: card mạng M2 đã đạt 1 Gbps, đừng nhắc thay dây nữa.

**Why:** đi tìm lỗi code khi mất điện là phí công; họ dùng trần để biết máy còn gánh được bao nhiêu nick, Nord/proxy mua thêm được.
**How to apply:** máy lag/sập → so giờ Kernel-Power 41 hai máy trước, rồi `do_muot.py` lúc giờ đăng dày. Hỏi sức chứa → `tran_may.py`. Máy mới: kiểm `powercfg /getactivescheme` và giờ tự ngủ.
