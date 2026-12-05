# Luật lọc báo cáo (người dùng chốt 01/12/2026)

Người dùng muốn **ít phải quan tâm**: máy tự lọc, chỉ báo cái quan trọng. Chi tiết đầy đủ luôn ghi FILE; tin nhắn trong chat phải NGẮN.

## 1. Đèn cả máy (dòng đầu mọi tin nhắn)
- 🔴 **ĐỎ** (phải báo ngay, đứng đầu): app tắt/treo, lịch đứng (data/canh_app/canh_bao_<ddmm>.md có 🔴), 0 bài OK trong 3 giờ, % lỗi đăng 24 giờ > 25%, buổi sáng BỎ QUA/lỗi, 407 thật, nick bị khoá/tạm khoá, video bị gõ ở ≥ 3 nick, acc Nord hoặc kho kênh duyệt sắp hết (< 15 kênh), ổ đĩa < 20 GB.
- 🟡 **VÀNG**: % lỗi 24 giờ 10–25%, quét/đo CHƯA ĐỦ, nick 2 lượt liền lỗi ≥ 15, kho kênh duyệt < 50 hoặc chủ đề tốt nhất còn < 5 kênh, việc chờ duyệt quá 3 ngày, app không làm mới được 2 ngày liền.
- 🟢 **XANH**: không có gì ở trên.

## 2. Mẫu tin nhắn hằng ngày
- XANH → tối đa 3 dòng: "🟢 Ổn. 24 giờ qua X bài OK (lỗi Y%), follower +Z (tổng T). Hôm nay nên mua N nick." Không bảng.
- VÀNG/ĐỎ → dòng đèn + mỗi vấn đề 1 dòng (chuyện gì / máy đã tự làm gì / cần bạn gì) + mục **CẦN BẠN** tối đa 3 việc, mỗi việc kèm phương án tôi đề xuất để bạn chỉ cần trả lời "ok".
- Không nhắc lại việc đã nhắc hôm qua mà người dùng không trả lời — trừ khi nó chuyển sang ĐỎ, hoặc là lần nhắc "quá 3 ngày" (chỉ 1 lần).
- Không liệt kê nick lẻ trừ khi người dùng cần làm gì với nick đó. Gộp: "13 nick lỗi tải video" thay vì 13 dòng.

## 3. Việc chờ duyệt
- Ghi trong `data/cho_duyet.json` {ma: {viec, tu_ngay, de_xuat, da_nhac_qua_han}}. Mỗi báo cáo cập nhật file này (thêm việc mới, bỏ việc người dùng đã quyết theo tasks/todo.md).
- Quá 3 ngày chưa quyết → nhắc 1 lần, kèm phương án mặc định; sau đó chỉ đưa vào báo cáo tuần.

## 4. Tuần / tháng
- Tuần (CN 20:00): tăng trưởng là chính — follower, view, nick tốt/kém, kênh chết, thí nghiệm, quyết định cần bạn. Tối đa ~15 dòng trong chat.
- Tháng (ngày 1): tổng kết tháng, chi phí/gia hạn, sao lưu ra USB, dọn file, kế hoạch tháng sau.
