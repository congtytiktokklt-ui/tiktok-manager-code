---
name: chia-lo-nick-test-ngach-manh
description: Nick mới chia TEST/ngách mạnh — từ id 407 (tối 04/12) là 60% TEST / 40% ngách mạnh; lô 398–406 giữ 30/70 ăn chắc
metadata:
  node_type: memory
  type: project
  originSessionId: bb573b69-4f68-4222-9e95-8d568261cf52
  modified: 2026-12-04T05:00:20.203Z
---

04/12/2026: người dùng chốt chia nick mới (id≥398) làm 2 phần — **30% TEST** (giữ mọi thí nghiệm: nuôi A/B, Chrome 150/158, thử ngách mới) và **70% NGÁCH MẠNH** (ăn chắc, không thí nghiệm, chỉ gán ngách trọng số ≥1.0).

**Why:** không muốn đốt hết nick mới vào thí nghiệm; ưu tiên chạy ăn chắc trên ngách đang dẫn (quân sự, ảo thuật...). Chấp nhận thí nghiệm nuôi/Chrome gom số chậm hơn.

**Cập nhật tối 04/12:** người dùng: "test key mới khoảng 60% test còn 40% làm key đã tối ưu để nuôi" → từ id 407 chia **60% TEST / 40% NGÁCH MẠNH** (`TY_LE_THEO_ID` trong phan_lo.py; lô 398–406 giữ 30% để không đảo nhóm nick đang chạy). "key" = ngách/chủ đề.

**How to apply:** nút chỉnh ở `scripts/phan_lo.py` — `TY_LE_TEST=0.30`, `la_test(pid)`, `ngach_manh()`. Đã nối vào `ab_nuoi.nhom_cua`, `tao_lo_3acc.chrome_cho`, `gan_kenh_moi.chon_kenh`. Đổi tỷ lệ: thêm mốc vào `TY_LE_THEO_ID` (mốc lớn nhất ≤ id quyết định), đừng sửa mốc cũ. Production 70% cần đủ kênh ngách mạnh đã duyệt, thiếu thì nick chờ. Liên quan [[ab-test-nuoi-profile]], [[loc-ngach-chu-de]], [[claude-quan-ly-chinh]].
