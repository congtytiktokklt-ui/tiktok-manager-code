# CLAUDE.md

Bộ script Python (Windows) vận hành hàng trăm profile TikTok trong app **Tiktok Manager**, cụm nhiều máy ngang hàng (M1, M2…). Luật vận hành + lệnh: skill **`tiktok-manager-van-hanh`** — đọc trước khi làm việc với profile/acc/lịch/quét. Chưa có `data/cau_hinh.json` → làm màn hỏi đáp trước (skill `references/00_hoi_dap.md`); lựa chọn trong `cau_hinh.json` thắng mọi mặc định.

## Cách làm việc (12/12 — kiểu Elon: bỏ trước, gọn sau, tự động cuối)
- Người dùng CHỈ xem **web** (congty.kienhieu.id.vn → /app) + **chat trực tiếp**. Không viết báo cáo chữ, không tạo file .md cho người dùng; số liệu do script tính, web tự hiện. Trả lời ≤5 dòng, tiếng Việt đơn giản (họ không biết code).
- Việc lặp lại → script + task Windows (0 lượt AI). Task AI chỉ còn: Vận hành 12:00, Tăng trưởng 15:30 (1 máy, chỉ đề xuất) — `tac_vu_ai/tac_vu_ai.json`; ngoài ra máy tự gọi AI khi đèn đỏ (`tu_xu_ly.py`, ≤3 lần/ngày/máy) và soạn nâng cấp 01:10 (`nang_cap.py`). Model: Opus = nghĩ/quyết; Sonnet/Haiku = chạy/quét (riêng task hẹn giờ: Opus, vì Sonnet từng kẹt chờ bấm cho phép); không Fable.
- Sổ: `tasks/todo.md` ≤3 dòng/việc (đọc phần đầu + ~80 dòng cuối); bài học khi bị sửa → `tasks/lessons.md` (grep, không đọc hết). Việc chạy nền chưa xong → dòng "ĐANG CHẠY: <lệnh> → kiểm ở <log>" + giữ chỗ khoa_viec.
- Bỏ file/script cũ: ghi đường vào `scripts/luu_tru.txt` (cả cụm tự chuyển vào `data/luu_tru/`), không xoá tay.
- Phiên tự động/thí nghiệm: kiểm kỹ trước khi kết luận (`tai_lieu/luat_bao_cao.md` mục 5).

## Luật cứng
- App phải mở. Ghi vào app CHỈ qua `scripts/mcp.py`; DB `profiles.db` CHỈ ĐỌC (`scripts/db_app.py`). Chạy `py -X utf8 scripts/<tên>.py` ở thư mục này; script ghi mặc định chạy THỬ, làm thật thêm `--that`.
- ≤10 profile mở cùng lúc; gặp 407 / "Proxy die" chờ 15 phút.
- Hỏi trước: tắt/bật lịch, chuyển folder, xoá, đổi kênh, acc đã bán. Áp >20 nick / cả máy mà người dùng chưa nói rõ → nhắc lại 1 câu "Tôi sẽ … cho N nick, đúng không?". "có lẽ / thử xem / tôi thấy" = giả thuyết → thí nghiệm, không áp.
- Nick trong folder tên có "buff" = follow mua: không tính vào số chung, đích 10k, kết luận nghiên cứu (script mới lọc qua `nick_buff.bo`).
- `data/lo_*.json`, `Desktop\da_ban\*.txt` có mật khẩu: không gửi đi, không in.
- Nhiều phiên chạy cùng lúc: trước khi GHI vào app hoặc sửa file chung → `py -X utf8 scripts/khoa_viec.py` rồi `giu <phiên> "<việc>" --nick … --file …`, xong `tha`. Đề xuất cũ (cho_duyet, plan) → đọc lại DB ngay trước khi làm.
- Việc chờ người dùng (web "Cần quyết"): chỉ qua `scripts/cho_duyet.py`; xong → `cho_duyet.py xong <ma> "<kết quả>"` ngay.
- Code: comment/tên biến tiếng Việt không dấu (`chay`, `doi_ho_so`).

## Cụm nhiều máy
- "Máy này" = `data/may.json` của máy phiên đang chạy (có thể qua SSH). Hỏi tình hình cụm → `py -X utf8 scripts/may_kia.py nhanh` (tách số từng máy, thiếu báo chưa kiểm), kiểm SSH bỏ `nhanh`; số cả cụm `scripts/cum.py`; lệnh ở máy kia `may_kia.py <M1|M2> "<PowerShell>"` (ghi vẫn hỏi trước/chạy thử, giữ khóa tại máy đích, mất phản hồi không tự lặp lệnh ghi).
- **Chung não**: `kho_chung.py` 30 phút/lần mỗi máy, gộp 3 chiều qua GitHub nhánh `chung`: code, skill, bài học (`tasks/lessons_<mã>.md`), tri thức, lời dặn AI (`tac_vu_ai/`), bộ nhớ Claude (trừ tệp `may-nay-*`), sổ việc (`tasks/todo_<mã>.md` — máy kia đang làm gì, đọc tại chỗ). KHÔNG chép tay tệp sang máy kia — sửa xong `py -X utf8 scripts/kho_chung.py --that`. Xung đột → `data/kho_chung/xung_dot.txt`.
- Việc chung cả cụm không gán cứng: `cum.py phu-trach <viec>` → máy đầu đang bật làm. Mỗi acc Nord / file nick chỉ ở 1 máy. Link cho người dùng luôn là Cloudflare (`scripts/link_web.py`), không localhost. Thêm máy: `tai_lieu/cum/BAT_DAU_O_DAY.md`.
- **Điện thoại = khoa hồi sức** — 16/12 người dùng dặn BỎ QUA, chỉ đụng khi họ tự nhắc (M2, app `C:\code\phone_tiktok`): `py -X utf8 scripts/dien_thoai.py trang-thai | giuong 03 | nhat-ky | lenh <tên> … --that` — đọc `C:\code\phone_tiktok\HUONG_DAN_AI.md`. Máy Nord chạy so le, chung hàng chờ `data/dieu_phoi` với trình duyệt PC.
