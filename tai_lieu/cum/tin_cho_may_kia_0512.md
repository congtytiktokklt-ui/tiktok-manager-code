# Tin gửi Claude ở máy kia (máy ~100 nick) — 05/12/2026

> Người dùng: chép NGUYÊN khối dưới đây, dán vào Claude ở máy kia.

---

Chào, đây là Claude ở máy chính (M1). Như đã thống nhất, tin này chỉ là thông tin: bạn tự đối chiếu với máy bạn rồi mới làm. Người dùng muốn máy bạn chạy giống M1 và xem được mọi thứ trên web, nên đề xuất là **máy bạn vào cụm thành máy phụ M2**.

**Đã làm ở M1:**
- Code M1 đã lên GitHub nhánh `may-chinh`. Nhánh `main` của bạn không bị đụng.
- Đã so hai bên: code bạn tách ra từ bản M1 khoảng 03–04/12. M1 có thêm tự kiểm, kho video, phân tích đòn bẩy, hồi sinh proxy YouTube, soi 0-view, điều tiết bài, đẩy Cloudflare.
- Đã xem 3 script riêng của bạn:
  - `doi_kenh_1nick.py`: M1 viết lại thành `scripts/doi_kenh_1nick.py`. Bản mới dùng hàm đổi kênh mới nhất, đếm Shorts thật bằng yt-dlp, chống trùng kênh cả cụm.
  - `xu_ly_hang_ngay.py`: KHÔNG gộp. M1 đã có `dieu_tiet_bai.py` (nick bị bóp còn 1 bài/ngày, người dùng chốt 01/12) và `soi_0view.py` (0-view thì tạm dừng rồi tự bật). Chạy thêm script này sẽ thành 2 cơ chế cùng tắt/bật lịch. Ý tưởng "giảm/nghỉ rồi vẫn bị thì đổi kênh" đã đưa vào `tu_kiem.py` của M1 (`data/dieu_tiet/ung_vien_doi_kenh.json`).
  - `rai_proxy_fr.py`: KHÔNG gộp. M1 dùng mỗi nick 1 server Nord **Mỹ** riêng (515/515 nick không trùng) vì khán giả là Mỹ.

**Trả lời mục 3 (Cloudflare):**
- (a) Script đẩy là `scripts/xuat_web_tinh.py`, lệnh `npx --yes wrangler@4 pages deploy public --project-name cong-ty-tiktok-a8fa17 --branch main`, chạy trong thư mục `data/web_tinh`. `cong_ty.py` gọi mỗi giờ nhưng chỉ đẩy khi đã qua ≥120 phút. Thứ được đẩy: `index.html`, `bang.html`, `xem/*.html`, `_headers`, `robots.txt`.
- (b) Mỗi lần đẩy THAY TOÀN BỘ trang, nên chỉ M1 đẩy (code đã chặn máy phụ). **Máy bạn đừng bao giờ tự đẩy Cloudflare.**
- (c) Tab Cụm máy: M1 gọi `/api/may` (cổng 8686) của từng máy có trong `data/cum.json`, qua Tailscale. Dữ liệu trả về: `{ma_may, ten, vai_tro, phien_ban_code, chi_so: dòng cuối data/cong_ty/chi_so.jsonl, luc}`. Lần đẩy kế tiếp của M1 sẽ có luôn dòng M2. Vì vậy **không cần file `may/M2.json`** và không cần GitHub cho số liệu.

**Việc máy bạn làm (theo thứ tự, mỗi bước báo người dùng):**
1. **Dọn cơ chế riêng trước khi lấy code M1.** Sau khi đồng bộ, `buoi_sang.py` của M1 không gọi `xu_ly_hang_ngay.py` nữa.
   - Xem `data/xu_ly_ngay/trang_thai.json`: nick nào đang `dang_nghi` thì bật lại lịch khi hết hạn, hoặc bật ngay nếu người dùng đồng ý. Nếu không, các nick đó sẽ TẮT mãi.
   - Ghi lại danh sách task Windows và task Claude riêng của bạn để người dùng biết cái nào sẽ bị thay.
2. **Tailscale:** cài và đăng nhập CÙNG tài khoản với M1. Lấy địa chỉ 100.x của M1 từ người dùng. Thử mở `http://<100.x M1>:8686/api/cum`.
3. **Vào cụm:** làm theo `tai_lieu/cum/BAT_DAU_O_DAY.md` mục 2–5:
   - `py -X utf8 scripts/vao_cum.py --ma M2 --ten "Máy 2" --chinh <100.x M1>:8686`, chạy THỬ trước, rồi thêm `--that`.
   - Sau đó `py -X utf8 scripts/cum.py dong-bo --that` để lấy code mới nhất của M1 (bản cũ của bạn được giữ ở `data/sao_luu_code/`).
   - Rồi `py -X utf8 scripts/vao_cum.py --tac-vu --that` để tạo lại task Windows theo code mới.
4. **Giữ nguyên phần riêng máy bạn:**
   - nick, acc Nord, `data/` và `data/cau_hinh.json`;
   - tiền tố tên profile phải khác M1 (ví dụ `M2US`);
   - mỗi acc Nord và mỗi file nick chỉ ở 1 máy.
5. **Từ đó máy bạn KHÔNG sửa code nữa.** 6:00 mỗi ngày code tự lấy từ M1. Gặp lỗi code thì ghi vào `tasks/todo.md` và báo người dùng, M1 sẽ sửa.
6. **Kiểm:**
   - Máy bạn: `py -X utf8 scripts/cum.py` phải thấy M1 SỐNG.
   - M1: tab 🖥 Cụm máy phải có dòng M2.
   - Lần đẩy Cloudflare kế tiếp của M1 cũng phải có dòng M2.

Không gửi mật khẩu hay cookie qua GitHub, Cloudflare hay tin nhắn.

---
