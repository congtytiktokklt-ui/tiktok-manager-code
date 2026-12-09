# REA — Luồng ĐĂNG VIDEO của Tiktok Manager 3.4.20

> Ngày khảo sát: 08/12/2026. Máy: M2. App: Tiktok Manager 3.4.20 (Rust + Tauri 2). Chỉ đọc: MCP schema, DB `profiles.db` (mode=ro), log `app.log`, chuỗi binary.
> Tài liệu liên quan: `01_REA_lich_dang.md`, `02_REA_api_sql_bang_chung.md` (API/SQL/offset/bằng chứng), `../nord/00_REA_nord_tiktok_manager.md`.

---

## 0. Tóm tắt 12 dòng

1. Có **2 đường đăng**: (a) **API** (HTTP, không mở Chrome, cần license VIP) và (b) **browser** (mở Chrome của profile, dùng giao diện TikTok web).
2. Nguồn video: **link YouTube** hoặc **file mp4** trên máy. M2 hiện dùng 100% YouTube.
3. Trước khi đăng, app **tải video** qua chuỗi fallback: **tải trực tiếp → VISIONOS (link tươi) → dlsrv → yt-dlp → yt_scraper**; tải 16 luồng, mảnh 6MB; tách audio rồi mux.
4. **Render** bằng ffmpeg: dựng 9:16 (1080×1920), overlay tiêu đề, crop giữa, trim, nhạc nền (replace/mix), cover; có chế độ **direct** (đăng file y nguyên).
5. **Chia phần**: `splitMode=count|minutes`, `splitPartMinutes`, `splitPartCount`, `splitOverMinutes`; `splitRandomOne=true` = **chỉ đăng 1 phần ngẫu nhiên mỗi slot**, `false` = đăng tuần tự tất cả phần.
6. **Content AI**: DeepSeek, 8 ngôn ngữ; nếu lỗi/không token → **dùng tiêu đề gốc**. M2: **411–412 lần (tùy snapshot) đều lỗi `NO_TOKEN`, 0 lần thành công**, nên caption = title, hashtag chỉ lấy từ cấu hình lịch.
7. **Đăng API**: kiểm session (vùng FR/GB), upload theo chunk, chờ TikTok xử lý, tạo bài, trả URL video.
8. **Dependency quan trọng**: API đăng dùng **service ký web `https://sign.ngon.dev/sign`**. Service lỗi → 502/530, bài fail (**5/412 lần**).
9. **Dọn dẹp**: xoá file render sau upload; tuỳ chọn `deleteAfterUpload` xoá video gốc.
10. **Hàng đợi**: `channel_videos` (queue lịch) và `scheduled_posts` (Lịch tháng MP4). M2 dùng `channel_videos`.
11. **Chống trùng**: `UNIQUE(profile_id, video_id)` + không retry nếu đã lên ít nhất 1 phần; `posted_videos` và `dedup_watch/log` **không dùng** cho đăng lịch.
12. **Số liệu M2 (snapshot 19:20)**: **412 bài (393 OK / 19 lỗi)**, **398 lần đăng API**; **13 lỗi tải video**, **5 lỗi service ký**, **1 lỗi proxy 407**. `post_video` **không được script nào gọi** — M2 đăng 100% bằng scheduler nội bộ.

---

## 1. Bề mặt MCP (tool đăng video)

### 1.1. `post_video` — đăng 1 video cho 1 hay nhiều profile

Tham số chính:

| Nhóm | Tham số | Ý nghĩa |
|---|---|---|
| Đích | `profiles: [id...]` | Mỗi profile là 1 bài riêng |
| Nguồn | `youtubeUrl` **hoặc** `localFile` | Bắt buộc một trong hai |
| Nội dung | `title`, `caption`, `hashtags`, `coverPath` | Title overlay; caption/hashtag bài đăng |
| Nhạc | `bgMusicPath`, `bgMusicMode` (`replace`/`mix`) | Thay/trộn nhạc nền |
| Cắt | `trimStart`, `trimEnd`, `cropCenter` | Cắt giây đầu/cuối; crop giữa 9:16 |
| Render | `renderMode` (`render`/`direct`) | `direct` chỉ dùng với `localFile` |
| Đăng | `uploadMode` (`api`/`browser`) | `api` mặc định với VIP; `browser` mở Chrome |
| AI | `aiContent`, `aiLanguage`, `sourceTitle`, `sourceDescription` | Tạo lại Title/Caption/Hashtag bằng DeepSeek trước khi đăng |
| Chờ | `wait` (mặc định true) | Chờ xong hay trả `jobId` ngay |

Ghi chú:
- `post_video` **là hành động công khai, khó gỡ**; tool tự mô tả yêu cầu xác nhận.
- Trả kết quả từng profile hoặc `jobId` nếu lâu; theo dõi bằng `get_job`.
- Cần license + ffmpeg/yt-dlp sẵn sàng.
- **Kiểm tra đầu vào** (chuỗi binary): `Cần youtubeUrl hoặc localFile`; `renderMode "direct" chỉ dùng được với localFile`; `Đăng API chỉ dành cho license VIP — dùng uploadMode "browser"`; `aiContent cần sourceTitle (hoặc youtubeUrl lấy được tiêu đề)`.
- **Không script nào trong repo gọi `post_video`/`schedule_trigger`** — M2 đăng 100% bằng scheduler (`post_history.source='scheduler'`). `post_video` là đường thủ công/MCP.

### 1.2. Các tool phụ

| Tool | Chức năng |
|---|---|
| `post_status` | Trạng thái task render/đăng: `waiting/running/done/error`; lọc theo `taskId`/profile |
| `post_history` | Lịch sử bài đã đăng/lỗi của 1 profile; lọc `result`, `search`, `limit` |
| `check_post` | Đọc danh sách video đã đăng qua API TikTok (không mở trình duyệt); trả `awemeList` với `awemeId/desc/createTime/play/like/comment/share/save/region/shadow/shadowReason/riskWarn/penaltyFlag/groupId/duration` |
| `generate_content` | Sinh Title/Caption/Hashtag bằng DeepSeek; M2 thiếu token trả lỗi `Chưa cấu hình token DeepSeek — vào Cài đặt → AI để nhập.` |
| `video_revenue` | Doanh thu Creator Rewards theo từng video trong tháng |
| `get_job` / `list_jobs` / `cancel_job` | Theo dõi/dừng việc nền |
| `profiles_set_last_posted` | Chỉ đặt nhãn "đăng gần nhất", không đăng |

### 1.3. Lệnh nội bộ trong binary (UI dùng, không expose MCP)

| Nhóm | Lệnh (suy ra từ chuỗi, có thể bị cắt) |
|---|---|
| Render/đăng | `render:post-by-link`, `render:post-by-link-parts-cancel`, `render:parts-progress`, `render:parts-done`, `render:merge-links`, `render:title-fit`, `render:batch-progress`, `render:batch-log`, `render:preview-frame`, `render:import-local-preview`, `render:stop-task` |
| Tải/nhạc | `post:download`, `post:download-progress`, `music:favorite-add/remove` |
| Lịch sử/trạng thái | `post:history`, `post:live-status`, `post:list-channels`, `post:save-config`, `post:set-profile-enabled`, `post:profile-stats` |
| Lịch tháng | `calendar:create`, `calendar:inspect`, `calendar:post-now`, `calendar:scan-folder`, `calendar:update`, `calendar:yt-info`, `calendar:yt-load`, `calendar:tiktok-calendar`, `calendar:tiktok-download`, `calendar:cancel-*` |

> Đây là các lệnh frontend gọi backend; MCP chỉ expose một phần (`post_video`, `post_status`, `post_history`…).

---

## 2. Mô hình dữ liệu

### 2.1. `post_history` — lịch sử đăng

```sql
CREATE TABLE post_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id INTEGER NOT NULL,
  video_id TEXT DEFAULT '',
  video_url TEXT DEFAULT '',
  title TEXT DEFAULT '',
  caption TEXT DEFAULT '',
  hashtags TEXT DEFAULT '',
  source TEXT DEFAULT '',
  result TEXT NOT NULL,       -- success | failed
  error TEXT DEFAULT '',
  posted_at TEXT NOT NULL
);
```

- `source` trên M2: **100% `scheduler`** (không phải `post_video` tay).
- `title`/`caption` thường trùng tiêu đề YouTube; `hashtags` chỉ có khi cấu hình lịch đặt.
- `video_id` là ID YouTube; cho phép đối chiếu trùng.

### 2.2. `channel_videos` — hàng đợi video của lịch

```sql
CREATE TABLE channel_videos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id INTEGER NOT NULL,
  video_id TEXT NOT NULL,
  video_url TEXT NOT NULL,
  title TEXT DEFAULT '',
  published_at TEXT DEFAULT '',   -- thực tế '' hoặc 'NA'
  video_type TEXT DEFAULT 'video',-- video | shorts
  status TEXT DEFAULT 'pending',  -- pending | posting | posted | error
  posted_at TEXT,
  source TEXT DEFAULT 'youtube',  -- youtube | local
  local_path TEXT DEFAULT '',
  render_mode TEXT DEFAULT 'render',
  attempts INTEGER DEFAULT 0,
  duration_sec INTEGER DEFAULT 0, -- thực tế 0 (đo lúc đăng)
  auto INTEGER DEFAULT 0,
  auto_channel_id INTEGER DEFAULT 0,
  view_count INTEGER DEFAULT 0,
  sort_seq INTEGER DEFAULT 0,
  UNIQUE(profile_id, video_id)
);
```

- `status='posting'` là trạng thái tạm khi job đang chạy; app có recovery cho dòng kẹt.
- `auto=1` dành cho kênh tự động đăng (autopost); M2 **0 dòng auto=1**.
- `sort_seq` là thứ tự nhập; `view_count` dùng cho `postOrder=popular`.

### 2.3. `scheduled_posts` — Lịch tháng MP4 (khác lịch ngày)

```sql
CREATE TABLE scheduled_posts (
  id, batch_id, profile_id, local_path, title, duration_sec,
  scheduled_at INTEGER,            -- mili-giây epoch
  upload_mode TEXT DEFAULT 'api',  -- api | browser
  render_mode TEXT DEFAULT 'render',
  use_ai, ai_lang, caption, hashtags,
  status TEXT DEFAULT 'pending',   -- pending | posting | posted | error | missed
  attempts, error, posted_at, created_at,
  source, video_url, video_id, render_style, publish_at, delete_after
);
```

- Đây là **"Lịch tháng"**: mỗi dòng = 1 file MP4 đăng cho 1 nick vào 1 thời điểm cụ thể.
- `scheduled_at` = **mili-giây epoch**; `publish_at` = **native TikTok schedule_time (giây)**, NULL = app tự canh giờ; native chỉ nhận mốc trong **[15 phút, 30 ngày]**.
- `missed` = app tắt quá giờ; chờ "Đăng bù" (thủ công).
- M2: **0 dòng** — không dùng.
- Bảng `schedule_batches` (id, name, created_at) đi kèm; M2 0 dòng.

### 2.4. `posted_videos`, `dedup_watch`, `dedup_log`

| Bảng | Vai trò thật |
|---|---|
| `posted_videos(profile_id, video_id)` | **0 dòng** — legacy, không dùng cho dedupe đăng lịch |
| `dedup_watch` | Theo dõi nick để **tự xoá video trùng trên TikTok** (group_id ≠ aweme_id trong 48h) — 0 dòng |
| `dedup_log` | Log xoá video trùng — 0 dòng |

Chống trùng đăng lịch thật nằm ở `UNIQUE(profile_id, video_id)` + logic "đã lên phần nào thì không retry".

---

## 3. Quy trình đăng từng bước (theo log thật)

### 3.1. Chọn nguồn và tải video

Log chuỗi thực tế:

```
[Scheduler] 🧲 Tự trích link tươi (VISIONOS)...
[Scheduler]    ✅ VISIONOS: 1080p itag=... + audio itag=...
[Scheduler]    ⬇️ Tải video (16 luồng · mảnh 6MB)...
[Scheduler]    ⬇️ Tải audio (16 luồng · mảnh 6MB)...
[Scheduler]    🔗 Mux video+audio (copy, không encode) → input_raw.mp4...
```

Fallback **đúng thứ tự** (sửa theo bằng chứng binary/offset `0x02084148`, `0x020842c0`, `0x020893fe`):
1. **Tải trực tiếp** từ `video_url`/`audio_url` JSON đã trích sẵn (`⚡ Tải TRỰC TIẾP...`).
2. **VISIONOS** — tự trích link tươi từ YouTube (player). Có thể gặp:
   - `Sign in to confirm you're not a bot` (86 dòng).
   - `This video is not available` (14 dòng).
   - Tổng `VISIONOS /player không OK` = **102 dòng**.
3. **dlsrv** — dịch vụ tải (Cloudflare + cap token); có thể `SESSION_NOT_READY` (59 lần) hoặc `HTTP 401/403/429`.
4. **yt-dlp** — fallback; có thể trả 0 video.
5. **yt_scraper** — fallback cuối khi yt-dlp 0 video.
6. **Proxy YouTube**: pool 20 proxy; nếu tất cả chết → **tạm dùng IP máy**. Tổng **95 lần** "cả N proxy đều không dùng được" (80 lần pool 20 + 15 lần pool 10).

Chi tiết:
- Tải **16 luồng**, mảnh **6MB**, video và audio riêng, mux `copy` (không encode lại).
- Có `⏳ Chờ slot tải dlsrv (tránh 429 khi nhiều cửa sổ)` — giới hạn tải đồng thời.
- Lỗi tải → video về `pending` để thử slot sau; nếu quá số lần → `error`.

### 3.2. Render

- ffmpeg dựng **1080×1920** (9:16), CFR, `setsar=1`; video ngang:
  - `cropCenter=true`: cắt cột giữa 9:16.
  - `cropCenter=false`: scale giảm + pad đen.
- **Title overlay** bằng PNG sinh từ font (Montserrat/Noto/Emoji); có `render:title-fit`.
- **Cover**: sinh `cover.png` từ khung + title; `coverPath` cho phép thay.
- **Cắt**: `trimStart`/`trimEnd`; nhiều đoạn trim được gộp.
- **Nhạc nền**:
  - `replace`: tách nhạc/lời bằng model (`[sep-model]`), bỏ nhạc gốc, giữ lời/tiếng động, chèn nhạc mới; anti-ACR `rubberband` + `loudnorm`.
  - `mix`: `amix` nhạc mới + tiếng gốc, có volume riêng.
  - Không tách được → trộn nhạc mới với tiếng gốc.
- **`forceMinDuration`**: `🔁 Ép ≥60s: lặp ×N` nếu video ngắn (hợp Creator Rewards).
- **`render_style=subseg`** (46/46 lịch M2): dò chuyển cảnh (`scdet`), chia đoạn nhỏ, đổi speed/zoom/pitch nhẹ rồi nối — tạo bản khác gốc; có `pure` (giữ nguyên + khung 9:16) chưa rõ khác biệt.
- **Encoder**: ưu tiên NVENC (GPU), fallback CPU `libx264`; GPU lỗi 3 lần liên tiếp → chuyển hẳn CPU đến khi restart app.
- **Tự kiểm output**: start_time=0, CFR, có audio AAC 44100/2ch, A/V khớp, không hình bệt/đen; lỗi → `❌ Render ra file KHÔNG DÙNG ĐƯỢC`.
- **`renderMode=direct`**: không dựng lại, copy file gốc (`direct_*.mp4`).
- **Cache**: `preview_cache\<hash>_h1080.mp4` dùng chung giữa job; job khác cùng video chờ dùng chung.
- Output: `render_output\video_<epoch_ms>_<8hex>.mp4`; **xoá sau upload**.
- Log mẫu: `✔ TikTok đã nhận video (1080x1920 · 17.3s)`.

### 3.3. Chia phần (split)

Tham số:
- `splitEnabled`: bật chia.
- `splitMode`:
  - `count`: chia đúng `splitPartCount` phần bằng nhau.
  - `minutes`: chỉ chia khi video dài hơn `splitOverMinutes`; mỗi phần ~`splitPartMinutes`.
- `splitRandomOne`:
  - `true`: **chỉ đăng ngẫu nhiên 1 phần** mỗi slot.
  - `false`: **đăng tuần tự tất cả các phần** tại slot.
- `forceMinDuration`: ép >1 phút.

Hành vi chuỗi phần (từ log/strings):
- `✂️ N phần (đăng tuần tự)`.
- Nếu 1 phần lỗi: `DỪNG chuỗi, bỏ N phần sau`.
- Nếu **chưa phần nào lên**: video về `pending` để thử lại.
- Nếu **đã lên ít nhất 1 phần**: `KHÔNG tự thử lại (tránh đăng trùng) → 'error'`.
- Profile đang đăng dở chuỗi phần: slot sau **chờ tối đa N phút** cho chuỗi xong.

M2:
- 45/46 lịch `splitRandomOne=1`; 1 lịch `=0`.
- `splitMode=minutes`: 42 lịch `splitOver=2`, 4 lịch `splitOver=3`; `partMinutes` 1.5 (42), 2.0 (1), 3.0 (3); `partCount=3`.
- Vì `randomOne=1`, mỗi slot đăng **1 bài** (không phải 3); dữ liệu: tối đa **2 bài/profile/ngày**, không có 3.

### 3.4. Content AI

- `useAiContent`/`aiContent` gọi DeepSeek, 8 ngôn ngữ: ja/en/ko/de/fr/pt/es/it.
- Log M2: 411–412 lần (tùy snapshot), 0 lần thành công:
  ```
  🪄 Đang tạo content AI (DeepSeek, en)...
  ⚠️ DeepSeek content lỗi: NO_TOKEN
  ⚠️ Tạo content AI lỗi — dùng tiêu đề gốc
  ```
- Vì `config.deepseek_api_token` rỗng, caption = title; hashtags chỉ lấy từ `profile_schedules.hashtags` (nếu có).
- Nếu có token, AI ghi đè title/caption/hashtag trước khi đăng.

### 3.5. Upload

#### API (M2 dùng)
```
[Upload] 🔌 Đăng API (không mở trình duyệt)…
[Upload] 🔑 Kiểm tra phiên đăng nhập…
[Upload] ✓ Phiên hợp lệ (vùng FR)
[Upload] ⬆ Đang upload 98.5MB…
[Upload] ⬆ Upload 25% / 50% / 75%
[Upload] ✔ Upload xong 98.5MB trong 11.5s (8.6 MB/s)
[Upload] ⏳ TikTok đang xử lý video…
[Upload] ✔ TikTok đã nhận video (1080x1920 · 17.3s)
[Upload] 📤 Đang đăng bài…
[Upload] ✅ Đã đăng: https://www.tiktok.com/video/<id>
```
Các bước thật (binary `src\post\api_post.rs`):
1. Kiểm session: `GET https://www.tiktok.com/api/v1/video/upload/auth/?aid=1988`; dùng cookie DB/Chrome; thiếu `sessionid` → `⚠ Thiếu cookie đăng nhập`.
2. `ApplyUploadInner` (`/top/v1?Action=ApplyUploadInner...`) lấy `UploadNodes/StoreInfos/StoreUri/UploadHost`; ký AWS4.
3. Upload từng chunk (`x-part-number`, `x-part-offset`, `content-crc32`); retry khi mạng chập chờn/`ERR_CANCELED`/chậm.
4. Chờ TikTok xử lý; retry khi lỗi tạm thời; video lớn chờ tiếp.
5. POST `https://www.tiktok.com/tiktok/web/project/post/v1/...` với `X-Bogus`/`X-Gnarly` lấy từ **`https://sign.ngon.dev/sign`**. Đây là **single point of failure**.
6. Trả URL `https://www.tiktok.com/video/<id>`; xoá file render.

- **Service ký web lỗi thực tế**: `HTTP 502` (1), `HTTP 530` (3), `không kết nối được` (1) = **5 lần**.
- Lỗi session/proxy: `proxy authorization required` (1 lần, 407).
- Sau upload: `[Upload] Deleted rendered file: ...`.
- Nếu bài được hẹn giờ native: `⏰ Đã hẹn giờ đăng — TikTok sẽ tự đăng vào giờ đã đặt.` (`publish_at`/`schedule_time` chỉ nhận trong **[15 phút, 30 ngày]**).

#### Browser (khi không VIP hoặc chọn browser)
- Mở Chrome của profile, vào `https://www.tiktok.com/tiktokstudio/upload?from=creator_center&tab=video`.
- Bơm file vào `input[type=file][accept*=video]` (không hộp thoại Windows); retry nếu editor không load.
- Chờ caption editor (`div.public-DraftEditor-content`), paste caption/hashtag bằng `ClipboardEvent`.
- Chờ cover thumbnail ready; chờ nút Post `button[data-e2e="post_video_button"]` chuyển enabled rồi bấm.
- Xác nhận URL rời `/upload`; nếu mất kết nối trước xác nhận: **`⚠ Không rõ bài đã lên chưa — kiểm tra kênh TikTok, KHÔNG tự đăng lại`**.
- Phát hiện modal vi phạm → `🚫 Video vi phạm chính sách TikTok — không đăng được!`.
- Chậm hơn API; phụ thuộc UI TikTok; dễ gặp thay đổi giao diện.
- Nếu bật `upload_bypass`, Chrome được thêm `--proxy-bypass-list` cho các host `*-up*.tiktokcdn*` (upload CDN đi thẳng, không qua proxy). M2: 122/122 profile `upload_bypass=0`.

### 3.6. Sau đăng

- Ghi `post_history` (success/failed, error, posted_at).
- Cập nhật `channel_videos.status='posted'` + `posted_at`.
- Xoá file render; nếu `deleteAfterUpload` thì xoá video gốc.
- Nếu lỗi: `attempts++`; quá max → `error`; nếu chưa lên phần nào → `pending` để slot sau thử lại.

---

## 4. Trạng thái, retry, lỗi

### 4.1. Trạng thái

| Nơi | Giá trị |
|---|---|
| `post_status` | waiting / running / done / error |
| `channel_videos.status` | pending / posting / posted / error |
| `scheduled_posts.status` | pending / posting / posted / error / missed |
| `post_history.result` | success / failed |

### 4.2. Retry

- Lỗi tải/render: video về `pending` để thử slot sau (log `↻ Video DB id=... về 'pending' để thử lại slot sau`).
- Quá số lần: `⛔ Video DB id=... parked as 'error' after max attempts` (số max chưa xác định; dữ liệu hiện attempts ≤1).
- Lỗi sau khi đã lên ≥1 phần: **không retry** (tránh trùng) → `error`.
- `schedule_videos action=reset-errored`: đưa video lỗi về `pending`, `attempts=0`.
- **Lưu ý**: `schedule_videos action=clear` xoá **tất cả** dòng `channel_videos auto=0` của profile, **kể cả `posted`** (chỉ còn `post_history`).
- Calendar: quá giờ khi app tắt → `missed`; người dùng bấm "Đăng bù".

### 4.3. Lỗi thực tế M2 (19 lỗi)

| Nhóm | Số lần | Ví dụ |
|---|---:|---|
| Tải video thất bại (VISIONOS/dlsrv/yt-dlp/direct) | **13** | `❌ Không thể tải video — tải trực tiếp, dlsrv lẫn yt-dlp đều thất bại!` |
| Service ký web | **5** | HTTP 502 (1), 530 (3), `sign.ngon.dev` không kết nối (1) |
| Proxy/session | 1 | `tunnel error: proxy authorization required` |

Phân nhóm lỗi vận hành (theo `scripts/tinh_hinh_dang_bai.py`):
1. Lỗi tải video (YouTube/proxy YouTube/cookie).
2. Hết phiên đăng nhập (`Login expired`).
3. Acc bị khoá/ban (`temporarily suspended|banned`).
4. Bị cấm đăng tạm thời (vi phạm, code 21).
5. Proxy Nord chặn (407/aborted/Proxy die).
6. Mạng/proxy chập chờn (timeout/reset/TLS).
7. TikTok trả HTTP lỗi.
8. File video mất / render lỗi.

### 4.4. Giới hạn / dependency

- Cần **license VIP** cho API; không VIP → browser.
- Cần `ffmpeg`, `yt-dlp`, `yt_scraper`, `dlsrv`, VISIONOS; thiếu một mắt xích → fallback.
- Cần **DeepSeek token** nếu muốn AI content; thiếu → title gốc.
- Cần **proxy YouTube** sống; hết → dùng IP máy (dễ bị YouTube chặn hơn).
- API phụ thuộc **sign.ngon.dev** — single point of failure.

---

## 5. Chống trùng (dedupe)

- `UNIQUE(profile_id, video_id)` trên `channel_videos` → không nạp trùng 1 video cho cùng profile.
- Khi retry, cùng `video_id` được dùng lại (status pending), không tạo dòng mới.
- `post_history` cho phép cùng `video_id` xuất hiện nhiều lần nếu lần trước fail; dữ liệu M2 có **15 cặp trùng**, tất cả đều **failed → retry** (không có success → success).
- `posted_videos` **0 dòng nhưng vẫn được query** khi kiểm trùng trước khi thêm bài (legacy); không có bằng chứng app ghi vào bảng này.
- Trước khi thêm bài, app kiểm nhiều nguồn: `scheduled_posts`, `posted_videos`, `channel_videos.status='posted'`, và với file local kiểm `local_path` trong `channel_videos`/`scheduled_posts`.
- `post_history` **append-only, không UNIQUE**: mỗi lần đăng/thử là 1 dòng.
- `dedup_watch/log` là **tự xoá video trùng trên TikTok** (group_id ≠ aweme_id), không phải chống đăng trùng; 0 dòng.

---

## 6. Bằng chứng số liệu (M2, 08/12/2026)

### 6.1. Tổng quan

| Chỉ số | Giá trị |
|---|---:|
| `post_history` | **412** (393 success / 19 failed) — snapshot 19:20 |
| Nguồn | 100% `scheduler` |
| `channel_videos` | **4.741** (4.358 pending, 1 posting, 382 posted) |
| Số profile có queue | 46 |
| `scheduled_posts` (Lịch tháng) | **0** |
| `schedule_batches` | **0** |
| `auto_channels` | **0** |
| `auto_profile_settings` | **0** |
| `posted_videos` | **0** |
| `dedup_watch/log` | **0 / 0** |

### 6.2. Đăng theo ngày / giờ

| Ngày | Số bài |
|---|---:|
| 03/12 | 79 |
| 04/12 | 79 |
| 05/12 | 75 |
| 06/12 | 77 |
| 07/12 | 70 |
| 08/12 (đến 12:13 UTC) | 32 |

- Giờ UTC cao điểm: 00-04 và 11-15 (giờ VN: 07-11 và 18-22).
- Khoảng cách giữa 2 bài liên tiếp: phổ biến **7-8 phút** (do các slot so le 8 phút giữa profile).
- Mỗi profile tối đa **2 bài/ngày** (157 lượt 2 bài, 97 lượt 1 bài).

### 6.3. Upload API

- **398 lần** `🔌 Đăng API`; **393 thành công**, 5 lỗi service ký.
- Kích thước file: median **52,5 MB**, p90 **111 MB**, max 304,8 MB.
- Thời gian upload: median **10,8 giây**, p90 21,0 giây, max 123 giây; tốc độ median **5,0 MB/s**.
- TikTok xử lý video: median **16,4 giây**, p90 27,9 giây, max 136,4 giây.
- Mẫu đẹp: 98.5MB, 11.5 giây, **8.6 MB/s**, video 1080×1920 17.3 giây.
- Vùng session: FR 354, GB 43.

### 6.4. Lỗi tải/AI

- **411–412 lần** AI `NO_TOKEN`, **0 lần thành công** → dùng title gốc; `title == caption` 410/412.
- **348/412 bài không có hashtag** (84,5%); hashtag chỉ lấy từ cấu hình lịch.
- **102 dòng** `VISIONOS /player không OK` (86 bot + 14 video unavailable + 2 khác).
- **95 lần** "cả N proxy đều không dùng được" (80 lần pool 20 + 15 lần pool 10) → dùng IP máy.
- 59 lần dlsrv `SESSION_NOT_READY`.
- 44 lần yt-dlp trả 0 video → yt_scraper.

---

## 7. Điều chưa rõ / cần kiểm

1. **Số lần retry tối đa** trước khi `parked as error` (chưa thấy hằng số; dữ liệu attempts ≤1).
2. **Cửa sổ trễ** của lịch ngày: binary/DB 19:28 cho thấy **không đăng bù** nếu app tắt qua slot (Calendar mới có `missed`); repo lại tin có đăng bù — cần test tắt 30 phút/2 giờ rồi mở.
3. **Thứ tự chọn video** khi `postOrder=popular`: xác nhận `view_count DESC, published_at ASC, id ASC`; có lọc `min_views`/`max_views` không.
4. **`render_style='subseg'`** khác gì `pure`/`merge` (chưa có mẫu).
5. **API ký web** `sign.ngon.dev` là service của tác giả app hay bên thứ ba; có giới hạn quota không.
6. **Browser mode** thực tế trên bản 3.4.20 (chưa có mẫu vì M2 VIP/API).
7. **`forceMinDuration`** hoạt động thế nào (lặp nội dung? tốc độ?).
8. **Giới hạn số video import** mỗi kênh (top 488; MCP không ghi max).

---

## 8. File:dòng / nguồn

- MCP schema: `%APPDATA%\tiktokmanager\mcp-cache.json` (tool `post_video`, `post_status`, `post_history`, `generate_content`).
- DB: `%APPDATA%\tiktokmanager\profiles.db` (bảng `post_history`, `channel_videos`, `scheduled_posts`, `posted_videos`, `dedup_*`).
- Log: `%APPDATA%\tiktokmanager\logs\app.log` — `[Scheduler]`, `[Upload]`, `[Render]`.
- Binary: `C:\Users\8\AppData\Local\Tiktok Manager\TiktokManager2.exe` — chuỗi `[Scheduler]`, `[Upload]`, SQL, `render:*`, `post:*`.
- Script liên quan trong repo: `scripts/gan_kenh_moi.py` (import channel), `scripts/nap68.py`, `scripts/xep_gio.py`, `scripts/them_gio.py`, `scripts/dieu_tiet_bai.py`, `scripts/lam_moi_app.py` (chờ task đăng xong), `scripts/tinh_hinh_dang_bai.py` (báo cáo), `scripts/soi_studio.py` (đọc kết quả).

---

## 9. Gợi ý áp dụng cho dự án điện thoại (CHƯA làm — chỉ ghi nhận)

> Điện thoại Android không có `sign.ngon.dev`/API đăng của app PC; không thể bê nguyên `post_video` sang. Hướng khả thi:
1. **PC giữ hàng đợi + render**: tải YouTube, cắt/render 9:16, chia phần, đặt caption/hashtag; lưu metadata (video_id, tiêu đề, thời lượng) vào `du_lieu.json`/file riêng.
2. **Đẩy file + caption sang điện thoại**: `adb push` vào `/sdcard/DCIM/...`, quét MediaStore, mở `SystemShareActivity` (đã có `man_hinh.day_va_mo_dang_video`).
3. **Tự động hoá UI TikTok**: ADB điền caption/hashtag, chọn cover, bấm Post; đọc lại profile để xác nhận bài đã lên. Rủi ro: TikTok đổi UI, chậm, dễ lỗi.
4. **Không dùng API ký web trên điện thoại** trừ khi có service tương đương; ưu tiên đường UI (chậm nhưng ổn định hơn về chính sách).
5. **Theo dõi kết quả**: đọc `check_post`/profile sau khi đăng; nếu 0 video → coi như fail, không retry mù.
6. **Chống trùng**: giữ `video_id` + hash file; không đăng lại cùng video cho cùng nick.

## 10. Kết luận REA đăng video

1. App là **máy đăng video hoàn chỉnh**: tải → render → chia phần → AI content (nếu có token) → upload API/browser → ghi lịch sử → retry/dọn dẹp.
2. Điểm mạnh: fallback tải nhiều tầng, upload API nhanh, chia phần linh hoạt, retry có kiểm soát trùng.
3. Điểm yếu: phụ thuộc **sign.ngon.dev**, VISIONOS, dlsrv, proxy YouTube; AI content cần token; metadata import (`published_at`, `duration_sec`) kém.
4. M2 hiện **không dùng** Lịch tháng MP4, autopost, dedupe tự xoá; chỉ dùng **lịch ngày + queue YouTube**.
