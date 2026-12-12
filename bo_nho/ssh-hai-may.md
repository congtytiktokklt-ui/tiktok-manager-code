---
name: ssh-hai-may
description: "SSH bằng khoá giữa M1 và M2 đã thông 2 chiều (08/12), cách gọi lệnh sang máy kia"
metadata:
  node_type: memory
  type: reference
  originSessionId: 39f46601-7e83-4e95-a1ca-656a8c41d297
  modified: 2026-12-08T03:22:48.476Z
---

08/12 đã thử thật: M1 `gleee@100.100.167.123` ↔ M2 `8@100.105.189.126`, khoá `~/.ssh/id_ed25519` mỗi máy. Từ M1, `ssh 8@100.105.189.126 "cd 'C:\code\du-an-tool-profile v2'; py -X utf8 scripts/mcp.py app_info"` đọc được app Tiktok Manager của M2 (mới thử đọc, chưa thử ghi). Liên quan [[cum-nhieu-may]], [[hai-may-ngang-nhau]].
