# Bài học

Mỗi lần bị người dùng sửa hoặc gặp sự cố mới: ghi 1 dòng luật + lý do + ngày.

- 2026-11-27: Trong shell của Claude, lệnh `python` trỏ nhầm vào stub Windows Store (`...\WindowsApps\python.exe`, in "Python tìm th...", thoát code 49), KHÔNG chạy được. Dùng đường dẫn đầy đủ `C:\Users\gleee\AppData\Local\Programs\Python\Python312\python.exe` (hoặc `py -X utf8`, nhưng py cùng bản này). Dự án dùng curl_cffi + playwright + openpyxl, KHÔNG dùng requests.

## 28/11/2026 — Đổi kênh nguồn mà không kiểm hàng chờ cũ đã mất
- Sự cố: 27/11 đổi kênh 3 profile (46, 76, 103) để gỡ kênh AI/game; script gọi `schedule_videos clear` nhưng không kiểm kết quả → hàng chờ giữ ~50–120 video kênh cũ, xếp popular nên lên đầu; 2 profile đã đăng lại nội dung AI/game người dùng cấm.
- Luật: sau mọi lần đổi kênh, (1) clear rồi đọc lại hàng chờ phải = 0 (trừ posted), (2) nạp xong lấy mẫu ≥ 10 video kiểm chủ kênh (oEmbed `author_url`) = kênh mới. Không đạt → để lịch TẮT, báo.

## 29/11/2026 — Lọc trùng kênh phải đối chiếu app
- Sai: dựng kế hoạch 89 nick bằng `chuoi_89.py` (bản sao chuoi_99) mà lọc 'đã dùng' chỉ dựa `link_DA_DUNG.txt` → gắn trùng kênh với 99 nick đang chạy (31/89 kênh quân sự/nấu ăn đã có nick khác dùng; 4 profile đã lỡ lưu trùng).
- Đúng: trước khi gán kênh, đọc `youtube_url` của MỌI dòng `profile_schedules` (DB chỉ đọc) + `kenh_youtube.json` (phan_cong + kenh_da_dung), loại kênh đã có profile khác; chạy lại kiểm sau khi lập kế hoạch và TRƯỚC `ap-dung`.
- Lỗi này đã gặp 27/11 (chuoi_99): ap-dung PHẢI tách 2 lượt: lượt Shorts (có diet_videos) và lượt chia phần (không diet_videos), không trộn trong cùng danh sách.
- Chạy nền bằng Start-Process phải dùng 'py', không phải 'python' (stub Windows Store trả 'Python tìm th...' rồi thoát).
- Giá trị cấu hình ghim cứng trong script (vd chromeVersion '150') phải ghi lý do ngay cạnh; không có lý do thì dùng mặc định của app.
- Bộ lọc kênh tự động (regex) luôn lọt kênh sai (hoạt hình trẻ em, bóng đá, meme): kênh phải qua Claude đọc tên + tiêu đề mẫu duyệt trước khi gắn cho nick.

## 29/11/2026 — "Đã lưu cookie (@...)" trong log KHÔNG có nghĩa là đăng nhập đủ
- Sai: báo nick 224 đã vào ('Đã lưu cookie vào Tiktok Manager (@a4omg)' trong log chay.py) → tính tổng 133, nhắn phiên khác gắn kênh. Phiên 'quét hàng ngày' bắt lỗi: DB cho thấy 224 có @ + cookie nhưng sec_uid TRỐNG (uid cũng rỗng) → chưa dùng được, chưa gắn kênh được.
- Đúng: tiêu chí ĐĂNG NHẬP ĐỦ = tiktok_account.user.uniqueId khác rỗng VÀ cột cookie khác rỗng VÀ cột sec_uid khác rỗng (DB profiles). Luôn kiểm 3 thứ này trong DB sau mỗi lượt/retry, KHÔNG tin chữ 'Xong'/'Đã lưu cookie' trong log (luật vàng 6). Khi xác nhận số lượng đăng nhập, dùng sec_uid, không chỉ handle.
- Bàn giao nick đã login: ghi id đạt chuẩn vào data/dn_ok_*.json; buoi_sang.py bước 1d (07:00) tự gắn kênh cho id có @+cookie+sec_uid chưa có kênh.

## 29/11/2026 — Đánh giá ngày đầu: không chấm chủ đề khi thiếu số liệu
- Ngày đầu có điểm lượt xem (chỉ 1 ngày, 1 file diem_*). Luật: chỉ đổi trọng số chủ đề khi ≥5 nick VÀ ≥3 ngày số liệu, mỗi tối tối đa ±50%. → Ngày 1 phải giữ baseline 1.0, KHÔNG áp trong_so_de_xuat trong diem_*.json (mới 1 ngày, dễ sai). Ghi tín hiệu vào ly_do để 2 ngày sau chỉnh.
- kiem_at_trong.py mở profile để soát @ trên TikTok → chậm (>120s cho 16 nick), nên chạy NỀN (Start-Process / run_in_background) rồi đọc .ket_qua, đừng chạy chờ đồng bộ.
- do_luot_xem hay gắn cờ "không lên FYP" cho nick vừa đổi kênh (bài đầu chưa lên) → cờ chỉ là tín hiệu, cần ≥3 bài mới sau đổi kênh mới đáng tin.

## 29/11/2026 — Nạp video nick Shorts & xếp giờ cạnh nick chia phần
- Sai: nạp nick Shorts bằng contentType 'both' + luồng diet_videos (giết yt-dlp đọc tab /videos) → 52/132 nick lọt video dài. Đúng: nick Shorts nạp contentType 'short' (app chỉ đọc tab /shorts); nick chia phần nạp 'both' ở lượt riêng.
- Sai: bộ xếp giờ chỉ biết cờ chia phần của nick MỚI, nick CŨ coi như 0' → 6 nick mới sát nick cũ chia phần 14–22'. Đúng: mọi lịch đang bật phải mang cờ split_enabled vào bộ xếp; sau mỗi lượt gắn kênh chạy kiem_gian_cach_0311.py (gồm cả nick chưa bật bằng cách giả lập) trước khi coi là xong.

## 30/11/2026 — Đánh giá ngày: đọc kỹ dòng "DỪNG lỗi proxy" + nhãn chủ đề sau khi thay kênh
- do_luot_xem báo "DỪNG: gặp lỗi proxy" nhưng phần kèm theo là `"success":true` → bộ lọc chữ (407/aborted) có thể khớp nhầm vào số liệu video. Trước khi kết luận proxy chết / chờ 15 phút, xem kết quả có success:true không.
- Thay kênh nguồn phải cập nhật cả `chu_de` trong kenh_youtube.json phan_cong, không thì điểm chủ đề tính sai ngách. Đề xuất tên/@ không chép y tên kênh YouTube nguồn.

## 30/11 - Nap shorts: PHAI dung nap68.nap (both + diet /videos), KHONG dung contentType='short'
- Goi schedule_import_channel voi contentType='short' -> app nap video cua kenh nhung GAN NHAN video_type='video' (khong phai 'shorts'), va ra 0 shorts. Thu tren 197/346: clear xong nap 'short' ra 0 short + 53/40 "video".
- Cach DUNG (da chung minh): nap68.nap(may, pid) = import contentType='both' + luong diet_videos giet yt-dlp doc tab /videos -> chi con /shorts tab -> video_type='shorts'. Nap lai 197/346 ra dung 53/40 shorts.
- BAI HOC: muon nap SHORTS-ONLY luon dung nap68.nap (phai co thread nap68.diet_videos chay song song), dung tin contentType='short'.
- Phu: nhieu kenh "short" that ra it short + nhieu video dai (vd 57: 3 short + 188 video). Nhung kenh it short nen de contentType=both + cat 1 phut, dung ep short-only keo can content.

## 01/12/2026 — Nap68.nap (import 'both') DOI content_type sang 'both'
- Su co: don 8083 video dai khoi 67 nick 'short' bang nap68.nap (import contentType='both' + diet /videos). Phu: moi lan import 'both' LAT content_type cua lich sang 'both' split=False. 69 nick giau short bi lat -> neu de nguyen se dang ca video dai KHONG cat (pham luat <1 phut).
- Luat: sau MOI dot clear+nap68.nap tren nick 'short', PHAI tra lai content_type dung: nick giau short (>=9) -> schedule_save contentType='short' split=False; nick it short (<9) -> 'both'+cat 1p. Kiem lai bang DB (dem content_type/split 69 nick) truoc khi bao xong.
- Script: tra_ve_short_3011.py (51 nick ve short), chuyen_it_short_3011.py (18 nick both+cat1p+nap lai). Sao luu: sao_luu_tra_short_3011.json, sao_luu_it_short_3011.json (hoan tac duoc).

## 01/12/2026 — Điều kiện "khe trống" phải tính theo quy mô máy
- lam_moi_app chờ khe không có giờ đăng trong -1..+3 phút + không bài nào chạy: đúng khi 100 nick, nhưng 323 nick × 2 = 646 giờ đăng/ngày (khe dài nhất 7 phút) → 3/3 ngày BỎ QUA mà không ai thấy. Luật: việc tự động nào có điều kiện chờ phải có cảnh báo khi BỎ QUA ≥ 2 ngày liền; khi số nick tăng gấp đôi, rà lại các ngưỡng thời gian.
- Lọc chữ "407" trên toàn bộ JSON kết quả là sai (khớp số view). Chỉ tìm dấu hiệu lỗi khi kết quả không thành công.

## 01/12/2026 — App tự cập nhật giữa ngày
- 13:25 Tiktok Manager tự cập nhật (3.4.4 → 3.4.11) và khởi động lại → mọi script đang gọi app chết với "Không nối được Tiktok Manager". Script chạy dài phải chạy lại được (bỏ phần đã xong) và sau khi chết phải kiểm app_info/version rồi chạy lại; báo cáo nên ghi đổi bản app.

## 01/12/2026 — Ước sức chứa máy sai vì không đo đường đăng bài thật
- Sai: lấy đỉnh 78 bài/giờ chia 10 luồng → "7,7 phút/bài" → trần 900 nick, khuyên mua 5 máy. Thật: app đăng qua API (không trình duyệt, không render), 1 bài ~1,1 phút; trần 720 nick là do xep_gio.py chỉ cho 1 bài/phút.
- Bài học: trước khi ước trần/khuyên mua phần cứng, đọc log app xem từng bài đi qua bước nào (trình duyệt? render? tải?) và đo thời gian thật; tìm luật tự đặt trong script trước khi đổ lỗi cho máy.

## 02/12/2026 — "Login expired" lặp có thể là acc BỊ BAN, không phải hết phiên
- #140 báo "Login expired" nhiều lượt (báo cáo đêm ghi "việc chờ cũ"). Đăng nhập lại 2 lần đều "Kẹt ở bước dien_mail". MỞ ẢNH LỖI mới thấy: TikTok hiện hộp "Your account was banned".
- Bài học: trước khi đăng nhập lại 1 nick "Login expired" lặp, XEM ảnh lỗi login (loi-profile-<id>.jpg) hoặc post_history — nếu là ban thì DỪNG (sự cố #12), không retry phí proxy. Phân biệt với #217 (qua được bước login, chỉ kẹt tải Outlook = proxy chậm, không ban).

## 02/12/2026 — schedule_import_channel (nap68.nap) LẬT content_type của lịch sang 'both'
- Đổi kênh 5 nick: đã lưu contentType='short' ở bước 1, nhưng sau nap68.nap (import contentType='both') thì content_type của LỊCH bị đặt về 'both' (split giữ nguyên over=3). Bước BẬT lưu y nguyên cfg sau nạp nên giữ 'both' → 5 nick thành 'both' dù hàng chờ 100% short.
- Bài học: khi đổi/nạp kênh cho nick SHORT, phải RE-SAVE contentType='short' SAU khi nạp (ở bước BẬT), đừng tin KHOA giữ lại. Đã vá tay (fix_ct) + sửa scripts/doi_kenh_5nick_0212.py ép contentType ở bước 4. (Cùng gốc với bẫy flush 30/11 đã ghi.)
