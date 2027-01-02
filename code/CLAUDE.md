# CLAUDE.md

Bộ script Python (Windows) vận hành hàng trăm profile TikTok trong app **Tiktok Manager**, cụm máy ngang hàng (M1, M2…). Đích đang chạy: nuôi gối đầu mọi lứa, tăng số nick lần đầu đạt 10.000 follow mỗi tuần và rút ngắn thời gian từ bài đầu tới mốc đó. Không giới hạn số nick hay ngày chốt. Loại nick buff.
Mỗi điều chỉ ghi ở MỘT chỗ, xem bản đồ cuối tệp. Thấy hai chỗ nói khác nhau: tin code/DB, rồi tệp này, rồi sửa chỗ sai.

## Cách làm việc
- Người dùng không biết code, CHỈ xem **web** (https://congty.kienhieu.id.vn → /app) và **chat**. Trả lời ≤5 dòng, tiếng Việt đơn giản: kết luận trước, rồi việc cần họ quyết. Không viết báo cáo chữ, không tạo tệp cho họ. Link luôn là Cloudflare (`scripts/link_web.py`), không localhost.
- Bỏ trước, gọn sau, tự động cuối. Việc lặp lại → script + task Windows (0 lượt AI). Task AI chỉ có 2: Vận hành 12:00, Tăng trưởng 15:30 (`tac_vu_ai/`). Máy tự gọi AI khi đèn đỏ (`tu_xu_ly.py`) và soạn nâng cấp 01:10 (`nang_cap.py`).
- Con số lấy từ script/DB, không ước lượng. Thiếu số = "chưa kiểm", không phải 0 hay "ổn". Trước khi kết luận hoặc báo "xong": `tai_lieu/luat_bao_cao.md` mục 5.
- "có lẽ / thử xem / tôi thấy" = giả thuyết → đưa số, thử nhóm nhỏ; không áp cả máy.
- Model: Opus nghĩ/quyết, Sonnet/Haiku chạy/quét, task hẹn giờ dùng Opus, không Fable.

## Điều phối và bàn giao
- Trước khi làm việc kéo dài, chạy `py -X utf8 scripts/dieu_phoi_viec.py xem` trên máy sở hữu. Đối chiếu nguồn thật. Chọn tối đa 3 ưu tiên theo sự cố, việc quá hạn và tác động tới đích 10k. Một việc một người chịu trách nhiệm. Vai Điều phối xếp việc trong phiên hiện tại. Chỉ gọi Nội dung hoặc Kỹ thuật khi cần chuyên môn. Không tạo lịch AI mới.
- Việc còn dở qua phiên hoặc cần người khác kiểm thì dùng sổ trên máy gốc. Lệnh sau nối vào `py -X utf8 scripts/dieu_phoi_viec.py`. Mở bằng `giao <ma> --ten "..." --vai "Vận hành" --tep "pham_vi_1,pham_vi_2" --han YYYY-MM-DD --dat "chỉ số và điều kiện đạt"`. Cập nhật bằng `tiep|cho|kiem|tra|chuyen <ma> --ban N` (chuyen thêm --cho-ai). Mọi lệnh ghi kèm `--ai "tên người hoặc phiên thật" --bang-chung "nguồn, giờ, số" --tiep "việc kế, điều kiện dừng hoặc lùi"`, có chi phí thực thêm --phi VND. Thử rồi thêm --that và đọc lại `xem <ma>`. Không ghi bí mật. Sổ ở từng máy, web ghép khi đọc. Không thay khoá hay quyền duyệt.
- Ghi mốc trước bước dài để nối tiếp nếu đứt phiên. Chỉ chạy song song sau khi kiểm tệp, nick và tài nguyên tách biệt. Người làm chuyển cho kiểm bằng cho. Phiên khác đọc nguồn độc lập, tìm phản ví dụ trước khi xem kết luận, ghi kiem hoặc tra. Không giả tên để tự duyệt. Thiếu bằng chứng thì giữ mở. Bản đêm đã áp dùng mã nc_<mã>, đo lại sau 24 giờ, sai thì đề xuất quay lui.
- Đọc lại số việc chờ và mã chưa xử lý trước khi báo xong. Lịch sử tìm ở Nghiên cứu → Gemini → Sổ phản biện. Không lấy số thẻ kết quả gần đây làm tổng.
- Đề xuất qua `cho_duyet.py them` thêm --phu-trach=, --han=, --bang-chung=, --rui-ro=, --dieu-kien= và --buoc-tiep= (đặt mỗi tham số có dấu cách trong ngoặc kép). Chủ nhật xem tuan, số đạt, số bị trả, chi phí còn thiếu và thay đổi thật ở đích 10k trước khi quyết định giữ hay bỏ việc lặp.

## Luật cứng
- **Ghi vào app CHỈ qua `scripts/mcp.py`**, app phải mở. DB `profiles.db` CHỈ ĐỌC (`scripts/db_app.py`).
- Chạy ở thư mục này: `py -X utf8 scripts/<tên>.py`. Script ghi mặc định chạy THỬ, làm thật thêm `--that`.
- ≤10 profile mở cùng lúc. Gặp 407 / "Proxy die" → dừng mở profile, chờ 15 phút.
- **Hỏi trước:** tắt/bật lịch, chuyển folder, xoá, đổi kênh (trừ nick hết video 01/01, nick chết → folder "Acc tắt lịch" và nick nghi chết → đổi kênh 1 lần 02/01: máy/AI tự lo, không hỏi), gỡ proxy, đụng acc đã bán. Áp >20 nick / cả máy mà họ chưa nói rõ → nhắc lại 1 câu "Tôi sẽ … cho N nick, đúng không?". Câu chung chung ("xử lý hết đi") không tính là gật cho xoá/gỡ. Script tự động đã được duyệt sẵn: danh sách trong SKILL.md.
- Video bị gõ (141): giữ "Only me", không xoá. Nick bảo vệ (`data/nick_bao_ve.json`): không đổi kênh, trừ khi kênh nguồn hết video thật (`doi_kenh_het_video.py chi-dinh`).
- Nick trong folder tên có "buff" = follow mua: không tính vào số chung, đích 10k, kết luận nghiên cứu (script mới lọc qua `nick_buff.bo`).
- `data/lo_*.json`, `Desktop\da_ban\*.txt` có mật khẩu: không gửi đi, không in.
- Trước khi GHI vào app hoặc sửa tệp chung: `py -X utf8 scripts/khoa_viec.py` xem ai đang giữ → `giu <phiên> "<việc>" --nick … --file …` → xong `tha`. Đề xuất cũ → đọc lại DB ngay trước khi làm.
- Việc chờ người dùng (web "Cần quyết"): chỉ qua `scripts/cho_duyet.py`; xong → `cho_duyet.py xong <mã> "<kết quả>"` ngay.
- Điện thoại (khoa hồi sức ở M2): BỎ QUA, chỉ đụng khi người dùng tự nhắc (đọc bộ nhớ `bo-qua-dien-thoai-tap-trung-nick-moi`).
- Chưa có `data/cau_hinh.json` → làm màn hỏi đáp trước (skill `references/00_hoi_dap.md`). Lựa chọn trong tệp đó thắng mọi mặc định.

## Cụm nhiều máy
- "Máy này" = `data/may.json` của máy phiên đang chạy. Tình hình cụm: `py -X utf8 scripts/may_kia.py nhanh`. Lệnh ở máy kia: `may_kia.py <M1|M2> '<PowerShell>'`; ghi thì vẫn hỏi trước, giữ khoá ở máy đích, mất phản hồi KHÔNG tự lặp lệnh ghi.
- **Kho chung** (`kho_chung.py`, 30 phút/lần: M1 :00/:30, M2 :15/:45) tự chép code, skill, tài liệu, lời dặn AI, bộ nhớ, bài học, sổ việc. KHÔNG chép tay sang máy kia. Sửa xong: `py -X utf8 scripts/kho_chung.py --that`, rồi đọc lại đoạn vừa sửa. Xung đột → `data/kho_chung/xung_dot.txt`.
- Việc chung cả cụm: `cum.py phu-trach <việc>` cho biết máy nào làm. Mỗi acc Nord, mỗi tệp nick chỉ ở 1 máy.

## Ghi lại
- `tasks/todo.md`: 1 dòng/việc, ≤300 ký tự, không kể lể. Chạy nền: "ĐANG CHẠY: <lệnh> → kiểm ở <log>". Hẹn xem lại: "KIỂM dd/mm: <ở đâu>" (sổ tự dọn, giữ dòng còn hẹn).
- Bị người dùng sửa hoặc gặp sự cố mới: 1 dòng ≤250 ký tự vào `tasks/lessons.md` (máy nào cũng ghi tệp này). Luật dùng lại nhiều lần thì đưa vào skill `references/07_bai_hoc.md`, hoặc tốt hơn là vào code.
- Bỏ tệp: ghi đường vào `scripts/luu_tru.txt` (cả cụm tự chuyển vào `data/luu_tru/`), không xoá tay. Code: comment/tên biến tiếng Việt không dấu.

## Bản đồ tệp
| Cần gì | Đọc |
|---|---|
| Làm việc với profile/acc/lịch/quét/bán/lỗi | skill `tiktok-manager-van-hanh` (SKILL.md chỉ đúng tệp con) |
| Mục tiêu, ai làm gì, giờ chạy | `tai_lieu/cong_ty/00_tong_quan.md` (giờ thật: `scripts/tac_vu_cum.json`) |
| Cái gì làm tăng view/follow, đã thử gì | `tai_lieu/cong_ty/04_so_tri_thuc.md` |
| Video tự làm bài nào thắng, bài nào thua (đọc trước khi chọn phim, viết kịch bản) | `tai_lieu/cong_ty/05_ket_qua_video_tu_lam.md` (máy tự viết) |
| Đèn, chờ duyệt, kiểm trước khi kết luận | `tai_lieu/luat_bao_cao.md` |
| Bài học theo nhóm việc | skill `references/07_bai_hoc.md` |
| Người dùng từng dặn gì | bộ nhớ (`MEMORY.md`) |
| Luật TikTok | `tai_lieu/dieu_khoan_tiktok.md` |
| Thêm máy mới | `tai_lieu/cum/BAT_DAU_O_DAY.md` |
