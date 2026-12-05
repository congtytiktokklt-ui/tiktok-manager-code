# Sổ tay công ty — tổng quan (cập nhật 01/12/2026)

## 1. Mục đích (người dùng chốt 01/12)
Xưởng nuôi nick TikTok khán giả Mỹ. **Thành phẩm** = nick đủ điều kiện:
- **Giỏ hàng** (TikTok Shop affiliate Mỹ: ~1.000 follower, 18+, không vi phạm nặng) → bán acc hoặc tự gắn giỏ.
- **Creator Rewards** (10.000 follower, 100.000 view/30 ngày, video **>1 phút**, nội dung **nguyên bản**) → tự kiếm tiền.

Số quan trọng nhất **không phải số nick đang nuôi, mà là số nick đạt chuẩn** và tốc độ nick tiến lên phễu.
Quy mô: hết 12/2026 khoảng 2.000–3.000 nick là trần cao; 10.000 là mục tiêu xa. Chi phí không theo dõi.

## 2. Sơ đồ công ty
| Phòng | Việc | Nhân viên (script = 0 token / AI = tốn token) |
|---|---|---|
| Giám đốc | Đặt hướng, duyệt ≤ 3 việc | Người dùng |
| Giám đốc điều hành (AI) | Đánh giá TUẦN đầy đủ chỉ số, nghiên cứu, đề xuất thay đổi | task `bao-cao-tuan` (CN 20:00) |
| Trưởng ca (AI) | Báo sáng gọn, xử lý đèn đỏ | task `bao-cao-buoi-sang` (07:40) |
| Trưởng phòng tăng trưởng (AI) | Chấm chủ đề/ngách, duyệt kênh, đổi tên/bio | task `danh-gia-cuoi-ngay` (21:30) |
| Nghiên cứu chủ đề (AI) | Chấm chủ đề đang thử, mở chủ đề mới, duyệt kênh, lọc ngách xấu | task `nghien-cuu-chu-de` (T3 + T6 20:00), file `data/thu_chu_de.json` |
| Thư ký | Gom số liệu → tóm tắt cho AI + bảng điều khiển | `cong_ty.py` (mỗi giờ) |
| Mua hàng / Kho | Nhận acc, kho 50 profile, tạo/nuôi profile | `nick_moi.py`, `buoi_sang.py`, `tao_lo_3acc.py`, `nuoi_profile.py` |
| Sản xuất | Đăng nhập, gắn kênh, bật lịch, đổi hồ sơ | `chay.py`, `gan_kenh_moi.py`, `doi_hang_loat.py` |
| Nội dung | Tìm kênh, lọc ngách, ưu tiên short, cắt 1 phút | `kho_kenh.py`, `loc_ngach.py`, `nap_dung.py`, `uu_tien_short.py` |
| Vận hành đăng | Giữ app sống, điều tiết số bài | `lam_moi_app.py`, `canh_app.py`, `dieu_tiet_bai.py` |
| Kiểm định | Quét follower, đo view/bóp, soi Studio, xoá 141, ẩn video cũ | `quet_hang_ngay.py`, `do_luot_xem.py`, `soi_studio.py`, `soi_toan_bo.py`, `an_video_cu.py` |
| Thành phẩm / Bán | Đánh dấu nick đạt chuẩn, xếp hạng, xuất acc | `xuat_acc_ban.py` (CHƯA có bước tự đánh dấu chuẩn — việc tiếp theo) |
| Nghiên cứu | Thí nghiệm A/B, luật TikTok | task thí nghiệm, `cap-nhat-dieu-khoan-tiktok` |
| Hạ tầng | Sao lưu, sức chứa máy | `sao_luu_tuan.py`, `data/cong_ty/cau_hinh.json` |

## 3. Nhịp làm việc
- **Web xem mọi thứ**: http://localhost:8686 (điện thoại cùng wifi: http://192.168.1.105:8686) — `scripts/web_bang.py`, tab Tổng quan/Hôm nay/Báo cáo/Nhật ký/Bài học/Lịch/Sổ tay. Sửa task AI → cập nhật `data/cong_ty/lich_ai.json`.
- **Mỗi giờ**: thư ký cập nhật `data/cong_ty/tom_tat.md` + `bang_dieu_khien.html`.
- **Mỗi ngày**: 07:40 trưởng ca (báo ≤ 3 dòng nếu xanh); 21:30 tăng trưởng (chỉ nhắn khi vàng/đỏ).
- **Mỗi tuần (CN 20:00)**: giám đốc điều hành — ĐỦ bộ chỉ số `01_bo_chi_so.md`, 5 góc nhìn, tối đa 3 thay đổi đề xuất, soi 1–2 script để tối ưu.
- **Mỗi tháng**: bảo trì, điều khoản TikTok.

## 4. Luật tiết kiệm token cho AI
1. Việc lặp lại → script. AI chỉ làm việc cần phán đoán.
2. AI đọc `data/cong_ty/tom_tat.md` TRƯỚC (~50 dòng). Chỉ mở file chi tiết cho mục 🟡/🔴.
3. Không đọc lại log dài, không in bảng to vào chat; chi tiết ghi file.
4. Số liệu so sánh lấy từ `data/cong_ty/chi_so.jsonl` (1 dòng/ngày), không tính lại từ đầu.

## 5. Sức chứa máy (đo lại 01/12 tối — bản trước SAI)
2× Xeon E5-2680 v4 (28 nhân / 56 luồng), RAM 64 GB, NVMe 500 GB (trống 181 GB), GTX 1050 Ti. Profile TB ~140 MB (397 cái = 55 GB).
- **Đăng bài không tốn máy**: app đăng qua API (948/948 bài không mở trình duyệt), không dựng lại video (0 lần encode). 1 bài từ giờ hẹn tới đăng xong: trung vị 1,1 phút, p90 2,1 phút. Upload TB ~64 MB/bài, ~22 giây.
- **Trần cũ 720 nick là do luật của mình**: `xep_gio.py` chỉ cho 1 bài/phút trên cả máy (1.440 bài/ngày). Ước "900 nick / 7,7 phút mỗi bài" trước đó là sai (lấy đỉnh bài/giờ do lịch hẹn, không phải sức máy).
- 01/12 nâng `bai_moi_phut` = 2 (`data/cong_ty/cau_hinh.json`) → trần ~1.410 nick (mô phỏng). Nấc 3 → ~2.100, nấc 4 → ~2.800. Lên nấc khi % lỗi đăng không tăng sau 2–3 ngày. Trần tự tính trong `cong_ty.py`.
- **Giới hạn tiếp theo (theo thứ tự sẽ gặp):**
  1. Proxy YouTube: 30 cái cho ~700 bài/ngày, lỗi tải là lỗi số 1. 2.800 nick (~5.600 bài/ngày) cần khoảng 150–250 proxy đa dạng → người dùng mua.
  2. Việc dùng trình duyệt (đăng nhập, nuôi, soi Studio, ẩn video, đổi hồ sơ): mỗi acc Nord 1 trình duyệt → 4 acc Nord = 4 luồng; RAM 64 GB chịu ~20–25 trình duyệt. Thêm acc Nord vào app (người dùng tự nhập mật khẩu) → 10–20 luồng. ĐÃ LÀM 01/12: bỏ khoá "mỗi lúc 1 lượt hàng loạt" (nick_moi từng bỏ lượt 12 lần) → bộ điều phối `tool_profile/dieu_phoi.py` gắn ở cửa `browser_open`: mỗi acc Nord 1 trình duyệt, tổng ≤ `toi_da_trinh_duyet` (10), 407 → nghỉ 15 phút. Thêm acc Nord = thêm luồng song song.
  3. Nuôi profile 12 phút/profile (4 luồng: 50 profile ≈ 3,5 giờ). Nếu A/B 08/12 cho thấy nuôi không có lợi → bỏ, tiết kiệm hết phần này.
  4. Quét follower tuần tự ~3 giây/nick (3.000 nick ≈ 2,5 giờ) → thêm profile đọc chạy song song khi > 1.500 nick.
  5. Mạng: 2.800 nick ≈ 360 GB/ngày upload ≈ 33 Mbps trung bình.

## 5b. 10.000 nick (ước tính lại 01/12)
- Đăng: 20.000 bài/ngày ≈ 14 bài/phút, CPU nhẹ vì không render → `bai_moi_phut` ~14–15 (chưa biết app chịu bao nhiêu job song song — phải thử từng nấc).
- Mạng ~1,3 TB/ngày upload ≈ 120 Mbps trung bình → cáp quang 1 Gbps. Proxy YouTube ~500–700. Ổ ~1,4 TB profile → NVMe 2 TB.
- Trình duyệt cho đăng nhập/soi/nuôi 10.000 nick: 20–40 luồng → RAM 128 GB.
- Kết luận: có thể chỉ cần **1–2 máy** (nâng RAM 128 GB + ổ 2 TB + cáp 1 Gbps) thay vì 5 máy như ước cũ. Chưa biết: app 1 bản có chịu 10.000 profile/1 DB không → kiểm khi qua 3.000.

## 6. Việc tối ưu nhân viên đã thấy (chờ nghiên cứu)
- Lỗi tải YouTube là lỗi số 1 (24h tới 01/12: 125/130 lỗi). Proxy mới từ 15:00 01/12 — theo dõi.
- (đã xác minh 01/12) App hiện KHÔNG render (đăng nguyên bản mux copy) → GPU không phải nút thắt; chỉ quan trọng nếu sau này bật biến đổi video.
- Creator Rewards cần video >1 phút + nguyên bản, mâu thuẫn luật "video <1 phút" → cần chiến lược riêng cho nick lớn (≥5k fl).
- Chưa có bước tự đánh dấu nick đạt chuẩn giỏ hàng / xếp hạng bán.
- 01/12 SỬA: tìm kênh đêm bỏ qua khi tổng kho ≥ 150 dù chủ đề tốt nhất (quân sự) chỉ còn 1 kênh duyệt → kho_kenh.tim nay tìm theo chủ đề thiếu (OK + chờ duyệt < 20).
- 01/12 THÍ NGHIỆM: Chrome 150/158 trên profile id ≥ 398 theo (id//4)%2 (độc lập nuôi chẵn/lẻ và acc Nord id%4); vòng thử 4 chủ đề mới (hàng không, rèn-thủ công, trang trại, tàu biển).
