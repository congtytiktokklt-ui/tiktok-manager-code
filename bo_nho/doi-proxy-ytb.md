---
name: doi-proxy-ytb
description: "Proxy YouTube — bỏ chết + dán lại đã có script tự làm; thay lô proxy mới thì làm ban đêm, người dùng tự dán"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0a1f2662-efb6-41ad-81a9-fe7199d80333
  modified: 2026-12-14T03:25:52.670Z
---

Người dùng dặn (13/12): đổi proxy YouTube làm **ban đêm**: copy → bỏ proxy chết → bôi đen số còn lại → dán đè → kiểm tra lại.

**Why:** đổi ban ngày đụng lúc đang tải bài.

**How to apply:** việc làm sống lại danh sách đang có đã do `scripts/hoi_sinh_proxy_yt.py` tự chạy trên M1 (nhật ký `data/canh_app/log.txt`) — kiểm nhật ký đó trước khi bảo người dùng làm tay. Lô proxy MỚI (dòng có mật khẩu) Claude chỉ chuẩn bị file + kiểm, người dùng dán.

16/12: lô mới M1 72 + M2 100, hạn 19/12; người dùng: chỉ nhắc ở máy 1 (scripts/theo_doi_proxy_yt.py, data/canh_app/proxy_lo_yt.json, trường "kem" ghi lô máy 2). Lô sau: `theo_doi_proxy_yt.py lo-moi <hạn> <tệp sao lưu cũ> --that`. (26/12: script theo_doi_proxy_yt.py đã cất, lô đó đã qua hạn; việc cứu proxy nay do `canh_dang.py` lo.)
