# 02 — Setup acc: tìm kênh nguồn → lên lịch đăng → đổi tên/@/bio/avatar

Thứ tự cho 1 lô acc mới: đăng nhập xong (file 01) → tìm/chọn kênh nguồn → lưu lịch TẮT + nạp video → kiểm → BẬT lịch → (≥ 1 ngày sau) đổi hồ sơ.

---

## 2.1 Tìm link kênh YouTube nguồn

### Nghiên cứu theo đề bài (Gemini YT)
- **Khi tìm CHỦ ĐỀ / ngách mới cho kênh** (và chỉ lúc đó): đọc trước `C:\code\du-an-tool-profile v2\tai_lieu\dieu_khoan_tiktok.md` (điều khoản TikTok tóm tắt, tự cập nhật ngày 1 hằng tháng) — nhất là mục AI, nội dung không nguyên bản, tin sai. Việc khác không cần đọc file này.
- Giữ người, sự kiện, chủ đề và kiểu nội dung người dùng yêu cầu. Nếu có nhiều ý, tìm lần lượt xen kẽ. Cho nghiên cứu cả podcast, streamer, người nói trước máy quay, review phim. Cảnh báo rủi ro riêng, không tự chuyển sang chủ đề khác.
- Người dùng dán link/@ kênh → `hieu_viec` mở kênh thật (tiêu đề, thẻ, xem 2 phút video) rồi mới tìm kênh cùng kiểu; không đoán theo tên kênh. Không mở được link thì báo lỗi, không tìm mò. Kênh ứng viên bị lọc theo tiêu đề thật trước khi xem video.
- Việc người dùng giao chạy Gemini 4 bằng tài khoản Pro (`agy`) ở mọi bước, trần riêng `AGY_GIAO_TRAN_NGAY`; việc nền dùng `AGY_VIDEO_TRAN_NGAY`. Gói API miễn phí 20 lượt/ngày chỉ là dự phòng. Kiểm đăng nhập `agy` qua SSH luôn sai, hỏi web của máy đó.
- **Gemini tự lướt YouTube (25/12, `scripts/luot_youtube.py`)**: việc giao trên web chạy tối đa 3 đợt, mỗi đợt Gemini tự chọn tìm / vuốt bảng tin Shorts / mở kênh / xem video / đọc bình luận, biết vì sao kênh đợt trước bị loại rồi đổi hướng; dừng khi đủ 6 kênh hoặc quá 25 phút; cuối cùng viết `bai_hoc` hiện trên web. Gõ "lướt youtube" = lướt tự do. Muốn Gemini giỏi hơn thì sửa `CACH_LAM` (cách nghĩ), đừng thêm luật cấm.
- **Thể thao, cắt phim, nội dung trẻ em (25/12, người dùng: "vẫn làm, nhưng có ngách dễ gãy nên cần chú ý")**: việc giao trên web KHÔNG loại 3 loại này nữa, chỉ gắn "⚠ Ngách dễ gãy" (`de_gay`: Gemini thấy trong video + `loc_noi_dung.de_gay` theo tên/tiêu đề). Người dùng bấm Dùng → kênh có `nguoi_chon`, kho không chặn vì 3 loại này. Kho tự động ban đêm (duyệt chiều 25/12) cũng nhận 3 loại này nhưng KHÔNG lấy ngách dễ gãy, và chỉ vào kho sau khi Gemini xem video theo luật mới (`da_xem.luat` ≥ 2512; mỗi đêm tối đa 15 kênh/máy). Mở lại kênh từng bỏ: ghi `mo_lai` trong kho_kenh_duyet.json, không xoá tay (máy kia sẽ kéo về). Kênh Gemini đề xuất được tìm TikTok theo tên + Gemini so hồ sơ (`soat_tiktok_ten`) TRƯỚC khi hiện để chọn. Vẫn loại hẳn: hình trẻ em thật bị gợi dục, làm nhục, gặp nguy hiểm.
- Muốn kết luận đúng đề cần 2 video khác nhau có bằng chứng đúng đề; 2 video trái nhau thì xem thêm video thứ 3 rồi theo số đông. Lệch đề thì loại khỏi lần tìm đó. Thiếu dữ liệu thì báo chưa kiểm được. Điểm tiềm năng không thay thế bằng chứng.
- Chỉ tham khảo khi đúng đề nhưng vướng điều kiện nguồn, có rủi ro sử dụng lại hoặc đã có trong dữ liệu. Không đưa các kết quả này vào kho. Kênh mới do người dùng giao nghiên cứu chờ chọn trên web, sau đó vẫn qua bộ lọc kho. Các kết quả cũ chưa kiểm độ đúng đề cần xem lại.
- Chạy thử `py -X utf8 scripts/gemini_youtube.py tim-chu-de --chu-de "<ý gốc>" --so 2`. Tìm nguồn tự động ban đêm là luồng riêng.

### Luật chọn kênh để dùng
- Người Mỹ xem hiểu: **tiếng Anh hoặc không lời**. Loại kênh Nam Á (Ấn, Pakistan…), kể cả tiêu đề tiếng Anh nhưng khán giả Ấn.
- **Chưa có TikTok riêng**: trang About không có link TikTok; @ cùng tên trên TikTok không phải tài khoản đang hoạt động; kênh ≥ 100k sub phải qua `kiem_tich_xanh.py` (có TikTok tích xanh / chính chủ ≥ 100k follower thì bỏ).
- **Chỉ nhận Shorts**. Theo `tim_99_link.py` và `tim_link_yt.py`, kiểm ít nhất 41 video dùng được, tối thiểu 10 video đạt 5.000 lượt xem và trung vị từ 5.000. Kho còn kiểm tối thiểu 30 Shorts, ngôn ngữ, khán giả và nội dung. Đọc ngưỡng đang chạy nếu có thay đổi. Không dùng video dài chia phần để bù.
- Ưu tiên nguồn 20.000 đến dưới 100.000 người đăng ký khi chọn trong kho. Xác minh quyền sử dụng nội dung trước khi đăng.
- Bỏ kênh tiêu đề lặp / chỉ có hashtag.
- **Ngách dễ gãy** (giải thể thao lớn có bản quyền như MotoGP, F1, bóng đá giải lớn; cảnh phim hãng lớn; nhân vật thiếu nhi nổi tiếng; clip streamer nổi tiếng): không tự lấy, chỉ dùng khi người dùng tự bấm chọn. Thể thao, cắt phim, trẻ em nói chung vẫn làm (25/12). Tránh: rượu, tin chính trị.
- **Không trùng** kênh nào đang dùng (sổ `data/kenh_youtube.json` + lịch trong app; có máy khác thì cả máy khác).
- Số sub không có trần, nhưng kênh ≥ 100k phải soát tích xanh trước.

### Kiểm tra kho
- Dùng `py -X utf8 scripts/kho_kenh.py cho-duyet 20` để xem mẫu kênh. Luồng tìm nguồn dùng `data/tim_link_99/`. Đừng sửa danh sách từ khóa tìm tự động chỉ vì người dùng muốn nghiên cứu một ý tưởng.
- Người dùng tự đưa danh sách link: vẫn phải soát đủ luật trên (TikTok riêng, trùng, kho) trước khi gán.

- Từ khoá mới + chủ đề mới mỗi đêm: `scripts/nghi_tu_khoa.py` (Gemini Pro, `kho_kenh.py tim` tự gọi lúc 18:30). Chủ đề mới vào `thu_chu_de.json` trạng thái `tim_kenh`.
- Đánh dấu `bo` phải ghi đúng lý do riêng của kênh. Sai nhãn chủ đề thì sửa `kho_kenh_nhan_sua.json`, KHÔNG bỏ kênh (22/12: 59/246 kênh bỏ theo lô nhìn tiêu đề là kênh tốt).

### Kênh đã chết / hết video
- `py -X utf8 scripts/kiem_rieng_tu.py` → kênh nguồn bị riêng tư (403) / bị xoá (404) → cần thay kênh.
- `tinh_hinh_dang_bai.py` có mục "Hết video / còn < 9 video" → thay hoặc nạp thêm kênh trong ngày.

---

## 2.2 Lên lịch đăng

### Luật lịch
- **Số bài/ngày**: nick mới ngâm 1 ngày sau khi gán kênh rồi 1 bài/ngày trong 7 ngày đầu; sạch thì máy tự lên 2 (`tang_bai.py`), nick đang nổ thử 3; bị bóp thì máy hạ về 1 (`dieu_tiet_bai.py`). 2 slot cách nhau ~12 giờ, rải đều cả ngày.
- Hai profile **chung server proxy cách nhau ≥ 60 phút** (luật 16/12, `xep_gio.py`), **chung thành phố ≥ 5 phút**, **mỗi khung 3 phút tối đa 6 bài** toàn máy. Profile bật chia phần tính là chiếm 25 phút.
- Không sửa lịch trong ±15 phút quanh giờ đăng của chính profile đó.

### Cấu hình chuẩn (qua API, `scripts/mcp.py`)
```python
from mcp import may
cfg = {'profile': pid, 'enabled': False, 'youtubeUrl': 'https://www.youtube.com/@Kenh/shorts', 'timeSlots': ['08:15', '20:40'],
       'caption': '', 'hashtags': '', 'contentType': 'short', 'videoSource': 'youtube',
       'useAiContent': True, 'aiTargetLang': 'en', 'postOrder': 'popular', 'minViews': 0, 'maxViews': 0,
       'splitEnabled': True, 'splitMode': 'minutes', 'splitOverMinutes': 3, 'splitPartMinutes': 3, 'splitPartCount': 3,
       'forceMinDuration': False, 'splitRandomOne': True}   # trần 3 phút: ≤3p đăng nguyên, dài hơn lấy 1 khúc 3p
may.json_tool('schedule_save', cfg)                       # 1. lưu TẮT
may.json_tool('schedule_import_channel', {'profile': pid, 'contentType': 'short'}, timeout=120)   # 2. nạp video (chạy nền trong app)
may.json_tool('schedule_get', {'profile': pid})           # 3. đọc lại: so từng trường + đếm video chờ
# 4. bật: schedule_save với y nguyên cfg nhưng 'enabled': True → đọc lại lần nữa
```
- Lô nick mới: máy tự làm bằng `gan_kenh_moi.py`, đoạn trên chỉ để hiểu / sửa lẻ. `contentType` chỉ nhận `"video" | "short" | "both"` (KHÔNG phải `"shorts"`).
- Nick có video tải sẵn trên máy: `videoSource` = `local` và `contentType` = `both` là ĐÚNG (tệp mp4 bị app xếp loại "video"), đừng sửa về `short`.
- `useAiContent` cần token DeepSeek trong app; không có thì app báo `NO_TOKEN` → đặt `False` và tự điền caption/hashtag.
- **Kênh chỉ dùng Shorts**: link `/shorts`, nạp bằng `contentType: 'short'` (app chỉ đọc tab /shorts nhưng vẫn ghi nhãn `video_type='video'` → đừng đếm nhãn để kết luận "lọt video dài"). Nạp bằng `both` làm lịch bị lật sang `both` → phải lưu lại `short` khi bật. Lọt video dài thật thì `schedule_videos` action `clear` rồi nạp lại.
- **Không chạy 2 lượt nạp cùng lúc.** Đang giờ đăng dày mà nạp xong thấy bài lỗi tải mới → dừng nạp (đọc kênh nhiều làm YouTube chặn proxy tải của app).
- Thử tải 1–4 video đầu hàng chờ, hoặc đăng thật 1 bài bằng `schedule_trigger` (ĐĂNG THẬT — hỏi người dùng trước).
- `schedule_enable` bật/tắt **cả máy hoặc cả folder**, không dùng cho từng profile. Bật cả folder phải loại acc đã bán + folder "tắt lịch", bật xong kiểm lại.

### Xếp giờ + kiểm luật
- Xếp giờ: `scripts/xep_gio.py` (đọc docstring). Lô nhỏ: Claude tự chọn giờ trống rồi kiểm.
- Kiểm (chỉ đọc): `py -X utf8 scripts/kiem_gian_cach_0311.py <id,id,...>` → không được có vi phạm mới. Cần `data/nord_thanh_pho_us.json` + `data/sheet_tt_us/nord_host_city.json` (bảng server Nord → thành phố; proxy không phải Nord thì thành phố để trống, chỉ kiểm chung server + khung 3 phút).

### Thay kênh cho profile đang chạy
1 nick: `scripts/doi_kenh_1nick.py` (đọc docstring; THỬ trước, `--that` sau; nick bảo vệ bị chặn). Nick chết view thì `doi_kenh_tu_dong.py` tự làm hằng ngày. Cả lô theo bảng riêng: bản mẫu cũ `scripts/ap_dung_2411.py`. Các bước giống nhau: mỗi nick sao lưu lịch → lưu TẮT kênh mới (giữ giờ cũ) → nạp → kiểm → thử tải → BẬT lại; né ±15 phút giờ đăng. Bảng kế hoạch: `{"<pid>": [ {handle, cid, ten, sub, quoc_gia, link, chia_phan, kho_that, ...} ]}` (phần tử đầu = kênh chính) + file `.tsv` cùng tên (cột: pid, @tiktok, handle, …, link ở cột 7).

### Ghi sổ (bắt buộc)
- Sao lưu rồi ghi `data/kenh_youtube.json` mục `phan_cong`: `{profile_id, tiktok, kenh, channel_id, ten_kenh, sub, ...}` — mỗi kênh chỉ thuộc 1 profile.
- Thêm link vào `data/tim_link_2110/link_DA_DUNG.txt`.
- Ghi `tasks/todo.md` ≤ 3 dòng: lô, dải profile, kết quả (chi tiết từng nick đã nằm trong `kenh_youtube.json`).

---

## 2.3 Đổi tên / @ / bio / avatar

### Luật
- Chỉ đổi ở folder làm việc chính (acc đang nuôi). Acc mới đăng nhập chờ ≥ 1 ngày. Đổi @ khoá 30 ngày, tên khoá 7 ngày.
- Tên ≤ 30 ký tự, bio ≤ 80 ký tự (emoji tính 2–3), @ 2–24 ký tự `a-z 0-9 _ .`.
- Hồ sơ hợp ngách kênh nguồn và ngôn ngữ khán giả; kiểu đặt @/tên/bio **hỏi người dùng** (đưa 3–5 phương án cho họ chọn), không áp kiểu cố định.
- Không trùng: soát gốc @ (bỏ phần đuôi chung, bỏ "s" cuối) và độ giống tên ≥ 0,85 với mọi acc đã có.
- Đổi avatar trước, hoặc cách lần đổi tên/bio ≥ 48 giờ.

### Lệnh
Bảng `.tsv` (dòng đầu tiêu đề, cột **Profile**, **Tên**, **@username**, **Bio**; cách nhau Tab hoặc `|`):
```powershell
py -X utf8 scripts/kiem_at_trong.py data/doi_ho_so_<ddmm>.tsv --ghi      # @ còn trống không; trùng thì thử đuôi "duoi_at_thay_the" (cau_hinh.json, hỏi người dùng)
# Ít profile (1 luồng, nghỉ 60 giây/profile):
py -X utf8 doi_ho_so.py data/doi_ho_so_<ddmm>.tsv --chi-kiem               # điền form rồi Cancel, không lưu
py -X utf8 doi_ho_so.py data/doi_ho_so_<ddmm>.tsv --chi 93                 # đổi thật 1 profile
py -X utf8 doi_ho_so.py data/doi_ho_so_<ddmm>.tsv                          # cả bảng
# Nhiều profile (vài luồng, mỗi acc Nord 1 profile mở một lúc, tự né giờ đăng):
py -X utf8 scripts/doi_hang_loat.py data/doi_ho_so_<ddmm>.tsv --luong 3 [--folder "<tên folder>"]
py -X utf8 scripts/doi_hang_loat.py data/avatar_<ddmm>.txt --avatar --luong 4 --anh <thư mục ảnh <id>.jpg>
# Sau lượt chạy:
py -X utf8 scripts/check_info_lai.py     # cho app cập nhật @ mới (mỗi acc cách nhau >= 60 giây)
py -X utf8 scripts/dem_ho_so.py          # đếm acc đã đổi @/tên/bio
```
- Dừng êm `doi_hang_loat`: tạo tệp `data/DUNG_doi_hang_loat`; **xoá tệp này trước khi chạy lại**.
- Kết quả: `<bảng>.ket_qua.jsonl`; chạy lại tự bỏ profile đã OK. Ô nào đã đúng thì không điền lại.
- "Something went wrong" khi lưu = TikTok chặn sửa hồ sơ acc đó → để yên vài ngày, thử lại bằng mẫu 15–20 acc.
- Không chạy cùng lúc với đăng nhập / soi Studio (luật vàng 1).
