# 02 — Setup acc: tìm kênh nguồn → lên lịch đăng → đổi tên/@/bio/avatar

Thứ tự cho 1 lô acc mới: đăng nhập xong (file 01) → tìm/chọn kênh nguồn → lưu lịch TẮT + nạp video → kiểm → BẬT lịch → (≥ 1 ngày sau) đổi hồ sơ.

---

## 2.1 Kênh YouTube nguồn

### Luật chọn kênh để dùng
- Người Mỹ xem hiểu: **tiếng Anh hoặc không lời**. Loại kênh Nam Á, kể cả tiêu đề tiếng Anh mà khán giả Ấn.
- **Chỉ Shorts.** Tối thiểu 30 Shorts trong kho; tìm mới cần ≥41 video dùng được, ≥10 video đạt 5.000 view, trung vị ≥5.000 (ngưỡng đang chạy nằm trong `tim_99_link.py`, `tim_link_yt.py`). Không lấy video dài chia phần để bù.
- **Việc người dùng giao Gemini dùng mức nới** (29/12, `tim_link_yt.NOI`): ≥30 video, trung vị ≥3.000, TikTok cùng tên gần như bỏ trống vẫn đưa ra, kèm dòng "⚠ Lưu ý" để họ tự chọn. Kho đêm giữ mức cũ.
- **Ưu tiên 20.000 – dưới 100.000 người đăng ký.** Kênh ≥100k phải qua `kiem_tich_xanh.py` trước.
- **Chưa có TikTok riêng:** trang About không có link TikTok; @ cùng tên trên TikTok không phải tài khoản đang hoạt động của họ.
- **Không trùng** kênh đang dùng ở bất kỳ máy nào (lịch trong app + `data/kenh_youtube.json`).
- Bỏ kênh tiêu đề lặp, chỉ có hashtag, rượu, tin chính trị, tin giả. Tìm chủ đề/ngách mới thì đọc trước `tai_lieu/dieu_khoan_tiktok.md` (mục AI, không nguyên bản).
- Chủ đề LỚN không bao giờ bỏ, chỉ bỏ ngách/kênh xấu. Thể thao, cắt phim, trẻ em **vẫn làm** (người dùng 25/12). **Ngách dễ gãy** (giải thể thao lớn có bản quyền, cảnh phim hãng lớn, nhân vật thiếu nhi nổi tiếng, clip streamer nổi tiếng): máy không tự lấy, chỉ dùng khi người dùng tự bấm chọn. Loại hẳn: trẻ em thật bị gợi dục, làm nhục, gặp nguy hiểm.
- Người dùng tự đưa link: vẫn soát đủ các luật trên trước khi gán.

### Người dùng giao Gemini nghiên cứu
- Giữ ĐÚNG đề (người, sự kiện, kiểu nội dung). Có rủi ro thì cảnh báo riêng, không tự chuyển đề. Dán link/@ → mở kênh thật rồi mới tìm kênh cùng kiểu; không mở được thì báo lỗi.
- Chạy: `py -X utf8 scripts/gemini_youtube.py tim-chu-de --chu-de "<ý gốc>" --so 2`, hoặc trên web: Nghiên cứu → Gemini (tìm kênh + chat).
- Gemini tự lướt YouTube tối đa 3 đợt / 25 phút (`luot_youtube.py`), tự chạy bộ lọc thật ngay lúc lướt (lệnh `kiem`), tìm thẳng kênh (`tim_kenh`), lần sang kênh cạnh (`hang_xom`).
- Ra 0 kênh → đọc `thong_ke` + `loai_som` của việc trong `hang_doi.json` xem rơi ở đâu trước khi kết luận "hết kênh"; mục `kho_co` là kênh đúng đề có sẵn trong kho. Kết quả kém → sửa `CACH_LAM` (cách nghĩ), đừng thêm luật cấm.
- Đúng đề cần 2 video có bằng chứng; trái nhau thì xem video thứ 3. Lệch đề thì loại. Thiếu dữ liệu thì báo chưa kiểm.
- Việc giao dùng tài khoản Pro (`agy`), hai máy CHUNG hạn mức: 1 việc ≈ 5% hạn mức tuần. Xem hạn mức thật bằng `agy usage --json`. API miễn phí 20 lượt/ngày chỉ dự phòng.
- Kênh tìm được chờ người dùng bấm Dùng trên web, sau đó vẫn qua bộ lọc kho. Nghiên cứu KHÔNG cho phép tự gán kênh, đổi lịch, đổi hồ sơ.

### Kho kênh (máy tự tìm mỗi đêm)
- 18:30 `kho_kenh.py tim` (từ khoá mới do `nghi_tu_khoa.py`) → 22:30 Gemini xem video → 01:30 soát tích xanh. Xem mẫu: `py -X utf8 scripts/kho_kenh.py cho-duyet 20`.
- Kho đêm nhận thể thao/phim/trẻ em nhưng không lấy ngách dễ gãy, và chỉ sau khi Gemini xem video theo luật mới (`da_xem.luat` ≥ 2512).
- Đánh dấu `bo` phải ghi lý do riêng của kênh đó. Sai nhãn chủ đề → sửa `kho_kenh_nhan_sua.json`, KHÔNG bỏ kênh. Mở lại kênh từng bỏ: ghi `mo_lai` trong `kho_kenh_duyet.json`, không xoá tay (máy kia sẽ kéo về).
- "Hết kênh" → đếm rơi ở từng bộ lọc của `kho_kenh.kho()` trước khi đi tìm thêm.

### Kênh chết / hết video
- `py -X utf8 scripts/kiem_rieng_tu.py` → riêng tư (403) / bị xoá (404) → thay kênh.
- Trước khi nói "hết video": `py -X utf8 scripts/kenh_con_video.py <pid>` (đọc thẳng YouTube). Không đọc được = chưa biết, giữ kênh.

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
1 nick: `scripts/doi_kenh_1nick.py` (đọc docstring; THỬ trước, `--that` sau; nick bảo vệ bị chặn). Nick chết view thì `doi_kenh_tu_dong.py` tự làm hằng ngày. Cả lô theo bảng riêng: bản mẫu cũ `scripts/ap_dung_2411.py` (dạng bảng xem docstring). Thứ tự an toàn: thử tải kênh mới TRƯỚC → sao lưu lịch → lưu TẮT kênh mới (giữ giờ cũ) → nạp → kiểm → BẬT lại; né ±15 phút giờ đăng.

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
- Tên/@ KHÔNG chứa tên người hay tên kênh nguồn (#13 bị ban mạo danh, 09/12).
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
