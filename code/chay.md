# Chạy tool

Tiktok Manager phải đang mở. Đứng ở thư mục dự án:

```
cd "C:\code\du-an-tool-profile v2"
$env:PYTHONUTF8 = "1"
```

## Nhập acc vào danh sách

```
py -X utf8 nhap_acc.py
```

Trình duyệt tự mở. Dán nhiều dòng `user|mk_tiktok|email|mk_outlook|...` (cột thứ 5 trở đi bỏ qua) → Tách acc → gán profile ID (gõ tay hoặc "Điền liên tiếp từ ID") → Lưu. Gợi ý và nút Điền chỉ dùng profile chưa đăng nhập TikTok (Tiktok Manager chưa có cookie hay @handle).

Không cho lưu khi: thiếu ID, ID trùng, email trùng, ID không có hoặc đang ở thùng rác trong Tiktok Manager, profile đã đăng nhập TikTok, acc đã đăng nhập ở profile khác (user trùng @handle), hoặc ở chế độ "Thêm vào" mà ID/email đã có trong file. Tiktok Manager chưa mở thì vẫn lưu được nhưng chưa đối chiếu ID; mở app rồi bấm Tải lại. "Ghi đè" hỏi lại trước khi thay file. Ctrl+C để tắt.

File khác: `py -X utf8 nhap_acc.py data/lo_2.json`.

## Phase 1

File có cột `profile_id`, `email` (@hotmail.com hoặc @outlook.com), `mat_khau_outlook`. Mail khôi phục = `<tên hotmail><đuôi riêng>@smvmail.com`, đuôi riêng lấy từ `duoi_mail_khoi_phuc` trong `data/cau_hinh.json` (chốt ở màn hỏi đáp; chưa đặt thì tool dừng).

```
py -X utf8 chay.py data/danh_sach.json --phase 1
```

- **Tự gửi lại mã:** chờ mã mà smvmail tải 2 lần vẫn chưa có (Microsoft chưa gửi) → tool tự bấm "gửi lại mã" bên Hotmail rồi chờ mã mới, tối đa `GIOI_HAN_GUI_LAI` (2) lần.
- **Acc shop đã thêm sẵn mail khôi phục khác:** trang "Verify your email" không có ô nhập mail của mình, hoặc Microsoft báo mail "không khớp" → tool ghi vào `data/phase1_bo_qua.json` rồi BỎ QUA (không tính là lỗi, không vào `chua_xong.json`). Lấy mail khôi phục từ shop rồi mới đăng nhập lại các acc này.

## Phase 2

Cùng profile. Mở địa chỉ trong `data/web.json` (tạm giả định `https://www.tiktok.com/login` theo ảnh). Đổi url trong file đó hoặc truyền `--web`.

File cần thêm cột `mat_khau`. Ô đăng nhập điền username TikTok (cột `ten_dang_nhap`); không có mới dùng email (07/12: điền email bị "Maximum number of attempts"). Mã 6 số lấy trong Outlook của profile.

```
py -X utf8 chay.py data/danh_sach.json --phase 2
```

- **Tự đồng ý cookie Outlook:** có nick Outlook bật hộp "We and our ... partners process data" che hộp thư, tải lại không mất → tool tự bấm **Accept all** để vào đọc mã (không cần người can thiệp).

## Cả hai

Mỗi profile làm Phase 1 xong rồi mới Phase 2. Phase 1 lỗi thì profile đó không sang web.

```
py -X utf8 chay.py data/danh_sach.json --phase 12
```

Mặc định không dùng Laya (nhận trang bằng chữ trên màn hình). Bật Laya làm fallback OCR:

```
py -X utf8 chay.py data/danh_sach.json --phase 2 --laya
```

Laya lấy từ `C:\code\laya-test\.venv`. Nếu chuyển chỗ cài, đặt biến `LAYA_SITE` tới thư mục `site-packages`.

## Proxy (chạy lô lớn)

Nhiều profile dùng chung một tài khoản NordVPN dễ bị `Proxy die: stream has been aborted` khi vượt giới hạn kết nối.

**Luật:** Tiktok Manager mở **tối đa 10 profile cùng lúc** (tính cả profile mở tay hoặc đang đăng bài). Bị lỗi abort thì **đợi đủ 15 phút** mới chạy tiếp. Tool chặn `--cung-luc` lớn hơn 10 và `--cho-proxy` nhỏ hơn 900. Khi một profile gặp proxy chết, các profile chưa mở trong lượt đó bị bỏ qua (không mở dồn vào Nord), rồi chờ đủ thời gian mới chạy lại.

Ba cờ xử lý:

- `--kiem-proxy`: kiểm tra proxy (qua `proxy_lookup`) trước khi mở. Proxy chết thì bỏ qua ngay, không tốn thời gian mở trình duyệt.
- `--dong-sau`: đóng trình duyệt sau khi xong mỗi profile, trả lại kết nối proxy (tránh giữ nhiều kết nối cùng lúc).
- `--thu-lai-proxy N` + `--cho-proxy GIAY`: chạy lại tối đa N vòng cho các profile lỗi proxy, mỗi vòng chờ GIAY giây (ít nhất và mặc định 900 = 15 phút) để proxy hồi.

Mỗi lần kiểm proxy đều tính vào giới hạn Nord: lượt 137–236 (12/10) bị chặn sau ~25 lần kiểm (~10 profile) ở cả 4 vòng. App đã tự kiểm proxy mỗi lần mở profile (proxy chết thì báo "Proxy die", tool vẫn bắt được), nên `--kiem-proxy` chỉ thêm một lần kiểm cho mỗi profile. Lô lớn thì **không** dùng `--kiem-proxy`. Phase 2 dùng luôn trình duyệt Phase 1 đang mở, không mở lại.

Khuyên dùng khi chạy lô lớn:

```
py -X utf8 chay.py data/danh_sach.json --phase 12 --cung-luc 2 --dong-sau --thu-lai-proxy 6
```

Cuối lần chạy, tool in tổng kết gồm **mọi** profile chưa đăng nhập được, chia theo nhóm lỗi: proxy chết, Microsoft chặn, proxy chậm, lỗi khác. Tổng kết này cũng được ghi vào `nhat_ky/<giờ chạy>/tong_ket.txt`. Các profile chưa xong được ghi vào `nhat_ky/<giờ chạy>/chua_xong.json`, chạy lại bằng `py -X utf8 chay.py nhat_ky/<giờ chạy>/chua_xong.json --phase 12 ...`. Mỗi lần chạy chỉ xét các profile trong file truyền vào, nên profile lỗi ở lần chạy trước không có trong tổng kết của lần sau.


## Đổi tên / @username / bio TikTok

Dán bảng vào file `.tsv` (ví dụ `data/doi_ho_so.tsv`). Dòng đầu là tiêu đề, cần các cột **Profile**, **Tên**, **@username**, **Bio**; các cột khác (Kênh nguồn, Giờ đăng...) bỏ qua. Cách nhau bằng Tab (copy từ bảng) hoặc `|`. Cũng nhận JSON (`data/ho_so_tiktok_25.json`).

```
py -X utf8 doi_ho_so.py data/doi_ho_so.tsv --chi-kiem          # chỉ kiểm @ còn trống: điền form rồi Cancel, không lưu
py -X utf8 doi_ho_so.py data/doi_ho_so.tsv --chi 93            # đổi thật 1 profile
py -X utf8 doi_ho_so.py data/doi_ho_so.tsv                     # đổi cả bảng, lần lượt, nghỉ 60s giữa các profile
```

- Kiểm file trước khi mở trình duyệt: @ 2–24 ký tự `a-z 0-9 _ .`, tên ≤ 30, bio ≤ 80 (TikTok đếm emoji 2–3 ký tự), không trùng profile/@, profile có trong app và đã đăng nhập TikTok.
- Mỗi profile: mở trang hồ sơ, ô nào đã đúng thì không điền. Đúng hết thì bỏ qua, nên chạy lại cả bảng không sao.
- @ đã có người dùng: không lưu gì, báo lỗi để đổi @ khác trong file.
- Sau khi Save, mở lại trang `/@<username mới>` để đọc lại cả 3 trường.
- Mặc định đóng êm profile rồi gọi `check_info` để Tiktok Manager cập nhật @handle. `--giu-mo` để giữ trình duyệt mở (app chưa thấy @ mới tới khi bấm Check).
- TikTok chỉ cho đổi @ 30 ngày/lần, tên 7 ngày/lần. Ô bị khóa thì báo lỗi, phần còn lại vẫn đổi.
- **Nord:** nhiều profile chung 1 tài khoản NordVPN (≤250/acc). Mở dồn (kể cả lần lượt 9 profile trong 4 phút) thì Nord chặn cả tài khoản ~8 phút: proxy báo 407, app báo "Proxy die". Vì vậy mặc định chạy 1 profile một lúc, nghỉ `--nghi 60` giây giữa các profile. Gặp proxy chết thì tool ngừng mở profile khác, chờ `--cho-proxy 900` giây (15 phút) rồi chạy lại các profile đó, tối đa `--thu-lai-proxy 2` vòng. Không nên tăng `--cung-luc` (tối đa 10).
- Không chạy trùng giờ đăng của lịch để app đăng video không đụng trình duyệt đang mở.
- Nhật ký và ảnh lỗi: `nhat_ky/<giờ chạy>/doi-ho-so-<id>.log`, `loi-doi-ho-so-<id>.jpg`.
