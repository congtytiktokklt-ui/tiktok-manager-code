---
name: thi-nghiem-newest-chong-trung
description: "Từ 30/11 thử post_order newest vs popular để giảm Trùng; so kết quả ~04-05/12, chưa tự nhân ra máy"
metadata:
  node_type: memory
  type: project
  originSessionId: e1886dc0-6d54-429f-b530-de8a6e01b75e
  modified: 2026-11-30T08:13:54.370Z
---

Từ 30/11/2026 đang chạy A/B chống "Trùng": đổi `post_order` 'popular'→'newest' trên **25 nick kênh tốt** (pids 6,11,13,30,81,105,109,112,113,116,117,122,124,130,131,138,146,157,166,205,206,207,209,218,219), 296 nick còn lại giữ 'popular' làm đối chứng. Gốc Trùng: cả máy dùng 'popular' → ai cũng đăng lại đúng clip viral.

**Why:** chỉ đổi 1 biến (postOrder) để A/B sạch — chưa thêm maxViews cap (#2). 10 nick vừa thay kênh 30/11 (51,60,61,62,66,69,80,84,92,101) cố ý giữ 'popular' để tách biến "kênh mới".

**How to apply:** ~04-05/12 so tỷ lệ Trùng/0-view của 25 nick newest vs nhóm popular rồi mới quyết định nhân ra máy — **chưa tự đổi quy trình**. Script scripts/thu_newest_3011.py, sao lưu data/sao_luu_newest_3011.json (hoàn tác được). Liên quan [[ab-test-nuoi-profile]] (test nuôi dùng id≥398 — thí nghiệm này cố ý loại dải đó để không chồng nhiễu).
