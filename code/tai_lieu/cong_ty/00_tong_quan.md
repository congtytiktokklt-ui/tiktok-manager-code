# Sổ tay công ty — tổng quan (cập nhật 22/12/2026)

## 1. Mục đích (người dùng chốt 01/12)
Xưởng nuôi nick TikTok khán giả Mỹ. **Thành phẩm** = nick đủ điều kiện:
- **Giỏ hàng** (TikTok Shop affiliate Mỹ: ~1.000 follower, 18+, không vi phạm nặng) → bán acc hoặc tự gắn giỏ.
- **Creator Rewards** (10.000 follower, 100.000 view/30 ngày, video **>1 phút**, nội dung **nguyên bản**) → tự kiếm tiền.

Số quan trọng nhất **không phải số nick đang nuôi, mà là số nick đạt chuẩn** và tốc độ nick tiến lên phễu.
Quy mô: hết 12/2026 khoảng 2.000–3.000 nick là trần cao; 10.000 là mục tiêu xa. Chi phí không theo dõi.

> 06/12: chuẩn agency + vòng đánh giá liên tục (so máy, test-and-learn, "xong" đúng nghĩa): `05_quy_trinh_chuan.md`.

## 2. Ai làm gì (cập nhật 22/12 — bỏ sơ đồ 11 phòng cũ, đã gộp từ 11–12/12)
| Ai | Việc | Giờ |
|---|---|---|
| Người dùng | Đặt hướng, bấm "Cần quyết" trên web, việc rủi ro | — |
| AI Vận hành (`phong-ky-thuat`, mỗi máy) | Máy chạy đủ, lỗi đăng/bù, nick hỏng/đứng im, ổ đĩa → `data/van_hanh/<ddmm>.md`, chỉ nhắn khi ĐỎ | 12:00 |
| AI Tăng trưởng (`phong-nghien-cuu`, 1 máy) | Đánh giá thí nghiệm, chủ đề/kênh/tiêu đề/giờ; chỉ ĐỀ XUẤT, không tự áp → `data/tang_truong/<ddmm>.md` | 15:30 |
| Script (task Windows, 0 lượt AI) | Mọi việc lặp lại | mục 3 |

Các task AI khác trong `tac_vu_ai/tac_vu_ai.json` đều có `tam_dung` (kể cả Bác sĩ điện thoại, bỏ từ 17/12). Tên phòng cũ trong tài liệu khác = 1 trong 2 AI trên.

## 3. Lịch vận hành chuẩn (NGUỒN DUY NHẤT — giờ thật nằm ở `scripts/tac_vu_cum.json`; tên task Windows giữ giờ cũ, đừng tin giờ trong tên)
**Mỗi ngày:** 01:10 tự nâng cấp (`nang_cap.py`, 1 máy: AI soạn trên bản nháp, máy kiểm, chờ người dùng bấm Áp dụng ở Cần quyết) → 01:30 soát tích xanh → 03:30 sao lưu → 04:00 chép bản sao lưu của máy kia (`chep_sao_luu.py`) → 06:15 làm mới app → 07:00 buổi sáng (quét follower, đo view) → 09:30 bảng điểm cụm → 10:30 soi chỉ số Studio → 10:40 + 14:40 đổi kênh nick chết view → 10:45 + 13:10 điều tiết bài → 10:55 + 13:20 soi 0 view → 11:30 soát luật → **12:00 AI Vận hành** → **15:30 AI Tăng trưởng** → 16:30 đổi hồ sơ → 18:30 tìm kênh → 20:00 cập nhật trọng số → 22:30 Gemini xem video.
**Vòng nghiên cứu:** 22:30 `mo_rong.py` tự chọn 1 chỗ đào (ngách đang lên / chủ đề lớn ít làm / ngách Gemini gợi ý) → Gemini tìm kênh → người dùng bấm Dùng/Bỏ → 15:30 Claude phản biện (`mo_rong.py phan-bien`) → web đếm nick đang dùng có lên không.
**Lặp:** 30 phút kho chung (06–24h) · 30 phút tự xử lý khi đèn đỏ (`tu_xu_ly.py`: mục đỏ 2 lần kiểm liền → gọi AI sửa, ≤3 lần/ngày/máy) · 2 giờ cứu proxy YouTube (12 lần/ngày, người dùng chốt 22/12) · mỗi giờ canh app, thư ký, đăng bù bài lỗi (08–22h) · nhập nick mới 08:00 và 20:00 (người dùng chốt 22/12) · 2 giờ canh nick kẹt (07–23h).
**Chủ nhật:** 00:30 soi toàn bộ Studio · 04:30 dọn rác (chỉ chuyển vào lưu trữ) · 15:10 dọn cache trình duyệt (thêm 1 lần thứ Tư 15:10).
**Web cho người dùng:** https://congty.kienhieu.id.vn (→ /app). Không đưa link localhost.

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
- (22/12) Ổ C mất ~11–20 GB/ngày do cache trình duyệt → đã có task dọn cache Chủ nhật 15:10.
- Tồn 426 nick chưa đổi hồ sơ, đổi 40/ngày (~11 ngày) → đề xuất nâng 80/ngày.
- Lỗi tải YouTube vẫn là lỗi đăng số 1 (đợt 05/12: 124 bài) → thêm proxy YouTube khi quá ~700 bài/ngày.
- Chưa nick nào đủ 1k; #15 (883 fl) ~2 ngày nữa → chưa có bước tự đánh dấu nick đạt chuẩn giỏ hàng / xếp hạng bán.
- Creator Rewards cần video >1 phút + nguyên bản → thí nghiệm Short 61–120s (chờ chỗ sau 11/12).
- 130 nick đứng yên ≥7 ngày; nấu ăn/thú cưng/thể hình +fl thấp → Phòng Nội dung đề xuất đổi kênh, giám đốc chốt.
- 141 dồn quân sự (6 nick gõ lặp) → theo dõi, đúng chốt 04/12 (không đổi hàng loạt).
- (10/12 Phòng Nội dung) KHO CẠN chủ đề thắng: quân sự 0, hài 0, thiên nhiên 0 kênh dùng được (đã gán hết; kênh còn lại bị bỏ vì súng/reup/lệch nhãn) → nick mới đang rơi vào vẽ/nhà cửa/thể thao (+fl thấp). Đã thêm 30 từ khoá; nếu tìm kênh 23:00 vẫn ra 0 → cần đổi cách tìm (kênh nhỏ <50k theo kênh mẫu đang thắng).
