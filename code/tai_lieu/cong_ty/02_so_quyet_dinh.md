# Sổ quyết định (mới nhất ở trên)

| Ngày | Quyết định | Ai chốt | Lý do / số liệu | Hoàn tác |
|---|---|---|---|---|
| 06/12/2026 | Mọi profile TẠO MỚI dùng Chrome 158 (CHROME_MOI); nick cũ giữ nguyên | Người dùng ("Chuyển 100% 158", 15:05) | Thử Chrome: 158 không hại; "thắng" 150 là do lô acc | `scripts/tao_lo_3acc.py` CHROME_MOI=None quay lại chia đôi |
| 06/12/2026 | Các máy NGANG HÀNG, học hỏi nhau, dùng chung web: kho chung GitHub gộp code/skill/bài học/tri thức/lời dặn AI mỗi sáng; việc chung 1 máy làm, tự thay khi máy đó tắt (`cum.py phu-trach`); web Cloudflare chung gom trang mọi máy; máy mới nối vào máy bất kỳ | Người dùng ("2 máy ngang nhau, như nhau, học hỏi nhau, cùng dùng chung web; thêm máy cũng vậy") | Trước: máy chính đè máy phụ; web chỉ có M1; điểm chủ đề M1 không sang M2 | Bản cũ ở data/sao_luu/truoc_ngang_hang_0612/ |
| 04/12/2026 | Quân sự bị gõ 141 tăng: KHÔNG đổi kênh hàng loạt — nick ổn để nguyên, nick bị gõ hạn chế từ từ (dieu_tiet 1 bài/ngày); kênh mới tránh cảnh bắn súng; nick gõ lặp → đề xuất đổi kênh riêng nick đó | Người dùng | Quân sự tăng fl nhanh nhất (+7,7/nick/ngày) | — |
| 04/12/2026 | Thử chủ đề "hoạt hình giải thích" (kênh tự làm cho người lớn, mẫu @AxenCool) — ngoại lệ của luật loại hoạt hình; vẫn loại hoạt hình trẻ em + phim bản quyền | Người dùng (phiên khác, 14:34) | Video dài 5–14p cắt 3p, không giả người thật | Đổi trang_thai "bo" trong data/thu_chu_de.json |
| 04/12/2026 | Thêm Phòng Kỹ thuật (14:00, lỗi/bóp/Trùng/0 view/141, xu hướng 7 ngày, sổ việc mở) + Phòng Nghiên cứu (15:30, 1 câu hỏi/ngày, thiết kế thí nghiệm không tự chạy) | Người dùng | Trước đó không ai theo dõi xu hướng kỹ thuật; cảm biến rời rạc | Tắt 2 task `phong-ky-thuat`, `phong-nghien-cuu` |
| 04/12/2026 | Sắp lại công ty: mỗi việc 1 phòng; Phòng Nội dung 20:00 hằng ngày lo mọi việc chủ đề/kênh; trưởng ca tối chỉ vận hành; sao lưu hằng ngày; gộp điều khoản vào báo cáo tháng; tuần dời 19:00 CN | Người dùng ("làm như công ty chuyên nghiệp") | Trước đó 2 task AI cùng duyệt kênh/lọc ngách, prompt lệch giờ thật | Bản cũ ở data/sao_luu/0412_quy_trinh/ |
| 04/12/2026 | Nghiên cứu chủ đề hằng ngày, giữ 6–8 chủ đề thử; loại phim/series bản quyền (The Simpsons, cartoon recap) | Người dùng | Trước chỉ T3+T6, 4 chủ đề | Task `nghien-cuu-chu-de` |
| 04/12/2026 | Nick mới chia 30% TEST / 70% ngách mạnh | Người dùng | Vừa thử vừa ăn chắc | `scripts/phan_lo.py` TY_LE_TEST |
| 04/12/2026 | Soft-start nick mới + bắt 0-view jail | Claude, người dùng đồng ý | Gốc 0 view = reup trùng khung hình | `dieu_tiet_bai`, `soi_0view.py` |
| 04/12/2026 | Web lên Cloudflare, không mật khẩu, tự đẩy 2 tiếng | Người dùng | Xem từ xa | web_cloudflare.md |
| 03/12/2026 | Nick chết tự tắt lịch | Người dùng | — | bật lại tay |
| 02/12/2026 | Cụm nhiều máy: M1 chính giữ code, máy phụ 6:00 tự lấy code | Người dùng | Mở rộng quy mô | `data/may.json` |
| 01/12/2026 | Trần video 3 phút (≤3p đăng nguyên, >3p cắt 3p), ưu tiên short | Người dùng | Đủ >1 phút cho Creator Rewards | `tran_3p.py` |
| 01/12/2026 | Nick bị bóp tự còn 1 bài/ngày; proxy nick bắt buộc | Người dùng | — | `dieu_tiet_bai.py` |
| 01/12/2026 | Claude quản lý chính: tự thêm công cụ/thí nghiệm; vẫn hỏi xoá vĩnh viễn, acc bán, đổi kênh hàng loạt, tiền | Người dùng | — | — |
| 01/12/2026 | Mục đích: bán acc + kiếm tiền; thành phẩm = đủ giỏ hàng hoặc Creator Rewards | Người dùng | — | — |
| 01/12/2026 | Giám đốc điều hành đánh giá theo TUẦN (không theo tháng), đủ bộ chỉ số | Người dùng | Theo dõi sát gấp 4 lần | — |
| 01/12/2026 | Không theo dõi chi phí; Nord cấp thêm theo số nick, giới hạn là cấu hình máy | Người dùng | Chi phí bấp bênh, không đáng kể | — |
| 01/12/2026 | Trần 900 nick với 10 luồng; mục tiêu tháng 12 khoảng 2–3k nick | Claude đo, người dùng chốt quy mô | Đỉnh 78 bài/giờ | Sửa `data/cong_ty/cau_hinh.json` |
| 01/12/2026 | Tên/@/bio tự đổi không cần duyệt | Người dùng | — | `cau_hinh.json` ho_so_nick_moi |
| 04/12/2026 | Quân sự bị 141: KHÔNG đổi kênh hàng loạt; nick ổn để nguyên, nick bị gõ tự giảm 1 bài/ngày (dieu_tiet), gõ lặp ≥2/7 ngày → đề xuất đổi kênh riêng; kênh mới tránh cảnh bắn súng/chiến trường thật | Người dùng | 141 dồn quân sự 44% nick | `cho_duyet` kt_0412_loc_kenh_quan_su |
