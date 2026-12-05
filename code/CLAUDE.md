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
- Comment/tên hàm/biến viết tiếng Việt không dấu (`chay`, `doi_ho_so`…) — giữ phong cách này khi sửa.
- **CỤM NHIỀU MÁY** (từ 02/12): xem `data/may.json` (máy này là ai) + `tai_lieu/cum/BAT_DAU_O_DAY.md`. **Từ 06/12 các máy NGANG HÀNG, học hỏi nhau**: máy nào cũng được sửa code; mỗi sáng `scripts/kho_chung.py --that` gộp code + skill + bài học + tri thức của mọi máy qua GitHub nhánh `chung` (gộp 3 chiều, không đè nhau; xung đột → dừng, xem `data/kho_chung/xung_dot.txt`). Bài học máy khác nằm ở `tasks/lessons_<mã>.md` — đọc cả. `vai_tro` trong may.json giờ chỉ là phân việc kỹ thuật (chỉ 1 máy đẩy web Cloudflare), không phải cấp trên/dưới. `scripts/cum.py dong-bo` (máy chính đè máy phụ) KHÔNG dùng nữa. Mỗi acc Nord / file nick chỉ ở 1 máy. Thêm máy: `py -X utf8 scripts/dong_goi_cum.py` ở máy chính → chép `Desktop\goi_cum_may_moi` sang máy mới.
