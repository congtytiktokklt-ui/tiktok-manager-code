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

## 02/12/2026 — Lô nick mới login lỗi đồng loạt = nghi nhà mail, không phải ban/proxy
- 50 nick mới (348-397) đăng nhập 0/50, CÙNG lỗi "Hộp thư …nnteam@smvmail.com chưa có thư mã mới (đã bấm gửi lại mã 0 lần)". KHÔNG phải ban (chưa qua bước login), KHÔNG phải proxy chết (không có 407). Nhiều khả năng nhà mail smvmail chưa trả mã / giới hạn cả lô cùng lúc.
- Bài học: khi ≥80%% một lô nick mới lỗi kiểu "hộp thư chưa có mã" → nghi nhà cung cấp mail lỗi/giới hạn CẢ LÔ (đừng retry phí từng nick, đừng mua thêm nick cùng nguồn mail tới khi mail về). Máy đã tự xếp thử lại phase 12; nếu lượt sau vẫn 0 → báo người dùng đổi/đợi nguồn mail. Nên có cảnh báo riêng cho tình huống này.

## 03/12/2026 — Mail khôi phục Microsoft KHÁC domain theo từng lô
- Lỗi "Hộp thư <...>nnteam@smvmail.com chưa có thư mã mới" cho cả 1 lô KHÔNG phải smvmail hỏng — mà có thể lô đó shop đặt mail khôi phục ở domain KHÁC (vd fviainboxes.com). Microsoft màn "Verify your email"/"Almost there" hiện domain thật (che local-part): PHẢI đọc dòng đó để biết đang gửi mã đi đâu, đừng mặc định smvmail.
- Cách kiểm nhanh: mở tay 1 profile → account.live.com/proofs/Add → đọc "Send a code to se*****@<domain>".
- File shop có thể KHÔNG kèm mail khôi phục (chỉ token MsaArtifacts + GUID) → không suy ra địa chỉ fviainboxes được, phải hỏi shop quy ước local-part.

## 03/12/2026 — Đổi hồ sơ bị kẹt vì phụ thuộc kiem_at_trong (WAF)
- 2 tối liền (02/12, 03/12) kiem_at_trong bị TikTok WAF chặn ngay nick đầu → bước D3 hoãn theo → 0 nick đổi, hàng chờ 240+. Luật: bước kiểm phụ (chỉ để tiện) không được chặn bước chính quá 1 lần; lần 2 phải đổi cách (chạy doi_hang_loat tự thử @ thay thế, hoặc chạy ban ngày) và báo.

## 03/12/2026 — Trang đăng nhập Microsoft mới (Fluent UI) phải bấm đúng phần tử tương tác
- Sự cố: tool kẹt ở "Sign in another way" và "Almost there / Send a code to". Các ô chọn (tile) là Fluent Card `div[data-testid=tile]`, nút thật là `span[role=button]` bên trong; chữ "Use your password" lặp ở nhiều lớp (listitem, card, header, link). Code cũ sort theo độ dài rồi bấm phần tử chữ đầu tiên (div listitem) → chỉ dội lên `role=main`, không chuyển trang.
- Luật: khi bấm mục trên trang Microsoft mới, CHỈ nhắm phần tử tương tác thật — querySelector `[role=button],button,a[href],[data-testid=tile]` rồi lọc theo chữ chứa; và bắn đủ chuỗi sự kiện chuột (pointerdown/mousedown/pointerup/mouseup/click), không chỉ `.click()`. Đừng bấm div/span chữ thường rồi `closest()` (dễ trúng container không có handler).
- Trang "Sign in another way" hiện NGẪU NHIÊN (có lúc vào thẳng password) → phải xử lý được, không dựa vào việc nó luôn/không bao giờ xuất hiện.
- Khi cần soi DOM trang kẹt: chạy `chay.py` KHÔNG `--dong-sau` để browser còn mở, rồi dùng browser_eval; xong nhớ browser_close.

## 04/12/2026 — Acc outlook.com của shop (lô uk) luôn thiếu mail khôi phục
- Sự cố: 4 acc @outlook.com trong 2 lô (10uk327 + 5uk480) đều lỗi Phase 1: Microsoft hiện "Verify your email" bắt xác minh mail khôi phục CÓ SẴN (shop đặt) nhưng KHÔNG gửi kèm trong file → tool điền smvmail rồi chờ mã, không bao giờ về → timeout.
- Luật: với acc không có mail khôi phục trong file mà Microsoft bắt "Verify your email" (xac_nhan_mail có ô nhập + mail bị che khác hotmail/smvmail), KHÔNG đoán = smvmail. Coi là acc thiếu mail khôi phục → báo xin shop. Ưu tiên yêu cầu shop giao acc HOTMAIL (kèm mail khôi phục fviainboxes), tránh acc outlook của shop này.
- Mail khôi phục domain lạ (vd dropinboxes.com) phải kiểm còn sống không (DNS) trước khi tính đổi: dropinboxes.com đã chết, không đọc được mã.
- kiem_hotmail (tool_profile/du_lieu.py) đã nới nhận @outlook.com để tạo mail smvmail, nhưng việc đó không cứu được acc bị bắt xác minh mail shop đặt.
- 04/12: Chuyển sổ theo ngày bằng cách tìm "26/11" trong tiêu đề đã kéo nhầm "## Hồ sơ máy (hỏi đáp 26/11/2026)" sang lưu trữ → luôn loại trừ mục "Hồ sơ máy" và xem lại phần đầu file sau khi chuyển.
- 04/12: Prompt task AI chép lại lịch/quyền → lệch dần với thật (giờ 23:00 cũ, "tự xoá 141" đã bị người dùng bỏ 03/12). Giờ chạy + phòng ban chỉ ghi 1 chỗ (00_tong_quan mục 2–3); quyền lấy từ data/cau_hinh.json; viết lại prompt phải đối chiếu memory/cau_hinh.

## 04/12/2026 — Đăng nhập lô tay mà quên sổ nick_moi
- Lô 6t0 (407–466) đăng nhập tay bằng chay.py, nhưng data/nick_moi/trang_thai.json vẫn giữ 10 profile (403, 407–423 lẻ) cho acc lô export c_0312 hỏng, hẹn tự thử lại lúc 18:18 → suýt đăng nhập acc khác đè lên nick vừa vào.
- Bài học: TRƯỚC khi gán profile cho lô tay, đọc data/nick_moi/trang_thai.json (profile nào đang được nick_moi giữ/hẹn thử lại). Đã thêm chốt trong nick_moi.can_dang_nhap: profile đã có acc khác đăng nhập → không thử lại, chuyển can_nguoi_xem.

## 04/12/2026 — kiem_at_trong WAF 3 tối liền
- Đổi hồ sơ: kiem_at bị WAF mà doi_hang_loat vẫn đổi được (tối 04/12 #5 OK ngay) → WAF chỉ chặn trang kiểm @, không chặn sửa hồ sơ. Từ nay WAF ở kiem_at thì bỏ qua bước kiểm, chạy thẳng doi_hang_loat.

## 05/12 — Đề xuất cũ nằm trong cho_duyet có thể đã lỗi thời
- `doi_kenh_0412` đề xuất đổi kênh 12 nick, nhưng 10 nick trong đó đã chết và đã chuyển sang folder 4 (tắt lịch) từ 03/12. Trước khi làm một đề xuất đã duyệt, phải đọc lại DB (folder, enabled, da_ban) và bỏ nick đã tắt/bán. Phòng Nội dung khi lập đề xuất cũng phải lọc folder 3/4 + lịch tắt.
- Proxy YouTube app v3.4.20: chỉ cần mở trang Proxy YouTube + nút "Kiểm tra" là hồi sinh (bản 3.4.17 phải cắt/dán). Khi app lên bản mới, thử lại các cách "app không làm được" trước khi giữ cách tay.

## 05/12 — Kiểm tên hiển thị trong DB: khoá là `nickName` (N hoa)
- tiktok_account.user lưu tên ở `nickName`, không phải `nickname` → đọc sai khoá thì cả 40 nick "hỏng" giả. So tên luôn dùng `u.get("nickName")`.

- 06/12: Đổi/nhận file acc của shop thì PHẢI kiểm cột mail khôi phục (cột 7) có vào file lô không (`grep -c email_khoi_phuc data/lo_*.json`). nick_moi.py từng bỏ cột này → 50 nick đăng nhập 0/50, tốn cả ngày. Gặp "chưa có thư mã" thì việc đầu tiên: so mail Microsoft gửi mã tới (che *** trong ảnh lỗi) với hộp tool đang đọc.

## 06/12 — Đọc file đo phải lấy dòng MỚI NHẤT mỗi nick
Nghe có vẻ "147 nick lỗi" nhưng đó là dòng lỗi cũ đã được đo lại thành công. Đếm dòng thô ≠ đếm nick. Trước khi kết luận "dữ liệu thiếu", gom theo nick (dòng đọc được mới nhất) rồi mới đếm; và đừng nói web/phiên "sai" khi chưa kiểm lại bằng số gốc.
