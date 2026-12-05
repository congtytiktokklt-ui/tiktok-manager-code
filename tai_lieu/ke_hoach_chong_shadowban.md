# Kế hoạch dài hạn chống shadowban / hạn đề xuất

Lập 04/12/2026. Đi cùng `tai_lieu/thuat_toan_tiktok.md` (thuật toán, giả thuyết G1–G4) và `nghien-cuu-niche-tiktok.md` mục 8.

## 0. Hiện trạng (số thật 04/12)
- 14/46 nick (30%) có video bị cờ "không lên FYP"; 10 nick có 1 video, 4 nick có 2 video; view = 0.
- Kiểm tay 2 video (#61 FR, #144 UK): caption = tiêu đề YouTube nguyên văn (kể cả `#shorts`, tên kênh gốc); nhạc = `original sound` (âm thanh gốc), không có nhạc thư viện.
- **Phát hiện lệch cấu hình:** #61 có `useAiContent: true` nhưng bài đăng 07:40 vẫn mang caption YouTube nguyên văn → AI caption có thể KHÔNG chạy thật. Cần kiểm trước mọi việc khác.
- Chưa phân biệt được nguyên nhân (tuổi nick / nội dung / kênh / IP) vì chưa có nhóm đối chứng.

## 1. Nguyên tắc
1. **Khác biệt hoá nội dung trước** — đây là nguyên nhân chính thức duy nhất TikTok công bố (không nguyên bản → không lên FYP).
2. **Làm từng thay đổi một, có nhóm đối chứng** — không đổi 5 thứ cùng lúc rồi không biết cái nào có tác dụng.
3. **Phát hiện sớm, ngắt sớm** — thấy cờ ở nick là giảm đăng ngay, không đợi nhiều ngày.
4. **Học từ số liệu** — mỗi ngày ghi lại nick nào bị cờ kèm đặc điểm (tuổi, nước, kênh, chủ đề, giờ, độ dài).

## 2. Bốn lớp

### Lớp A — Phòng (trước khi đăng)
| Việc | Cách làm | Kiểm |
|---|---|---|
| Caption riêng mỗi video | Sửa/kiểm `useAiContent` thật sự chạy; bỏ `#shorts`, tên kênh gốc, "| tên kênh"; 3–5 hashtag đúng ngách | Đọc `post_history` 5 bài mới nhất của 5 nick: không còn tiêu đề YouTube nguyên văn |
| Âm thanh | Giảm/tắt âm gốc + thêm sound thư viện TikTok đang trend (cần thử xem app có làm được không; nếu không thì thêm bước xử lý video trước khi nạp hàng chờ) | Nghe/soi 3 video; trang video hiện tên nhạc thư viện |
| Biên tập | Cắt khúc/đổi tốc độ nhẹ/khung viền do app tạo; che hoặc cắt logo kênh gốc | Xem khung hình, không còn watermark |
| Chọn nguồn | Loại kênh thiếu nhi/hoạt hình, kênh một-hãng-bản-quyền; ưu tiên kênh vlog/quay thật, Shorts ≤ 60s | Lọc ở bước duyệt kênh (`loc_ngach.py`) |
| Warm-up nick mới | Ngày 1–3 không đăng; ngày 4–7 một bài/ngày; tuần 2 mới lên 2 bài | Lịch tự BẬT theo tuổi nick, không bật tay |
| Không rập khuôn | Giờ đăng, độ dài, caption, nhạc khác nhau giữa các nick | Không có 2 nick cùng giờ + cùng kênh |
| Proxy | Mỗi nick một IP riêng đúng nước khán giả (đã rải 84 nick Pháp; nick UK còn lệch) | `rai_proxy_fr.py` thử sau mỗi lô mới |

### Lớp B — Phát hiện (hằng ngày, đã có một phần)
- Đã có: `do_luot_xem.py` (cờ từng video) → `diem_<ngày>.json`.
- Thêm: mỗi nick ghi **bài thứ mấy / tuổi nick / kênh / chủ đề / giờ đăng / độ dài / nước** vào `data/xu_ly_ngay/bang_theo_doi.jsonl`. Đây là dữ liệu để kiểm G1–G4.
- Báo ngày (không chỉ cờ): tỷ lệ nick bị cờ, view trung vị của 3 bài đầu, và nick lệch khỏi trung vị.
- Cờ chỉ có nghĩa khi nick ≥ 3 bài (bài học 04/12), nên phân loại: **theo dõi / đáng ngờ / xác nhận**.

### Lớp C — Xử lý (đã có `xu_ly_hang_ngay.py`, cần siết)
1. Cờ ≥ 2 ngày và ≥ 3 video → nghỉ 72 giờ (đã có).
2. Sau nghỉ vẫn cờ → đổi kênh nguồn (`doi_kenh_1nick.py`, tối đa 3 nick/ngày) và đổi chủ đề, không chỉ đổi kênh cùng loại.
3. Cờ lặp lần 2 → chuyển nick sang "nuôi lại": 1 bài/ngày, nội dung mới nguyên bản hơn.
4. Nick còn view 0 sau 14 ngày dù đã làm 1–3 → coi là nick chết, dừng đầu tư (đừng đốt thêm kênh).
5. Không xoá video hàng loạt, không kháng nghị tự động (người dùng quyết).

### Lớp D — Học (hằng tuần, thay vì đoán)
- A/B: chia nick mới thành 2 nhóm (vd đăng ngay vs warm-up 3 ngày) và so tỷ lệ cờ sau 7 ngày. Mỗi lần chỉ đổi 1 biến.
- Tạo 3 nhóm đối chứng cho lô kế tiếp: (1) caption AI + nhạc thư viện, (2) caption AI thôi, (3) như cũ.
- Ghi kết luận vào `data/xu_ly_ngay/gia_thuyet.md`; nhóm nào lệch rõ thì áp ra toàn bộ.

## 3. Thứ tự làm đề xuất
1. **Hôm nay:** kiểm vì sao AI caption không chạy (`useAiContent` đúng nhưng caption sai). Đây là lỗi cấu hình rẻ nhất để sửa.
2. Thử xử lý nhạc/biên tập trên 3–5 nick (nhóm A/B), giữ nhóm đối chứng.
3. Sửa lịch warm-up tự động theo tuổi nick (lô nick mới 50 nick sắp tạo là dịp áp ngay).
4. Thêm cột theo dõi vào bước 1a buổi sáng.
5. Sau 7 ngày đọc kết quả A/B rồi quyết áp rộng.

## 4. Chỉ số thành công
- Tỷ lệ nick có cờ giảm từ 30% xuống dưới 10% sau 2 tuần.
- View trung vị 3 bài đầu của nick mới > 200 (nick không cờ hiện 76–884).
- Không có nick nào đăng bài thứ 2 trong ngày khi chưa qua warm-up.

## 5. Rủi ro đã biết
- Cả mô hình (nhiều nick + proxy + antidetect) có thể trái điều khoản TikTok; kế hoạch này chỉ giảm rủi ro, không xoá rủi ro.
- Reup nội dung người khác luôn có rủi ro bản quyền; thay đổi chỉ làm video "đủ biến đổi" hơn, không bảo đảm được.
