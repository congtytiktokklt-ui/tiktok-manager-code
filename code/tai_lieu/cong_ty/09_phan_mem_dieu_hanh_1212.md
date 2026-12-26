# Phần mềm điều hành — biến web thành "văn phòng từ xa" (đề xuất 12/12/2026)

> (26/12) Đề xuất cũ ngày 12/12. Web chat, màn hình, thông báo điện thoại đã làm xong theo cách khác một phần, xem web /app.

## Tóm tắt (1 phút)
Web `congty.kienhieu.id.vn` hiện chỉ để **xem**. Đề xuất nâng thành **1 phần mềm** bạn cài lên màn hình điện thoại (như app), làm được 5 việc:

| # | Bạn làm trên điện thoại | Cách làm | Công | Tốn tiền? |
|---|---|---|---|---|
| 1 | **Nói chuyện / giao việc cho AI** đang chạy trên máy | Claude app → mục Code → **Remote Control** (có sẵn của Anthropic) + ô **"Giao việc"** trên web (hàng đợi, xem tiến độ, lịch sử) | 0 công + 1–2 ngày | không (dùng gói Claude đang có) |
| 2 | **Xem màn hình M1/M2 lúc này** | Trang "Màn hình" trên web: ảnh chụp tự làm mới 5 giây/lần, chỉ xem | nửa ngày | không |
| 3 | **Cầm chuột từ xa** khi cần | **Chrome Remote Desktop** (Google, miễn phí, có app điện thoại) — không khoá phiên như Remote Desktop của Windows | 15 phút cài | không |
| 4 | **Nhận báo đỏ + ra lệnh nhanh** | **Telegram bot**: máy sập / bài lỗi nhiều / ổ đầy → nhắn bạn; bạn gõ `/manhinh M1`, `/tinhhinh`, `/giao <việc>` | 1 ngày | không |
| 5 | **Duyệt 1 chạm** đề xuất của AI và **xem thí nghiệm tự chấm điểm** | "Cần bạn quyết" + "Sổ thí nghiệm" có hạn chót, tự kết luận | 2 ngày | không |

**Không cần chờ:** (1a) Remote Control dùng được **ngay hôm nay**, đã có sẵn trong app Claude bạn đang dùng.

## 1. Giao việc cho AI từ xa
**a) Remote Control (có sẵn, 0 công).** App Claude trên điện thoại → tab **Code** → chọn phiên đang chạy trên M1/M2 → gõ như đang ngồi trước máy. Máy vẫn làm việc tại chỗ (file, app Tiktok Manager), điện thoại chỉ là "cửa sổ". Điều kiện: máy bật + app Claude mở + phiên bật Remote Control. Hợp với: việc cần trao đổi qua lại.

**b) Ô "Giao việc" trên web (làm mới, 1–2 ngày).** Hợp với: việc giao rồi bỏ đó, xem kết quả sau.
```
 Bạn gõ việc trên web ─► hàng đợi (máy chỉ huy) ─► máy được chọn chạy Claude Code chế độ tự động (claude -p)
        ▲                                                     │ tuân CLAUDE.md, khoá việc, chạy THỬ trước
        └──── tiến độ trực tiếp + báo cáo + câu hỏi ◄──────────┘ việc rủi ro → đẩy vào "Cần bạn quyết", KHÔNG tự làm
```
- Chọn **mức**: "Tay chân" (Sonnet — chạy script, quét, sửa lỗi) / "Đầu óc" (Opus — nghiên cứu, đánh giá). Mặc định tay chân để tiết kiệm lượt.
- Mỗi việc 1 thẻ: đang chờ → đang làm (log trực tiếp) → xong (báo cáo 5 dòng + link) / cần bạn quyết.
- Giới hạn: tối đa 2 việc chạy cùng lúc mỗi máy; chỉ admin giao được; mọi việc ghi sổ.
- Cần: cài Claude Code CLI trên máy + đăng nhập tài khoản Claude của bạn (1 lần, bạn bấm đồng ý).

## 2. Xem màn hình (chỉ xem)
- Trang **Màn hình**: ảnh toàn màn hình M1/M2 (thu nhỏ, nén) mỗi 5 giây khi trang đang mở; không mở thì không chụp (không tốn máy).
- Kèm **lưới trình duyệt đang mở** của app (tối đa 10 profile): ảnh từng profile qua app → thấy profile nào kẹt captcha/lỗi.
- An toàn: chỉ thiết bị admin xem được; ảnh không lưu lại; đi qua đường hầm Cloudflare, không mở cổng nào.

## 3. Điều khiển chuột/bàn phím
| Cách | Hợp không | Lý do |
|---|---|---|
| **Chrome Remote Desktop** | ✅ đề xuất | miễn phí, app iOS/Android, dùng chung màn hình đang chạy (không đăng xuất phiên → app + AI vẫn chạy bình thường), mã PIN |
| RustDesk | dự phòng | mã nguồn mở, không cần tài khoản Google, cài phức tạp hơn |
| Remote Desktop (RDP) của Windows | ❌ | chiếm phiên → màn hình thật bị khoá → tự động hoá chụp màn hình/app có thể hỏng |
| Trình duyệt-RDP của Cloudflare | ❌ | bắt đăng nhập kiểu mã email (bạn đã không muốn) |
Cần bạn: cài Chrome Remote Desktop trên M1, M2 (đăng nhập Google của bạn + đặt PIN — tôi không gõ mật khẩu thay bạn).

## 4. Telegram — chuông báo + lệnh nhanh
- **Báo đỏ** (chỉ khi thật sự cần bạn): máy không đăng được bài >1 giờ, >15% bài lỗi, ổ <20 GB, web/đường hầm chết, Nord hết chỗ, nick ngôi sao rớt.
- **Người gác ngoài**: 1 Worker Cloudflare (miễn phí) gõ cửa web 5 phút/lần — **cả 2 máy cùng chết** vẫn báo được (tự máy không báo được cái chết của chính nó).
- **Lệnh**: `/tinhhinh` (5 chỉ số), `/manhinh M1` (gửi ảnh), `/giao <việc>` (vào hàng đợi mục 1b), `/duyet` (danh sách chờ quyết).
- Cần bạn: tạo bot với @BotFather (2 phút) rồi tự dán mã bot vào tệp `data/telegram.json` (mã là chìa khoá — tôi không tự gõ).

## 5. Quy trình làm việc mới: vòng tuần "Đo → Nghĩ → Duyệt → Áp → Chấm"
Vấn đề cũ: nhiều nghiên cứu, ít thay đổi; không biết thí nghiệm nào thắng; số mỗi nơi một kiểu.
```
 Đo (tự động, mỗi ngày)  →  Nghĩ (Opus, 2 lần/tuần)  →  Bạn duyệt 1 chạm (≤3 đề xuất/lần)
        ▲                                                         │
 Chấm (tự động khi tới hạn) ◄──  Áp (nửa máy, có nhóm đối chứng) ◄┘
```
- **1 sổ số liệu chung** (máy chỉ huy; sao lưu sang Cloudflare D1 miễn phí): mỗi nick mỗi ngày: fl, tim, view, bài đăng ok/lỗi, ngách, lô, máy. Mọi báo cáo/AI đọc 1 chỗ → hết "7 con số khác nhau".
- **Sổ thí nghiệm tự chấm**: mỗi thí nghiệm khai sẵn *chỉ số thắng* (+fl/nick/ngày), *nhóm đối chứng*, *hạn chót*. Tới hạn máy tự tính → **Thắng → nhân ra cả máy (bạn bấm 1 lần)** / Thua → bỏ / Chưa rõ → gia hạn 1 lần. Web hiện đồng hồ đếm ngược.
- **Trang "Hôm nay" ~300 chữ**: 5 chỉ số + đèn, 3 việc AI làm hôm nay, ≤3 việc cần bạn quyết. Phần chi tiết bấm mở.
- **Nhân viên AI giữ 4** (đã gọn 11/12) nhưng gắn vào vòng tuần: Vận hành (Sonnet, ngày) · Tăng trưởng (Opus, 2 lần/tuần ra đề xuất) · Đánh giá cuối ngày (Sonnet) · Bác sĩ điện thoại (M2).

## 6. Công cụ & tài khoản thêm cho AI (xếp theo lợi / công)
| Công cụ | Để làm gì | Giá | Ai làm |
|---|---|---|---|
| **TikTok Creative Center** (trang công khai) | xu hướng hashtag/nhạc/creator theo nước (US) → chọn ngách đang lên | miễn phí, không cần tài khoản | AI tự đọc |
| **YouTube Data API** (khoá API) | tìm kênh nguồn nhanh, đo tốc độ tăng view kênh → kho kênh tốt hơn, ít quét trình duyệt | miễn phí 10.000 đơn vị/ngày | bạn tạo khoá ở Google Cloud (5 phút), dán vào tệp |
| **Telegram bot** | mục 4 | miễn phí | bạn tạo bot |
| **Cloudflare Workers + D1 + R2** (tài khoản bạn đang có) | người gác ngoài, sao lưu số liệu, lưu ảnh màn hình/báo cáo | miễn phí trong hạn mức | AI làm (cần bạn cho 1 khoá API Cloudflare giới hạn quyền) |
| **Google Trends** | xác nhận chủ đề đang lên ngoài TikTok | miễn phí | AI tự đọc |
| Apify (TikTok scraper) | số liệu kênh đối thủ hàng loạt | ~5 USD tín dụng miễn phí/tháng, hơn thì trả | để sau, khi cần |
| Gmail riêng cho AI | nhận báo cáo, đăng ký công cụ | miễn phí | để sau — chỉ khi thật cần |

## 7. Lộ trình gộp (thay lộ trình 11/12)
| Bước | Việc | Thời gian | Cần bạn |
|---|---|---|---|
| ✅ 0 | Web trên domain, 2 máy cùng gánh, đăng nhập kiểu kết bạn | xong 12/12 | — |
| 1 | Bật **Remote Control** (hướng dẫn) + trang **Màn hình** + **cài như app** trên điện thoại (PWA) | nửa ngày | bật Remote Control trong app Claude |
| 2 | **Telegram**: báo đỏ + người gác ngoài + lệnh nhanh | 1 ngày | tạo bot |
| 3 | **Giao việc AI qua web** (hàng đợi, log trực tiếp, Sonnet/Opus) | 1–2 ngày | cài + đăng nhập Claude Code CLI |
| 4 | **Sổ số liệu chung + sổ thí nghiệm tự chấm + trang Hôm nay 300 chữ** | 2 ngày | — |
| 5 | "Chỉ huy + máy chạy", kho acc chung, bảng sức chứa, ca đêm (bước 2–4 cũ) | 2 ngày | — |
| 6 | Công cụ ngoài: Creative Center, YouTube API | 1 ngày | tạo khoá YouTube |
| — | Chrome Remote Desktop | 15 phút, lúc nào cũng được | đăng nhập Google + PIN |

## Rủi ro & cách chặn
- **Người lạ vào điều khiển máy** → chỉ thiết bị admin được giao việc/xem màn hình; thiết bị "xem" chỉ đọc số; thu hồi 1 chạm; mọi lệnh ghi sổ; `/api` nội bộ luôn chặn từ Internet.
- **AI làm bậy khi được giao từ xa** → cùng luật CLAUDE.md (khoá việc, chạy THỬ trước, việc rủi ro phải qua "Cần bạn quyết"); không cho lệnh xoá vĩnh viễn/acc bán/đổi kênh hàng loạt chạy thẳng.
- **Hết lượt Claude** → mặc định Sonnet; tối đa 2 việc song song/máy; trang Giao việc hiện lượt đã dùng hôm nay.
- **Ảnh màn hình lộ thông tin** → chỉ admin; không lưu; có thể làm mờ vùng mật khẩu sau.
- **Làm nhiều thứ cùng lúc lại rối** → làm đúng thứ tự, mỗi bước xong mới sang bước sau, bước nào cũng có cách tắt.

Tự kiểm: ✅ đã kiểm web domain + đăng nhập kết bạn chạy trên cả M1/M2 (thử qua tên miền thật); ✅ Remote Control là tính năng chính thức (tài liệu Anthropic: điện thoại/trình duyệt nối vào phiên đang chạy trên máy, máy phải bật); ⚠️ chưa kiểm gói Claude của bạn có Remote Control chưa (một số nguồn nói ban đầu chỉ gói Max) và máy chưa có Claude Code CLI (`claude` chưa cài) — kiểm ở bước 1/3; ⚠️ so sánh Chrome Remote Desktop/RustDesk dựa trên nguồn có thiên vị (blog RustDesk), chọn CRD vì không khoá phiên — thử thật ở bước cài.
Nguồn: code.claude.com/docs/en/remote-control · code.claude.com/docs/en/headless · rustdesk.com/blog/chrome-remote-desktop-alternative
