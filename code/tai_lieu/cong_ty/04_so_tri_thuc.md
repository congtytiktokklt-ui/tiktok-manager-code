# Sổ tri thức: cái gì làm tăng view / follow (gộp 26/12/2026)

✅ có bằng chứng nội bộ trong phạm vi mẫu · 🔶 quan sát, chưa xác định nguyên nhân · ❌ đã bác trong điều kiện ghi rõ. Quy tắc mẫu và kiểm định tại `tai_lieu/luat_bao_cao.md` mục 5. Khi ghi thêm phải có ngày, nguồn, số mẫu, chỉ số và giới hạn. Không coi dữ liệu cũ là lệnh vận hành.

## Kết quả chưa xác nhận
- 🔶 **02/01 · Sổ phản biện Gemini**. 55 lượt từ 21/12 đến 01/01 có 152 đề xuất, 149 mã kênh. Đối chiếu lịch hai máy thấy 9 nick trùng nguồn, 8 đủ mốc 26/12 và 02/01, 6 tăng. Nhiều lượt tìm xảy ra sau mốc đầu. Không suy ra hiệu quả hoặc tự nhân rộng. Hướng dùng tiếp và lý do từng lượt nằm trong sổ Gemini, không ghi lặp danh sách ở đây.
- 🔶 **31/12 · Follow giảm sau 28/12**. Hai bản ghi cũ cùng ghi 10.039 ngày 31/12 nhưng khác mốc 28/12 (15.460 khi bỏ buff và 15.901 ở bản kia). Khoảng quét dài 28 giờ. Không ghép hai mẫu hoặc gán nguyên nhân duy nhất. Kiểm lại `data/nghien_cuu/giam_fl_3112/` trước khi dùng. Các giả thuyết gồm vài nick hết đà, video mới thiếu số xem gốc và khung đăng bị kẹt.

<details><summary>Hai ghi nhận 31/12 cần đối chiếu lại mẫu</summary>

- 🔶 **Các giả thuyết khi follow giảm từ 28/12** (bỏ buff, quy về 24 giờ): hai máy 24/12 7.762 → 28/12 15.460 → 31/12 10.039. (1) Sóng clip nổ cũ tắt: M1 quân sự + sinh tồn −2.694/ngày, nhiều hơn cả mức giảm chung −1.996; view không giảm. (2) App nạp Shorts với view = 0 từ ~11/12 nên không đăng được video hay nhất trước: bài biết view gốc M1 90% → 23%, M2 ~4%; nick chưa đổi kênh, cùng lứa: có view hơn +56% (95%: +4 tới +139), hợp với thử chia ngẫu nhiên +68%. (3) Nick cũ còn view gốc thì hàng ngon cạn: view YouTube giữa 176k (01/12) → 19k (26/12). (4) Lứa mới yếu: 5 bài đầu đạt ≥1k 24% (28/11) → 4–12% (từ 06/12). (5) Kẹt khung giờ: 30/12 M1 73, M2 250 nick; nới luật gỡ được 66 và 95 (tính thử). KHÔNG phải do 3 bài/ngày (view/bài +7%, −15 tới +34). Script: `data/nghien_cuu/giam_fl_3112/`. (31/12)
- 🔶 **Follow/ngày giảm từ 28/12 trùng lúc vài nick hết sóng.** Quy về 24 giờ, hai máy 28/12 15.901 → 31/12 10.039 (−5.862); 7 nick tụt nhiều nhất (M1 #24 #72 #619 #106, M2 #847 #457 #548) chiếm −5.495, vẫn đăng đều. TB tuần 17–24/12 5.956/ngày, 24–31/12 11.928. Bài ≥10k view sau 24 giờ không giảm rõ (M1 2,1–3,5%, M2 1,2–2,0%, bài 26–29/12). Lần quét 28/12 cách 28 giờ nên cột web cao giả. (31/12)

</details>

## Kết quả theo từng chỉ số
- ✅ **Caption + hashtag AI hơn tiêu đề gốc: view 48 giờ khoảng +45%** (95%: +25 tới +67; gộp 2 lần chia ngẫu nhiên M1, đã trừ view, follow, đà tăng sẵn có): `ai0912` +44%, `cap_ai2012` +48%. Follow cũng hơn, bỏ 5 nick nổ nhất vẫn hơn (p<0,01). KHÔNG dùng số trung bình 13,36 / 2,14: 3 nick #106 #72 #88 chiếm 59% follow nhóm thử; trung vị 0,9 / 0,5 follow/ngày. Chưa tách được công của caption với hashtag. Cách tính: `data/nghien_cuu/soat_tn_3012/`. (30/12)
- ✅ **Tải video sẵn: lên đủ 97% số bài theo lịch, để app tự tải 74%** (264 và 200 trên 272 bài, 20 nick mỗi bên, 23–30/12; tuần trước đó hai nhóm bằng nhau 244 / 244). Follow 7 ngày ngang nhau (trung vị 4 / 4). Bài từ tệp sẵn 3 ngày gần đây vẫn hỏng: M1 3,7%, M2 8,9%, phần lớn do proxy của nick lúc kiểm tra phiên / tải lên. (30/12)
- 🔶 **Follow tụt mà view không tụt = đổi nguồn view.** 28→30/12, M1 cùng 934 nick: view 7,76 → 8,56 triệu/ngày nhưng follow/1k view 1,52 → 0,92. Quân sự hai máy 5.147 → 1.314 follow/ngày (70% mức giảm); clip nổ mới là mẹo vặt: #587 1,36 triệu view +240, #509 1,2 triệu +353. Lứa cũ quân sự M1 clip ≥10k: 4,7% (08–25/12) → 1,7% (26–28/12, 401 bài), một phần lớn do #34 #72 #78; bỏ 3 nick đó thì 2,7 → 1,9%, chưa chắc. (30/12)
- 🔶 **Soát lại kho kênh từ 08/11** (~1.850 lượt kênh đủ ≥6 bài, hai máy, so trong cùng máy + cùng tuần, 10 bài đầu; quan sát, không chia ngẫu nhiên). Tốt hơn: ngách xây nhà/công trường (33 lượt, 36% có clip ≥10k so 9,5%, chủ yếu M1), câu cá, quân đội; video ≤20 giây; view nguồn trung vị ≥30k. Kém hơn: kênh ≥100k sub, video >60 giây, kênh nghỉ >180 ngày, thú cưng, đồ ăn. Không khác: nước khai của kênh, nghỉ 30–180 ngày. (28/12)
- 🔶 **Chấm theo NGÁCH NHỎ, không theo chủ đề lớn** (người dùng dặn 28/12; số cũng vậy: bỏ điểm chủ đề lớn, đoán chéo hai máy không kém đi). Trong cùng chủ đề lớn, % lượt kênh có clip ≥10k: quân sự: hải quân đội/drill sergeant 44, đặc nhiệm 45, máy bay chiến đấu 6; sinh tồn: câu cá biển 36, câu sông hồ 21, động vật hoang dã 0; nhà cửa: trát tường/sơn 46, ống nước 17 (6 lượt); game: Roblox 0 (20 lượt), game khác 18. Mỗi ngách chỉ 10–45 lượt nên coi là gợi ý. Bảng: `data/cham_kenh/mo_hinh.json`. (28/12)
- 🔶 **Cách chọn kênh mới `cham_kenh.py`** (đang chạy từ 28/12, người dùng duyệt): điểm = view YouTube, sub, độ dài, nghỉ >180 ngày, kiểu video, ngách nhỏ. Học máy này đoán máy kia AUC ~0,62 (cách cũ 0,51–0,54). Kênh ≥300k sub mà view cao: 23% có bài ≥1k, kênh nhỏ cùng mức view 52%. Kênh yếu chỉ gác, mỗi chủ đề lớn luôn giữ ≥8 kênh. KIỂM 12/01: lượt kênh gán từ 29/12, hạng A/B so C/D, tỷ lệ có bài ≥1k trong 10 bài đầu. (28/12)
- 🔶 **ChatGPT xếp ngách đúng hơn Gemini nhẹ**: 45 kênh mẫu lệch 19, soi tay thấy ChatGPT hợp lý hơn ~15 (người soi biết trước ai trả lời); nhãn ChatGPT đoán view chéo máy 0,617 so 0,608. (28/12)
- 🔶 Thợ thật Âu/Mỹ gần như đều có TikTok riêng: lọc 31 kênh thợ mới tìm, 0 kênh dùng được → ngách xây nhà khan nguồn, đừng tốn lượt tìm lại từ khoá thợ phổ thông. (28/12)
- 🔶 5 bài đầu cao nhất <300 view → 21% có bài ≥1k trong 10 bài sau, ≤3% có 10k; ≥5.000 → 88–92% và 44–52%. (28/12)
- ✅ **2 bài/ngày hơn 1 bài**: cùng nick, +0,9 tới +1,9 follow/ngày, dù view mỗi bài giảm ~15%. 3 bài so với 2: chưa rõ. (09/12)
- ✅ **Follow đến từ clip nổ.** Nick +≥10/ngày gần như đều có clip ≥10.000 view (19/22). Top 10% nick chiếm 74% view → chọn trúng kênh quan trọng hơn mọi chỉnh nhỏ. Nick 100–999 follow: 65% có clip ≥10k; nick <10 follow: 3%. (04/12, 06/12, 21/12)
- ✅ **Hơn kém do KÊNH/ngách nhỏ, không do chủ đề lớn.** Cùng chủ đề, kênh tốt/xấu chênh 5–10 lần; chủ đề chỉ giải thích ~7%. (30/11, 07/12)
- ✅ **Có hashtag đúng chủ đề hơn không có**: không tag −34% view trong cùng nick; 3–5 tag là đủ. Hashtag KHÔNG kéo thêm follow trên mỗi view. (08/12, đo lại 25/12)
- 🔶 **Kênh nguồn nhỏ tốt hơn kênh lớn.** Kho ưu tiên 20.000 – dưới 100.000 sub: nick ≥14 ngày đứng im 13%, kênh ≥100k 42% (21/12, quan sát). Thử nhỏ 15 nick mỗi bên 14/12: ngang.
- 🔶 Video đúng dịp Noel +14% (chưa rõ); Halloween đăng tháng 12: −33% → tránh video trái mùa. (25/12)
- 🔶 Follow trên 1.000 view khác nhau nhiều theo ngách. Dùng TRUNG VỊ theo nick, ≥5 nick (quân đội chung: tổng 0,27, trung vị 0,74 vì 1 video 9 triệu view). (25/12)

## Không đáng kể hoặc đã bác
- ✅ **Cỡ nhóm 15–20 nick chỉ thấy được mẹo làm view tăng gấp đôi** (784 nick M1, đã trừ mức sẵn có, 80% cơ hội thấy): 20 nick +101%, 50 +55%, 100 +37%, 200 +25%, 300 +20%. "Không khác rõ" ở thử nghiệm nhỏ KHÔNG phải là đã bác. Đổi kênh gộp 2 máy vẫn kém: view −20% (−34 tới −4). (30/12)
- 🔶 So trong cùng nick, 27.442 bài từ 08/12 (quan sát): clip 91–180 giây −20% view so với 16–30 giây, 61–90 giây −7%; giờ Mỹ 06–11h +10% so với 20–23h. Lợi nhỏ, chưa đáng mở thử riêng. (30/12)
- ❌ Tiêu đề video nguồn rỗng (chỉ ngày tháng/hashtag) làm kém view: cùng nick cùng kênh M1 91 cặp, M2 55 cặp, trung vị ngang nhau. (30/12)
- ❌ #fyp, #viral, #shorts giúp view: hoà hoặc kém. (08/12, 25/12: −12 tới −14%)
- ❌ Chrome 158 hơn 150. Trần 75 giây cho video. Quốc gia của kênh nguồn. Nick đăng nhiều hoặc già thì tụt view. (04–14/12)
- 🔶 Giờ đăng: trong cùng nick chỉ lệch ±5%. (09/12)
- 🔶 Độ dài tự nó không hại tới 3 phút. Kém thật là: trên 3 phút, có chữ "Part", video dài cắt khúc. (06/12)
- ❌ Khán giả Pháp, Anh: 42 nick Pháp +0,20 follow/ngày, 7 nick Anh 0. (08/12)
- 🔶 Đổi kênh nick chết view: chưa thấy lợi, người dùng cho TẠM DỪNG luật 28/12. A/B `doi_kenh_1912`, 5 ngày sau khi vào nhóm, nick có tăng follow: M1 đổi 29% (75 nick) / giữ 56% (90), M2 29% (65) / 43% (171). Nhiễu: nhóm đổi đăng ít bài hơn (4 so 6 bài), M2 có 63 nick nhóm giữ bị đổi từ 23/12. Trước đó 09–18/12: 0,93 so với 0,85.
- 🔶 Đăng video hot nhất của chính kênh: không hơn hàng chờ cũ. Bài ≥1.000 xem: M1 21,6% / 15,1%, M2 19,7% / 24,6% (37 nick mỗi bên, 23–29/12). (29/12) **Chấm lại 30/12, trừ view sẵn có của từng nick, gộp 2 máy (35 nick mỗi bên): view +68% (95%: +5 tới +170), follow chưa rõ.** Chưa đủ để dùng, cũng chưa đủ để bác, vì soát 13 thử nghiệm thì một cái hơn do may rủi là bình thường. Video nguồn càng nhiều view càng dễ bị Trùng: M1 0,7% (<30k) tới 4,2% (>1 triệu); M2 1,8% tới 15–19% (từ 30k).
- 🔶 Đổi tên + bio theo clip nổ: không hơn (53 nick, 72% tăng; giữ 26 nick, 85%). Clip trên 15 giây: dừng, chỉ 8–9 nick mỗi bên. (28/12)
- 🔶 Điểm "người Mỹ xem" chấm từ bình luận YouTube không đoán được view: 350 lượt kênh, điểm ≥7 so với <7: có bài ≥1k 54% / 52%, ≥10k 36% / 34% (so trong cùng máy, cùng tuần). Mẫu cố ý lấy nhiều kênh có clip lớn nên chỉ so hai bên với nhau. Chưa đo follow. Số "14/35, 23/33" ghi trưa 28/12 bỏ vì bài cũ bị ghi nhầm kênh. (28/12)
- ❌ Kênh nguồn lớn bị "Trùng" nhiều hơn: nay 0,5% (<50k sub, 7.758 video) / 0,6% / 0,9% (từ 200k, 1.114 video). Kênh từ 200k kém ở chỗ khác: 14,7% bài đạt 1.000 xem so với 25–27%. (27/12)
- 🔶 "Popular" thực ra đang đăng video mới nhất trước (từ 10–11/12 app nạp Shorts với view = 0). (22/12)

## Nick mới, nick đứng, nick bị bóp
- 🔶 **Nick im lâu vẫn có lúc bật, nhưng hiếm.** 288 nick (≥14 ngày, ≥8 bài, chưa bài nào ≥1k), 15 ngày, 2.069 bài hai máy: 55 bài ≥1k, 4 bài ≥10k (0,2%; cả máy ~3,1%). Nick M1 đã từng có bài ≥10k: 7 ngày sau 55–63% có thêm. → không tắt nick im, giảm bài mà chờ. (29/12)
- 🔶 **0 view đi theo NICK/lô acc nhiều hơn theo kênh.** 2.455 lượt nick–kênh hai máy: 74 lượt chết (≥50% bài đầu <5 view), dồn theo lô (M1 27/11: 10/49, M2 03/12: 15/41). 26 kênh có nick chết mà ≥2 nick dùng: 24 kênh chạy bình thường ở nick khác. 5 bài đầu chết: ở lại kênh cũ 10/10 vẫn chết, đổi kênh 3/3 có view lại (quá ít). App không có cờ "trùng", chỉ có "không lên FYP". (29/12)
- 🔶 **Nick mình trùng nhau: mất cơ hội nổ, không thấy gây 0 view.** 67 nick khoẻ, cùng nick: bài mà nick khác của mình đã đăng có 2,8% đạt ≥1k view, bài riêng 7,7%; <5 view 2,7% so 1,9%. Nguyên nhân: kho chỉ tránh kênh máy kia ĐANG dùng. Đã vá: `data/cham_kenh/da_dang.json` (cả cụm). (29/12)
- ⚪ Video đã có người khác đăng trên TikTok có gây 0 view không: CHƯA ĐO ĐƯỢC, trang tìm video bật ô kéo hình chống robot sau vài lượt (dừng, không vượt). (29/12)
- 🔶 Chờ ≥1 ngày sau gán kênh rồi 1 bài/ngày trong 7 ngày: bài đầu gần như không bị bóp (0–4% khi chờ ≥2 ngày; người dùng rút xuống 1 ngày 11/12).
- ✅ Nick 7–10 ngày tuổi đứng im là thường. Nick đứng chỉ thoát khi có clip ≥1.000 view (41% so với 1,5%); đăng ≥12 video/tuần thì 40% có clip như vậy. (19/12)
- 🔶 **M2 ít xem hơn chủ yếu vì ít nick khoẻ, không phải vì số bài.** Nick 15–40 ngày, từ 12 bài/tuần, trước đó đã quen ≥600 xem/bài: M1 191 nick, M2 20. Cùng mức xem sẵn có thì hai máy gần nhau (100–600 xem: 18–21% bài đạt 1.000 ở M1, 11–28% ở M2). Nhiều bài đi kèm nhiều clip đạt hơn ở nick đã quen 100–600 xem, dưới 100 xem thì lợi ít; chưa phải thử nghiệm chia ngẫu nhiên. (31/12)
- 🔶 **Video "Ranking" và Minecraft/Roblox kém mặt bằng ở cả hai máy.** Bài 11–30/12 đạt 1.000 xem sau 48 giờ: Ranking M1 15,7%, M2 5,5% (144 nick); Minecraft/Roblox 15,9% và 1,0% (122 nick); chung 24,4% và 9,5%. Chỉ là bỏ ngách, không bỏ chủ đề gaming. (01/01)
- 🔶 Cờ bóp trong 48 giờ đầu thường tự hết. Bị bóp hoặc 141: 1 bài/ngày trong 5–7 ngày, 18/19 nick hồi. (08/12, 11/12)
- 🔶 0 view từ bài đầu / shadowban: ngâm 7 ngày không đủ (23/26 vẫn 0 view) → tắt lịch, không chờ. (11/12, người dùng chốt 17/12)
- ✅ 0 view của nick vừa đổi kênh là bài kênh cũ: chỉ tính bài sau ngày gán. (04/12)

## Rủi ro nội dung
- 🔶 Quân sự bị gõ 141 gấp ~3 lần, dồn vào Thế chiến 2 / Đức Quốc xã và cảnh bắn thật → chọn lính hiện đại, máy móc. (05/12)
- 🔶 Đăng lại nguyên Short YouTube khó được Creator Rewards (TikTok chấm "nguyên bản") → tiền chính là bán acc / giỏ hàng, trừ khi có nội dung tự làm. (08/12)
- 🔶 Nick beta, bài trên 1 phút tới 29/12: đăng lại / ghép clip người khác bị loại "không nguyên gốc" 11/41 bài (riêng #885 kênh @mindbloxy 4/9); tự làm 0/7 (mẫu nhỏ, bài mới 1–2 ngày, chưa bài tự làm nào có tiền). Soi hằng ngày: `canh_beta.py`. (29/12)
- 🔶 Bài trùng (TikTok thấy video đã có người đăng) do KÊNH NGUỒN: 735 bài / 25 nick beta, kênh tệ 13/13, 19/24, 18/27, kênh sạch 0/30, 0/29. 5 bài đầu không trùng → sau đó trùng 11/257; từ 2 bài trùng → 65/161. Bài dài trùng bị loại tiền 12/15, không trùng 1/21 (mẫu nhỏ). Soi: `canh_beta.py`, web mục Chăm sóc nick beta. (29/12)
- 🔶 **Video gốc càng nhiều view YouTube càng dễ trùng.** 4.013 bài: gốc <100k view trùng 19%, ≥100k trùng 50%. Cùng nick cùng kênh 26 cặp: 36% so 54% (18 cao hơn, 5 thấp hơn). View TikTok không kém hẳn: gốc 20–100k giữa 346, ≥100k giữa 371. Kênh ≥500k sub trùng 52%, <5k sub 14%. (29/12)
- 🔶 **Chọn video nguồn MỚI ra không thấy tránh được trùng.** 1.707 bài / 83 nick thường: nguồn <30 ngày trùng 49% (<7 ngày 19/37), 90–365 ngày 32%, trên 1 năm 14%; ≥90 ngày và <10k view YouTube 11% (258 bài). Nick bật "Mới nhất trước" trùng 38%, "Phổ biến" 26%. So trong cùng nick chỉ có 4 nick nên chưa chắc do tuổi; đăng trong ngày đầu mới có 3 bài, chưa kiểm được. (30/12)
- 🔶 **Đăng thật sớm chỉ cứu được khoảng 1/3 bài trùng.** 125 bài trùng / 18 nick beta: bản đầu trên TikTok có TRƯỚC khi video lên YouTube 63 bài, trong 1 giờ đầu 18, 1–24 giờ 11, 1–30 ngày 7, sau 30 ngày 26. Cách tính: số mã groupId >> 32 = giờ đăng (lệch tối đa 75 giây); chưa biết ai đăng bản đầu. (30/12)
- 🔶 **Ghép 2–8 clip của cùng kênh (không giọng, không phụ đề) chưa bị trùng lần nào.** Nick beta, bài trên 1 phút: ghép 0/21 trùng (5 nick), một clip dài 25/40 trùng (14 nick). Loại tiền "không nguyên gốc": ghép 0/12, một clip 7/17. View giữa ngang nhau: 371 so 325. Hai nhóm khác ngày, khác nick và khác cả KÊNH NGUỒN (#490 ghép từ @Muddyfeet, bài trùng từ kênh cũ; #504 ghép từ kênh trượt tuyết cũ) nên chưa rõ là nhờ ghép hay nhờ kênh; hợp lệ chưa có nghĩa là có tiền. (30/12)
- ⏳ Tiền beta: mới #162 có số. Bài chuyện thật Thế chiến 2: RPM 7,04$, 97% là phần thưởng thêm; bài cảnh game: 0,09$. Mẫu 2 bài, chưa kết luận. TikTok không công bố RPM. Số kênh/ngách: `data/nghien_cuu/beta_rpm_trung_2912.json`. (29/12)
- 🔶 **Video tự làm đợt đầu: không trùng nhưng chưa bài nào ≥1.000 view.** 18 bài / 9 nick tới 30/12 16:55: trùng 0/18; 9 bài đã qua 1 ngày giữa 828, cao nhất 925, 3/9 trên mức giữa của nick. 3D, phim thật + giọng AI, tin tức ngang nhau. (30/12)
- 🔶 **Khuôn thẻ số liệu chạy mạnh ở #486 (so sánh máy bay, 12/33 bài ≥10k, giữa 5.109) và #74 ("Did you know", 3/34, giữa 4.530), trùng 1 bài mỗi nick.** #500 xếp hạng xe, #508 so máy bay cũng bật. Nhưng ngoài #486 #74, tiêu đề kiểu so sánh / xếp hạng chỉ bật 51/2.016, bài khác 961/27.638 → khuôn một mình chưa đủ, phải đúng chủ đề; bản tự làm CHƯA THỬ. (30/12)
- 🔶 **Bài trên 1 phút: key "không gian nhỏ" (tiny house, mini camper van, small bedroom makeover) mạnh nhất.** 4.421 bài ≥60 giây hai máy, 1,5–21 ngày, bỏ buff: chung 2,5% đạt ≥10k; nhà tí hon / xe cắm trại 19,8% (86 bài, 13 nick, nhưng chỉ 3 nick có bài nổ), giữa #681 7.521, #124 6.733; nick beta #110 phòng ngủ nhỏ 3D giữa 4.019 (25 bài). Dựng lều / bushcraft: ngắn 8%, dài chỉ 1/117. Đăng lại nên trùng nhiều: 19/24, 16/20, 20/25. Bản tự làm chưa thử, chưa có số tiền. (30/12)
- 🔶 Nick beta chuyển HẲN sang bài ghép trên 1 phút thì view tụt: #490 4.528→287, #504 6.110→233, #594 2.899→279 (trung vị, trước/sau 26/12), trong khi 18 nick beta vẫn đăng bài ngắn chỉ còn 0,86 lần. Ngược lại #110 đăng bài dài liền mạch một clip: 3.859 (28 bài). → bài dài xen với bài ngắn, đừng thay hết. (29/12)
- 🔶 TikTok không đưa lên For You video dùng lại mà không thêm gì mới; đổi caption nhiều khả năng không đủ. (07/12)
- ✅ Video lấy từ tệp có sẵn hầu như không lỗi đăng (1/710), tải từ YouTube lỗi 608/1.473. (25/12)

## TikTok chấm video thế nào (nguồn ngoài, TikTok không công bố trọng số)
Xem hết, xem lại, chia sẻ, lưu mạnh hơn like/comment. Video đưa cho nhóm nhỏ trước, giữ được người xem mới mở rộng → 3 giây đầu quyết định. Vi phạm lặp lại thì mất For You, có thể lan sang tài khoản liên quan (`tai_lieu/dieu_khoan_tiktok.md`).
