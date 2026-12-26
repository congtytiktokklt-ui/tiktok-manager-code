---
name: dien-thoai-giao-opencode
description: "15/12 người dùng: MỌI vấn đề điện thoại giao opencode xử lý, Claude chỉ gửi 1 câu lệnh ngắn"
metadata:
  node_type: memory
  type: feedback
  originSessionId: ffc9c79c-8ce8-44d4-bf7e-18b55606d04b
  modified: 2026-12-15T09:44:42.175Z
---

**(16/12) TẠM BỎ:** người dùng dặn bỏ qua mọi việc điện thoại ([[bo-qua-dien-thoai-tap-trung-nick-moi]]). Chỉ dùng tệp này khi họ tự nhắc tới điện thoại.


Mọi vấn đề điện thoại (khoa hồi sức M2, C:\code\phone_tiktok) → giao opencode, Claude không tự mò sửa.

**Why:** 15/12 người dùng nói "tất cả các vấn đề về phone bảo opencode xử lý hết, chỉ gửi nó câu lệnh đơn giản ngắn gọn" — tiết kiệm lượt Claude.

**How to apply:** ở M2 chạy nền:
`cd C:\code\phone_tiktok; .venv\Scripts\python.exe -X utf8 tools\truc_opencode.py --phut 180 --lenh "<1 câu ngắn>"`
(giám sát tự nhắc khi opencode dừng giữa chừng). Xem kết quả: `data\opencode_benh_vien.log` (dòng TONG). Lịch sẵn: task OpencodeBenhVien 13:00. Liên quan [[benh-vien-doi-kenh-moi]], [[dien-thoai-chap-chon-binh-thuong]].

15/12 chốt thêm: task Claude "bac-si-dien-thoai" 11:45 chỉ còn chuyển 1 lệnh cho opencode rồi thoát (tac_vu_ai/bac-si-dien-thoai.md). truc_opencode.py tự bỏ qua nếu opencode đang chạy (không mở ca chồng).

16/12 người dùng chốt: opencode được TOÀN QUYỀN tự nghiên cứu gốc rễ + tự sửa code/cấu hình phone, không chỉ chạy việc; Claude không hỏi lại, chỉ giao lệnh rộng.
