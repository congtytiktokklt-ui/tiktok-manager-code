# 05 — Bảng xử lý sự cố

Nguồn để chẩn đoán: báo cáo `tinh_hinh_dang_bai.py`, log app `%APPDATA%\tiktokmanager\logs\app.log` (giờ UTC), log tool trong `nhat_ky/`.

| # | Thấy gì | Nghĩa là | Làm gì |
|---|---|---|---|
| 1 | Khoảng lặng > 45 phút, log app im lặng | Máy tắt / mất điện / app tắt | Kiểm app còn chạy. Slot đã lỡ không đăng bù được — chấp nhận |
| 2 | Log app lặp "Bỏ qua tick — lượt trước còn đang chạy" | Lịch kẹt (hay do bấm backup tay) | Hỏi người dùng rồi khởi động lại app |
| 3 | Script báo "Không nối được Tiktok Manager" | App tắt / đang tự cập nhật | `canh_app.py` tự mở lại app mỗi giờ (đã được cho phép); cần ngay thì mở app. Xem `mcp-endpoint.json` có mới không |
| 4 | `407` / `Proxy die: stream has been aborted` | Tài khoản Nord tạm đầy phiên | Dừng mở profile 15 phút. Chỉ acc Nord đó nghỉ |
| 5 | `407` ở mọi server của 1 acc Nord > 1 giờ | Gói Nord hết hạn / đổi mật khẩu | Người dùng xem trang tài khoản Nord. Chuyển profile sang acc còn sống (bản mẫu `chia_lai_acc.py`). **Không** bấm "Chia lại" trong app |
| 6 | Profile báo "CHƯA mở" ngay sau khi vừa mở | Giấy phép antidetect / proxy của profile hỏng | `scripts/doi_server_chan_ip.py --id=<id>` xem kế hoạch → thêm `--that` (đổi server cùng thành phố) → gọi `proxy_refresh` |
| 7 | "Login expired" | Hết phiên | Đăng nhập lại (file 01) |
| 8 | "Không thể tải video" lẻ tẻ | YouTube / proxy YouTube chập chờn | Để yên, app thử video kế |
| 9 | "Không thể tải video" hàng loạt (hàng trăm/ngày) | Proxy YouTube chết, cookie YouTube hết đăng nhập, hoặc YouTube chặn IP ("not a bot") | Kiểm trang Proxy YouTube trong app (thử từng proxy: `curl -x http://user:pass@ip:port -m 15 https://www.youtube.com/generate_204` → 204 là sống). Cookie hết hạn → người dùng xuất lại cookie YouTube bằng **cửa sổ ẩn danh** với 1 acc YouTube phụ riêng. Không chép bản sao lưu cookie cũ đè lên |
| 10 | 1 profile lỗi tải video nhiều lần liền | Kênh nguồn riêng tư / bị xoá | `scripts/kiem_rieng_tu.py` → thay kênh (file 02), dọn video chết khỏi hàng chờ (`schedule_videos`) |
| 11 | "Community Guideline violations, temporarily prevented from posting" (code 21) | Bị cấm đăng tạm | Đưa vào `cho_duyet` (đề xuất tắt lịch), soi Studio xem video nào bị gõ; KHÔNG tự tắt, KHÔNG tự xoá (file 03). Bật lại chỉ khi người dùng kiểm tay thấy hết phạt |
| 12 | "temporarily suspended" / "Your account was banned" | Acc bị khoá / ban | Đưa vào `cho_duyet` (đề xuất tắt lịch + chuyển folder "tắt lịch"), người dùng gật mới tắt (`schedule_save enabled=false`, giữ cấu hình). Không đăng nhập để lách |
| 13 | Video "Only me + Content under review" (status 141) | TikTok giữ video | GIỮ nguyên "Only me", không xoá (người dùng chốt 03/12; chỉ xoá khi có lệnh rõ, file 03). Nhiều video cùng chủ đề → đề xuất đổi kênh |
| 13b | Hai máy cùng chết một giờ, không có dòng lỗi | Mất điện (từng 15, 19, 20/12) | So giờ Kernel-Power 41 của hai máy trước khi tìm lỗi code. Máy mới: đặt nguồn không tự ngủ |
| 14 | Trang TikTok của nick trả mã 10221 | TikTok không trả trang | Ghi nhận; kiểm @ trong app có phải @ cũ không. Không kết luận "bị ban" |
| 15 | Microsoft "too many times" / 429 | Chặn theo IP | `doi_server_chan_ip.py --id=<id> --that` rồi chạy lại đăng nhập |
| 16 | "Password sign-in isn't available" | Chặn theo acc | Chờ 1–2 ngày, chạy lại 1 lần. Không đổi server |
| 17 | "Maximum number of attempts reached" | Acc TikTok khoá tạm | Nghỉ 1–2 giờ, `--phase 2` |
| 18 | "Something went wrong" khi lưu hồ sơ | TikTok chặn sửa hồ sơ acc đó | Để yên vài ngày, thử lại mẫu 15–20 acc |
| 19 | TikTok đòi mã 2FA về email lạ | Acc có thể bị người khác động | DỪNG, báo người dùng |
| 20 | Outlook đứng mãi ở màn logo | Proxy chậm / không tới máy chủ Microsoft | Đổi server rồi chạy lại |
| 20b | Outlook bật hộp "We and our ... partners process data" che hộp thư, không lấy được mã | Hộp đồng ý cookie của Outlook, tải lại không mất | Tool đã tự bấm **Accept all** (từ bản vá 26/11). Nếu vẫn kẹt, bấm tay Accept all một lần cho profile đó |
| 21 | Server Nord ra IP ngoài Mỹ | Server không ở Mỹ | Đổi sang server Mỹ |
| 22 | Nghi hàng chờ Shorts lẫn video dài | Nạp kênh lọt tab /videos | App ghi nhãn `video_type='video'` cho cả Shorts, đừng đếm nhãn. Xem độ dài thật vài video; lọt thật thì `schedule_videos` `clear` rồi nạp lại (dấu "đã đăng" mất theo → so `post_history`) |
| 23 | Upload timeout / ENOTFOUND rải rác buổi tối | Nord/DNS trục trặc tạm | Bỏ qua nếu lẻ tẻ |
| 24 | `doc_bio.py` dừng sau 3 lỗi liền | TikTok chặn tạm profile đọc | Đợi 15 phút, chạy lại đúng lệnh (tự đọc tiếp) |
| 25 | `soi_studio.py` / `xoa_video_an.py` báo "DỪNG …" | Chốt an toàn | Để nguyên, báo người dùng. Không bấm tay trong Studio để lách |

## Khi app tự cập nhật
- Kiểm các script còn nối được (`scripts/mcp.py list browser`), tên tool không đổi.
- Kiểm `%APPDATA%\tiktokmanager\bin\yt-dlp.conf` còn các dòng đã thêm (nếu có), dòng đầu `# coding: utf-8`.

## Nguyên tắc chung khi sửa lỗi
1. Tìm nguyên nhân gốc trước (đọc log, xem ảnh lỗi), không thử bừa.
2. Thử trên 1 profile trước, đúng rồi mới làm cả nhóm.
3. Lỗi lặp lại ở nhiều profile cùng acc Nord / cùng giờ → nghĩ tới proxy trước, không phải acc.
4. Sửa xong ghi 1 dòng `tasks/lessons.md`: thấy gì → nguyên nhân → cách xử lý → ngày. Các bẫy cũ: `07_bai_hoc.md`.

## Lỗi "Không thể tải video — tải trực tiếp, dlsrv lẫn yt-dlp đều thất bại" dồn cục (03/12)
- Hay gặp nhất: app ghi proxy YouTube là "chết" (config `ytextract_proxy_dead`) rồi KHÔNG tự thử lại → mọi lượt tải chạy bằng IP máy → YouTube chặn "not a bot". 03/12: 39/42 bị ghi chết nhưng thử thì vẫn sống. Cách gỡ (người dùng chỉ, 27/12, đã đưa vào `hoi_sinh_proxy_yt.py`): bấm "Kiểm tra"; còn sót thì chép danh sách → bấm "Bỏ N proxy chết" → dán lại → "Kiểm tra". Tự cắt chữ trong ô rồi dán lại mà không bấm nút đó thì dấu chết vẫn còn.
- MÁY TỰ LÀM (22/12): task `cuu proxy ytb` canh 5 phút/lần nhưng chỉ bấm khi có chuỗi lỗi tải hoặc đã qua 2 giờ, trần 12 lần/ngày (người dùng chốt 22–23/12, đừng tự tăng), cả 2 máy → `scripts/canh_dang.py --that` gọi `hoi_sinh_proxy_yt.py`: ≥10% bị ghi chết thì bấm nút "Kiểm tra" trang Proxy YouTube, còn thì bấm lại (tối đa 3 lần). Đo 22/12: xoá dòng rồi dán lại KHÔNG có tác dụng (20 → 20), chỉ "Kiểm tra" gỡ được (20 → 0, ~6 giây) → đừng sửa ô danh sách. Bấm tay: nút trên web hoặc trang Proxy YouTube. Không chạy được qua SSH (chạy `Start-ScheduledTask`).
- Proxy "đang nghỉ" (YouTube chặn "not a bot") thì "Kiểm tra" KHÔNG gỡ được, phải chờ ≥30 phút. Nhiều proxy nghỉ mà ít proxy chết = YouTube đang chặn, không phải proxy hỏng. Đo bằng `do_proxy_yt_that.py` trước khi khuyên mua / gỡ; gỡ proxy phải hỏi.
- **26/12, gốc của phần lớn lỗi đăng**: 601/614 lỗi 24 giờ ở M1 là không tải được video YouTube (bị chặn robot + dlsrv hết lượt ngày). Nick có video sẵn trên máy lỗi 1/710, nick tải từ YouTube lỗi 608/1.473 → bấm "Kiểm tra" thêm không chữa được. Không tìm cách vượt kiểm tra robot. Đang chờ người dùng ở thẻ `tu_xu_ly_dang_bai_proxy_youtube`.
- `canh_app.py` (mỗi giờ): proxy vẫn chết sau khi bấm, hoặc ≥5 lỗi tải/60' → ghi cảnh báo lên web.
- Lỗi "Service ký web không kết nối được (sign.ngon.dev)" = máy chủ tác giả app sập, không sửa phía mình; video quay về hàng chờ.
