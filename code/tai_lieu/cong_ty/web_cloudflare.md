# Web bảng điều khiển trên Cloudflare (xem từ bất cứ đâu)

> (26/12) CÁCH CŨ, ĐÃ TẮT từ 12/12 (`data/cloudflare.json` `bat: false`). Web chính là https://congty.kienhieu.id.vn qua đường hầm `scripts/duong_ham.py`, vào bằng xin–duyệt thiết bị. Đừng đưa link pages.dev cho người dùng. Phần dưới chỉ để dựng lại dự phòng.

**Đưa link cho người dùng (08/12):** `py -X utf8 scripts/link_web.py [tệp.md ...]` in link chung, link máy này và link THẲNG tới từng báo cáo (`.../may/<mã>/xem/<tệp>`). `--day` = máy đang đẩy web đẩy ngay (không tốn thêm lượt: lần tự đẩy sau tính lại từ lần này). Nhân viên AI (tac_vu_ai/) dùng lệnh này, không còn ghi localhost. Sau này gắn tên miền riêng: chỉ sửa dòng `WEB_CHUNG` trong scripts/link_web.py (code chung, sang mọi máy) → mọi link tự đổi.

**Link: https://cong-ty-tiktok-a8fa17.pages.dev** — 04/12 người dùng chọn KHÔNG mật khẩu (`"mat_khau": false`): ai có link đều xem được, đừng đăng link công khai. Tự cập nhật 2 tiếng/lần. Trong PowerShell gõ `npx.cmd` thay cho `npx` (máy chặn npx.ps1).

Web http://localhost:8686 chỉ xem được trong mạng nhà / Tailscale. Bản Cloudflare là **bản chụp** của chính web đó, đẩy lên Cloudflare Pages (miễn phí) mỗi 2 tiếng, mở bằng điện thoại ở đâu cũng được: `https://<tên dự án>.pages.dev`.

**Từ 06/12: WEB CHUNG CHO MỌI MÁY.** Trang đầu = **Cả cụm** (số từng máy + cộng cả cụm, việc cần bạn quyết / báo cáo hôm nay / bài học mới của MỌI máy). Bấm 🖥 M1, 🖥 M2… để xem đủ bảng từng máy (`may/<mã>/`). Mỗi máy tự vẽ trang của mình (`/api/web-tinh` trên web 8686 của máy đó); máy phụ trách `day_web` gom lại và đẩy. Ai đẩy: máy đầu tiên đang bật **đã cài Cloudflare** (theo M1, M2…); máy đó tắt → máy sau (nếu đã `npx wrangler login` + có `data/cloudflare.json`) tự đẩy thay. Máy đang tắt → web hiện bản nhớ lần cuối, ghi "số lúc …". Web 8686 của máy nào cũng có trang gộp: `http://<máy>:8686/ca-cum`.

**An toàn**
- Đang chạy KHÔNG mật khẩu (người dùng chọn). Muốn bật lại: `"mat_khau": true` trong `data/cloudflare.json` + bước 4 dưới — khi đó thiếu mật khẩu thì web báo "đang khoá" (503) và script không đẩy.
- Có dặn Google không đưa lên tìm kiếm (noindex).
- Chỉ có những trang web 8686 đang hiện (email đã che, mật khẩu/token đã che). Không có file lô acc, file đã bán, API cụm. Trang của máy khác gom về chỉ nhận tệp .html/.json, không cho ghi ra ngoài thư mục web.
- Chỉ xem, không bấm được gì làm thay đổi app.

**Cài lần đầu (làm 1 lần, ở máy nào cũng được; cài thêm ở máy khác để có máy đẩy thay)**
1. Tạo tài khoản miễn phí ở https://dash.cloudflare.com/sign-up (bạn tự làm).
2. Mở PowerShell ở thư mục dự án, gõ `npx wrangler login` → trình duyệt mở → bấm **Allow**.
3. `py -X utf8 scripts/xuat_web_tinh.py --tao-du-an` (tạo dự án tên trong `data/cloudflare.json`, mặc định `cong-ty-tiktok-m1`; tên bị trùng thì đổi trong file đó).
4. `npx wrangler pages secret put MAT_KHAU --project-name cong-ty-tiktok-m1` → gõ mật khẩu bạn muốn dùng để xem web.
5. `py -X utf8 scripts/xuat_web_tinh.py --that` → in ra link. Mở thử trên điện thoại (tên đăng nhập gõ gì cũng được, mật khẩu là mật khẩu bước 4).
6. Muốn tự cập nhật: sửa `data/cloudflare.json` thành `"bat": true`. Thư ký mỗi giờ (`cong_ty.py`) sẽ tự đẩy, cách nhau 2 tiếng (`phut_giua_2_lan`).

**Hằng ngày**
- Đẩy ngay bằng tay: `py -X utf8 scripts/xuat_web_tinh.py --that`.
- Xem thử không đẩy: `py -X utf8 scripts/xuat_web_tinh.py` → mở `data/web_tinh/public/index.html`.
- Nhật ký lần đẩy tự động: `data/cong_ty/log_cloudflare.txt`.
- Đổi mật khẩu: chạy lại bước 4 rồi đẩy lại.
- Tắt: `"bat": false` trong `data/cloudflare.json`. Gỡ hẳn: xoá dự án trong trang Cloudflare → Workers & Pages.

**Giới hạn**: Cloudflare miễn phí cho đẩy 500 lần/tháng → 2 tiếng/lần ≈ 360 lần. Số liệu trên Cloudflare có thể chậm tối đa ~2 tiếng so với web 8686.
