# 07 — Bài học đã chắt lọc (tới 26/12/2026)

Rút từ sổ `tasks/lessons*.md` của M1 và M2. Mỗi dòng là một lần đã hỏng thật. Đọc đúng nhóm việc sắp làm. Chi tiết từng vụ: `tasks/cu/lessons_truoc_2612.md`.

## A. Kết luận bằng số
- Cảnh báo chỉ là tín hiệu. Tìm hậu quả thật (bài có lên không, log app) trước khi gọi là "báo giả" hoặc "hỏng".
- Đếm theo NICK với dòng đọc được mới nhất, không đếm dòng thô (06/12: "147 nick lỗi" toàn dòng cũ đã đo lại xong).
- Thiếu trường = CHƯA RÕ. Đổi hoặc thêm nguồn số thì soát mọi nơi dùng trường bị thiếu (22/12: None bị hiểu là "không bị bóp", suýt tăng bài cho nick 0 view).
- Nick đang có follow mà đọc ra 0 = nghi đọc sai: xem 3 lần quét gần nhất + `nick_bao_ve.json` trước khi đụng (24/12, #24 có 574 follow bị tắt lịch oan).
- `check_post` trả toàn 0 view và 0 like cho nick từng có view = lỗi đọc (`do_luot_xem.doc_sai`).
- So hai nhóm chênh nhiều lần vẫn có thể do CÁCH CHỌN nhóm. So trước/sau trên cùng nick, cùng ngày bắt đầu, tách máy (23/12).
- Đừng suy từ view YouTube sang TikTok, đừng loại cả chủ đề vì 1 nick (22/12).
- Kết quả 0 cho nhiều thứ liền nhau = nghi bước ĐỌC/TÌM hỏng, không phải thứ đó kém (11/12 YouTube đổi giao diện; 22/12 hết lượt API).
- Lỗi mới xuất hiện → xem MÌNH vừa đổi gì trước khi đổ cho bên ngoài (21/12: đo view hỏng do mình tăng lên 4 luồng).
- Ước sức máy, mức tốn: đo ngay TRƯỚC và SAU một việc thật, đừng suy từ một lần đọc (01/12 trần nick; 25/12 hạn mức Gemini).
- Hai máy cùng chết một giờ, không có dòng lỗi = mất điện (so Kernel-Power 41 của hai máy).

## B. Đăng nhập, mail, tệp nick của shop
- Đăng nhập đủ = DB có `uniqueId` + `cookie` + `sec_uid`, cả ba khác rỗng. Không tin chữ "Xong / Đã lưu cookie" trong log.
- Cả lô lỗi giống nhau → mở TỆP GỐC của shop đếm từng cột trước (19/12: 389 nick 0 vào được vì tool chỉ đọc mail khôi phục khi đúng 7 cột). Không bao giờ ghi lại tệp nick mà bỏ cột.
- "Chưa có thư mã": so đuôi mail Microsoft hiện (che ***) với hộp tool đang đọc; đọc dòng "Thư mới nhưng chưa khớp mẫu" trong log (thư có thể bằng tiếng Trung).
- Đuôi fviainboxes.com, fviadropinbox.com, fviamail.work, dropinboxes.com cùng một nhà, đọc chung ở fviainboxes.com. Kiểm mail sống bằng MX, không bằng trang web.
- Acc có sẵn mail khôi phục của shop: chỉ đăng nhập Outlook, không vào trang thêm mail (sẽ bung "Verify your email", không bỏ qua được).
- "Kẹt ở bước dien_mail" / "Login expired" lặp lại → mở ảnh `loi-profile-<id>.jpg`: có thể là "Your account was banned" → dừng, không thử lại.
- Thử đi thử lại 1 acc → Microsoft khoá mật khẩu 1–2 ngày. Thử trên nick mới.
- Bơm cookie phải có `expires`, domain `tiktok.com` không dấu chấm đầu, rồi mở lại đọc `sessionid` để so.
- Trang Microsoft kiểu mới: bấm đúng `[role=button], button, a[href]`, bắn đủ chuỗi sự kiện chuột.
- Đăng nhập lô bằng tay: xem `data/nick_moi/trang_thai.json` có đang giữ profile đó không; profile tạo tay phải có trong `kho_dang_ky.json`.
- Hỏng hàng loạt "Proxy die … iphey" = server Nord hỏng, không phải acc.

## C. Đổi hồ sơ
- "Đã bấm Save nhưng TikTok chưa nhận" phần lớn là BÁO OAN: API trễ vài phút, trang công khai trễ hàng giờ. Hỏi lại `check_user` cuối lượt rồi mới kết luận.
- Quét ra 10221 hoặc "chưa đăng nhập" mà app vẫn đăng được → @ đã đổi hoặc lỗi tạm; kiểm `check_user`, thử lại sau 1–2 ngày.
- TikTok chặn trang kiểm @ (`kiem_at_trong`) không có nghĩa chặn sửa hồ sơ → bỏ bước kiểm, chạy thẳng `doi_hang_loat`.
- Tên/@ KHÔNG chứa tên người hay tên kênh nguồn (09/12: #13 bị ban vì mạo danh).
- Đặt tên/bio theo video ĐANG CHỜ (`channel_videos` pending), không theo bài đã đăng hay nhãn cũ.
- DB lưu tên hiển thị ở khoá `nickName` (N hoa).

## D. Kênh nguồn và hàng chờ
- Trước khi gán: đọc `youtube_url` của MỌI lịch trong app + `kenh_youtube.json`, so sau khi `unquote(...).lower()` cả hai vế. Kiểm lại ngay trước lúc ghi.
- Đổi kênh: tìm và THỬ TẢI kênh mới trước, xong mới xoá hàng chờ cũ (22/12: 11 nick đang tốt bị tắt lịch oan). Xoá xong đọc lại phải = 0; nạp xong lấy ≥10 video kiểm đúng chủ kênh.
- `schedule_videos clear` xoá luôn dấu "đã đăng" → nạp lại kênh cũ sẽ đăng trùng; so với `post_history`.
- Nạp bằng `both` lật `contentType` của lịch → lưu lại `short` khi bật. App ghi nhãn `video_type='video'` cho cả Shorts, đừng đếm nhãn.
- "Hết video chờ trong app" ≠ kênh hết video. Đọc YouTube thật: `kenh_con_video.py <pid>`; không đọc được = chưa biết, giữ kênh.
- 1 nick lỗi tải nhiều ngày: thử `yt-dlp -s <link>`; thường là chủ kênh đã xoá video.
- Nhãn chủ đề trong kho lấy theo từ khoá tìm, sai ~30%. Kiểm bằng tiêu đề thật (`chu_de_lon.py`); regex chỉ để khoanh vùng, kết luận phải đọc tay. Đổi kênh thì sửa cả `chu_de`.
- Kho báo hết kênh: đếm rơi ở từng bộ lọc của `kho_kenh.kho()` trước (thường nghẽn ở soát tích xanh), rồi mới đi tìm thêm.
- Từ 10–11/12 app nạp Shorts với view = 0 → lịch "popular" thực ra đăng video mới nhất trước.
- Bài đăng từ tệp có `post_history.video_id` rỗng → đếm bằng `channel_videos` source='local'.

## E. Proxy
- YouTube: sổ của app ghi "chết" thường sai. Thử thật bằng `do_proxy_yt_that.py`, xem nhật ký app bằng `ti_le_proxy_yt.py` trước khi khuyên mua/bỏ. Đếm chết SAU khi "Kiểm tra" chạy xong.
- Nord: thử từng cái, có đối chứng. Dò hàng loạt làm Nord chặn cả acc ~15 phút rồi kết luận sai "server nào cũng 407".
- Đổi proxy xong gọi `proxy_refresh` TỪNG nick cách ≥5 giây (vân tay còn theo proxy cũ).

## F. Viết và sửa script
- Bước kiểm có thể hỏng vì lý do bên ngoài thì đặt TRƯỚC bước ghi; hỏng = giữ nguyên trạng thái cũ. Thiếu dữ liệu = dừng.
- Sửa script của luật tự động = áp cho cả máy ở lượt kế. Chưa được gật thì để bản sửa trong `data/sao_luu/`.
- Mỗi luật tự động phải ĐẾM số việc làm được so với số đủ điều kiện (19/12: hai luật "đã duyệt" gần như không chạy 10 ngày). Có điều kiện chờ thì phải báo khi bị bỏ qua ≥2 ngày.
- Bước phụ hỏng không được chặn bước chính quá 1 lần.
- Script chỉnh lịch: so SỐ khung giờ trước/sau khi lưu (24/12: 222 lượt bị cắt từ 3 khung còn 2).
- Cùng một API trả kiểu khác nhau giữa hai máy (`browser_running`: số hoặc dict; `lo_*.json` có phần tử lạ) → kiểm `isinstance`, chạy thử trên CẢ HAI máy.
- Tệp theo ngày: glob `<tiền tố>_[0-9]*`; quét lẻ ghi vào thư mục riêng, không cùng mẫu tên với quét chính.
- Đọc nối đuôi chỉ dùng cho tệp chỉ viết thêm. Kiểm bộ đệm bằng NỘI DUNG, không bằng số lượng (23/12: số sai cả tuần mà test vẫn xanh).
- Chỉ tìm dấu hiệu lỗi ("407") khi kết quả KHÔNG thành công; chữ số đó có thể là số view.
- Thay thứ gì trong app: thử đúng nguyên lệnh app sẽ chạy, bật xong đọc tỉ lệ hỏng thật (25/12, card đồ hoạ).
- App tự cập nhật giữa ngày → script dài phải chạy lại được, bỏ phần đã xong. App lên bản mới thì thử lại những điều "app không làm được".

## G. Hai máy, SSH, Windows
- Tệp vừa sửa có thể bị kho chung ghi đè quanh phút :00/:30 (M1), :15/:45 (M2) → đọc lại trước khi tin.
- Trong lệnh gửi qua PowerShell, `@tên` phải nằm trong nháy đơn (`'@tên'`), nếu không sẽ mất chữ. Việc nhiều bước ở máy kia: viết script rồi chạy tệp.
- `may_kia.py` hết giờ chỉ cắt SSH, lệnh bên kia VẪN CHẠY → xem log/tiến trình, đừng chạy lại. Tiến trình nền mở qua SSH chết theo phiên → dùng task Windows.
- `kho_chung.py` chạy qua SSH lỗi đăng nhập GitHub → `Start-ScheduledTask` việc "kho chung" ở máy đó.
- Dò tiến trình bằng `-match '<tên>'` tự khớp chính nó → lọc thêm `Name -like 'py*'`. `timeout` của Git Bash để lại python con.
- JSON gộp hai máy: danh sách trong dict có thể là một BẢN GHI → khai vào `GOP_NGUYEN_KHOA`.
- Sửa tính năng chung: kiểm ở TỪNG máy rồi mới báo xong (khoá API, task, cảnh báo cũ).
- Nhiều việc AI cùng ngừng mà task Windows vẫn chạy → kiểm hạn mức tuần của Claude trước.
- Tắt/gộp một việc tự chạy thì sửa mọi nơi kiểm tên việc đó, không thì báo thiếu sai.

## H. Web
- Sửa xong chạy `thu_web.py` (mọi trang, mọi nút, khổ điện thoại, có bộ nhớ tạm), rồi xem ở link Cloudflare. Đo bằng dữ liệu thật và lúc máy bận.
- Nút mời người dùng bấm: điều kiện từ chối phải kiểm TRƯỚC khi hiện nút.
- "Gọn" không phải là cất bớt. Thứ người dùng hay hỏi (lỗi đăng, nick mới, nick lên/đứng, video nổ, thí nghiệm) phải thấy ngay. Mỗi số chỉ hiện một chỗ.
- Tính nặng ngay trong tiến trình web làm mọi trang chờ → lưu sẵn kết quả. `pythonw` không có stdout.
- Ô nhập đặt NGOÀI vùng tự vẽ lại. Chữ cho người dùng là tiếng Việt, thử trên câu thật.
- 502 không có nghĩa là chưa lưu → xem giờ sửa tệp. "Đã đăng ký thông báo" ≠ nhận được: phải gửi thử 1/1.

## I. Làm việc với người dùng
- Báo "XONG x/y, còn z"; lô thử ≠ xong. Đèn xanh, mã thoát 0 ≠ làm được → đọc nhật ký và kết quả thật.
- Đề xuất lập buổi sáng có thể hỏng buổi chiều → đọc lại DB trước khi làm; bỏ nick đã tắt/bán.
- Từ họ dùng như tên riêng → tìm trong code/sổ cả hai máy trước khi tự dựng. Họ dán link → mở link thật, không đoán theo tên.
- Nick tắt lịch: tách rõ chờ hẹn / ngừng theo lệnh / chết thật.
- Đừng đề xuất bỏ nick khi chưa thử đổi chủ đề. Không tự đăng thay app.
- Họ cũng xem ô ghi chú trong app: làm gì với nick thì ghi chú phải theo (`ghi_chu_tu_dong.py`).
- Cờ "đạt" của AI khác (Gemini) không đáng tin một mình; so với bằng chứng và số của mình.
