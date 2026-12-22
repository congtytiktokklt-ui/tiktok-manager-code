# Sổ tay công ty — tổng quan (cập nhật 04/12/2026: sắp lại phòng ban + lịch chuẩn)

## 1. Mục đích (người dùng chốt 01/12)
Xưởng nuôi nick TikTok khán giả Mỹ. **Thành phẩm** = nick đủ điều kiện:
- **Giỏ hàng** (TikTok Shop affiliate Mỹ: ~1.000 follower, 18+, không vi phạm nặng) → bán acc hoặc tự gắn giỏ.
- **Creator Rewards** (10.000 follower, 100.000 view/30 ngày, video **>1 phút**, nội dung **nguyên bản**) → tự kiếm tiền.

Số quan trọng nhất **không phải số nick đang nuôi, mà là số nick đạt chuẩn** và tốc độ nick tiến lên phễu.
Quy mô: hết 12/2026 khoảng 2.000–3.000 nick là trần cao; 10.000 là mục tiêu xa. Chi phí không theo dõi.

> 06/12: chuẩn agency + vòng đánh giá liên tục (so máy, test-and-learn, "xong" đúng nghĩa): `05_quy_trinh_chuan.md`.

## 2. Sơ đồ công ty (sắp lại 04/12 — mỗi việc CHỈ 1 phòng làm)
| Phòng | Việc DUY NHẤT của phòng | Ai làm | Giờ |
|---|---|---|---|
| Giám đốc | Đặt hướng, chốt ≤ 3 thay đổi/tuần, việc rủi ro | Người dùng | — |
| Giám đốc điều hành (AI) | KPI tuần, nhân rộng cái tốt / cắt cái xấu, ≤ 3 đề xuất, sổ quyết định + sổ thí nghiệm, soi 1 script/tuần | task `bao-cao-tuan` | CN 19:00 |
| Trưởng ca sáng (AI) | Báo cáo sáng (tin nhắn bắt buộc duy nhất mỗi ngày), xử lý đèn đỏ buổi sáng | task `bao-cao-buoi-sang` | 07:40 |
| Phòng Nội dung (AI) | TẤT CẢ về chủ đề/kênh: trọng số chủ đề chính, chủ đề thử (6–8), duyệt kênh, từ khoá tìm kênh, lọc ngách | task `nghien-cuu-chu-de` | 20:00 |
| Chuyên gia sức khoẻ nick (AI, từ 08/12) | Từng nick: giai đoạn, NGÂM bao lâu (jail/bóp/shadowban/chết/tắt lịch), bước tiếp + ai lo; đo lại nick ngâm tới mốc; đo hiệu quả ngâm; tra cứu 1 câu/ngày; sổ `06_so_suc_khoe_nick.md`, ngưỡng `data/suc_khoe_nick/luat.json`. Không ghi vào app — chỉ đề xuất | task `chuyen-gia-suc-khoe-nick` + `suc_khoe_nick.py` | 11:00 |
| Phòng Kỹ thuật (AI) | Sức khoẻ kỹ thuật: lỗi đăng, Trùng/hạn đề xuất, bóp, 0-view jail, 141, nick chết, task/script lỗi — xu hướng lên/xuống, nguyên nhân, sổ việc mở `data/ky_thuat/viec_mo.json` | task `phong-ky-thuat` + `ky_thuat.py` | 14:00 |
| Phòng Tối ưu Tiêu đề & Lịch đăng (AI, từ 06/12) | TẤT CẢ về tiêu đề/caption, hashtag, giờ đăng, số bài/ngày: tìm điểm mạnh, thiết kế + chạy A/B theo lô ngày (≤1 thí nghiệm mới/ngày), báo `data/toi_uu/<ddmm>.md` | task `phong-toi-uu-tieu-de-lich-dang` | 17:00 |
| Phòng Nghiên cứu (AI) | Cái gì làm view lên/xuống: (A) đòn bẩy theo thứ — T5 độ dài, T6 kênh/post_order, T7 tài khoản (T2 tiêu đề, T3 hashtag, T4 giờ/số bài đã chuyển sang Phòng Tối ưu 06/12), CN tổng hợp (`phan_tich_don_bay.py`); (B) 1 câu hỏi/ngày tìm web (`data/nghien_cuu/cau_hoi.json`); (C) thiết kế thí nghiệm (không tự chạy) + sổ tri thức `04_so_tri_thuc.md` | task `phong-nghien-cuu` | 15:30 |
| Trưởng ca tối (AI) | Vận hành: tự kiểm, sự cố buổi chiều/tối (nguyên nhân sâu → sổ việc Kỹ thuật), chốt ngày — không mở profile | task `danh-gia-cuoi-ngay` | 21:30 |
| Phòng Hồ sơ (AI) | Kiểm + làm lại đổi hồ sơ lần trước, đổi tên/@/bio lô nick mới | task `doi-ho-so-nick-moi` | 16:30 |
| Thư ký (script) | Gom số liệu → `tom_tat.md`, bảng điều khiển, tự chuyển chủ đề thử sang "đang thử" | `cong_ty.py` | mỗi giờ |
| Kho / Sản xuất (script) | Nhận acc, tạo/nuôi profile, đăng nhập, gắn kênh, bật lịch | `buoi_sang.py`, `nick_moi.py`, `gan_kenh_moi.py`, `chay.py` | 07:00, mỗi giờ 08–22 |
| Vận hành đăng (script) | Giữ app sống, điều tiết số bài | `lam_moi_app.py`, `canh_app.py`, `dieu_tiet_bai.py` | 06:15, mỗi giờ, 10:45+13:10 |
| Kiểm định (script) | Quét follower, đo view/bóp, soi Studio (video 141 GIỮ "Only me", không xoá — người dùng chốt 03/12) | `quet_hang_ngay.py` (trong buổi sáng), `soi_toan_bo.py` | 07:00, CN 00:30 |
| Tìm kênh (script) | Tìm kênh YouTube cho chủ đề thiếu | `kho_kenh.py tim` | 18:30 |
| Lính gác AI (script, 08/12) | Nhân viên AI quá giờ chưa có báo cáo (hết hạn mức / app tắt) + lệnh nền phiên cũ chạy > 24h → "Cần bạn quyết" trên web, tự bỏ khi hết | `canh_ai.py` (trong `canh_app.py`) | mỗi giờ |
| Hạ tầng (script) | Sao lưu, dọn rác | `sao_luu_tuan.py`, `don_rac.py` | 03:30 mỗi ngày, CN 04:30 |
| Thành phẩm / Bán | Xuất acc bán | `xuat_acc_ban.py` | khi người dùng cần |

Luật phân việc: phòng nào không phải việc của mình thì KHÔNG làm, chỉ ghi "chuyển phòng X" vào báo cáo. Trưởng ca tối không chấm chủ đề / duyệt kênh; Phòng Nội dung và Trưởng ca tối không đổi hồ sơ (chỉ Phòng Hồ sơ) / không xử lý sự cố.

## 3. Lịch vận hành chuẩn (NGUỒN DUY NHẤT — prompt task AI không chép lại giờ, chỉ trỏ về đây)
**Mỗi ngày:** (17:00 Phòng Tối ưu Tiêu đề & Lịch đăng, sau Phòng Nghiên cứu) 03:30 sao lưu → 06:15 làm mới app → 07:00 buổi sáng (quét, đo, soi, sửa hàng chờ, kho profile) → **07:40 báo cáo sáng** → **11:00 Chuyên gia sức khoẻ nick** → **14:00 Phòng Kỹ thuật** → **15:30 Phòng Nghiên cứu** → **16:30 Phòng Hồ sơ** (kiểm + làm lại đổi hồ sơ lần trước, đổi lô mới) → mỗi giờ 08–22 nick mới; mỗi giờ canh app + thư ký → 10:45, 13:10 điều tiết → 10:55, 13:20 soi 0-view jail (tự dừng 3 ngày, tự bật lại) → 18:30 tìm kênh → **20:00 Phòng Nội dung** (duyệt luôn kênh vừa tìm) → **21:30 Trưởng ca tối** (tự kiểm, sự cố, chốt ngày — không mở profile).
**Mỗi tuần (CN):** 00:30 soi toàn bộ Studio · 04:30 dọn rác · **19:00 giám đốc điều hành** (trước Phòng Nội dung 20:00 để không chạy chồng).
**Mỗi tháng (ngày 1, 10:00):** tổng kết tháng + bảo trì + cập nhật điều khoản TikTok (gộp 1 task).
Vì sao không phải mọi thứ đều hằng ngày: soi toàn bộ Studio mở MỌI profile (luật 10 profile/407) — hằng ngày đã soi nick hụt; đổi chiến lược lớn cần ≥ 3–7 ngày số liệu nên để tuần.

**Báo cáo vào chat:** sáng (luôn, ≤ 3 dòng nếu xanh) · tối (CHỈ vàng/đỏ hoặc có việc cần bạn) · tuần · tháng. Phòng Nội dung, Kỹ thuật, Nghiên cứu không nhắn (Kỹ thuật chỉ nhắn khi ĐỎ thật); 3 dòng kết luận của họ đi vào tin tối/sáng. Dòng chảy: Kỹ thuật thấy vấn đề → gửi câu hỏi → Nghiên cứu tìm cách → đề xuất thí nghiệm → giám đốc CN / người dùng chốt. Thí nghiệm: báo đúng ngày hẹn (task 1 lần).
**Web cho người dùng (08/12):** WEB CLOUDFLARE CHUNG https://cong-ty-tiktok-a8fa17.pages.dev (Cả cụm) + `/may/<mã>/` (bảng từng máy) — đưa link này, KHÔNG đưa localhost. Link thẳng tới 1 báo cáo: `py -X utf8 scripts/link_web.py <tệp.md>` (`--day` = đẩy web ngay). localhost:8686 / 192.168.1.105:8686 chỉ là máy chủ nội bộ (Cloudflare chụp từ đó). Sửa task AI → cập nhật `data/cong_ty/lich_ai.json`.

## 3b. 5 CHỈ SỐ CHÍNH (dòng đầu mọi báo cáo, cùng thứ tự)
1. **Nick đủ 1.000 fl** (tổng, +mới) — đích của công ty.
2. **Sắp chạm 1k trong 30 ngày** (số nick).
3. **+fl/nick/ngày** (trung bình máy) — tốc độ.
4. **% lỗi đăng 24h** — sức khoẻ vận hành.
5. **% video bị bóp** — sức khoẻ nội dung.
Mọi đề xuất phải nói nó đẩy chỉ số nào.

## 3c. Sổ sách (không để phình)
- `tasks/todo.md`: "Hồ sơ máy" + nhật ký THÁNG HIỆN TẠI. Task AI chỉ ghi 1 dòng/lần. Đầu tháng giám đốc tháng chuyển tháng cũ sang `tasks/luu_tru/todo_<yyyy-mm>.md`.
- Quyết định đã chốt → `02_so_quyet_dinh.md` (1 dòng). Thí nghiệm → `03_so_thi_nghiem.md`. Điều đã biết/chứng minh → `04_so_tri_thuc.md`.
- Báo cáo chi tiết ở file; chat chỉ bản lọc.

## 4. Luật tiết kiệm token cho AI
0. **Chọn model (08/12 người dùng):** Opus = ĐẦU ÓC (nghiên cứu, đánh giá, quyết định, so kết quả thí nghiệm: Phòng Nghiên cứu, Nội dung, Tối ưu, Trưởng ca tối, Giám đốc tuần/tháng, task so-ket-qua-*). Sonnet (hoặc Haiku cho việc rất đơn giản) = TAY CHÂN (báo cáo theo mẫu, đọc số, chạy script, quét lại, làm lại việc hỏng: Trưởng ca sáng, Kỹ thuật, Hồ sơ, phiên con chạy lại). KHÔNG dùng Fable. Model ghi ở `tac_vu_ai/tac_vu_ai.json` ("model"); app lưu model riêng từng máy → máy nào cũng phải tự đặt (`update_scheduled_task`). Task mới/phiên con: chọn theo luật này.
1. Việc lặp lại → script. AI chỉ làm việc cần phán đoán.
2. AI đọc `data/cong_ty/tom_tat.md` TRƯỚC (~50 dòng). Chỉ mở file chi tiết cho mục 🟡/🔴.
3. Không đọc lại log dài, không in bảng to vào chat; chi tiết ghi file.
4. Số liệu so sánh lấy từ `data/cong_ty/chi_so.jsonl` (1 dòng/ngày), không tính lại từ đầu.

## 5. Sức chứa máy (đo lại 01/12 tối — bản trước SAI)
2× Xeon E5-2680 v4 (28 nhân / 56 luồng), RAM 64 GB, NVMe 500 GB (trống 181 GB), GTX 1050 Ti. Profile TB ~140 MB (397 cái = 55 GB).
- **Đăng bài không tốn máy**: app đăng qua API (948/948 bài không mở trình duyệt), không dựng lại video (0 lần encode). 1 bài từ giờ hẹn tới đăng xong: trung vị 1,1 phút, p90 2,1 phút. Upload TB ~64 MB/bài, ~22 giây.
- **Trần cũ 720 nick là do luật của mình**: `xep_gio.py` chỉ cho 1 bài/phút trên cả máy (1.440 bài/ngày). Ước "900 nick / 7,7 phút mỗi bài" trước đó là sai (lấy đỉnh bài/giờ do lịch hẹn, không phải sức máy).
- 01/12 nâng `bai_moi_phut` = 2 (`data/cong_ty/cau_hinh.json`) → trần ~1.410 nick (mô phỏng). Nấc 3 → ~2.100, nấc 4 → ~2.800. Lên nấc khi % lỗi đăng không tăng sau 2–3 ngày. (Đây là luật giờ đăng, KHÔNG còn là trần.) **22/12: trần trên web = chỉ cấu hình máy (CPU, RAM, ổ đĩa) → `scripts/tran_may.py`.**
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

## 6. Việc tối ưu đang mở (giám đốc điều hành cập nhật mỗi CN; xong thì xoá dòng, ghi sổ quyết định)
- **Ổ đĩa trống 161→113 GB trong 4 ngày (−12 GB/ngày) → hết ~16/12**: dọn cache + cảnh báo <60 GB (đề xuất tuần 06/12).
- Tồn 426 nick chưa đổi hồ sơ, đổi 40/ngày (~11 ngày) → đề xuất nâng 80/ngày.
- Lỗi tải YouTube vẫn là lỗi đăng số 1 (đợt 05/12: 124 bài) → thêm proxy YouTube khi quá ~700 bài/ngày.
- Chưa nick nào đủ 1k; #15 (883 fl) ~2 ngày nữa → chưa có bước tự đánh dấu nick đạt chuẩn giỏ hàng / xếp hạng bán.
- Creator Rewards cần video >1 phút + nguyên bản → thí nghiệm Short 61–120s (chờ chỗ sau 11/12).
- 130 nick đứng yên ≥7 ngày; nấu ăn/thú cưng/thể hình +fl thấp → Phòng Nội dung đề xuất đổi kênh, giám đốc chốt.
- 141 dồn quân sự (6 nick gõ lặp) → theo dõi, đúng chốt 04/12 (không đổi hàng loạt).
- (10/12 Phòng Nội dung) KHO CẠN chủ đề thắng: quân sự 0, hài 0, thiên nhiên 0 kênh dùng được (đã gán hết; kênh còn lại bị bỏ vì súng/reup/lệch nhãn) → nick mới đang rơi vào vẽ/nhà cửa/thể thao (+fl thấp). Đã thêm 30 từ khoá; nếu tìm kênh 23:00 vẫn ra 0 → cần đổi cách tìm (kênh nhỏ <50k theo kênh mẫu đang thắng).
