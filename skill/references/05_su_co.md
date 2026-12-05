# 05 — Bảng xử lý sự cố

Nguồn để chẩn đoán: báo cáo `tinh_hinh_dang_bai.py`, log app `%APPDATA%\tiktokmanager\logs\app.log` (giờ UTC), log tool trong `nhat_ky/`.

| # | Thấy gì | Nghĩa là | Làm gì |
|---|---|---|---|
| 1 | Khoảng lặng > 45 phút, log app im lặng | Máy tắt / mất điện / app tắt | Kiểm app còn chạy. Slot đã lỡ không đăng bù được — chấp nhận |
| 2 | Log app lặp "Bỏ qua tick — lượt trước còn đang chạy" | Lịch kẹt (hay do bấm backup tay) | Hỏi người dùng rồi khởi động lại app |
| 3 | Script báo "Không nối được Tiktok Manager" | App tắt / đang tự cập nhật | Mở lại app (hỏi trước). Xem `mcp-endpoint.json` có mới không |
| 4 | `407` / `Proxy die: stream has been aborted` | Tài khoản Nord tạm đầy phiên | Dừng mở profile 15 phút. Chỉ acc Nord đó nghỉ |
| 5 | `407` ở mọi server của 1 acc Nord > 1 giờ | Gói Nord hết hạn / đổi mật khẩu | Người dùng xem trang tài khoản Nord. Chuyển profile sang acc còn sống (bản mẫu `chia_lai_acc.py`). **Không** bấm "Chia lại" trong app |
| 6 | Profile báo "CHƯA mở" ngay sau khi vừa mở | Giấy phép antidetect / proxy của profile hỏng | `scripts/doi_server_chan_ip.py --id=<id>` xem kế hoạch → thêm `--that` (đổi server cùng thành phố) → gọi `proxy_refresh` |
| 7 | "Login expired" | Hết phiên | Đăng nhập lại (file 01) |
| 8 | "Không thể tải video" lẻ tẻ | YouTube / proxy YouTube chập chờn | Để yên, app thử video kế |
| 9 | "Không thể tải video" hàng loạt (hàng trăm/ngày) | Proxy YouTube chết, cookie YouTube hết đăng nhập, hoặc YouTube chặn IP ("not a bot") | Kiểm trang Proxy YouTube trong app (thử từng proxy: `curl -x http://user:pass@ip:port -m 15 https://www.youtube.com/generate_204` → 204 là sống). Cookie hết hạn → người dùng xuất lại cookie YouTube bằng **cửa sổ ẩn danh** với 1 acc YouTube phụ riêng. Không chép bản sao lưu cookie cũ đè lên |
| 10 | 1 profile lỗi tải video nhiều lần liền | Kênh nguồn riêng tư / bị xoá | `scripts/kiem_rieng_tu.py` → thay kênh (file 02), dọn video chết khỏi hàng chờ (`schedule_videos`) |
| 11 | "Community Guideline violations, temporarily prevented from posting" (code 21) | Bị cấm đăng tạm | Tắt lịch, soi + xoá video vi phạm (file 03), báo người dùng. Bật lại chỉ khi người dùng kiểm tay thấy hết phạt |
| 12 | "temporarily suspended" / "Your account was banned" | Acc bị khoá / ban | Tắt lịch ngay (`schedule_save enabled=false`, giữ cấu hình). Không đăng nhập để lách. Hỏi có chuyển folder "tắt lịch" không |
| 13 | Video "Only me + Content under review" (status 141) | TikTok giữ video | Xoá theo file 03 khi được lệnh. Nhiều video cùng chủ đề → đề xuất đổi kênh |
| 14 | Trang TikTok của nick trả mã 10221 | TikTok không trả trang | Ghi nhận; kiểm @ trong app có phải @ cũ không. Không kết luận "bị ban" |
| 15 | Microsoft "too many times" / 429 | Chặn theo IP | `doi_server_chan_ip.py --id=<id> --that` rồi chạy lại đăng nhập |
| 16 | "Password sign-in isn't available" | Chặn theo acc | Chờ 1–2 ngày, chạy lại 1 lần. Không đổi server |
| 17 | "Maximum number of attempts reached" | Acc TikTok khoá tạm | Nghỉ 1–2 giờ, `--phase 2` |
| 18 | "Something went wrong" khi lưu hồ sơ | TikTok chặn sửa hồ sơ acc đó | Để yên vài ngày, thử lại mẫu 15–20 acc |
| 19 | TikTok đòi mã 2FA về email lạ | Acc có thể bị người khác động | DỪNG, báo người dùng |
| 20 | Outlook đứng mãi ở màn logo | Proxy chậm / không tới máy chủ Microsoft | Đổi server rồi chạy lại |
| 20b | Outlook bật hộp "We and our ... partners process data" che hộp thư, không lấy được mã | Hộp đồng ý cookie của Outlook, tải lại không mất | Tool đã tự bấm **Accept all** (từ bản vá 26/11). Nếu vẫn kẹt, bấm tay Accept all một lần cho profile đó |
| 21 | Server Nord ra IP ngoài Mỹ | Server không ở Mỹ | Đổi sang server Mỹ |
| 22 | Hàng chờ Shorts lẫn video dài | Nạp kênh lọt tab /videos | Đếm `video_type='video'` → `schedule_videos` action `clear` → nạp lại |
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
4. Sửa xong ghi `tasks/lessons.md`: thấy gì → nguyên nhân → cách xử lý → ngày.

## Lỗi "Không thể tải video — tải trực tiếp, dlsrv lẫn yt-dlp đều thất bại" dồn cục (03/12)
- Hay gặp nhất: app ghi proxy YouTube là "chết" (config `ytextract_proxy_dead`) rồi KHÔNG tự thử lại → mọi lượt tải chạy bằng IP máy → YouTube chặn "not a bot". 03/12: 39/42 bị ghi chết nhưng thử thì vẫn sống.
- Sửa (05/12, app v3.4.20): MÁY TỰ LÀM — canh_app mỗi giờ thấy ≥30% bị ghi chết mà thử còn sống → gọi `scripts/hoi_sinh_proxy_yt.py --that` (UI Automation bấm menu "Proxy YouTube" → nút "Kiểm tra" → quay lại trang cũ; không clipboard, tối đa 8 lần/ngày). Thử 05/12: 29 chết → 0. Tay: mở trang Proxy YouTube bấm "Kiểm tra". Chỉ khi vẫn chết mới dùng cách cũ — (04/12, bản 3.4.17: nút "Kiểm tra" KHÔNG hồi sinh): Tiktok Manager → trang "Proxy YouTube" → bấm vào ô danh sách, Ctrl+A, Ctrl+X, chờ 3 giây, Ctrl+V (đúng 1 lần — dán 2 lần làm dính dòng), rồi đọc DB kiểm lại đủ dòng + ytextract_proxy_dead rỗng. Nguyên nhân 04/12 03:25: nhà proxy trả 407 hàng loạt một lúc (không có lệnh MCP; muốn máy bấm thì dùng điều khiển màn hình, phải được người dùng cho). Proxy dải 23.141.116.x (IPv6 cũ) YouTube chặn → đã gỡ 03/12, đừng thêm lại.
- `canh_app.py` (mỗi giờ) tự đo: ≥30% proxy bị ghi chết hoặc ≥8 lỗi tải/60' → ghi cảnh báo, hiện web tab Báo cáo "Cảnh báo canh app".
- Lỗi "Service ký web không kết nối được (sign.ngon.dev)" = máy chủ tác giả app sập, không sửa phía mình; video quay về hàng chờ.
