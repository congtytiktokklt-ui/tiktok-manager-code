# CLAUDE.md

Bộ script Python (Windows) vận hành hàng trăm profile TikTok trong app **Tiktok Manager**. Quy trình, luật vận hành và lệnh nằm trong skill **`tiktok-manager-van-hanh`** (`%USERPROFILE%\.claude\skills\tiktok-manager-van-hanh\SKILL.md`) — đọc skill đó trước khi làm bất cứ việc gì liên quan tới profile/acc/lịch/quét.

- **Chưa có `data/cau_hinh.json` → làm MÀN HỎI ĐÁP trước** (skill: `references/00_hoi_dap.md`). Lựa chọn của người dùng trong `data/cau_hinh.json` + mục "Hồ sơ máy" đầu `tasks/todo.md` thắng mọi ví dụ/mặc định.
- Người dùng không biết code: trả lời tiếng Việt, đơn giản; việc rủi ro (tắt/bật lịch, chuyển folder, xoá, đổi kênh, acc đã bán) phải hỏi trước.
- App phải đang mở. Ghi vào app CHỈ qua `scripts/mcp.py`; DB `profiles.db` CHỈ ĐỌC (`scripts/db_app.py`).
- Chạy lệnh đứng ở thư mục này: `python -X utf8 scripts/<tên>.py`. Script có bước ghi mặc định chạy THỬ; làm thật thêm `--that` (đọc docstring đầu file).
- Tối đa 10 profile mở cùng lúc; gặp 407 / "Proxy die" chờ 15 phút.
- `data/lo_*.json`, `Desktop\da_ban\*.txt` có mật khẩu: không gửi đi, không in khi không cần.
- Phiên tự động/báo cáo/thí nghiệm: trước khi kết luận hay đề xuất, làm đủ `tai_lieu/luat_bao_cao.md` mục 5 (kiểm kỹ).
- Ghi mọi việc đã làm vào `tasks/todo.md`; bài học khi bị sửa vào `tasks/lessons.md`.
- **Chống phiên giẫm nhau (06/12)** — nhiều phiên Claude chạy cùng lúc:
  1. Trước khi GHI vào app (lịch, kênh, hồ sơ, folder, đăng nhập) hoặc sửa code/file dùng chung: `py -X utf8 scripts/khoa_viec.py` xem ai đang giữ, rồi `khoa_viec.py giu <tên phiên> "<việc>" --nick ... --file ...`; xong thì `tha`. Bị từ chối → chờ hoặc hỏi người dùng, không làm đè.
  2. Đề xuất/kế hoạch lập từ trước (cho_duyet, plan json) phải ĐỌC LẠI DB ngay trước khi làm: nick còn bật/còn ở folder nuôi, kênh mới còn trống (`kho_kenh.kenh_trong_app()`). Đề xuất cũ hơn vài giờ coi như có thể đã lỗi thời.
- **Chống hiểu nhầm (06/12)**: lời người dùng có "có lẽ / hình như / thử xem / tôi thấy" = GIẢ THUYẾT → đưa vào thí nghiệm, không áp. Việc áp cho >20 nick hoặc cả máy mà người dùng chưa nói rõ "áp/làm hết" → nhắc lại 1 câu "Tôi sẽ … cho N nick, đúng không?" trước khi làm.
- **Chống ôm việc (06/12)**: một phiên tự động làm tối đa ~3 việc lớn; việc chạy nền chưa xong khi đóng phiên → ghi rõ trong `tasks/todo.md` dòng "ĐANG CHẠY: <lệnh> → kiểm ở <file log>" và giữ chỗ trong `khoa_viec.py` (tự kiểm sẽ thấy). Không ghi "sáng mai kiểm" mà không có ai được giao kiểm.
- Comment/tên hàm/biến viết tiếng Việt không dấu (`chay`, `doi_ho_so`…) — giữ phong cách này khi sửa.
- **CỤM NHIỀU MÁY** (từ 02/12): xem `data/may.json` (máy này là ai) + `tai_lieu/cum/BAT_DAU_O_DAY.md`. **Từ 06/12 các máy NGANG HÀNG, như nhau, học hỏi nhau, chung 1 web**: máy nào cũng được sửa code; mỗi sáng `scripts/kho_chung.py --that` gộp code + skill + bài học + tri thức + lời dặn nhân viên AI (`tac_vu_ai/`) của mọi máy qua GitHub nhánh `chung` (gộp 3 chiều; xung đột → dừng, xem `data/kho_chung/xung_dot.txt`). Bài học máy khác ở `tasks/lessons_<mã>.md` — đọc cả. Việc chung cả cụm (tìm kênh, nghiên cứu chủ đề, R&D, tối ưu tiêu đề, giám đốc tuần, đẩy web) KHÔNG gán cứng: `py -X utf8 scripts/cum.py phu-trach <viec>` → máy đầu đang bật làm, tắt thì máy sau làm thay. Web chung: Cloudflare (trang Cả cụm + `may/<mã>/`) hoặc `http://<máy>:8686/ca-cum`. `vai_tro` trong may.json và `cum.py dong-bo` đã bỏ. Mỗi acc Nord / file nick chỉ ở 1 máy. Thêm máy: máy BẤT KỲ chạy `py -X utf8 scripts/dong_goi_cum.py` → chép `Desktop\goi_cum_may_moi` sang máy mới (`tai_lieu/cum/BAT_DAU_O_DAY.md`).
