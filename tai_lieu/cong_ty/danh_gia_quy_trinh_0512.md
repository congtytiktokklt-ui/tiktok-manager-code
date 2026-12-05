# Đánh giá lại toàn bộ quy trình — 05/12/2026

Người dùng yêu cầu: "đánh giá lại toàn bộ quy trình làm việc, các lỗi và tìm cách tối ưu; quét thêm chỉ số (độ dài, dạng video, giờ đăng…), lấy được gì lấy hết để đánh giá và test tối ưu từng ngày".

## 1. Quy trình hiện tại (1 ngày)
| Giờ | Ai làm | Việc |
|---|---|---|
| mỗi giờ | Windows: canh app, thư ký (cong_ty.py), nick mới | app sống? lịch kẹt? proxy YT (05/12: tự hồi sinh); bảng số liệu + tự kiểm + web (đẩy Cloudflare 2 tiếng/lần) |
| 03:30 CN | sao lưu | |
| 06:15 | làm mới app | |
| 07:00 | buổi sáng | quét follower, đo view (check_post), soi Studio nick hụt/cờ mới, nuôi nhóm A |
| 07:40 | Claude: trưởng ca sáng | báo sáng (đèn + 5 chỉ số) |
| 08:10 / 13:10 | điều tiết bài | nick bị bóp còn 1 bài/ngày, nick mới khởi động chậm |
| 08:20 | soi 0 view | |
| 14:00 | Claude: Phòng Kỹ thuật | lỗi, bóp, Trùng, 0 view |
| 15:30 | Claude: Phòng Nghiên cứu | đòn bẩy, 1 câu hỏi, thí nghiệm |
| 18:30 | tìm kênh đêm | |
| 20:00 | Claude: Phòng Nội dung | chủ đề, duyệt kênh, lọc ngách |
| 21:30 | Claude: trưởng ca tối | sự cố, đổi hồ sơ, chốt ngày |

## 2. Lỗi tìm được (04–05/12) và nguyên nhân gốc
| # | Lỗi | Nguyên nhân gốc | Đã sửa |
|---|---|---|---|
| 1 | Gạt cảnh báo proxy YT là "báo giả", đèn xanh → đêm 124 bài lỗi | Suy luận "proxy sống ⇒ ổn" (proxy sống ≠ app đang dùng); cảnh báo đỏ mỗi giờ kèm chữ "báo giả" → quen gạt | canh_app tự bấm "Kiểm tra" (hoi_sinh_proxy_yt.py); tu_kiem soi "tạm dùng IP máy" trong log app |
| 2 | 13/40 đổi hồ sơ hỏng, không ai làm lại | Phiên tối đóng khi việc nền chưa xong, ghi "sáng mai kiểm" nhưng phiên sáng không kiểm; @ trùng không có đường lui | doi_ho_so tự thử 4 biến thể @; tu_kiem soi file kết quả việc đêm; luật 8 |
| 3 | Đề xuất đổi kênh 10 nick đã chết | Chép đề xuất cũ của Phòng Nội dung, không đọc lại DB | tu_kiem soi đề xuất nhắc nick tắt/bán; luật 2 |
| 4 | Số theo ngày trên web lệch ngày (04/12: 594/120 thay vì 703/10) | Dòng ngày ghi số "24h" đo sáng hôm sau | cong_ty đếm theo ngày lịch |
| 5 | A/B nuôi đếm "bài/nick"; so khi mỗi nhóm 3–4 nick | Thước đo sai; không tách lô | ab_nuoi_sanh theo lô ngày + độ tin |
| 6 | Báo sáng/Phòng Kỹ thuật dùng file view thiếu 142 nick (37%) | Đo view lần 1 lỗi reader, lần đo bù xong 14:19 — sau lúc các phiên đọc | tu_kiem báo phủ đo view; luật 0 chạy tu_kiem trước khi báo |
| 7 | Bài học "nap68 lật content_type" ghi 3 lần vẫn lặp (4 nick 68/274/308/309 đang 'both') | Bài học chỉ là chữ, không thành kiểm tra tự động | tu_kiem: "video dài lọt vào nick không chia phần", "nick sắp hết video" |
| 8 | Phiên 21:30 ôm 4 việc lớn trong ~9 phút | Đề bài quá dài (9 task ≈ 73 KB chữ), phiên làm vội | luật 9 "làm ít mà chắc"; tu_kiem gánh phần soi lặp lại |

**Mẫu chung:** phiên kết luận bằng chữ, không kiểm bằng số; bài học không biến thành kiểm tra máy; việc giao qua phiên không có người nhận.
**Cách sửa chung:** mọi thứ kiểm được bằng số → đưa vào `scripts/tu_kiem.py` (mỗi giờ, hiện web), phiên chỉ còn đọc kết quả + xử lý 🔴/🟡 + báo "Tự kiểm".

## 3. Dữ liệu: đã lấy hết những gì lấy được
`scripts/kho_video.py` (mới) — 1 dòng / video, ghép 5 nguồn: số đo TikTok (view, like, comment, share, lưu, độ dài, caption, Trùng/bóp/risk, riêng tư/xoá), bài đăng (video YouTube nguồn), hàng chờ (Shorts hay video dài, view YouTube nguồn, ngày ra), lịch (thứ tự lấy, loại, chia phần, AI), nick (chủ đề, kênh, sub kênh, lô TEST/mạnh, Chrome, nuôi, tuổi nick, bài thứ mấy, follower).
Chỉ số tính thêm: giờ VN + giờ Mỹ, thứ, nhóm độ dài, số hashtag, hashtag kiểu YouTube, emoji, dấu hỏi, "Part N", tỉ lệ like/share/lưu/comment, **view ở mốc 24h/48h/72h** (so công bằng giữa video đăng khác ngày).
Lần đầu: 4.171 video / 387 nick / 7 lần đo.

**Chưa lấy được (cần mở trình duyệt TikTok Studio):** thời gian xem trung bình, % xem hết, nguồn view (For You / hồ sơ / tìm kiếm). App không có lệnh API cho các số này (đã thử check_user, check_post). Đề xuất: mỗi sáng soi Studio thêm ~10 video (5 tốt nhất, 5 kém nhất) — làm sau.

## 4. Phát hiện đầu tiên từ kho (view sau 48h, 7 ngày, tương quan)
- **Video cắt khúc dài / "Part N" kém hẳn:** >3 phút view trung vị 78 (cả máy 309), 32% 0 view; so trong cùng nick: video >60s thua 62/94 nick, "Part N" thua 32/49, nguồn video dài thua 14/17. → mâu thuẫn quyết định 01/12 (trần 3 phút vì Creator Rewards). Đã có đề xuất chờ duyệt `nc_0412_do_dai_video` (thử cắt 60–90s).
- **Hashtag có ích:** 3–5 hashtag view 673 vs 0 hashtag 218; cùng nick: ≥3 hashtag thắng 40/26, hashtag YouTube thắng 42/25 → nên thử điền hashtag chủ đề (`nc_0412_hashtag`), không cần DeepSeek.
- **Kênh nguồn nhỏ tốt hơn:** <50k sub 482 vs ≥200k 177 (đang thí nghiệm kênh nhỏ 06–14/12).
- **Giờ đăng:** 12–14h giờ Mỹ (0–2h sáng VN) view 579, 18–20h giờ Mỹ chỉ 238 → ứng viên thí nghiệm dời giờ.
- Chrome 158 > 150 (567 vs 290) nhưng nhóm 158 lệch tuổi/chủ đề → chờ so 06/12.

## 5. Test tối ưu từng ngày (cách làm từ nay)
1. Sáng: buổi sáng đo view → thư ký (mỗi giờ) thấy file view mới → tự chạy `phan_tich_don_bay.py` (kho_video + bảng đòn bẩy) → web ô "🧪 Đòn bẩy view".
2. Phòng Nghiên cứu 15:30 đọc bảng, chọn ≤ 1 thí nghiệm mới/ngày trên **lô TEST của ngày đó** (mỗi ngày 1 lô khác), ghi nhóm ra `data/thi_nghiem_*.json`.
3. Mỗi thí nghiệm so **trong cùng lô** + độ tin (đủ/sơ bộ/ít), đúng ngày hẹn cứ soi, không dời.
4. Kết quả "đủ" → đề xuất nhân rộng (người dùng duyệt); "sơ bộ" → soi tiếp.

## 6. Còn cần người dùng quyết
- Thử cắt khúc 60–90 giây thay 3 phút (chạm quyết định Creator Rewards 01/12).
- Điền sẵn 3–4 hashtag theo chủ đề cho 20 nick (thử 1 nick trước).
