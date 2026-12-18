---
name: m1-lay-nick-tu-hang-cho-m2
description: "18/12 người dùng — máy khác (M1) muốn đăng nhập hộ nick của M2 thì CHỈ lấy trong ~249 nick đang chờ ở hộp thư M2, không lấy nick đã gán profile M2"
metadata:
  node_type: memory
  type: project
  originSessionId: 218e2df0-17ca-4b85-a95c-0d6c8100c8f6
  modified: 2026-12-18T15:06:16.034Z
---

18/12/2026 người dùng dặn: "bảo M1 lấy trong 249 nick đang chờ thôi". M2 có ~249 nick nằm chờ trong hộp thư
`Downloads\Acc tik tok\ukkkkkkk_con_lai_*.txt` của M2 vì M2 hết profile trống (thiếu acc Nord thứ 5).

**Why:** nick đã gán vào profile M2 (có trong `data/lo_*.json` hoặc DB app của M2) vẫn được nick_moi.py của M2 tự thử lại
mỗi 6 giờ → nếu M1 cũng đăng nhập thì 2 máy đăng nhập cùng 1 acc TikTok (dễ bị khoá, lệch cookie).

**How to apply:**
- Máy kia chỉ lấy nick từ tệp hộp thư M2, KHÔNG lấy nick trong lo_*.json / profile của M2.
- nick_moi.py máy nhận sẽ TỪ CHỐI nick còn nằm trong hộp thư M2 (HOI_ACC tính cả "cho") → phải CẮT đúng N dòng khỏi tệp
  hộp thư M2 (giữ phần còn lại, sao lưu trước, tránh phút :20 khi nick_moi M2 chạy) rồi mới chép sang hộp thư máy nhận.
  Lấy N = số "Profile trống đã nuôi sẵn sàng" của máy nhận (`py -X utf8 -u scripts/nick_moi.py` chạy thử). Giống lần
  15/12 M1 chuyển 186 nick sang M2 (ghi ở todo_M1).
- Tệp có mật khẩu: không in ra chat, không gửi ra ngoài cụm. Liên quan [[lo-nick-moi-chuyen-may-2]], [[cum-nhieu-may]].
