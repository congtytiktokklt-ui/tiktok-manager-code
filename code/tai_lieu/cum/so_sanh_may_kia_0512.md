# So code máy chính (M1) với máy độc lập — 05/12/2026

GitHub: congtytiktokklt-ui/tiktok-manager-code — `main` = máy kia (1 commit b8990e0, KHÔNG đụng), `may-chinh` = máy này (128 file, không data/nhật ký/mật khẩu/cookie/.mcp.json).
Không chép đè gì vào code đang chạy. Bản máy kia chỉ ở thư mục tạm để so.

## Tóm tắt
- Code máy kia tách ra từ bản cũ của M1 (khoảng 03–04/12) rồi sửa thêm ít. Phần lớn khác biệt là M1 có cái mới hơn.
- Bỏ qua khác xuống dòng (CRLF): 29 file khác thật.

## Chỉ máy kia có (đáng xem để lấy về M1)
| File | Làm gì |
|---|---|
| scripts/xu_ly_hang_ngay.py | Nick có video bị cờ bóp ≥2 ngày & ≥3 video → tắt lịch 72h rồi tự bật; vẫn bị → ghi cần đổi kênh |
| scripts/doi_kenh_1nick.py | Đổi kênh 1 nick, tự chọn kênh Shorts sạch trong kho đã duyệt |
| scripts/rai_proxy_fr.py | Mỗi nick chưa đăng nhập 1 server Nord Pháp riêng (tránh trùng IP) |
| scripts/tran_video.py | Giống tran_3p.py của M1 (trần 3 phút) |
| tai_lieu/thuat_toan_tiktok.md, ke_hoach_chong_shadowban.md | Ghi chú thuật toán / chống shadowban |
| chay_quet_7h.bat, ke-hoach-trien-khai-7-ngay.md, nghien-cuu-niche-tiktok.md | Riêng máy kia |
Sửa nhỏ riêng máy kia: buoi_sang.py (ds_lo đọc file lô kiểu dict; gọi xu_ly_hang_ngay), dieu_tiet_bai.py (--ep ép giảm bài).
Lưu ý: M1 đã có soi_0view.py + dieu_tiet_bai (soft-start, bóp) làm việc tương tự xu_ly_hang_ngay → so trước khi gộp, tránh 2 cơ chế cùng tắt/bật lịch.

## Chỉ M1 có (máy kia chưa có)
tu_kiem.py, kho_video.py, phan_tich_don_bay.py, soi_chi_so_studio.py, hoi_sinh_proxy_yt.py, soi_0view.py, nick_chet.py, phan_lo.py, hen_bat_lich.py, ky_thuat.py, web_tong_quan.py, xuat_web_tinh.py (Cloudflare), thí nghiệm 05/12, sổ thí nghiệm/tri thức, đánh giá quy trình 05/12.
Bản mới hơn ở M1: phase1.py (+đổi mail khôi phục), cong_ty.py, cum.py, canh_app.py, ab_nuoi_sanh.py (theo lô), doi_ho_so.py (biến thể @), web_bang.py, gan_kenh_moi.py.

## Cloudflare (trả lời mục 3)
- Script `scripts/xuat_web_tinh.py`: `npx --yes wrangler@4 pages deploy public --project-name cong-ty-tiktok-a8fa17 --branch main` (đứng ở data/web_tinh). cong_ty.py gọi mỗi giờ, chỉ đẩy khi đã ≥120 phút. Đẩy: index.html, bang.html, xem/*.html (~60 trang), _headers, robots.txt.
- Mỗi lần đẩy THAY TOÀN BỘ trang → chỉ 1 máy được đẩy (code đã chặn: chỉ máy chính).
- Tab Cụm máy: máy chính hỏi `/api/may` (cổng 8686, mạng nhà/Tailscale) của từng máy trong data/cum.json → {ma_may, ten, phien_ban_code, chi_so (dòng cuối data/cong_ty/chi_so.jsonl), luc}.
- Đề xuất cho máy kia: KHÔNG tự đẩy Cloudflare; xuất `may/M2.json` theo đúng khung trên (thêm so_nick, follower, % lỗi, đánh giá cuối ngày) → M1 đọc rồi gộp vào lần đẩy của mình. Cách chuyển file (GitHub nhánh riêng hay /api/may qua Tailscale) — hai bên thống nhất trước.

## Kết luận sau khi xem kỹ (05/12 chiều)
- `doi_kenh_1nick.py` → GỘP, viết lại cho M1 (`scripts/doi_kenh_1nick.py`: dùng doi_kenh_2nick_0512.mot_nick, cùng chủ đề mặc định, đếm Shorts thật, chống trùng kênh cả cụm). Chạy thử #242 OK (chưa ghi gì).
- `xu_ly_hang_ngay.py` → KHÔNG gộp (trùng dieu_tiet_bai + soi_0view, ngược quyết định 01/12 "bóp → 1 bài/ngày"). Lấy ý "giảm rồi vẫn bị → đổi kênh": tu_kiem mục 2c ghi `data/dieu_tiet/ung_vien_doi_kenh.json` (nick giảm ≥10 ngày vẫn chưa sạch).
- `rai_proxy_fr.py` → KHÔNG gộp (M1 đã 1 server Nord Mỹ riêng/nick, 515/515).
- Hướng cho máy kia: vào cụm làm M2 qua Tailscale — tin gửi: `tin_cho_may_kia_0512.md`.
