# 01 — Tự đăng nhập acc (auto log acc)

Ý tưởng: mỗi acc gồm TikTok + Hotmail. Tool làm 2 phase trên cùng profile:
- **Phase 1**: đăng nhập Hotmail trong profile (điền mật khẩu Hotmail), thêm **email khôi phục** `<tên hotmail><đuôi riêng>@smvmail.com`, đọc mã xác minh trong hộp thư smvmail đó. Đuôi riêng = `duoi_mail_khoi_phuc` trong `data/cau_hinh.json` (chốt ở màn hỏi đáp nhóm B; chưa đặt thì tool DỪNG, không tự chọn).
- **Phase 2**: vào trang đăng nhập TikTok (`data/web.json`), điền **username TikTok** (07/12: điền email bị "Maximum number of attempts" ngay lần đầu; không có username mới dùng email) + mật khẩu TikTok, lấy mã 6 số trong hộp thư Outlook vừa đăng nhập ở Phase 1.
Xong thì app có cookie + @ của acc. Acc mới chạy `--phase 12` (cả hai). Hotmail đã có email khôi phục và đã đăng nhập sẵn trong profile → chỉ `--phase 2`.

**Điều kiện**: email của acc là **@hotmail.com** hoặc **@outlook.com** (tool kiểm khi nhập acc). Lô có mail khôi phục của shop (vd @fviainboxes.com) phải giữ cột đó khi nhập, thiếu thì Phase 1 bị bỏ qua. Acc dùng email khác → không tự đăng nhập được, người dùng đăng nhập tay.

## Bước 0 — Có profile trong app
- Mỗi profile 1 acc, proxy đúng nước khán giả, mỗi profile 1 server proxy riêng nếu được (hết server Mỹ thì tối đa 2 nick/server, xem `06_nord.md`).
- Ít profile: người dùng tạo tay trong app. Nhiều profile (Nord): bản mẫu `scripts/tao_lo_3acc.py <từ> <đến> --thu` (tên theo `tien_to_ten_profile` trong `data/cau_hinh.json`; sửa `ACC_THEO_DU`, `FOLDER_ID` trước — xem docstring).

## Bước 1 — Nhập acc, gán vào profile
```powershell
cd "C:\code\du-an-tool-profile v2"
py -X utf8 nhap_acc.py                 # mở trang web cục bộ 127.0.0.1; lưu vào data/lo_<...>.json
py -X utf8 nhap_acc.py data/lo_2.json  # ghi vào file khác
```
- Người dùng dán nhiều dòng `user|mk_tiktok|email|mk_email|...` (cột 5 trở đi bỏ qua; acc của người dùng khác thứ tự thì Claude sắp lại cột trước khi dán) → **Tách acc** → gán profile ID (gõ tay hoặc "Điền liên tiếp từ ID") → **Lưu**.
- Trang tự chặn: thiếu/trùng ID, trùng email, ID không có hoặc đã đăng nhập TikTok, acc đã đăng nhập ở profile khác. App chưa mở thì vẫn lưu được nhưng CHƯA đối chiếu ID → mở app, bấm Tải lại.
- File `data/lo_*.json` (profile_id, ten_dang_nhap, mat_khau, email, mat_khau_outlook) là **nguồn mật khẩu duy nhất** về sau (app không lưu email/mật khẩu) → giữ kỹ, không xoá, không gửi đi.
- Ghi vào `tasks/todo.md`: file lô nào ↔ dải profile nào.

## Bước 2 — Chạy đăng nhập
```powershell
# Lô lớn (khuyên dùng): 2 profile song song, đóng sau mỗi profile, lỗi proxy tự chờ 15 phút thử lại tối đa 6 vòng
py -X utf8 chay.py data/lo_<...>.json --phase 12 --cung-luc 2 --dong-sau --thu-lai-proxy 6
# Chỉ 1 tài khoản proxy: --cung-luc 1
# Hotmail đã có email khôi phục + đã đăng nhập sẵn trong profile: --phase 2
```
- Lượt dài → chạy nền, log ra file. **Không dùng `--kiem-proxy` cho lô lớn** (mỗi lần kiểm tính vào giới hạn Nord).
- Tool chặn `--cung-luc` > 10 và thời gian chờ proxy < 15 phút — đừng tìm cách lách.
- Phase 1 lỗi thì profile đó không sang Phase 2; Phase 2 dùng luôn trình duyệt đang mở. `--web` đổi địa chỉ trang đăng nhập (mặc định `data/web.json`); `--laya` bật đọc màn hình bằng OCR khi nhận trang bằng chữ không được.
- Chia lô theo tài khoản Nord: mỗi acc Nord một lệnh, lệnh sau khởi động trễ ~10 giây.

## Bước 3 — Đọc kết quả
- `nhat_ky/<giờ chạy>/tong_ket.txt`: mọi profile chưa xong, chia nhóm lỗi (proxy chết, Microsoft chặn, proxy chậm, lỗi khác), và **số acc BỎ QUA** (xem dưới).
- `nhat_ky/<giờ chạy>/chua_xong.json`: chạy lại thẳng file này bằng đúng lệnh trên (**không** gồm acc bỏ qua).
- **Acc BỎ QUA** (`data/phase1_bo_qua.json`): acc mà **shop đã thêm sẵn mail khôi phục khác** → Phase 1 không thêm được mail của mình (Microsoft bắt xác minh mail có sẵn / báo "không khớp"). Tool tự ghi chú và bỏ qua, KHÔNG tính là lỗi, KHÔNG cho vào `chua_xong.json`. Việc cần làm: **liên hệ shop lấy mail khôi phục của acc đó**, rồi mới đăng nhập lại. Báo người dùng danh sách acc này.
- **Tự gửi lại mã**: khi tới bước nhập mã mà hộp smvmail tải 2 lần vẫn chưa có mã (Microsoft đôi khi chưa gửi), tool tự bấm "gửi lại mã" bên Hotmail rồi chờ mã mới (tối đa 2 lần). Không cần can thiệp tay nữa.
- **Tự đồng ý cookie Outlook (Phase 2)**: có nick khi lấy mã TikTok, Outlook bật hộp "We and our ... partners process data" che hộp thư, tải lại không mất → tool tự bấm **Accept all** để vào đọc mã. Không cần can thiệp tay nữa.
- Ảnh lỗi `loi-profile-<id>.jpg` trong cùng thư mục: mở xem khi lỗi lạ.
- **Xác nhận thật**: DB có đủ `uniqueId` + `cookie` + `sec_uid` (cả ba khác rỗng). Đừng tin chữ "Xong" trong log. Với acc quan trọng: đăng thử 1 bài (`schedule_trigger`).

## Xử lý lỗi đăng nhập
| Thấy | Làm |
|---|---|
| Microsoft "too many times" / 429 | Bị chặn theo IP → `py -X utf8 scripts/doi_server_chan_ip.py --id=<id,...>` (xem kế hoạch) rồi thêm `--that`, chạy lại acc đó |
| "Password sign-in isn't available" | Chặn theo acc → chờ 1–2 ngày, chạy lại 1 lần. Không đổi server |
| TikTok "Maximum number of attempts reached" | Nghỉ 1–2 giờ rồi chạy `--phase 2` |
| Outlook đứng mãi ở màn logo | Proxy chậm / không tới máy chủ Microsoft → đổi server rồi chạy lại |
| TikTok đòi mã 2FA về email lạ | DỪNG, báo người dùng (acc có thể đã bị người khác động) |
| "Your account was banned" | DỪNG acc đó, báo người dùng, không thử lại |
| `407` / Proxy die | Dừng 15 phút (tool tự chờ) |
| Server Nord ra IP ngoài Mỹ | Đổi sang server ở Mỹ |

Chạy lại hàng loạt acc bị chặn: thử mẫu 15–20 acc trước, tỉ lệ vào được thấp thì dừng, báo người dùng.

## Đăng nhập lại profile "Login expired" (hết phiên)
1. Lấy acc của profile đó từ `data/lo_*.json`, ghi ra `data/dang_nhap_lai_<ids>_<ddmm>.json` (cùng định dạng).
2. Kiểm giờ đăng kế tiếp của profile còn xa (≥ 25 phút).
3. `py -X utf8 chay.py data/dang_nhap_lai_<...>.json --phase 2 --cung-luc 1 --dong-sau`
4. Xác nhận bằng 1 bài đăng thử.

## Acc ĐÃ đăng nhập sẵn trong app từ trước (chưa qua tool)
`nhap_acc.py` từ chối profile đã đăng nhập, nên với acc cũ Claude tự lập `data/lo_cu_<ddmm>.json` (danh sách
`{profile_id, ten_dang_nhap, mat_khau, email, mat_khau_outlook, email_khoi_phuc}`) từ file acc người dùng đưa:
khớp từng acc với profile theo @ trong app (`tiktok_account` → `user.uniqueId`), dòng nào không khớp chắc chắn thì hỏi.
Cần file này thì mới xuất acc bán được (file 04). Không chạy `chay.py` với file này.

## Sau khi đăng nhập
- Acc mới đăng nhập **chờ ≥ 1 ngày** mới đổi tên/@/bio (TikTok hay chặn sửa hồ sơ acc vừa vào).
- Sang `02_setup_acc.md` để gán kênh nguồn + lịch.
