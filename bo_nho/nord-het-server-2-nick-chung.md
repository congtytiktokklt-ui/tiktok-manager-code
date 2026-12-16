---
name: nord-het-server-2-nick-chung
description: 16/12 Nord Mỹ hết server thường cho cả cụm — người dùng chọn cho 2 nick chung 1 server (scripts/chung_server_nord.py)
metadata:
  node_type: memory
  type: project
  originSessionId: fe8b63e6-d4b2-42e1-bb29-0744a7cda6ca
  modified: 2026-12-16T10:53:22.136Z
---

16/12/2026: cụm đã dùng hết ~1586 server Nord Mỹ thường; nhóm "Dedicated IP" (~690 server) từ chối mọi acc. Người dùng chọn phương án **2 nick chung 1 server** (không mua thêm proxy, không đổi nước).

**Why:** 260 profile M2 kẹt trên server hỏng, 44 nick đứng đăng từ 14/12.

**How to apply:** nick/profile hỏng server → `py -X utf8 scripts/chung_server_nord.py` (thử) rồi `--that`: tối đa 2 profile/server, ghép với nick ít view, không ghép 10% nick nhiều view nhất, giờ đăng cách ≥60 phút, không dò proxy hàng loạt. Liên quan [[lo-nick-moi-chuyen-may-2]], [[bo-qua-dien-thoai-tap-trung-nick-moi]].
