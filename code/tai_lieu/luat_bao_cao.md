# Đèn, việc chờ duyệt, kiểm trước khi kết luận (viết lại 26/12/2026)

Người dùng chỉ xem web + chat, muốn ít phải quan tâm: máy tự lọc, chỉ đưa cái quan trọng.

## 1. Đèn cả máy
- 🔴 **ĐỎ:** app tắt/treo, lịch đứng, 0 bài thành công trong 3 giờ, lỗi đăng 24 giờ >25%, buổi sáng hỏng, 407 thật, nick bị khoá, video bị gõ ở ≥3 nick, acc Nord hoặc kho kênh sắp hết (<15 kênh), ổ đĩa <20 GB.
- 🟡 **VÀNG:** lỗi 24 giờ 10–25%, quét/đo chưa đủ, 1 nick lỗi ≥15 lần trong 2 lượt liền, kho <50 kênh hoặc chủ đề tốt nhất <5 kênh, việc chờ duyệt quá 3 ngày, app không làm mới được 2 ngày liền.
- 🟢 **XANH:** không có gì ở trên.

## 2. Nhắn người dùng
Kết luận trước. Mỗi vấn đề 1 dòng: chuyện gì / máy đã làm gì / cần họ gì. Tối đa 3 việc cần họ, mỗi việc kèm phương án để họ chỉ cần trả lời "ok". Gộp ("13 nick lỗi tải video"), không liệt kê nick lẻ trừ khi họ phải làm gì với nick đó. Không nhắc lại việc họ chưa trả lời, trừ khi nó thành ĐỎ.

## 3. Việc chờ duyệt (chỉ qua `py -X utf8 scripts/cho_duyet.py`)
- `them <mã> "<việc>" "<đề xuất>" [--theo-doi --han=<ngày>]` · `loai` · `han` · `xong <mã> "<kết quả>"`.
- **quyet** = người dùng phải chọn hoặc làm tay. **theo_doi** = AI đang lo / đang thử, luôn kèm hạn. Việc AI tự làm được không đưa vào "quyet".
- **Hết là đóng NGAY** trong phiên đó: làm xong, họ đã quyết, hoặc sự cố tự khỏi.

## 4. Nghiệm thu
- Việc trong sổ chờ kiểm phải có nguồn đọc lại và người kiểm khác người làm. Chưa có lượt đo sau sửa thì vẫn chờ kiểm. Không coi báo cáo của chính phiên làm là xác nhận độc lập.
- Đếm riêng lượt tìm, mã kênh khác nhau, kênh được duyệt và nick đủ mốc. Số đo lỗi khác số không đạt. Khi một đợt đã khép lại, chưa đủ bằng chứng cũng là kết quả, không được tự dùng nó để mở rộng.

## 5. Kiểm kỹ trước khi kết luận
Rút từ lỗi thật. Áp cho mọi phiên, nhất là phiên tự động và thí nghiệm.
0. `py -X utf8 scripts/tu_kiem.py --gon` ở ĐẦU và CUỐI phiên tự động. 🔴 phải xử lý hoặc đưa vào chờ duyệt. Ghi 3 ý: ĐÃ KIỂM (nguồn, phủ bao nhiêu nick) / CHƯA KIỂM (vì sao) / NGHI.
1. **Không gạt cảnh báo là "báo giả"** khi chưa xem hậu quả: log app (`%APPDATA%\tiktokmanager\logs\app.log`, giờ UTC), lỗi 3 giờ qua.
2. **Đề xuất nhắc tới nick:** đọc lại DB ngay lúc viết, bỏ nick folder bán / tắt lịch, lịch tắt, `da_ban.json`, nick chết, nick buff.
3. **Việc chạy nền/đêm:** đối chiếu kết quả, đếm OK/hỏng, gom lý do, phần hỏng phải có hướng xử lý. Chưa xong khi hết phiên → ghi tên tệp kết quả, phiên sau phải nêu.
4. **Số theo ngày** = ngày lịch 00–24h. "24 giờ qua" là cửa sổ trượt, kèm 3 giờ gần nhất.
5. **Thí nghiệm:**
   - Ghi trước: nhóm thử, đối chứng, chỉ số chính, ngày so, cách chia (`data/thi_nghiem_*.json`). Không đổi tiêu chí theo kết quả, không dời ngày hẹn.
   - So A/B trong CÙNG lô, cùng tuổi, cùng chủ đề; hoặc trước–sau trên chính nick đó. Nhóm chọn vì "đang tệ" không được so với trung bình cả máy.
   - Đủ tin để kết luận: mỗi bên ≥15 nick và ≥30 video, ≥80% có chỉ số chính, không trùng nick, không lệch sẵn từ trước. Thiếu thì ghi "chưa rõ" và không nhân rộng.
   - Nói rõ thứ gây nhiễu (lô khác, sự cố lỗi tải trùng thời gian).
6. **Quét thiếu phải nói:** đọc được bao nhiêu / tổng, nick nào không đọc được.
7. **"XONG" đúng nghĩa:** "XONG x/y, còn z (lý do, ai làm tiếp)". Lô thử ≠ xong. Kiểm ở đúng chỗ người dùng sẽ nhìn (web / app / DB).
8. **Số mỗi video** lấy từ `kho_video.py` + `phan_tich_don_bay.py`, không tự tính kiểu khác.
9. Nhiều việc mà ít thời gian → làm ít mà chắc, việc chưa làm ghi "chưa làm".
10. So máy kia: `py -X utf8 scripts/so_may.py` (chuẩn hoá theo nick). Chỉ số kém rõ phải có người lo.
