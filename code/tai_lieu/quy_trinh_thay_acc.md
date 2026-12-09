# Quy trình thay acc TikTok trên 10 máy J7 (bản gọn)

Mỗi máy đã được đánh số **MAY 01 … MAY 10** (tên thiết bị + hình nền chữ to).
Chu kỳ 1 acc: **VÀO → đăng 1 video → ngồi 3 ngày → RA → acc sau**.

## 1. Trước khi vào acc mới (máy đã có acc cũ hoặc vừa RA)

Mở **“THAY ACC TIKTOK”** trên Desktop → tích máy → chọn **nước của proxy** → bấm **VAO ACC MOI**.

Máy sẽ tự:
1. Gỡ TikTok + xoá dữ liệu còn sót (`/sdcard/Android/data/...`, DCIM/TikTok).
2. Đặt lại mã quảng cáo (GAID).
3. Đặt múi giờ + ngôn ngữ theo nước proxy.
4. Cài lại TikTok từ APK đã kiểm chữ ký.

Nếu không dùng cửa sổ, lệnh tương đương:

```
py -X utf8 dieu_khien/doi_info.py --may May3 --lam-moi --nuoc VN --cai-tiktok --that
```

## 2. Vào acc

1. Kiểm tra máy đã đúng nước: **múi giờ + ngôn ngữ** (nếu proxy US thì máy phải giờ Mỹ, tiếng Anh).
2. Mở TikTok → đăng nhập acc (email/SĐT riêng, không trùng acc khác).
3. Từ chối quyền Vị trí / Danh bạ / Ảnh nếu không cần.
4. Lướt feed 2–5 phút cho tự nhiên.
5. Đăng **1 video**, rồi **để máy đó 3 ngày** (không đổi gì thêm).

## 3. Sau 3 ngày (RA ACC)

Mở **“THAY ACC TIKTOK”** → tích máy → bấm **RA ACC (XOA)**.

Máy sẽ gỡ TikTok + xoá dữ liệu = **đăng xuất acc và xoá dấu trên máy**.
Acc trên server TikTok vẫn còn (nếu sau này muốn vào lại thì đăng nhập lại trên máy khác/đúng máy).

Lệnh tương đương:

```
py -X utf8 dieu_khien/doi_info.py --may May3 --sach --that
```

## 4. Những điều phải giữ

- **1 máy = 1 proxy/IP** (đổi acc không đổi IP của máy). Không dùng 1 IP cho nhiều máy.
- Mỗi acc **email/SĐT riêng**, không dùng chung Google account.
- Video mỗi acc **khác nhau** (không cắt lại cùng 1 video).
- Không đổi múi giờ/ngôn ngữ khi acc đang sống; chỉ đổi lúc VÀO.
- Máy đang có acc **không root, không cài app clone / mock GPS**.

## 5. Giới hạn cần biết (nói thật)

- Các acc lần lượt đi qua **cùng 1 điện thoại** nên TikTok vẫn thấy **cùng phần cứng** (model, cảm biến, GPU) và **cùng IP** → chúng có thể bị **liên kết với nhau**.
- Vì vậy cách này phù hợp để **nuôi/thử acc** (test thị trường, ấm acc), không phù hợp cho bộ acc chủ lực cần sống lâu.
- Acc chủ lực / acc có doanh thu: **1 acc = 1 máy** (muốn nhiều acc thì mua thêm máy cũ, ~0,5–1,5 triệu/máy).
- Nếu 1 acc bị ban, nên **đổi máy khác** cho acc kế tiếp trên cùng IP đó (hoặc đổi IP), đừng dùng lại máy vừa dính ban.

## 6. Xem lại lịch sử

- `dieu_khien/doi_info_nhat_ky.json`: mỗi lần VÀO/RA (giờ, máy, nước, kết quả).
- `dieu_khien/doi_info_goc.json`: giá trị gốc để hoàn tác (múi giờ/ngôn ngữ/tên cũ).
