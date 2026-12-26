# Luật lọc báo cáo (người dùng chốt 01/12/2026, gọn lại 04/12)

> (26/12) Từ 12/12 người dùng chỉ xem web + chat: mục 2 và 4 (tin nhắn sáng/tối/tuần/tháng) KHÔNG còn chạy. Còn hiệu lực: mục 1 (đèn), mục 3 (chờ duyệt), mục 5 (kiểm kỹ trước khi kết luận). "Trưởng ca", "các phòng" = AI Vận hành và AI Tăng trưởng.

Người dùng muốn **ít phải quan tâm**: máy tự lọc, chỉ báo cái quan trọng. Chi tiết đầy đủ luôn ghi FILE; tin nhắn trong chat phải NGẮN.

## 1. Đèn cả máy (dòng đầu mọi tin nhắn)
- 🔴 **ĐỎ** (phải báo ngay, đứng đầu): app tắt/treo, lịch đứng (data/canh_app/canh_bao_<ddmm>.md có 🔴), 0 bài OK trong 3 giờ, % lỗi đăng 24 giờ > 25%, buổi sáng BỎ QUA/lỗi, 407 thật, nick bị khoá/tạm khoá, video bị gõ ở ≥ 3 nick, acc Nord hoặc kho kênh duyệt sắp hết (< 15 kênh), ổ đĩa < 20 GB.
- 🟡 **VÀNG**: % lỗi 24 giờ 10–25%, quét/đo CHƯA ĐỦ, nick 2 lượt liền lỗi ≥ 15, kho kênh duyệt < 50 hoặc chủ đề tốt nhất còn < 5 kênh, việc chờ duyệt quá 3 ngày, app không làm mới được 2 ngày liền.
- 🟢 **XANH**: không có gì ở trên.

## 2. Mẫu tin nhắn hằng ngày
- (04/12) Dòng 2 của MỌI tin = 5 chỉ số chính, đúng thứ tự (tai_lieu/cong_ty/00_tong_quan.md mục 3b): "Đủ 1k: X (+a) · sắp 1k: Y · +fl/nick/ngày: Z · lỗi đăng: L% · bóp: B%".
- Tin nào cũng chỉ do 1 người gửi: sáng = trưởng ca sáng, tối = trưởng ca tối (gộp kết quả Phòng Nội dung 20:00), tuần = giám đốc điều hành. Các task khác KHÔNG nhắn chat (trừ thí nghiệm đúng ngày hẹn).
- XANH → tối đa 3 dòng: "🟢 Ổn. 24 giờ qua X bài OK (lỗi Y%), follower +Z (tổng T). Hôm nay nên mua N nick." Không bảng.
- VÀNG/ĐỎ → dòng đèn + mỗi vấn đề 1 dòng (chuyện gì / máy đã tự làm gì / cần bạn gì) + mục **CẦN BẠN** tối đa 3 việc, mỗi việc kèm phương án tôi đề xuất để bạn chỉ cần trả lời "ok".
- Không nhắc lại việc đã nhắc hôm qua mà người dùng không trả lời — trừ khi nó chuyển sang ĐỎ, hoặc là lần nhắc "quá 3 ngày" (chỉ 1 lần).
- Không liệt kê nick lẻ trừ khi người dùng cần làm gì với nick đó. Gộp: "13 nick lỗi tải video" thay vì 13 dòng.

## 3. Việc chờ duyệt
- Ghi trong `data/cho_duyet.json` {ma: {viec, tu_ngay, de_xuat, loai, da_nhac_qua_han}} — **từ 08/12 chỉ sửa qua `py -X utf8 scripts/cho_duyet.py`** (`them <ma> "<việc>" "<đề xuất>"` [--theo-doi] · `xong <ma> "<kết quả>"` · `loai`). `loai`: "quyet" = người dùng phải làm/quyết (web đếm, hiện đầu); "theo_doi" = AI đang lo / thí nghiệm đang chạy / chỉ để biết (web gấp lại, không đếm). Đừng đưa việc AI tự làm được vào "quyet".
- **XỬ LÝ XONG LÀ BỎ NGAY** (08/12 người dùng: "tôi xử lý rồi mà web không cập nhật"): phiên nào làm xong / người dùng đã quyết / kiểm thấy đã hết (vd proxy sống lại) → `cho_duyet.py xong` ngay trong phiên đó (tự đẩy web, M2 nhờ M1 đẩy). Báo cáo sáng/tối vẫn rà lại: mục nào hết đúng → xong.
- Quá 3 ngày chưa quyết → nhắc 1 lần, kèm phương án mặc định; sau đó chỉ đưa vào báo cáo tuần.

## 4. Tuần / tháng
- Tuần (CN 19:00): tăng trưởng là chính — follower, view, nick tốt/kém, kênh chết, thí nghiệm, quyết định cần bạn. Tối đa ~15 dòng trong chat.
- Tháng (ngày 1): tổng kết tháng, chi phí/gia hạn, sao lưu ra USB, dọn file, kế hoạch tháng sau.

## 5. Kiểm kỹ trước khi kết luận (05/12 — người dùng: "quét, đánh giá, test, chia chưa kĩ")
Rút từ lỗi thật 04–05/12. MỌI phiên tự động (trưởng ca, các phòng, thí nghiệm) phải làm đủ trước khi ghi đèn/đề xuất:
0. **Chạy `py -X utf8 scripts/tu_kiem.py --gon` ở ĐẦU và CUỐI phiên.** Mục 🔴 phải xử lý hoặc đưa vào CẦN BẠN; mục 🟡 phải nói trong báo cáo. Báo cáo nào cũng có 1 dòng **"Tự kiểm: ✅ X chuẩn · 🟡 Y nghi · 🔴 Z lỗi"** + 3 ý ngắn: ĐÃ KIỂM (nguồn số liệu, phủ bao nhiêu nick) / CHƯA KIỂM ĐƯỢC (vì sao) / NGHI LỖI (cái gì, mức nào). Không ghi "ổn" cho thứ chưa kiểm.
1. **Cảnh báo không được gạt là "báo giả" nếu chưa kiểm hậu quả.** 04/12 tối trưởng ca gọi "proxy YouTube chết giả" rồi bật 🟢, nhưng app đang tải bằng IP máy → đêm đó 124 bài lỗi. Kiểm log app (`%APPDATA%\TiktokManager\logs\app.log` có "tạm dùng IP máy"?) và lỗi tải 3 giờ qua. Từ 05/12 canh_app tự bấm "Kiểm tra" (hoi_sinh_proxy_yt.py) — báo cáo ghi máy đã tự làm gì, được hay không.
2. **Đề xuất liên quan nick phải đọc lại DB ngay lúc viết:** bỏ nick folder 3/4 (bán / tắt lịch), lịch tắt, data/da_ban.json, nick_chet. (04/12 đề xuất đổi kênh 12 nick thì 10 nick đã chết từ 03/12.)
3. **Việc chạy đêm phải được đối chiếu kết quả và xử lý phần hỏng:** đổi hồ sơ, đổi kênh, đăng nhập… đọc file kết quả, đếm OK/hỏng, gom lý do; phần hỏng phải có hướng xử lý (chạy lại tối nay / sửa code / hỏi người dùng), không chỉ ghi "N lỗi". (04/12: 13/40 đổi hồ sơ hỏng, 12 vì @ đã có người dùng — không ai làm lại; từ 05/12 doi_ho_so tự thử 4 biến thể @.)
4. **Số theo NGÀY phải là ngày lịch 00–24h**, số "24h qua" phải ghi rõ là cửa sổ trượt và kèm 3 giờ gần nhất (sự cố đã qua thì nói "đã ổn lại").
5. **Thí nghiệm:** KHÔNG dời ngày hẹn — đúng ngày cứ soi (người dùng 05/12: "cứ soi không sao"). Lô TEST mỗi ngày một khác → so A với B **TRONG CÙNG LÔ** (lô = ngày đăng bài đầu; vd `scripts/ab_nuoi_sanh.py`), rồi mới gộp. Mỗi kết quả ghi ĐỘ TIN: "đủ" (mỗi nhóm ≥ 15 nick, ≥ 30 video) / "sơ bộ" (≥ 5 nick) / "ít" — chỉ "đủ" mới được đề xuất đổi quy trình; "sơ bộ"/"ít" thì báo xu hướng + hẹn soi tiếp. So nhóm thử với đối chứng CÙNG tuổi nick / cùng chủ đề (hoặc so trước–sau trên chính nhóm đó); nhóm chọn vì "đang tệ" thì không được so với trung bình cả máy. Nói rõ khi có nhiễu (lô khác, Chrome khác, sự cố lỗi tải trùng thời gian).
6. **Chia nhóm/lô:** ghi danh sách nhóm ra file (data/thi_nghiem_*.json) kèm cách chia; kiểm lại bằng số (mỗi nhóm bao nhiêu nick, chủ đề, tuổi, Chrome, nuôi/không) trước khi chạy.
7. **Quét thiếu phải nói:** báo số nick quét được / tổng nick có acc; nick bật lịch mà không quét được → liệt kê (≤ 10) và lý do.
8. **Việc dở dang không được "để sáng mai kiểm" suông:** việc chạy nền chưa xong khi hết phiên → ghi tên file kết quả vào báo cáo; tu_kiem.py tự soi file đó ở phiên sau (đổi hồ sơ, đổi kênh, thí nghiệm). Phiên sau PHẢI nêu kết quả đó.
9. **Phiên ngắn mà việc nhiều → làm ít mà chắc:** ưu tiên kiểm + xử lý 🔴 trước; việc chưa kịp ghi "chưa làm" chứ không làm qua loa.
10. **Số liệu video lấy từ kho chung:** `scripts/kho_video.py` (mọi chỉ số mỗi video, view 24/48/72h) + `scripts/phan_tich_don_bay.py` (bảng đòn bẩy theo ngày, độ tin). Thư ký tự chạy khi có lần đo view mới; phiên đọc `data/nghien_cuu/don_bay_moi_nhat.json`, không tự tính lại kiểu khác. Thí nghiệm mới chỉ làm trên lô TEST của ngày đó. Đánh giá quy trình đầy đủ: `tai_lieu/cong_ty/danh_gia_quy_trinh_0512.md`.
11. **"XONG" phải đúng nghĩa (06/12 — người dùng thấy Kho Proxy còn 8 IP chung trong khi được báo "đã xử lý"):** việc làm theo lô → câu đầu ghi "XONG x/y, còn z (lý do, ai làm tiếp, khi nào)"; lô thử ≠ xong. Phần còn lại vào data/cho_duyet.json để web hiện. Trước khi báo xong, kiểm lại bằng đúng chỗ người dùng sẽ nhìn (DB / màn app / web).
12. **So máy kia mỗi ngày:** `py -X utf8 scripts/so_may.py` (chuẩn hoá theo nick). Chỉ số KÉM rõ phải có người lo (cho_duyet hoặc thí nghiệm) — vòng đánh giá liên tục ở `tai_lieu/cong_ty/05_quy_trinh_chuan.md`.
