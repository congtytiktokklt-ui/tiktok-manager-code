---
name: cum-nhieu-may
description: "Cụm M1 + M2 ngang hàng qua Tailscale + kho chung; M2 làm y như M1 (thị trường Mỹ); lấy nick hộ máy kia chỉ từ hộp thư chờ"
metadata:
  type: project
---

02/12/2026 người dùng: "tôi sẽ làm cụm vài máy, tối ưu đi". Từ 06/12 các máy ngang hàng, đồng bộ bằng `kho_chung.py`. Máy có thể KHÁC MẠNG → nối qua Tailscale (IP 100.x), đừng giả định cùng wifi.
11/12: "đổi hết sang cách làm và thị trường giống máy 1" → M2 không còn là phòng thí nghiệm; đánh giá M2 bằng +follow/nick/ngày so M1.
18/12: "bảo M1 lấy trong 249 nick đang chờ thôi" → máy này đăng nhập hộ máy kia thì CHỈ lấy nick còn trong hộp thư chờ (`Downloads\Acc tik tok`), không lấy nick đã gán profile (hai máy đăng nhập cùng 1 acc dễ bị khoá).

**Why:** muốn nhân rộng mà vẫn xem một web; thí nghiệm FR/UK ở M2 không ra view.
**How to apply:** lấy hộ nick: CẮT đúng N dòng khỏi tệp hộp thư máy kia (sao lưu trước, tránh lúc `nick_moi.py` chạy) rồi mới chép sang; N = số profile trống sẵn sàng. Tệp có mật khẩu: không in, không gửi ra ngoài cụm. SSH khoá đã thông 2 chiều (08/12): M1 `gleee@100.100.167.123`, M2 `8@100.105.189.126`, nhưng gọi qua `may_kia.py`. Thêm máy: `tai_lieu/cum/BAT_DAU_O_DAY.md`. Liên quan [[web-cloudflare]].
