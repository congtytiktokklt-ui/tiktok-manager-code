---
name: nick-ngon-cam-doi-kenh
description: "07/12 nick đang làm ngon thì KHÔNG đổi kênh; thử chủ đề mới chỉ trên nick mới"
metadata:
  type: feedback
---

07/12/2026 người dùng: "mấy nick đang làm ngon có chủ đề đừng đổi nhé".

**Why:** nick ngon là tài sản đang tăng follow.
**How to apply:** danh sách `data/nick_bao_ve.json` (+follow/ngày ≥5, hoặc ≥100 follow, hoặc view trung vị ≥1000), code chặn ở `tool_profile/bao_ve_kenh.py`; chỉ mở khi người dùng nói rõ đúng nick (`CHO_DOI_KENH_NICK_NGON=<id>`). Đề xuất đổi kênh phải loại nick này. Nick ngon mà kênh nguồn hết video thật thì báo người dùng, đừng để nằm im (25/12 có 9 nick như vậy). Liên quan [[chu-de-lon-ngach-nho]].
