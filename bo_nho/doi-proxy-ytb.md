---
name: doi-proxy-ytb
description: "Proxy YouTube: 30/12 máy phải TỰ cứu proxy chết, đừng để nhắc, nhưng chạy ngầm không chiếm máy; không gỡ khi chưa được gật, đổi lô mới làm ban đêm và người dùng tự dán; dải 160.187 tốt, 163.61 kém"
metadata:
  type: feedback
---

- 13/12/2026: thay lô proxy làm **ban đêm**; lô mới (có mật khẩu) Claude chỉ chuẩn bị tệp + kiểm, người dùng dán.
- 22/12: việc cứu proxy chỉ **12 lần/ngày**, chê 5 phút/lần là quá nhiều. 23/12 cho bấm ngay khi có chuỗi lỗi tải, vẫn trần 12.
- 23/12 trách vì 39 proxy hỏng bị gỡ sau câu "xử lý hết đi": "cũng để hết đấy cho tôi chứ sao lại xoá, cùng lắm là dán ra đâu đó".
- 25/12 cho chia dải 160.187: M1 giữ 7 cái, M2 nhận 6 cái.

- 27/12: người dùng thêm vào M1 30 cổng proxy xoay 23.141.116.x (IP ra là IPv6 cùng dải 2602:f791), muốn máy tự xoay qua API khi bị chặn; nhà bán ProxyMart (IPv6 xoay), khoá API ở `data/bi_mat/proxymart.txt` M1, script `xoay_proxy_yt.py`. Xoay qua API được nhưng vẫn bị chặn: đo 2 lần đều 30/30 bị YouTube chặn, lô cũ 6/12 tới 10/14 tải được → đừng đề xuất mua thêm IPv6 của nhà này. 00:48 đã gỡ khỏi app theo lời người dùng, chép ra Desktop M1.

- 27/12: người dùng duyệt cách tự cứu của họ: chép hết danh sách → bấm nút bỏ proxy chết → dán lại → Kiểm tra (họ làm tay 23:56 26/12 ra 94/94 sống). Máy tự làm, trần 12 lần/ngày vẫn giữ; phải còn đủ số proxy sau khi dán.

- **30/12: người dùng bảo "lần sau tự giác nhé, đừng để phải nhắc, proxy die thì làm sao tool chạy mượt"** → thay lệnh bỏ hẳn 29/12. Đã dựng lại `cuu_proxy_yt.py`, bật cả M1 và M2 (người dùng bảo bật luôn M2). "Có gì thì thông báo, hoặc không thì tự làm, việc tool chạy ổn định là quan trọng, ưu tiên" → tự làm trước, hỏng mới báo điện thoại. Sau đó: "cứ làm sao hiệu quả là được, không quan trọng bao nhiêu lần trên ngày" → bỏ trần 12 lần/ngày, chỉnh nhịp theo số đo mà không cần hỏi (M1 cứu khi ≥50% chết, M2 chỉ khi lỗi tải dồn). Proxy chết nhiều mà máy chưa tự cứu thì tự xử lý luôn, không đợi hỏi.
- 29/12 từng bảo bỏ hẳn vì "có cứu được tí nào đâu mà toàn lỗi và chiếm chuột" → tự cứu phải chạy ngầm, không chiếm máy. Cũng ghét cửa sổ đen bật lên khi đang dùng máy: việc nền phải chạy ẩn (`scripts/chay_an.py`).

**Why:** proxy là đồ họ bỏ tiền mua; số tụt mà không ai báo thì tưởng mất.
**How to apply:** không gỡ khi chưa gật ĐÚNG việc đó; được gật thì chép cái gỡ ra tệp trên Desktop máy đó và báo số lượng + chỗ để. Đo 25/12: dải 160.187 tải được ~92%, 161.248 ~50–70%, 163.61 gần 0; đo lại bằng `do_proxy_yt_that.py` trước khi mua/gỡ vì YouTube đổi chặn theo ngày. Khi mọi proxy chết, app tự tải bằng IP máy → gỡ bớt có thể làm tệ hơn. Cách xử lý: skill `references/05_su_co.md`.
