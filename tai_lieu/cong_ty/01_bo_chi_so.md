# Bộ chỉ số + cách đánh giá (dùng cho đánh giá TUẦN — phải đủ mỗi lần)

Nguồn: `data/cong_ty/chi_so.jsonl` (1 dòng/ngày), `tom_tat.md`, file quét gốc. Luôn so **tuần này vs tuần trước** trên CÙNG tập nick.

## A. Phễu thành phẩm (quan trọng nhất)
1. Số nick theo mốc follower: 0 · 1–99 · 100–499 · 500–999 · 1k–10k (đủ giỏ hàng) · ≥10k.
2. Số nick MỚI qua mỗi mốc trong tuần; số nick dự kiến chạm 1k trong 30 ngày.
3. Đã bán trong tuần.

## B. Tăng trưởng follower
4. Tổng fl, +fl tuần, +fl trung bình/nick/ngày (xu hướng 7 ngày).
5. Fl theo **tuổi nick** (0–3, 4–7, 8–14, 15–30, >30 ngày) → biết nuôi bao lâu thì tới đâu.
6. **Nổi bật**: top 10 nick tăng mạnh (chủ đề, kênh, video nào kéo) → nhân rộng cái chung của chúng.
7. **Đứng yên**: nick ≥ 7 ngày không tăng → đổi kênh/chủ đề.

## C. Nội dung
8. View trung vị video ≥ 24h, % video bị bóp (không lên FYP), video viral (≥ 10k view) trong tuần.
9. Theo chủ đề và ngách: +fl/nick/ngày, view, % bóp → tăng/giảm trọng số chủ đề.

## D. Vận hành
10. Bài OK/ngày, % lỗi, nhóm lỗi chính; nick chết (10221), nick bị giảm bài, video 141.
11. Nhân viên script: việc nào lỗi/chậm/chưa chạy.

## E. Sức chứa
12. Nick bật lịch / trần; CPU, RAM, ổ đĩa trống; slot/ngày.

## 5 góc nhìn mỗi tuần
1. **Phễu**: chỗ nào nick bị kẹt nhiều nhất? (vd 1–99 → 100 khó nhất).
2. **Nhân rộng cái tốt**: nick/chủ đề/kênh nổi bật có điểm gì chung?
3. **Cắt cái xấu**: ngách, kênh, giờ đăng kéo xuống.
4. **Rủi ro**: bóp, khoá, lỗi tải, điều khoản TikTok đổi.
5. **Sức chứa**: còn chỗ cho bao nhiêu nick, nút cổ chai tiếp theo là gì.

## Luật thay đổi
- Mỗi tuần tối đa 3 thay đổi, mỗi thay đổi có số liệu đi kèm và cách hoàn tác.
- Thay đổi lớn (nhiều nick) thử nhóm nhỏ trước (A/B), đủ ≥ 3–7 ngày mới nhân ra.
- Ghi quyết định vào `tai_lieu/cong_ty/02_so_quyet_dinh.md`.
