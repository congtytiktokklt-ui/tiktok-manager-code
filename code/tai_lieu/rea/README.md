# REA — Đăng video & Đăng lịch (Tiktok Manager 3.4.20)

Bộ tài liệu **dịch ngược** (chỉ đọc, không sửa phần mềm) về 2 mảng vận hành của Tiktok Manager:

| File | Nội dung |
|---|---|
| `00_REA_dang_video.md` | Tải video → render → chia phần → AI content → upload API/browser → retry/dedupe |
| `01_REA_lich_dang.md` | 3 hệ lịch (lịch ngày, Lịch tháng MP4, autopost), thuật toán xếp giờ, luật giãn cách |
| `02_REA_api_sql_bang_chung.md` | Hợp đồng API TikTok (auth/apply/upload/post), SQL gốc + offset, tên hàm frontend từ V8 cache, bằng chứng log, điều chưa rõ |

Tài liệu Nord cũ: `../nord/00_REA_nord_tiktok_manager.md`, `data/luu_tru/tai_lieu/nord/01_ap_dung_phone_tiktok.md`.

---

## 10 kết luận quan trọng nhất

1. **Có 3 hệ lịch tách biệt**, đừng nhầm:
   - Lịch ngày: `profile_schedules.time_slots` + `channel_videos`, app quét 30 giây.
   - Lịch tháng MP4: `scheduled_posts`, mỗi file 1 thời điểm, app quét 30 giây.
   - Autopost: `auto_channels`, canh kênh YouTube theo khung hoặc quét liên tục.
2. M2 hiện chỉ dùng **lịch ngày**; 46 lịch (10 bật), **4.358 video chờ + 1 đang đăng**, **412 bài** trong 6 ngày (393 OK / 19 lỗi).
3. Mỗi profile tối đa **2 bài/ngày**; slot so le **8 phút**; bài đăng 0-2 phút sau slot.
4. Chọn video theo `postOrder`: `oldest` / `newest` / **`popular` = view cao nhất** (M2 dùng popular).
5. Khi tới slot, app ghi **atomic** `last_fired` + `channel_videos.status='posting'`; tick sau không chồng.
6. Chia phần: `splitRandomOne=true` = **1 phần ngẫu nhiên mỗi slot**; `false` = đăng tuần tự tất cả phần; lỗi giữa chuỗi → dừng các phần sau.
7. Đăng API nhanh (median 52,5MB/10,8s), nhưng phụ thuộc **`sign.ngon.dev`**; service lỗi → 502/530 (**5/412 lần**).
8. Tải video có 5 tầng fallback: **trực tiếp → VISIONOS → dlsrv → yt-dlp → yt_scraper**; 16 luồng/6MB; hết proxy YouTube → dùng IP máy (95 lần).
9. AI content **chưa chạy** vì thiếu token DeepSeek: 411–412 lần `NO_TOKEN`, 0 lần thành công → dùng tiêu đề gốc; hashtag chỉ lấy từ cấu hình lịch.
10. Bộ script ngoài mới là "bộ não" xếp giờ: `xep_gio.py` (2 bài cách 12h, tối ưu theo giờ ET + view thật), `them_gio.py`, `gio_theo_khan_gia.py` (theo follower), `dieu_tiet_bai.py` (giảm/tăng bài).

---

## Luật giãn cách (áp dụng khi xếp giờ)

- Cùng **server**: ≥20 phút.
- Cùng **thành phố**: ≥5 phút.
- Profile **chia phần**: chiếm 25 phút.
- Cùng phút: ≤ `bai_moi_phut` bài (config hiện 2).
- Khung 3 phút: ≤6 bài (hoặc 3 × `bai_moi_phut`).

---

## Số liệu M2 (08/12/2026)

| Chỉ số | Giá trị |
|---|---:|
| `profile_schedules` | 46 (10 bật) |
| Slot | 29 lịch 2 slot, 17 lịch 1 slot |
| `channel_videos` | 4.741 (4.358 pending / 1 posting / 382 posted) |
| `post_history` | 412 (393 OK / 19 lỗi) |
| Upload API | 398 lần; median 52,5MB, 10,8s, 5,0 MB/s |
| Lỗi tải video | 13 |
| Lỗi service ký | 5 (502/530/connect) |
| Lỗi proxy 407 | 1 |
| AI content | 411–412 lần `NO_TOKEN`, 0 thành công |
| `auto_channels` / `scheduled_posts` | 0 / 0 |

---

## Ghi chú

- Tài liệu chỉ để hiểu và sau này áp dụng; **không có thay đổi nào trong `C:\code\phone_tiktok`**.
- Muốn kiểm lại số liệu: dùng `scripts/db_app.py` (mode=ro) và `scripts/mcp.py` với các tool chỉ đọc (`schedule_dashboard`, `schedule_get`, `post_history`, `autopost_status`).
