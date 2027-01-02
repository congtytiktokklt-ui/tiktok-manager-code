# Tổng quan vận hành

## 1. Mục đích
Xưởng nuôi nick TikTok khán giả Mỹ, đăng Shorts lấy từ kênh YouTube. **Thành phẩm** là nick đủ điều kiện:
- **Giỏ hàng** (TikTok Shop affiliate Mỹ: ~1.000 follow, 18+, không vi phạm nặng) → bán acc hoặc tự gắn giỏ.
- **Creator Rewards** (10.000 follow, 100.000 view/30 ngày, video **trên 1 phút**, nội dung **nguyên bản**) → tự kiếm tiền.

Số quan trọng là số nick ĐẠT CHUẨN và tốc độ tiến lên, không phải số nick đang nuôi.
**Đích đang chạy (người dùng chốt 29/12)** là nuôi gối đầu mọi lứa. Đo số nick mới đạt 10.000 follow trong 7 ngày và trung vị số ngày từ bài đầu đến mốc. Kiểm thêm các mốc 100, 1.000 và 5.000, tách theo tuổi. Chỉ tính nick đang hoạt động, bỏ nhóm buff và đã bán.

## 2. Ai làm gì
| Ai | Việc | Giờ |
|---|---|---|
| Người dùng | Đặt hướng, bấm "Cần quyết" trên web, việc rủi ro | — |
| AI Vận hành (`phong-ky-thuat`, mỗi máy) | Máy chạy đủ, lỗi đăng/bù, nick hỏng/đứng im, ổ đĩa → `data/van_hanh/<ddmm>.md`, chỉ nhắn khi ĐỎ | 12:00 |
| AI Tăng trưởng (`phong-nghien-cuu`, 1 máy) | Đánh giá thí nghiệm, chủ đề/kênh/tiêu đề/giờ; đề xuất và thử đúng giới hạn `mo_thu.py` → `data/tang_truong/<ddmm>.md` | 15:30 |
| Script (task Windows, 0 lượt AI) | Mọi việc lặp lại | mục 3 |

Tên phòng cũ gặp trong code hay báo cáo cũ (Trưởng ca, Kỹ thuật, Sức khoẻ nick → Vận hành; Nghiên cứu, Tối ưu, Nội dung → Tăng trưởng).

## 3. Lịch chạy (giờ thật: `scripts/tac_vu_cum.json`; đừng tin giờ trong tên task Windows)
**Mỗi ngày**
| Giờ | Việc |
|---|---|
| 01:10 | Tự soạn nâng cấp (1 máy, bản nháp, chờ người dùng bấm Áp dụng) |
| 01:30 | Soát tích xanh kênh ≥100k |
| 03:30 | Sao lưu |
| 04:00 | Làm mới app + chép bản sao lưu của máy kia |
| 04:30 | Buổi sáng: quét follow → đo view → chấm điểm |
| 09:30 | Bảng điểm cụm |
| 10:30 | Soi chỉ số Studio |
| 10:40, 14:40 | Thay kênh nick hết video (đổi kênh nick chết view: tạm dừng từ 28/12) |
| 10:45, 13:10 | Điều tiết số bài |
| 10:55, 13:20 | Soi 0 view |
| 11:30 | Soát luật (luật nào chạy mà không ra việc) |
| **12:00** | **AI Vận hành** |
| 12:30 | Soi key và đối thủ |
| **15:30** | **AI Tăng trưởng** |
| 16:30 | Đổi hồ sơ nick mới |
| 18:30 | Tìm kênh |
| 20:00 | Cập nhật trọng số chủ đề |
| 22:30 | Gemini xem video + tự lướt từ video đang nổ (`luot_no.py`) + tự chọn tối đa 1 ngách (`mo_rong.py`) khi đã kiểm hết lượt trước |

**Lặp:** kho chung 30 phút (06–24h) · tự xử lý khi đèn đỏ 30 phút (`tu_xu_ly.py`: đỏ 2 lần liền → gọi AI, ≤3 lần/ngày/máy) · canh đăng bài 5 phút (báo điện thoại; tự cứu proxy YouTube, `cuu_proxy_yt.py`) · canh app, thư ký, đăng bù (08–22h) mỗi giờ · nhập nick mới 08:00 và 20:00 · canh nick kẹt 2 giờ (07–23h).
**Chủ nhật:** 00:30 soi toàn bộ Studio · 04:30 dọn rác (chỉ chuyển vào lưu trữ) · 15:10 dọn cache trình duyệt (thêm thứ Tư 15:10).
M2 lệch vài phút tới 20 phút (`lech_may`). M1 có thêm việc thử nghiệm riêng: xem `Get-ScheduledTask`; lời dặn từng việc: tìm tên trong `tasks/cu/`.

**Vòng nghiên cứu** nằm ở Nghiên cứu → Gemini → Sổ phản biện. Một mã cho mỗi lần tìm, dùng chung giữa hai máy. Giữ riêng ba kết quả đáng nghiên cứu tiếp, dừng và chưa rõ. Hướng được chọn có thể đi vào lượt tìm mới. Người dùng vẫn quyết định dùng kênh. Cách chấm trong `tac_vu_ai/phong-nghien-cuu.md` mục 6.
Khi còn việc chưa kiểm, chưa chạy xong hoặc sổ bị lỗi, cả ba luồng tự tìm đêm đều nhường lượt. Việc đã giao vẫn được xử lý. Số nick có tăng chỉ tính trên nick đủ hai mốc và không chứng minh tác dụng của nguồn.

## 3b. 5 chỉ số chính (đề xuất nào cũng phải nói nó đẩy chỉ số nào)
1. **Nick đủ 1.000 follow** (tổng, +mới)
2. **Sắp chạm 1.000 trong 30 ngày**
3. **+follow/nick/ngày**: tốc độ
4. **% lỗi đăng 24 giờ**: sức khoẻ vận hành
5. **% video bị bóp**: sức khoẻ nội dung

## 4. AI đọc gì trước cho đỡ tốn lượt
`data/cong_ty/tom_tat.md` (~50 dòng) trước; chỉ mở tệp chi tiết cho mục 🟡/🔴. So sánh theo ngày lấy từ `data/cong_ty/chi_so.jsonl`. Không đọc lại log dài, không in bảng to vào chat.

## 5. Sức chứa máy
- Hỏi "máy gánh được bao nhiêu nick" → `py -X utf8 scripts/tran_may.py`: chỉ tính CPU, RAM, ổ đĩa (người dùng chốt 22/12), không lấy Nord, proxy hay luật giờ đăng làm trần. 26/12: M1 ~2.700, vướng RAM.
- Đăng bài đi qua API, không mở trình duyệt, ~1,1 phút/bài. Việc dùng trình duyệt (đăng nhập, soi Studio, đổi hồ sơ): mỗi acc Nord 1 cái, tổng ≤10.
- Nghẽn thật hiện nay là tải video từ YouTube (skill `references/05_su_co.md`).

## 6. Việc đang mở
Web Công việc tổng hợp hai máy, mục Cần quyết chỉ dành cho lựa chọn của chủ. Sổ bàn giao gốc nằm tại máy nhận việc. Lịch và thẩm quyền xem `CLAUDE.md`.
