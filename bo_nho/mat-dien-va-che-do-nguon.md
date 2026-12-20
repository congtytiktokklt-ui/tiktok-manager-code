---
name: mat-dien-va-che-do-nguon
description: "20/12 M1+M2 tắt cùng lúc (15/12, 19/12, 20/12) = mất điện, không phải quá tải; cả 2 máy từng cài tự ngủ 30 phút — 20/12 cả M1 và M2 đã High performance, không ngủ; UPS chưa mua"
metadata:
  node_type: memory
  type: project
  originSessionId: 4b570b40-a92d-40fd-8879-614b5bdd2129
  modified: 2026-12-20T03:20:44.027Z
---

20/12/2026 người dùng kêu web + máy lag. Kiểm: M1 và M2 tắt đột ngột CÙNG LÚC (Kernel-Power 41 + EventLog 6008 ở cả hai) ~17:00 15/12, ~05:00→07:23 19/12, ~07:24→08:23 20/12 → mất điện chung, không phải máy hỏng hay quá tải (CPU <12%, RAM trống ~51/64 GB, web qua Cloudflare 0,3–0,45 giây). Mất điện cũng là lý do buoi_sang 2 máy "chết ngang không dòng lỗi" sáng 20/12.

Cả 2 máy cài kế hoạch nguồn Balanced tự NGỦ sau 30 phút không ai dùng (M2 từng ngủ 28/11 00:41→08:45; M1 ngủ 22/11, 25/11). 20/12 M2 đã chuyển High performance (không ngủ, màn hình vẫn không tắt; hoàn tác `powercfg /setactive SCHEME_BALANCED`). Kiểm lại 20/12 10:20: M1 cũng đã ở "Hiệu năng cao", ngủ = không bao giờ (STANDBYIDLE AC/DC = 0) — mục "M1 chờ duyệt" cũ đã hết hiệu lực. Còn đề xuất mua UPS cho 2 máy (chưa quyết). Mất điện vẫn làm mất hẳn các khung đăng lúc máy tắt + task 06:15 làm mới app (chạy bù bỏ qua nếu trễ).

**Why:** tiến trình ở cả 2 máy cùng chết một giờ mà không có dòng lỗi thường là mất điện — đừng đi tìm lỗi code trước.
**How to apply:** máy lag/sập → so giờ Kernel-Power 41 của hai máy trước; trùng giờ = mất điện. Máy mới vào cụm: kiểm `powercfg /getactivescheme` và giờ tự ngủ. Liên quan [[cum-nhieu-may]], [[hai-may-ngang-nhau]].
