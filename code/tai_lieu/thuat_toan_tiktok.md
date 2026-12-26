# Thuật toán TikTok + cách máy này áp dụng

> (26/12) Lập 04/12. Mục 1 (cách TikTok chấm) còn dùng; cột "Máy đang làm" ở mục 3–4 đã cũ: `tran_video.py`, `xu_ly_hang_ngay.py` đã cất, trần hiện tại 3 phút, nick mới 1 bài/ngày. Tệp `nghien-cuu-niche-tiktok.md` không còn.

- **Lập:** 04/12/2026. **Độ tin cậy:** [CT] = trang chính thức TikTok · [PH] = blog/nghiên cứu bên thứ ba (TikTok KHÔNG công bố trọng số, mọi thứ [PH] chỉ là xấp xỉ — phải kiểm bằng số của chính máy này).
- Đi cùng: `tai_lieu/dieu_khoan_tiktok.md` (luật, gậy, kháng nghị) và `nghien-cuu-niche-tiktok.md` (chủ đề, nước, giờ đăng, bản quyền).
- Cập nhật: task `cap-nhat-dieu-khoan-tiktok` (ngày 1) đọc lại; task `nghien-cuu-chu-de` (T3, T6) kiểm các giả thuyết ở mục 3 bằng số liệu thật.

## 1. TikTok chấm video thế nào (tóm tắt)
1. **Chia 3 nhóm tín hiệu** [PH, khớp mô tả của TikTok]: hành vi người xem · thông tin video (caption, âm thanh, hashtag) · thiết lập tài khoản (ngôn ngữ, vùng, thiết bị — yếu).
2. **Tín hiệu mạnh nhất** [PH]: tỷ lệ xem hết, xem lại, chia sẻ, lưu. Like/comment yếu hơn. Các nguồn không thống nhất thứ tự giữa "xem hết" và "chia sẻ".
3. **Chạy thử theo đợt** [PH]: video được đưa cho nhóm nhỏ trước; nhóm đó xem hết/chia sẻ tốt thì mới mở rộng. Vì vậy **3 giây đầu + độ dài vừa phải** quyết định nhiều nhất.
4. **Độ dài** [PH]: không có độ dài tối ưu chung. Nghiên cứu 32.000 video (Fanpage Karma): tương tác cao nhất ở 30–90 giây; Buffer: độ dài không quyết định, **hook và chất lượng** quan trọng hơn. → trần 2 phút của dự án là hợp lý, ưu tiên 15–60 giây.
5. **Nick mới** [PH]: 10–20 video đầu là giai đoạn thử; nên đăng đều 1–2 video/ngày hơn là dồn.
6. **Không đủ điều kiện lên For You (FYF)** [CT]: nội dung **không nguyên bản / sao chép không thêm gì sáng tạo**; (từ nguyên tắc cộng đồng) tin sai, nội dung rủi ro… Video "ineligible" vẫn còn trên trang cá nhân và tìm kiếm, chỉ **không được đề xuất** → đây chính là cờ "không lên FYP (hạn đề xuất)" mà `check_post` báo. Được kháng nghị [CT].
7. **Vi phạm lặp lại** → tạm khoá khỏi FYF, rồi hạn chế/khoá nick; khoá có thể lan sang **tài khoản liên quan** [CT] (xem điều khoản mục 2.3).
8. **Watermark/logo nền tảng khác, ảnh chụp màn hình, chất lượng thấp** [PH]: bị hạ đề xuất (nguồn không chính thức).

## 2. Đã có đủ chưa? (so với tài liệu hiện có)
| Chủ đề | Có trong tài liệu | Đủ? |
|---|---|---|
| Luật nhiều nick, gậy, kháng nghị, AI, tin sai | `dieu_khoan_tiktok.md` | **Đủ**, cập nhật hằng tháng |
| Nội dung không nguyên bản, bản quyền nhạc/hình | `nghien-cuu` mục 6 | Đủ lý thuyết; **thiếu kiểm chứng** app có làm thật không (mục 3) |
| Chủ đề, nước, giờ đăng, warm-up | `nghien-cuu` mục 1B, 3, 8 | Đủ lý thuyết |
| **Cách thuật toán xếp hạng + độ dài + FYF** | trước 04/12 chỉ vài dòng | **Thiếu → file này bổ sung** |
| Xử lý video bị bóp/bị gõ/lỗi hàng ngày | buổi sáng 1a–1b (đọc cờ, soi Studio, xoá 141) | Thiếu bước **hành động với nick bị bóp** → `xu_ly_hang_ngay.py` (mục 4) |

## 3. Ứng dụng được chưa? (kiểm 04/12 bằng cấu hình thật)
| Khuyến nghị | Máy đang làm | Trạng thái |
|---|---|---|
| Video ≤ 2 phút, hook | Trần 2 phút áp 46 nick (`tran_video.py`, 04/12): Short >2p cắt 1 khúc 1p30; kênh dài >3p cắt khúc 2p | **ĐÃ ÁP** |
| Nick mới warm-up 1–3 ngày không đăng, tuần đầu 1 bài/ngày | **Không**: nick FR/UK bật 2 bài/ngày từ ngày đầu | **LỆCH** — số liệu 04/12: 14/46 nick có video bị cờ "không lên FYP" (5/7 nick UK, nhiều nick 1–2 video đều bị cờ). Giả thuyết số 1 cần kiểm |
| Mỗi nick 1 IP, IP đúng nước khán giả | Đã rải 84 server Pháp riêng (04/12); nhưng kênh nhắm nhiều nước ≠ proxy Pháp/Mỹ/Anh | Một phần |
| Nhạc: tắt tiếng gốc/đổi nhạc TikTok; che watermark; biên tập lại | App có `renderStyle: subseg`, `useAiContent`; **chưa kiểm** có thật đổi nhạc/che logo | **CHƯA KIỂM** — việc kiểm: mở 3 video đã đăng, xem có logo kênh gốc/nhạc gốc không |
| Đăng đều, giờ cố định, nick khác nhau khác caption | Có (giờ cố định, AI caption) | Đã áp |
| Không xoá hàng loạt video khi tụt view | Chỉ xoá mã 141 đã xác minh | Đã áp |
| Kháng nghị khi video bị gõ oan | Có công cụ trong app, **chưa dùng** | Chưa — để người dùng quyết |
| Hạn chế nick bị bóp: dừng 2–3 ngày | **Mới thêm** `xu_ly_hang_ngay.py` | **ĐÃ ÁP (04/12)** |

**Giả thuyết cần kiểm bằng số của máy (T3/T6 kiểm):** (G1) nick đăng ngay từ ngày 1 bị cờ nhiều hơn nick warm-up; (G2) video >60 giây bị cờ nhiều hơn video ngắn; (G3) nick UK bị cờ nhiều hơn nick US vì lệch giờ/proxy; (G4) kênh nguồn cụ thể bị cờ lặp lại. Mỗi giả thuyết ghi kết quả vào `data/xu_ly_ngay/gia_thuyet.md`.

## 4. Quy trình xử lý hằng ngày video bị bóp / bị gõ / lỗi (chạy tự động trong buổi sáng 7:00)
1. `do_luot_xem.py` đọc cờ từng video (không mở trình duyệt) → `data/luot_xem/diem_<ddmm>.json`.
2. `soi_studio_ca_lo.py` soi nick hụt/bị cờ, **tự xoá video mã 141** (đã có từ trước).
3. **`xu_ly_hang_ngay.py --that` (mới):**
   - Nick có cờ 1 ngày → THEO DÕI.
   - Cờ ở ≥ 2 ngày khác nhau và tổng ≥ 3 video → **TẮT lịch 72 giờ** (tối đa 8 nick/ngày, né ±15 phút giờ đăng), hết hạn tự BẬT lại.
   - Sau khi nghỉ mà vẫn ≥ 2 video mới bị cờ → ghi `data/xu_ly_ngay/can_doi_kenh.json`.
4. Task AI 21:30: đọc `data/xu_ly_ngay/<ddmm>.md`; với nick trong `can_doi_kenh.json` chạy `scripts/doi_kenh_1nick.py <pid> --that` (tối đa 3 nick/ngày), rồi kiểm giả thuyết G1–G4 và ghi vào `gia_thuyet.md`.
5. **Nick lỗi đăng** (lỗi tải video, hết video, 48 giờ không đăng): `tinh_hinh_dang_bai.py` mục 5 + buổi sáng 1c tự nạp lại hàng chờ. Việc nặng hơn (đổi kênh) theo bước 4.
6. Nick bị tạm khoá / gậy nặng: **tắt lịch, tách riêng, báo ngay** (điều khoản mục 3.5) — không tự mở lại.
7. Không làm: xoá video hàng loạt, tự kháng nghị, đăng nhập lại nick bị khoá.

## Nguồn [PH]
- https://buffer.com/resources/tiktok-algorithm/ · https://blog.hootsuite.com/tiktok-algorithm/ · https://buffer.com/resources/how-often-should-you-post-on-tiktok/
- https://www.fanpagekarma.com/insights/optimal-tiktok-video-length/ · https://buffer.com/resources/longer-tiktoks-get-more-views-data/
- [CT] https://www.tiktok.com/community-guidelines/en/integrity-authenticity/ (nội dung không nguyên bản không đủ điều kiện FYF)
