# Kiến trúc mới cho cụm máy chạy 24/24 — đề xuất 11/12/2026

## Tóm tắt (1 phút)
1. **Web: cả 2 máy cùng phục vụ 1 domain** (Cloudflare Tunnel chạy ở cả M1 và M2). Máy nào tắt thì máy kia tự gánh, web vẫn sống. Số luôn tươi (đọc thẳng từ máy, không còn đẩy lên 2 tiếng/lần). Có đăng nhập bằng email của bạn.
2. **Thêm máy = 30 phút:** cắm gói cài + 1 mã đường hầm → máy mới tự vào web, tự nhận code, tự nhận acc.
3. **Đổi cách làm việc giữa các máy:** từ "ngang hàng, gộp 3 chiều" (hay xung đột, khó biết ai làm gì) sang **"1 máy chỉ huy + các máy chạy"**: chỉ huy lo code, nghiên cứu, kho kênh, chia acc, web; máy chạy chỉ đăng bài + báo số. Máy chỉ huy tắt → máy chạy đầu tiên tự lên thay (đã có sẵn `cum.py phu-trach`).
4. **Kho acc chung:** mua acc bỏ vào 1 chỗ, tự chia cho máy còn profile trống (hết cảnh M1 133 acc chờ trong khi M2 50 profile trống).
5. **Tận dụng 24/24:** việc nặng (tạo profile, quét, dọn ổ, nghiên cứu) chạy ban đêm giờ VN = ban ngày Mỹ không đụng giờ đăng chính; báo động đỏ gửi Telegram thay vì bắt bạn mở web.

## 1. Web chạy thẳng từ máy, nhiều máy cùng gánh
```
 Bạn (điện thoại/máy tính)
        │  https://<domain của bạn>   (đăng nhập email — Cloudflare Access)
        ▼
   Cloudflare (miễn phí)
        │  1 đường hầm, nhiều "đầu nối"
   ┌────┴─────┐
   ▼          ▼
  M1 :8686   M2 :8686   (+ máy mới chỉ cần chạy cloudflared với cùng mã)
   │  ◄─Tailscale─►  │   trang Cả cụm hỏi số từng máy trực tiếp
```
- **Cùng 1 đường hầm, chạy ở mọi máy** (Cloudflare gọi là "replica"): Cloudflare tự gửi người xem tới máy đang sống. M1 tắt → M2 gánh, không phải làm gì.
- **Trang chủ = Cả cụm** (số mọi máy, lấy trực tiếp qua Tailscale lúc mở trang — đã có sẵn `/ca-cum`). **Trang từng máy** `/may/M2/…`: máy nào nhận yêu cầu thì chuyển tiếp sang đúng máy đó qua Tailscale (thêm ~30 dòng code).
- **An toàn (bắt buộc):** đăng nhập bằng email (mã gửi về email, Cloudflare Access miễn phí tới 50 người); chặn các đường nội bộ `/api/*` (kênh, server Nord, gói trang) khỏi Internet — chỉ Tailscale gọi được. Không bao giờ hiện mật khẩu acc (web đã lọc).
- **Bỏ:** đẩy Cloudflare Pages 2 tiếng/lần, trang tĩnh, `link_web.py` đổi sang domain mới.

## 2. "1 chỉ huy + các máy chạy" thay cho "ngang hàng gộp 3 chiều"
| | Hiện tại (ngang hàng) | Đề xuất |
|---|---|---|
| Sửa code | máy nào cũng sửa → gộp 3 chiều mỗi 3h, từng kẹt xung đột 20h, sập lượt 06:00 hai ngày liền | chỉ máy chỉ huy sửa; máy chạy **kéo 1 chiều** bản mới mỗi giờ, tự khởi động lại web |
| Nhân viên AI | M2 chạy gần nguyên bộ, trùng M1 | AI nghĩ (Tăng trưởng, Hồ sơ) chỉ ở chỉ huy; máy chạy chỉ có Vận hành (Sonnet, ngắn) |
| Kho kênh | M2 trống vì chỉ M1 tìm | chỉ huy duyệt kênh cho cả cụm, máy chạy gán từ kho chung (đã chống trùng qua `/api/kenh`) |
| Acc mới | mỗi máy hộp thư riêng | **kho acc chung ở chỉ huy**, tự chia theo profile trống + chỗ Nord của từng máy |
| Khoá việc | `khoa_viec` mỗi máy riêng → không khoá chéo được | khoá ở chỉ huy, máy chạy hỏi qua Tailscale |
| Máy chỉ huy tắt | — | máy chạy đầu tiên đang sống tự nhận vai (cum.py phu-trach đã có) |
- Không mất gì của "học hỏi nhau": bài học, số liệu máy chạy vẫn gửi về chỉ huy; chỉ khác là **1 nơi ra quyết định và sửa code**.

## 3. Thêm máy mới (mục tiêu 30 phút, không cần Claude ngồi gõ nhiều)
1. Cài Tiktok Manager + Tailscale + Python (gói `dong_goi_cum.py` đã có).
2. Chạy 1 lệnh cài `cloudflared` với **mã đường hầm** chung → máy tự vào web.
3. `vao_cum.py --noi` → máy tự báo danh, kéo code từ chỉ huy, nhận lịch Windows chuẩn của máy chạy.
4. Chỉ huy thấy máy mới có profile trống → tự chia acc từ kho chung.
→ Trên web hiện thêm 1 dòng máy, không phải sửa code.

## 4. Ý tưởng tận dụng 2 máy chạy 24/24
| Ý tưởng | Lợi | Công |
|---|---|---|
| **Kho acc chung + tự chia theo sức chứa** | không acc nào nằm chờ khi máy khác còn chỗ | 1 ngày |
| **Bảng sức chứa** trên web: profile trống, chỗ Nord (250/acc), ổ đĩa, proxy YouTube, bài/ngày từng máy | biết lúc nào mua thêm acc/Nord/máy, trước khi nghẽn | nửa ngày |
| **Ca đêm**: tạo profile, quét, dọn cache hằng tuần (`don_cache.py`), nghiên cứu → 01:00–06:00 VN | ban ngày máy rảnh cho đăng nhập + đăng bài | nửa ngày (dời lịch) |
| **Báo đỏ qua Telegram** (M2 đã có cấu hình Telegram): máy không đăng được, >15% bài lỗi, ổ <20 GB, web chết | bạn không phải mở web để biết sự cố | nửa ngày |
| **Tăng nick theo đòn bẩy đã chứng minh**: ngôi sao 3–4 bài, bỏ nuôi, ngách thắng; M1 56 luồng CPU/64 GB RAM còn dư — nút thắt thật là acc Nord (4 acc × 250 profile) + proxy YouTube | tăng "số vé" mà không mua máy | theo tiền mua acc/Nord — bạn quyết |
| **1 sổ số liệu chung**: mỗi máy đẩy số ngày (fl, bài, lỗi) về chỉ huy → web + nghiên cứu đọc 1 chỗ, hết 7 con số nick khác nhau | số thống nhất | 1 ngày |

## 5. Lộ trình đề xuất
| Bước | Việc | Cần bạn |
|---|---|---|
| 1 (1 ngày) | Web chạy thẳng từ M1 + M2 bằng domain, đăng nhập email, chặn `/api` khỏi Internet, trang từng máy chuyển tiếp qua Tailscale; tắt đẩy Pages | domain đã vào Cloudflare + bấm cho phép 1 lần |
| 2 (1 ngày) | Đổi sang "chỉ huy + máy chạy": code kéo 1 chiều, AI nghĩ chỉ ở chỉ huy, khoá việc chung | duyệt đổi luật "ngang hàng" (bạn đặt 06/12) |
| 3 (1 ngày) | Kho acc chung + bảng sức chứa | — |
| 4 (nửa ngày) | Ca đêm + báo đỏ Telegram + dọn cache hằng tuần | — |
| 5 | Gói thêm máy 30 phút (cập nhật `dong_goi_cum.py`) | khi có máy mới |

## Rủi ro & cách chặn
- **Lộ web ra Internet** → đăng nhập email + chặn `/api`; kiểm bằng cách mở từ mạng 4G không đăng nhập phải bị chặn.
- **Máy chỉ huy chết lúc đang sửa code** → máy chạy vẫn chạy bản cũ (kéo 1 chiều không làm hỏng máy chạy); vai chỉ huy tự chuyển.
- **Đổi mô hình giữa chừng làm rối** → làm từng bước, mỗi bước có cách quay lại (giữ `kho_chung.py` cũ tới khi bước 2 chạy ổn 3 ngày).

Tự kiểm: ✅ đã kiểm web cả cụm đọc số trực tiếp qua Tailscale (`web_cum.ds_song`), web hiện chỉ cho mạng nhà/Tailscale (IP check trong `web_bang.py`), M1 56 luồng/64 GB, ổ còn 205 GB sau dọn. 🟡 chưa thử: chạy cloudflared nhiều máy cùng đường hầm trên máy này (theo tài liệu Cloudflare là được). 🔴 nghi: sức chứa thật của app khi tăng số nick/máy chưa đo.
