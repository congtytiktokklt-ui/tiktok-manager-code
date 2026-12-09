# TikTok đo gì — và chuẩn hoá 1 máy farm trước khi đăng nhập

> Lập 08/12/2026 cho 10 điện thoại J7 Prime ở M2. Đọc kèm `doi_info_chuan.md` (giới hạn máy không root),
> `00_theo_doi_va_kiem_soat.md` (hệ thống theo dõi đã có) và `C:\code\phone_tiktok\HUONG_DAN_AI.md`.

## 1. TikTok đo / gửi những gì

| Nhóm | Thứ TikTok thấy | Dùng để | Máy farm xử lý được? |
|---|---|---|---|
| Mạng | IP, nhà mạng, quốc gia/thành phố, múi giờ của IP, DNS, IPv6, UDP/QUIC | Ghép nick với vùng/khán giả; phát hiện proxy rò | ✅ IP Nord US riêng; TUN chặn UDP/QUIC/IPv6, Remote DNS |
| Thiết bị | model, brand, build fingerprint, CPU/GPU, RAM, màn hình, density, cảm biến, camera, IMEI, MAC, **SSAID (ANDROID_ID)**, **GAID** | Nhận diện máy, chống multi-account | ⚠ Chỉ đổi GAID; SSAID/IMEI/MAC/model **không đổi được nếu không root** |
| Hệ thống | phiên bản Android, ngôn ngữ/locale, múi giờ, font, danh sách app, Accessibility, root/hook/clone/mock GPS, tài khoản Google, SIM/nhà mạng | Phát hiện farm/giả lập | ✅ locale, múi giờ, app rác, Accessibility, Google; SIM thật (không SIM cũng là trạng thái thật) |
| Cài đặt TikTok | `iid`, `cdid`, `clientudid`, `openudid`, `install_time`, phiên bản app | Nối các lần cài/cùng một máy | ✅ gỡ + cài lại sạch từ APK 48.0.3 |
| Hành vi | phiên, thời gian xem, xem hết, like/comment/share/save, tìm kiếm, hashtag, follow | Chấm chất lượng nick/video | ✅ nuôi theo ngách, so le, ngẫu nhiên thời gian |
| Nội dung | caption, hashtag, nhạc, độ nguyên bản, watermark, độ dài | Chọn video vào For You | ⚠ phụ thuộc nguồn video + caption AI (việc của PC) |
| Tài khoản | email/SĐT, vùng, tuổi, lịch sử đăng nhập/thiết bị | Khoá/kháng nghị, liên kết nick | ⚠ mỗi nick 1 email/SĐT; không dùng chung |

**Điểm quan trọng:** thứ TikTok dùng để "gom" nhiều nick mạnh nhất là **IP + hành vi + nội dung**, không phải model máy.
Vì vậy không cần root/giả model (giả nửa vời còn tệ hơn): chỉ cần IP riêng đúng nước, múi giờ/ngôn ngữ khớp, GAID mới,
TikTok cài sạch, không app farm, và mỗi máy hành vi khác nhau.

## 2. Chuẩn của 1 máy trước khi đăng nhập nick

1. **IP**: Nord US riêng, không trùng server của profile PC nào và không trùng máy khác; TUN `hev.sockstun` bật,
   không còn `http_proxy`, IP đọc **từ trong máy** phải là US và khác IP nhà.
2. **Múi giờ**: đúng múi giờ của IP (ví dụ Seattle → `America/Los_Angeles`), không để `Asia/Ho_Chi_Minh`.
3. **Ngôn ngữ**: `en-rUS` (đổi trước lần mở TikTok đầu tiên).
4. **GAID**: đã đặt lại (Google → Quảng cáo → Đặt lại mã nhận dạng).
5. **TikTok**: gỡ sạch + cài lại APK 48.0.3; **chưa mở**, chưa đăng nhập.
6. **Máy**: 0 tài khoản Google, không Laixi/Xiaowei/quà tặng Galaxy, Accessibility tắt, không app clone/root/mock GPS,
   không WARP/Surfshark/Nord app.
7. **Màn hình**: kích thước/density gốc, tên máy bình thường (không "Galaxy J7 Prime" giống hệt 10 máy).
8. **Hành vi**: mỗi máy 1 ngách, giờ lệch, không 2 máy chạy cùng lúc cùng một acc Nord.

## 3. Hiện trạng 10 máy (kiểm 08/12 23:05, chỉ đọc)

| Máy | Proxy Nord | TUN | IP US | Múi giờ | Ngôn ngữ | 6 điểm | Ghi chú |
|---|---|---|---|---|---|---|---|
| MAY 01 | ✅ us12951 | ✅ | ✅ Seattle | ❌ VN | ❌ vi | 4/6 → đang cấu hình | 23:30 chạy lại quy trình chuẩn |
| MAY 02 | ✅ us13573 | ✅ | ✅ Seattle | ❌ VN | ❌ vi | 4/6 | chờ cấu hình |
| MAY 03 | ❌ | ❌ | ❌ IP nhà | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 04 | ❌ | ❌ | ❌ IP nhà (WARP cũ) | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 05 | ❌ | ❌ | ❌ IP nhà | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 06 | ❌ | ❌ | ❌ IP nhà (WARP cũ) | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 07 | ❌ | ❌ | ❌ IP nhà (WARP cũ) | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 08 | ❌ | ❌ | ❌ IP nhà (WARP cũ) | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 09 | ❌ | ❌ | ❌ IP nhà | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |
| MAY 10 | ❌ | ❌ | ❌ IP nhà | ❌ VN | ❌ vi | 3/6 | chưa gắn proxy |

**Kết luận:** trước 23:30 chưa có máy nào đạt 6/6. Hai máy có Nord nhưng múi giờ/ngôn ngữ vẫn Việt Nam;
tám máy còn lại ra IP nhà. Không được đăng nhập nick vào 8 máy này.

## 4. Theo dõi hằng ngày (đã có sẵn, không xây mới)

| Việc | Nguồn / lệnh | Ngưỡng báo động |
|---|---|---|
| App điện thoại sống, 10 máy ADB | `py -X utf8 scripts/dien_thoai.py trang-thai` | app tắt, máy offline |
| 6 điểm an toàn từng máy | app (cửa sổ Tình trạng) / `kiem_an_toan_tiktok` | <6/6 |
| IP thật trong máy, nước, thành phố | `trang_thai_ai.json` → `ip_cuoi` | IP nhà, sai nước, trùng máy khác |
| 407 / proxy chết | `data/dieu_phoi/nghi_den.txt`, `nhat_ky_may.jsonl` | 407 → nghỉ 15 phút cả PC + ĐT |
| Phiên nuôi, video đã lướt, tím | `nhat_ky_may.jsonl` (loại `nuoi`) | 0 video / lỗi mạng |
| Màn lạ, đăng xuất, vi phạm | `nhat_ky_may.jsonl` (`man_la`, `bi_dang_xuat`, `vi_pham`) | dừng máy, báo người |
| Sức khoẻ nick PC | `suc_khoe_nick.py`, `data/suc_khoe_nick/` | ngâm/chết, 0 view |
| Web chung | tab 📱 Điện thoại + ô tóm tắt Cả cụm | — |

**Không tự bấm:** Điều khoản dịch vụ, captcha, xác minh, ngày sinh. App dừng máy và chờ người.
TikTok có thể hỏi lại điều khoản sau khi cài lại — bấm **"Đồng ý và tiếp tục" (Agree and continue)** một lần trên máy.

## 5. Điều không nên làm

- Root 10 máy để giả model/fingerprint: mất Knox, hỏng Play Integrity, vẫn lộ CPU/GPU/cảm biến.
- Cài app clone / Parallel Space / mock GPS / Xposed.
- Đổi múi giờ/ngôn ngữ/GAID khi nick **đang đăng nhập** (TikTok thấy `is_data_changed`).
- Để 2 máy cùng 1 server Nord, hoặc 1 acc Nord mở nhiều máy cùng lúc.
- Tin ô follower/`check_account` mặc định của app PC; phải đọc `check_info`/Studio.

## 6. Việc còn thiếu (08/12)

1. Cấu hình 8 máy chưa có proxy (đang làm cuốn chiếu, 1 acc Nord nên mỗi lần 1 máy).
2. Chọn nhóm nick đưa vào viện: 16 nick shadowban hiện có **đều là FR/UK**, trong khi 08/12 đã chốt bỏ FR/UK —
   cần người dùng quyết trước khi đăng nhập.
3. Bật `lich_nuoi` (09:30 / 14:30 / 20:30) sau khi có nick trên máy.
4. Đo lại sau 7 ngày: view, follower, cờ, tỷ lệ sống.
