# Sổ thí nghiệm (giám đốc điều hành rà mỗi CN; kết luận xong → sổ quyết định)

| Bắt đầu | Thí nghiệm | Nhóm | Ngày so | Trạng thái |
|---|---|---|---|---|
| 30/11 | Nuôi profile vs không nuôi | id ≥ 398 chẵn = nuôi, lẻ = không | 09/12 (task `ab-nuoi-ket-qua`) | đang chạy — chưa tự đổi quy trình |
| 30/11 | post_order newest vs popular (chống "Trùng") | 25 nick newest | 05/12 (task `so-ket-qua-newest`) | đang chạy — chưa nhân ra máy |
| 01/12 | Chrome 158 vs 150 | id ≥ 398 theo (id//4)%2 | 06/12 (task `so-chrome-158-150`) | ĐÓNG 06/12: 158 thắng (view TV 622 vs 246, 0-view 1% vs 6%, bóp 2,2% vs 7%) → người dùng chốt mọi profile MỚI dùng 158 (CHROME_MOI) |
| 01/12 | Vòng thử chủ đề mới (hàng không, rèn, trang trại, tàu biển) | ~15% nick mới, 6 nick/chủ đề | ~11/12 (Phòng Nội dung chấm) | đang thử — trang trại, rèn khởi đầu tốt |
| 04/12 | Soft-start nick mới + bắt 0-view jail | nick mới | theo dõi tuần | soft-start đã chạy; soi_0view BẬT 04/12 (10:55 + 13:20 mỗi ngày) |
| 04/12 | Chia lô nick mới 30% TEST / 70% ngách mạnh | `scripts/phan_lo.py` TY_LE_TEST | theo dõi tuần | đang chạy |
| 04/12 | ĐỀ XUẤT: cắt khúc 60–90s thay vì 3 phút | 20 thử / 20 đối chứng | 7 ngày | đề xuất — chờ chỗ (sau 06/12) + duyệt |
| 04/12 | ĐỀ XUẤT: điền 3–4 hashtag chủ đề cho nick nguồn ít hashtag | 20 nick | 7 ngày | đề xuất — hoặc bật AI caption (cần token DeepSeek) |
| 05/12 | Kênh nguồn NHỎ (<50k sub) vs LỚN (≥50k) | CHỈ nick TEST lô 6t0: THỬ 410 411 413 414 422 425 430 434 440 451 453 454 461 463 465 · ĐỐI CHỨNG 412 415 421 423 431 432 433 442 462 464 424 441 443 450 455 (`data/thi_nghiem_kenh_nho.json`) — không xếp thêm thí nghiệm khác lên 30 nick này | 14/12 (task `so-ket-qua-kenh-nho`) | đang chạy (bật lịch 06/12) — chưa nhân rộng |
| 05/12 | ĐỀ XUẤT: đổi Chrome 150→158 cho nick CŨ (kiểm 158 có tự làm view lên không, hay do lô acc) | 15 thử id 300–349 → chrome_version 158 / 15 đối chứng cùng dải, cùng chủ đề; loại nick newest/nuôi/kênh nhỏ; thử 2 nick trước | 7 ngày | đề xuất — chờ chỗ (7 đang chạy) + CHỈ khi so-chrome-158-150 (06/12) ủng hộ 158 |
| 06/12 | [M2] Hashtag 4 tag theo niche vs để trống (AI caption không chạy, 0 hashtag) | 39 nick FR: 20 THỬ / 19 ĐỐI CHỨNG, ghép cặp cùng niche + cỡ kênh (`data/thi_nghiem_hashtag_m2.json`) | 13/12 | đang chạy — hoàn tác `scripts/thi_nghiem_hashtag_m2.py --hoan-tac` |
| 06/12 | [M2] Kênh nguồn nhỏ <50k vs lớn | 10 THỬ / 10 ĐỐI CHỨNG nick FR kênh ≥50k | +7 ngày | ĐÃ DUYỆT, chờ kho kênh Shorts M2 (tìm kênh 06/12 tối) |

## Cập nhật 05/12 (người dùng duyệt hết)
- A/B nuôi: DỜI so từ 09/12 → ~16/12 (mới 7/63 nick id≥398 đăng bài, lô 6t0 bật 06/12).
- Newest vs popular: so xong 05/12 → NGANG (yếu: 25 nick chọn vì đang Trùng, không cùng điểm xuất phát). ĐÓNG, không nhân ra máy, không dời.
- Chrome 158 vs 150: giữ 06/12; kết quả lệch tuổi nick/lô, đọc kèm lưu ý.
- Chủ đề thử: 16 chủ đề; 10 chưa có nick vì nick mới đăng nhập 0/50 (hộp thư chưa có mã). Tỷ lệ khám phá 15%→25%. Chưa có nick sau 7 ngày kể từ lúc có suất → giữ, không bỏ vì chưa có số liệu.
- 3 ĐỀ XUẤT (cắt 60–90s, hashtag 3–4, Chrome 150→158 nick cũ): ĐÃ DUYỆT, nhưng chỉ chạy khi có chỗ nick (không xếp lên 30 nick kênh nhỏ) và Chrome chỉ sau kết quả 06/12.
- Luật xử 0-view/view kém: xem tasks/todo.md ngày 05/12.

## Cập nhật 06/12 (Phòng Nghiên cứu)
- Chrome 158 vs 150: dòng "158 thắng" ở trên LỆCH — 150 ngoài id 200–299 (122 nick) view TV 591 ≈ 158 (624). HUỶ đề xuất đổi Chrome nick cũ. Giữ 158 cho nick mới (vô hại).
- ĐỀ XUẤT: Short nguồn 61–120s cho 20 nick (vs 20 đối chứng) để vào Creator Rewards không mất view — 7 ngày — chờ chỗ (đang chạy >5), chi tiết data/cho_duyet.json `nc_0612_short_dai`.
| 06/12 | ĐỀ XUẤT (Phòng Tối ưu): giờ đăng 12–14h giờ Mỹ ET vs giữ nguyên (view TV 555 vs ~300 trên số thô) | 30 nick/nhóm id chẵn/lẻ cùng chủ đề, dưới 50 fl; thử = dời 1 trong 2 giờ đăng vào 00:00–02:59 VN; loại nick hashtag cũ/TEST 2x2/kênh nhỏ/nuôi A/B/bóp (còn 127 nick đủ điều kiện, 07/12) | 7 ngày | đề xuất — chờ duyệt (không chồng thí nghiệm nào nên không phải chờ 11/12); chi tiết data/toi_uu/0712.md |

## Cập nhật 07/12 (Phòng Nghiên cứu)
- GỬI Phòng Nội dung (chấm vòng chủ đề thử ~11/12): bỏ bài ngày đầu của mỗi nick và lô uk 03–04/12 (profile 392–406), áp cùng cách cho mọi chủ đề; lô fvia bài ngày đầu 90% bị bóp. Chi tiết data/nghien_cuu/2026-12-07.md.
- QUAN SÁT (không đổi gì): lô 6t0 có 25 nick Chrome 150 / 25 nick 158 → Phòng Nghiên cứu so view 48h ngày 10/12, +fl ngày 14/12.
| 06/12 | ĐỀ XUẤT (Phòng Tối ưu): giờ đăng 12–14h giờ Mỹ ET vs giữ nguyên (view TV 555 vs ~300 trên số thô) | ≥15 nick/nhóm id chẵn/lẻ cùng chủ đề; loại nick hashtag cũ/TEST 2x2/kênh nhỏ/nuôi A/B/bóp | 7 ngày | đề xuất — chờ hashtag cũ (11/12) xong + duyệt |
| 07/12 | [M2] ĐỀ XUẤT: caption tiếng Pháp (AI) vs nguyên tiêu đề YouTube tiếng Anh cho nick FR | 4 THỬ / 4 ĐỐI CHỨNG FR, chọn sau 13/12 | 7 ngày | đề xuất — chờ chỗ (hashtag M2 đến 13/12) + cần token DeepSeek; `data/cho_duyet.json` `nc_0712_caption_phap_m2` |

| 08/12 | Giờ đăng 12–14h giờ Mỹ ET (00:00–02:59 VN) vs giữ nguyên — người dùng duyệt "Có, thử 30 nick" | 30 thử (id chẵn, dời 1/2 giờ) + 30 đối chứng (id lẻ) cùng chủ đề, <50 fl; danh sách `data/thi_nghiem_gio_0812.json` | 18/12 (CHƯA có task tự so — bị chặn tạo; Phòng Tối ưu 17:00 so khi đến hạn) | đang chạy — không đổi giờ 60 nick này tới 18/12 |
| 08/12 | Nhóm ngôi sao 3 bài/ngày (T) vs 2 bài/ngày (C) — người dùng "duyệt hết" kế hoạch 10k | 36 nick có video ≥10k hoặc +≥10 fl/ngày, xen kẽ T/C theo fl (`data/thi_nghiem_3bai_0812.json`) | 15/12 | đang chạy — 17/18 T đã lên 3 khung (#251 lượt sau) |
| 08/12 | ĐÃ ÁP (không thí nghiệm): hashtag chủ đề cho 425 lịch; chọn kênh <50k sub + chỉ Shorts; 57–63 nick cắt khúc → kênh Shorts; nick qua 7 ngày sạch → 2 bài; tự đổi kênh nick chết view | cả máy (trừ nhóm thí nghiệm) | so lô ngày trước/sau 08/12 vào 12/12 và 15/12 | đã áp — đo bằng +fl/nick/ngày, fl/1k view, % bài ≥10k |

## Cách làm mới từ 08/12
Phát hiện đúng trong cùng nick + lô ngày ≥3 ngày và hoàn tác được → áp cho MỘT NỬA máy (chia id riêng), so sau 3–4 ngày, thắng → cả máy. Bỏ "chờ chỗ", bỏ giới hạn 10%/5 thí nghiệm. Báo cáo đòn bẩy đầy đủ chỉ CN. Chi tiết: khối CÁCH LÀM MỚI trong tac_vu_ai/phong-*.md.

| 08/12 | ĐỀ XUẤT (Phòng Nghiên cứu): câu mời theo dõi theo chủ đề ở đầu ô hashtag ("Follow for daily <chủ đề> 👉 #...") vs giữ nguyên — vì hashtag kéo view nhưng KHÔNG kéo follow | nửa máy: ~166 THỬ (md5('cta1208-id') chẵn) / ~170 ĐỐI CHỨNG, lịch bật folder nuôi, loại nick các thí nghiệm khác; thử 2 nick trước, không dùng ô caption | sơ bộ 12/12, chốt 15/12 | đề xuất — Phòng Tối ưu áp (hoàn tác: trả ô hashtag từ sao lưu); chỉ số chính fl/1k view, view TV không tụt >15%; `cho_duyet` nc_0812_cta_follow |

## Cập nhật 08/12 tối — Thí nghiệm 50/50 + tự tính thời gian (người dùng: "áp dụng dần, tăng test lên 50/50, test bao lâu tự tính")
- Công cụ: `scripts/thi_nghiem.py` (chia nhóm md5(tên-id) — các thí nghiệm chia ĐỘC LẬP, chạy chồng nhau vẫn so được; tính số ngày từ dữ liệu thật: view từng bài + fl từng ngày, 95%/80%). Sổ máy đọc: `data/thi_nghiem/so_50_50.json`.
- PHÁT HIỆN: chênh lệch GIỮA nick rất lớn (view/bài lệch ~4 lần giữa nick) → so 2 nhóm nick khác nhau gần như không bao giờ đủ chắc; phải so TRƯỚC/SAU trong cùng nick. Bảng số ngày (bắt +25% / +50%):
  - Nhanh (view bài, nick cũ: hashtag, câu mời, giờ, độ dài): 30 nick/nhóm 35/12 ngày · 157/nhóm (nửa máy) **9/4 ngày**.
  - Chậm (+fl/ngày, nick cũ: 3 bài, kênh): ≥7 ngày; 18/nhóm cần 11 ngày cho +25%.
  - Nick mới (chủ đề, Chrome, kênh nhỏ — không có mốc trước): cần ≥25 nick/nhánh, 14 ngày, và chỉ thấy hiệu ứng ≥ gấp đôi. 6 nick/ngách không đủ cho bất kỳ kết luận nào.
- Hệ quả cho thí nghiệm đang chạy: giờ đăng 30/30 (18/12) chỉ bắt được +50%; kênh nhỏ 15/15 (14/12) KHÔNG đủ chắc — đọc như gợi ý, không chốt; chủ đề lớn → ngách nhỏ phải gộp ≥25 nick/nhánh hoặc chấm bằng view theo kênh.
| 08/12 | Câu mời theo dõi đầu ô hashtag vs giữ nguyên — CHÍNH THỨC 50/50 | 317 nick: THỬ 157 / ĐỐI CHỨNG 160 (`thi_nghiem.nhom("cta1208")`), `scripts/thi_nghiem_cta_0812.py` | tự tính: so 15/12 (7 ngày) | ĐANG CHẠY — 157/157 nick THỬ đã gắn câu mời 08/12 tối (bài thật #312 #555 OK, giữ tiêu đề); hoàn tác `--hoan-tac` |
- Chrome nick mới "thấp rồi nâng dần vs cao hẳn": app KHÔNG có lệnh đổi phiên bản Chrome profile đã tạo (profiles_edit chỉ sửa email/mật khẩu) → nhánh "nâng dần" chưa làm được tự động. Đang có sẵn so sánh thấp/cao trên nick mới: lô 6t0 25 nick 150 / 25 nick 158 (view 48h 10/12, +fl 14/12) — đủ cỡ cho hiệu ứng gấp đôi. Giữ 158 cho nick mới tới lúc đó.
- 08/12 17:20 Phòng Tối ưu: THỬ mở rộng giờ 12–14h Mỹ ra nửa máy (lô 2, md5 gio1208b, `scripts/thi_nghiem_gio_nua_0812.py`) → KHÔNG áp: khung 00:00–02:59 VN đã 242/761 bài, 20/31 nick thử không có phút hợp lệ (luật giãn cách) → nhóm lệch 11/32. Lô 1 (30/30) giữ nguyên, chốt 18/12. Nếu thắng: thử khung phụ 15–17h Mỹ.

- 08/12 19:40 người dùng "Có, mở rộng" → giờ đăng LÔ 2 (bản 2, `scripts/thi_nghiem_gio_nua_0812.py`, md5 gio1208b): khung giãn 23:00–03:59 VN (11–16h ET), lấy cả nick ≥398 và nick 1 bài/ngày, chỉ loại nick ở việc đụng giờ (lô 1, khán giả, 3 bài, 0 view). 233 nick đã có bài trong khung nên không vào. THỬ 62 (18 nick không xếp được phút hợp lệ vì luật giãn cách) / ĐỐI CHỨNG 92. Gộp lô 1 → ~105/nhóm → kết luận 20/12 (+25%), đọc sớm 12/12 (chỉ thấy nếu ≥+50%). Hoàn tác `--hoan-tac`. Lưu ý: nhóm thử hơi lệch về nick dễ xếp giờ.
| 08/12 | [M2] ĐỀ XUẤT `nc_0812_hashtag_phap_m2`: thêm 2 tag Pháp (#pourtoi #france) thay #shorts #fyp, giữ 4 tag chủ đề, vs giữ nguyên | NỬA nick FR M2 có lịch bật (chia băm md5("ht_fr"+id) chẵn/lẻ), bắt đầu 13/12 ngay sau khi chốt A/B hashtag M2 (không làm bẩn A/B đang chạy) | 16–17/12 | đề xuất — hoàn tác dễ (ô hashtag), Phòng Tối ưu áp; đo view 48h, 0-view, fl/1k view, +fl/ngày |
| 08/12 | [M2] ĐỀ XUẤT `us_vs_fr_m2` (người dùng "Thử nick Mỹ"): nick MỸ vs nick PHÁP cùng công thức — M2 0% video ≥1k vs M1 26% (cùng tuổi nick 0–7 ngày M1 vẫn 25%) → nghi do nước | 10 nick Mỹ MỚI trên M2 (dùng 50 profile proxy US trống, id 143–192): 5 công thức M2 hiện tại / 5 công thức M1 08/12 (Shorts gốc, kênh <50k, 3–5 hashtag, chủ đề quân sự/thiên nhiên/xe); đối chứng = nick FR cùng tuổi | warm-up 1–3 ngày + 7 ngày đăng | CHỜ NICK — M2 chưa có nick Mỹ nào (2 file cũ Downloads	iktok-accounts*.txt 27/11, 10 acc chưa dùng, chưa rõ nước) |
| 08/12 | [M2] **FR sang IP Mỹ** (người dùng "thử 10 nick trước"): CHỈ đổi proxy Nord FR→US (New York/Los Angeles, 1 nick/server), giữ kênh, giờ, số bài | 10 nick FR đang khoẻ: 55,57,59,66,69,71,74,79,83,86 (xen kẽ theo id trong 23 nick khoẻ, bỏ #54); 13 nick FR khoẻ còn lại + mọi FR/UK khác TẮT LỊCH 08/12 (người dùng bỏ FR/UK) | soi 11/12, chốt 15/12 | đang chạy — so trước–sau trên chính nhóm (view TV trước 229,5) + so nick US 0812 (nhiễu tuổi); độ tin tối đa SƠ BỘ (<15 nick); `data/thi_nghiem_fr_sang_my_0812.json`. Hoàn tác: rai_proxy_dn bản cũ `data/rai_proxy_dn_0812_1758.json` |
| 08/12 | [M2] DỪNG: A/B hashtag M2 (06/12), đề xuất hashtag Pháp `nc_0812_hashtag_phap_m2`, caption Pháp `nc_0712_caption_phap_m2` | — | — | người dùng bỏ FR/UK 08/12 (tắt lịch 30 nick) → không còn đủ nick FR; số A/B hashtag tới 08/12 vẫn giữ trong data/thi_nghiem_hashtag_m2.json |

## Cập nhật 09/12 (Phòng Nghiên cứu, T4 giờ + số bài)
- KHÔNG đề xuất thí nghiệm mới: giờ đăng đang có thí nghiệm (lô 1+2, đọc sớm 12/12, chốt 18–20/12), 3 bài đang chạy (15/12). Trong cùng nick không tách được giờ (lịch cố định 2 khung cách 12h).
- Soi sớm câu mời theo dõi (cta1208, bài ~12h tuổi): THỬ 111 bài view TV 230 vs ĐỐI CHỨNG 110 bài 251 (−8%, trong ngưỡng an toàn 15%), 0-view 0 vs 1, Trùng 3 vs 1 → chưa có dấu hiệu bị bóp; giữ, đọc lại 12/12.
- PHÁT HIỆN gửi Phòng Kỹ thuật: 904 khung lịch đang bật nhưng ngày 08/12 chỉ 684 lượt đăng (thành công + lỗi) → ~220 khung/ngày không chạy, không ghi lỗi; 59 nick có khung 06–15h VN chưa chạy hôm nay (vd #6 khung 12:07, last_fired 00:07). Theo luật ✅ 2 bài vs 1 bài (+1,7 fl/ngày/nick), cứu lại ~100–150 bài/ngày ≈ +170–250 fl/ngày. `cho_duyet` nc_0912_khung_hut.

## Cập nhật 09/12 tối (Phòng Tối ưu) — AI ghi đè caption + hashtag
- PHÁT HIỆN: từ ~11h VN 09/12 (token DeepSeek), mọi lịch `useAiContent=1` (M1 566/566, M2 70/70) → app viết lại caption VÀ THAY ô hashtag (6 tag AI, mất "Follow for daily…", mất #shorts #fyp). cta1208, câu mời 16 nick (luật 3), hashtag_cu_0612, tran75 bị đè ở CẢ 2 nhánh từ 09/12 11h.
| 09/12 | Caption + hashtag AI vs tiêu đề YouTube + hashtag lịch — 50/50 | 272 nick: GIỮ AI 123 / TẮT AI 149 (`thi_nghiem.nhom("ai0912")`), `scripts/thi_nghiem_ai_0912.py`; + 74 nick thí nghiệm hashtag tắt AI hết (trả đúng thiết kế) | đọc sớm 12/12, chốt 19/12 (tự tính) | ĐANG CHẠY — chỉ số view 48h, fl/1k view; an toàn: AI tụt >15% view → tắt AI cả máy; hoàn tác `--hoan-tac` |
- cta1208: LÀM LẠI CÓ LÝ DO — chỉ tính bài 08/12 tối→09/12 11h + từ 09/12 tối ở nửa TẮT AI; chưa đủ bài 15/12 thì chốt cùng 19/12. hashtag_cu (11/12), tran75 (14/12): bỏ bài 09/12 11h→lúc tắt AI khi so.

## Cập nhật 10/12 (Phòng Nghiên cứu)
- Chrome 158 vs 150 lô 6t0 (hẹn 10/12 view 48h): NGANG 82,5 vs 82,0 (27/29 nick) → ❌ trong sổ tri thức; +fl lô này vẫn so 14/12 cho đủ.
- Câu mời theo dõi (nc_0812_cta_follow) đọc sớm nick ≥7 ngày (ĐC tính lại bằng md5, gần đúng): THỬ +fl/ngày 3,41→3,01 (83 nick) vs ĐC 2,67→2,50 (59); view 24h bài 09/12 THỬ −10% vs ĐC +12%. CHƯA kết luận (fl trễ 24–48h) — soi đúng 12/12, chốt 15/12; nếu 12/12 THỬ vẫn kém ĐC cả fl lẫn view → đề xuất gỡ.
- Không thí nghiệm mới: độ dài/định dạng không phải nút bấm (do kênh). Theo dõi 18 nick đổi kênh Shorts 08/12 (≥7 ngày) 12/12 + 15/12 trước khi đổi 45 nick còn đăng video >120s.

## Cập nhật 11/12 (Tăng trưởng — gộp 3 phòng, luật mới: tối đa 2 thí nghiệm, hết hạn chốt không dời)
- ĐÓNG hashtag nick cũ (0612, hạn 11/12): NGANG — +fl T 0,99 vs C 0,87, 11/20 cặp; giữ hashtag đã áp, không nhân thêm. Dòng sổ tri thức 11/12.
- 2 thí nghiệm CHÍNH từ nay (đo bằng +fl/ngày): (1) ngôi sao 4 vs 3 bài (18/12); (2) Series Part 1/2/3 ngách dự án dài (bắt đầu 14/12, chốt 24/12; ứng viên data/tang_truong/series_part_ung_vien_1112.json — 18 nick, bằng chứng yếu: TV 0,8, 2 nick kéo TB).
- Các thí nghiệm cũ còn chạy (cta1208, ai0912, giờ lô 1+2, tran75, kênh nhỏ, A/B nuôi) KHÔNG mở rộng, KHÔNG dời: chốt đúng hạn (14/12 tran75 + kênh nhỏ, 15/12 cta, 16/12 nuôi — nuôi đã bỏ 11/12 nên chỉ ghi số, 18–20/12 giờ, 19/12 ai0912). Không mở thí nghiệm mới khác tới khi còn ≤2.
- 13/12 CHỐT hashtag_cu_0612: NGANG (view 251 vs 209 t=0,96; fl 1,16 vs 1,06) + bị caption AI đè từ 09/12 → BỎ, không áp; tệp chuyển lưu trữ, 40 nick trở lại luật tự động.

## Cập nhật 14/12 (Tăng trưởng)
- CHỐT kenh_nho (hạn 14/12): NGANG (view 77 vs 96 t=-0,3; fl 0,23 vs 0,13) → BỎ, không nhân rộng; nick giữ kênh, luật tự đổi kênh lo nick chết view.
- CHỐT hashtag_tran75 (hạn 14/12): NGANG cả 2 yếu tố (hashtag fl t=-1,42; trần 75s view t=-1,01) → BỎ; chạy `--hoan-tac` (trả hashtag + cách cắt về lịch 05/12, giữ kênh/giờ), giữ trần 3p cả máy.
- 2 tệp đánh trang_thai=da_chot_bo; web_do bỏ qua thí nghiệm da_chot* (hết báo "cần quyết").
