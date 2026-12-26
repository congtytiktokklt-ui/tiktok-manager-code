# 04 — Lưu dữ liệu, cập nhật dữ liệu, lấy acc để bán

## 4.1 Dữ liệu nằm ở đâu

| Tệp | Chứa gì | Ai ghi | Lưu ý |
|---|---|---|---|
| `%APPDATA%\tiktokmanager\profiles.db` | DB của app: profile, proxy, lịch, hàng chờ video, sổ đăng bài | App | **Chỉ đọc.** Không chép sang máy khác |
| `data/cau_hinh.json` | Lựa chọn của người dùng (folder, tên profile, trường giao khách…) | Claude sau màn hỏi đáp | Đổi ý thì sửa ở đây |
| `data/lo_*.json`, `data/dang_nhap_lai_*.json` | Acc (profile_id, user, mật khẩu TikTok, email, mật khẩu email, [email khôi phục]) | `nhap_acc.py` / Claude | **CÓ MẬT KHẨU.** Nguồn duy nhất khi xuất acc bán. Không xoá, không gửi đi |
| `nhat_ky/<giờ>/` | Log đăng nhập, ảnh lỗi | `chay.py` | Xem khi đăng nhập lỗi |
| `data/kenh_youtube.json` | Kênh nguồn ↔ profile | Claude (sao lưu trước khi ghi) | Mỗi kênh chỉ 1 profile |
| `data/tim_link_2110/` | Kho link: đã dùng / chưa dùng / bỏ | `tim_link_yt.py` | |
| `data/tim_link_99/` | Kênh tìm được mỗi đêm + kho kênh đã duyệt | `kho_kenh.py tim` | |
| `data/nick_buff.json` | Danh sách nick follow buff (bản lưu, gốc là folder tên có "buff") | `nick_buff.py` | Không tính vào số chung |
| `data/sheet_tt_us/quet_DDMM.jsonl` | Follower/tim/video từng ngày | `quet_hang_ngay.py` | Giữ hết để so tăng trưởng |
| `data/sheet_tt_us/video_an_quet_DDMM.tsv` | Video hụt theo ngày | `soi_video_an.py` | |
| `data/vi_pham_studio/studio_<ngày>.jsonl` | Kết quả soi Studio | `soi_studio.py` | |
| `data/xoa_tay.json` | `{"pid": {"so": n, "ngay": "...", "ghi_chu": "..."}}` video đã xoá | `xoa_video_an.py` / Claude khi người dùng tự xoá tay | Thiếu → lần quét sau báo hụt sai |
| `data/da_ban.json` | `{"pid": "yyyy-mm-dd"}` acc đã bán | `xuat_acc_ban.py` | Mọi script tự bỏ các id này |
| `data/tinh_hinh_dang_bai_*.md` | Báo cáo đăng bài | `tinh_hinh_dang_bai.py` | |
| `Desktop\bang_tong_<ddmm>.xlsx` | Bảng tổng hợp (không mật khẩu) | `xuat_bang_tong.py` | |
| `Desktop\da_ban\acc_*.txt` | File acc đã giao khách | `xuat_acc_ban.py` | **CÓ MẬT KHẨU** |
| `tasks/todo.md`, `tasks/lessons.md` | Nhật ký việc, bài học | Claude | Phiên sau đọc để biết tình hình |

## 4.2 Cập nhật dữ liệu (sau mỗi việc)
- Số hằng ngày đã lên web; chỉ khi người dùng XIN file Excel: `py -X utf8 scripts/xuat_bang_tong.py` → `Desktop\bang_tong_<ddmm>.xlsx` (Excel đang mở file đó thì đóng trước).
- Sau khi gán/đổi kênh: ghi `data/kenh_youtube.json` + `link_DA_DUNG.txt` (file 02).
- Sau khi xoá video: script tự ghi `xoa_tay.json`. Người dùng tự xoá tay video trong app TikTok → Claude ghi thêm vào `xoa_tay.json` (cộng dồn `so`).
- Sau mỗi lô đăng nhập: ghi `tasks/todo.md` file lô ↔ dải profile.
- **Sao lưu**: máy tự làm 03:30 mỗi ngày (giữ 14 bản), 04:00 kéo thêm bản của máy kia. Muốn cất ra USB / ổ khác thì hỏi người dùng nơi cất; file có mật khẩu → chỉ cất chỗ riêng tư.
- **KHÔNG** bấm backup thủ công trong Tiktok Manager khi lịch đang chạy (làm lịch đứng hàng giờ).

## 4.3 Chọn nick cho khách XEM (chưa bán)
Khi người dùng nói "lấy N nick X–Y follower cho khách xem":
1. Lọc từ file `quet_*.jsonl` mới nhất theo khoảng follower người dùng nói.
2. Loại: đã bán, nick buff (trừ khi người dùng xin đúng nick đó), tắt lịch, từng bị gõ video (`xoa_tay.json`), từng bị chặn đăng / khoá (`post_history` có "Community Guideline" / "suspended"), đang hụt video (`video_an_quet_*.tsv` mới nhất), @ sai.
3. Xếp theo yêu cầu (vd "tăng chậm" = follower tăng/ngày thấp; so với file quét cũ nhất còn có).
4. Ứng viên (+ vài dự phòng): QUÉT LẠI riêng bằng profile đọc (`doc_bio.py --mo` → `doc_bio.py <ds> <kq>` → `doc_bio.py --dong`) để lấy số HÔM NAY.
5. Trả lời: bảng tiếng Việt (pid, @, follower, tăng/ngày, tim, video) + nick dự phòng + khối tiếng Anh gửi khách CHỈ có link `https://www.tiktok.com/@...` kèm follower/like (không viết @ trần — Telegram biến thành mention; không mật khẩu).
6. KHÔNG tắt lịch, KHÔNG ghi `da_ban.json` — khách chỉ xem.

## 4.4 Lấy acc để BÁN ("lấy acc @X để bán")
```powershell
py -X utf8 scripts/xuat_acc_ban.py @nick1 @nick2            # THỬ: in @ + profile ID + email
py -X utf8 scripts/xuat_acc_ban.py @nick1 @nick2 --that     # làm thật
```
1. Chạy THỬ → **nêu lại @ + profile ID + email cho người dùng xác nhận đúng acc** (số profile gần nhau rất dễ nhầm). Thấy mâu thuẫn thì hỏi.
2. Chạy `--that`: script sao lưu lịch → tắt lịch (giữ mọi cấu hình) → đọc lại xác nhận → chuyển sang folder tên chứa "BÁN" (chưa có thì tạo theo `folder_da_ban`) → thêm id vào `data/da_ban.json` → gộp MỌI acc của lần này vào **một** file `Desktop\da_ban\acc_<nick1>_<nick2>.txt`:
   - dòng 1 = `tieu_de_ban`, mỗi acc 1 dòng đúng các trường `truong_ban` (cả hai trong `data/cau_hinh.json`, chốt ở màn hỏi đáp nhóm E), cách nhau `|`;
   - trường @username có dấu `@`; không thêm trường nào khác (token, mã thiết bị…). Script đọc lại file so từng trường với nguồn.
   - Khách cần đổi định dạng → sửa `data/cau_hinh.json` (hỏi người dùng), không sửa script.
3. Trả lời người dùng: đường dẫn file + nội dung trong **khối code**, giải thích để ngoài khối.
4. **Chống mất dấu `*`**: Telegram nuốt cặp `*...*` thành chữ nghiêng → khách nhập sai mật khẩu. Dưới nội dung LUÔN ghi số dấu `*` (script in sẵn); từ 2 dấu trở lên nhắc: "dán vào Telegram phải bọc trong backtick (```) hoặc gửi nguyên file". Khách báo sai mật khẩu → việc đầu tiên là so chuỗi họ dán với file.
5. Từ đó **không động vào acc này nữa** (luật vàng 3). Script dừng vì thiếu trường (không thấy acc trong file acc / thiếu trường khách cần) → báo người dùng, không tự bịa.
6. Ghi `tasks/todo.md`: ngày, @, profile ID, tên file (KHÔNG ghi mật khẩu vào sổ).
