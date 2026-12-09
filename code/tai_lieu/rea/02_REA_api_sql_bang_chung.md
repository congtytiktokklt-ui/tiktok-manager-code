# REA phụ — API, SQL và bằng chứng (Tiktok Manager 3.4.20)

> Ngày khảo sát: 08/12/2026, snapshot DB lúc **19:28** (giờ máy). Máy: M2. App: **Tiktok Manager 3.4.20** (Rust + Tauri 2, `TiktokManager2.exe` 40.285.696 byte).
> Chỉ đọc: MCP schema (`%APPDATA%\tiktokmanager\mcp-cache.json`), DB `profiles.db` (`mode=ro`), log `app.log`, chuỗi binary, V8 Code Cache. **Không sửa file, không dừng app, không gọi tool ghi.**
> Tài liệu này **bổ sung** cho `00_REA_dang_video.md` và `01_REA_lich_dang.md` (không thay thế): đi sâu vào hợp đồng API, câu SQL gốc, tên hàm frontend và số liệu log cuối ngày.

---

## 0. Đính chính / chốt lại so với 2 tài liệu trước

| Vấn đề | Chốt từ bằng chứng mới |
|---|---|
| Thứ tự fallback tải video | **Trực tiếp (video_url/audio_url) → VISIONOS → dlsrv → yt-dlp → yt_scraper**. Không phải “VISIONOS → yt-dlp → yt_scraper → dlsrv”. Bằng chứng: chuỗi `⚡ Tải TRỰC TIẾP...`, `🧲 Tự trích link tươi (VISIONOS)...`, `🎯 Tải qua dlsrv...`, `⬇️ Tải bằng yt-dlp...` (offset `0x02084148`, `0x020842c0`, `0x020893fe`) và trace log 08:52. |
| Số lỗi “service ký” | **5 lần service ký** (3× HTTP 530, 1× HTTP 502, 1× không kết nối) + **1 lần proxy/session** (`proxy authorization required`) = 6 dòng `post_history` lỗi không phải tải video. Không phải 6 lần service ký. |
| `last_fired` | Được ghi **ngay lúc dispatch**, không phải lúc đăng xong. Bằng chứng: 19:28:49 profile 71 có `last_fired='2026-12-08 19:28'`, `channel_videos.status='posting'`, chưa có dòng `post_history`. |
| Số liệu cuối (19:28) | `post_history` **412** = 393 success + 19 failed; `channel_videos` **4.741** = 4.358 pending + 382 posted + **1 posting**; `attempts>0` = 16 dòng, max attempts = **1**. |
| “80 lần cả 20 proxy chết” | Tổng **95 lần** “cả N proxy đều không dùng được”: **80 lần N=20** + **15 lần N=10** (pool bị đổi). |
| “86 lần VISIONOS bot” | **102 dòng** `VISIONOS /player không OK` (86 bot + 14 “This video is not available” + 2 lý do khác). |
| `render_style` | Chỉ thấy **2 giá trị**: `pure` (“Giữ nguyên”) và `subseg` (“Chia đoạn nhỏ”, mặc định). `merge` là **mode autopost**, không phải render_style. |
| Content type / video_type | SQL có nhánh lọc `video_type='shorts'` / `'video'`, nhưng nhiều kênh `/shorts` được lưu `video_type='video'` (profile 54: 100/100 là `video`). App vẫn đăng được → filter có thể bị bỏ qua/không khớp; cần kiểm thêm. |
| `post_video` MCP | Không script nào trong repo gọi; 100% bài M2 do scheduler nội bộ (`post_history.source='scheduler'`). |

---

# (A) Lệnh / chức năng

## A.1. MCP tools (hợp đồng công khai)

Nguồn: `mcp-cache.json` (serverInfo version **3.4.20**, 66 tool, Bearer token trong `mcp-endpoint.json`).

### Đăng video / trạng thái
| Tool | Tham số chính | Ghi chú |
|---|---|---|
| `post_video` | `profiles[]`, `youtubeUrl` \|\| `localFile`, `title`, `caption`, `hashtags`, `coverPath`, `bgMusicPath`, `bgMusicMode` (`replace`/`mix`), `trimStart`, `trimEnd`, `cropCenter`, `renderMode` (`render`/`direct`), `uploadMode` (`api`/`browser`), `aiContent`, `aiLanguage`, `sourceTitle`, `sourceDescription`, `wait` | Mặc định API nếu VIP; browser nếu không VIP. `direct` chỉ với `localFile`. Chạy nền, trả `jobId` nếu lâu. |
| `post_status` | `taskId?`, `profile?` | Trạng thái `waiting/running/done/error` (Trung tâm Tasks). |
| `post_history` | `profile`, `search?`, `result?`, `limit` 1..2000 | Đọc `post_history`. |
| `get_job` / `list_jobs` / `cancel_job` | `jobId`, `wait_seconds` 0..55 | Job nền. |

### Lịch ngày
| Tool | Tham số chính |
|---|---|
| `schedule_dashboard` | `{}` — mọi profile: bật/tắt, pending, next video |
| `schedule_get` | `profile` — config + queue |
| `schedule_save` | `profile`, `enabled`, `youtubeUrl`, `timeSlots[]`, `caption`, `hashtags`, `contentType` (`video`/`short`/`both`), `videoSource` (`youtube`/`local`), `folderPath`, `useAiContent`, `aiTargetLang`, `postOrder` (`oldest`/`newest`/`popular`), `minViews`, `maxViews`, `splitEnabled`, `splitMode` (`count`/`minutes`), `splitPartCount` ≥2, `splitOverMinutes`, `splitPartMinutes`, `forceMinDuration`, `splitRandomOne` |
| `schedule_enable` | `enabled`, `folderId?` — tất cả hoặc 1 folder |
| `schedule_trigger` | `profile`, `useAiContent?`, `aiTargetLang?` — đăng NGAY video kế tiếp |
| `schedule_videos` | `profile`, `action` = `list`/`reset-errored`/`clear` |
| `schedule_import_channel` | `profile`, `youtubeUrl?`, `contentType?` — chạy nền |
| `schedule_import_folder` | `profile`, `folderPath`, `renderMode` (`render`/`direct`) |

### Tự động đăng (autopost)
| Tool | Tham số chính |
|---|---|
| `autopost_status` | `{}` — config chung + live (gate, keys, rows) |
| `autopost_channels` | `{}` |
| `autopost_add_channel` | `profile`, `channelUrl`, `windows[]` (`"HH:MM-HH:MM"`), `intervalMin` 1..1440 |
| `autopost_remove_channel` | `id` |
| `autopost_set_enabled` | `enabled` (master, cần VIP) |
| `autopost_profile` | `profile`, `fields?` (enabled, mode `render`/`merge`, min/max_minutes, split_*, first_part_*, force_min_duration, use_ai, ai_lang) |
| `autopost_history` | `profile` |

### Liên quan
`check_post`, `check_info`, `check_account`, `generate_content` (DeepSeek, 8 ngôn ngữ), `profiles_set_last_posted`, `video_revenue`, `app_info`.
`check_post` giới hạn `count` 1..100; `generate_content` ngôn ngữ `ja/en/ko/de/fr/pt/es/it`.

## A.2. Lệnh IPC / event nội bộ (suy ra từ chuỗi binary + V8 cache)

Tên có thể bị cắt trong binary; các tên dưới đã đối chiếu chéo với tên hàm frontend trong V8 cache.

**Đăng / render**
- `post:download`, `post:download-progress`, `post:download-cancel` (event/tiến độ tải TikTok)
- `render:post-by-link`, `render:post-by-link-parts`, `render:post-by-link-parts-cancel`, `render:merge-links`
- `render:stop-task`, `render:status`, `render:progress`, `render:paused`, `render:log`
- `render:preview-frame`, `render:import-local-preview`, `render:title-fit`
- `render:parts-plan`, `render:parts-tick`, `render:parts-progress`, `render:parts-done`, `render:parts-wait`, `render:parts-log`
- `render:batch-log`, `render:batch-progress-tick`, `render:batch-progress`
- `render:profile-pending` (event)
- `task:event` (event chung của Trung tâm Tasks)

**Lịch ngày**
- `schedule:get-dashboard`, `schedule:get-config`, `schedule:save-config`, `schedule:save-config-now`
- `schedule:set-profile-enabled`, `schedule:set-folder-enabled`, `schedule:set-all-enabled`
- `schedule:trigger-now`, `schedule:get-videos`, `schedule:clear-videos`, `schedule:reset-errored`
- `schedule:import-channel`, `schedule:import-folder`, `schedule:import-progress`, `schedule:scan-folder`
- `schedule:sync-channel`, `schedule:update-video`, `schedule:log`
- `calendar:changed_channel_video_id`, `schedule:log_scheduled_post_id` (cầu nối Calendar ↔ lịch ngày)

**Autopost**
- `autopost:get-config`, `autopost:save-config`, `autopost:get-const`, `autopost:save-setup`
- `autopost:list-channels`, `autopost:live-status`, `autopost:profile-stats`, `autopost:history`
- `autopost:all-profile-settings`, `autopost:set-profile-enabled`
- `autopost:remove-profile`, `autopost:remove-channel`

**Lịch tháng / Calendar**
- `calendar:list`, `calendar:create`, `calendar:update`, `calendar:delete`
- `calendar:post-now`, `calendar:cancel-batch`, `calendar:cancel-folder`
- `calendar:pick-files`, `calendar:scan-folder`, `calendar:inspect`, `calendar:thumb`
- `calendar:yt-info`, `calendar:yt-load`, `calendar:yt-log` (event)
- `calendar:tiktok-calendar`, `calendar:tiktok-download`, `calendar:download-progress`

**Dedup**
- `dedup:config-get`, `dedup:config-set`, `dedup:watch-list`, `dedup:watch-add`, `dedup:watch-pause`, `dedup:watch-clear`, `dedup:watch-remove`, `dedup:log`, `dedup:run-now`, `dedup:updated` (event)

## A.3. Tên hàm frontend đọc được từ V8 Code Cache

Nguồn: `%LOCALAPPDATA%\dev.ngon.tiktokmanager.rust\EBWebView\Default\Code Cache\js\*` — 194 file, chứa 5 bản build asset (hash khác nhau). Tên hàm/chuỗi UI khôi phục được (không phải đoán):

| Nhóm | Hàm / component |
|---|---|
| Đăng | `postByLink`, `postByLinkParts`, `cancelPostByLinkParts`, `postByLinkUrl`, `checkPost`, `checkPostDownload`, `onCheckPostDownloadProgress`, `getPostHistory`, `markPosted`, `setLastPosted` |
| Lịch | `scheduleGetConfig`, `scheduleSaveConfig`, `scheduleGetDashboard`, `scheduleGetVideos`, `scheduleImportChannel`, `scheduleSyncChannel`, `scheduleUpdateVideo`, `scheduleClearVideos`, `scheduleResetErrored`, `scheduleScanFolder`, `scheduleTriggerNow`, `scheduleSetAllEnabled`, `scheduleSetFolderEnabled`, `scheduleImportFolder`, `onScheduleLog`, `onScheduleImportProgress` |
| Autopost | `autopostGetConfig`, `autopostSaveConfig`, `autopostSaveSetup`, `autopostLiveStatus`, `autopostListChannels`, `autopostProfileStats`, `autopostHistory`, `autopostAllProfileSettings`, `autopostSetProfileEnabled`, `autopostRemoveProfile` |
| Calendar | `calendarList`, `calendarCreate`, `calendarUpdate`, `calendarDelete`, `calendarInspect`, `calendarThumb`, `calendarPickFiles`, `calendarScanFolder`, `calendarYtInfo`, `calendarYtLoad`, `calendarPostNow`, `calendarCancelBatch`, `calendarCancelFolder`, `calendarTiktokDownload`, `calendarChanged` |
| Dedup | `dedupConfigGet/Set`, `dedupWatchList/Add/Pause/Clear/Remove`, `dedupLog`, `dedupRunNow`, `onDedupUpdated` |
| Render | `startRenders`, `stopAllRenders`, `rendersPaused`, `onRendersPaused`, `renderPreviewFrame`, `renderTitleFit`, `renderTracked`, `renderTriggered`, `renderCache`, `onRenderProfilePending` |
| View / dialog | `AutoPostView`, `AutopostWizardDialog`, `AutopostPostForm`, `AutopostHistoryDialog`, `ScheduleDashboardView`, `ScheduleDialog`, `ScheduleField`, `CalendarView`, `CalendarScheduleDialog`, `BulkScheduleDialog`, `PostByLinkDialog`, `PostHistoryDialog`, `CheckPostDialog`, `AutoDedupView`, `CheckDupView`, `RenderStyleSelect` |

Suy ra UI có: tab **Đăng 1 video / theo link** (`PostByLinkDialog`), **Lịch đăng** (`ScheduleDialog` + `ScheduleDashboardView`), **Lịch tháng** (`CalendarView`), **Tự động đăng** (`AutoPostView` + wizard), **Tự xoá trùng** (`AutoDedupView`), **Lịch sử đăng** (`PostHistoryDialog`), **Trung tâm Tasks**.

---

# (B) SQL + ý nghĩa

Toàn bộ schema lấy từ `sqlite_master` của `profiles.db` (16 bảng). Dưới đây là các bảng liên quan trực tiếp.

## B.1. Bảng và default

### `profile_schedules` — lịch ngày (1 dòng / profile)
```sql
CREATE TABLE profile_schedules (
  profile_id INTEGER PRIMARY KEY,
  enabled INTEGER DEFAULT 0,
  youtube_url TEXT DEFAULT '',
  content_type TEXT DEFAULT 'both',        -- video | short | both
  time_slots TEXT DEFAULT '[]',            -- JSON ["07:00","18:00"]
  caption TEXT DEFAULT '',
  hashtags TEXT DEFAULT '',
  last_fired TEXT DEFAULT NULL,            -- "YYYY-MM-DD HH:MM" (giờ máy, = giờ slot)
  video_source TEXT DEFAULT 'youtube',     -- youtube | local
  folder_path TEXT DEFAULT '',
  folder_render_mode TEXT DEFAULT 'render',
  use_ai_content INTEGER DEFAULT 0,
  ai_target_lang TEXT DEFAULT 'en',
  split_enabled INTEGER DEFAULT 0,
  split_over_minutes INTEGER DEFAULT 10,
  split_part_minutes REAL DEFAULT 5,
  post_order TEXT DEFAULT 'oldest',        -- oldest | newest | popular
  min_views INTEGER DEFAULT 0,
  max_views INTEGER DEFAULT 0,
  split_mode TEXT DEFAULT 'minutes',       -- count | minutes
  split_part_count INTEGER DEFAULT 3,
  force_min_duration INTEGER DEFAULT 0,
  split_random_one INTEGER DEFAULT 0,
  render_style TEXT DEFAULT 'subseg',      -- pure | subseg
  delete_after_upload INTEGER DEFAULT 0
);
```
Offset schema: `0x020716e5`; `last_fired` `0x02071827`; default `subseg` `0x02074059`.

### `channel_videos` — hàng đợi lịch ngày
```sql
CREATE TABLE channel_videos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id INTEGER NOT NULL,
  video_id TEXT NOT NULL,                  -- ID YouTube (hoặc hash local)
  video_url TEXT NOT NULL,
  title TEXT DEFAULT '',
  published_at TEXT DEFAULT '',            -- thực tế '' hoặc 'NA'
  video_type TEXT DEFAULT 'video',         -- video | shorts
  status TEXT DEFAULT 'pending',           -- pending | posting | posted | error
  posted_at TEXT DEFAULT NULL,
  source TEXT DEFAULT 'youtube',           -- youtube | local
  local_path TEXT DEFAULT '',
  render_mode TEXT DEFAULT 'render',       -- render | direct
  attempts INTEGER DEFAULT 0,
  duration_sec INTEGER DEFAULT 0,          -- thực tế 0 (đo lúc tải)
  auto INTEGER DEFAULT 0,                  -- 1 = autopost
  auto_channel_id INTEGER DEFAULT 0,
  view_count INTEGER DEFAULT 0,
  sort_seq INTEGER DEFAULT 0,              -- thứ tự đã chốt theo post_order
  UNIQUE(profile_id, video_id)
);
```
Index: `idx_cv_profile_status_type(profile_id,status,video_type,published_at)`, `idx_cv_local_path(local_path)`.

### `post_history` — append-only, mỗi lần đăng/thử 1 dòng
```sql
CREATE TABLE post_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id INTEGER NOT NULL,
  video_id TEXT DEFAULT '',
  video_url TEXT DEFAULT '',
  title TEXT DEFAULT '',
  caption TEXT DEFAULT '',
  hashtags TEXT DEFAULT '',
  source TEXT DEFAULT '',                  -- scheduler | manual | calendar | autopost
  result TEXT NOT NULL,                    -- success | failed
  error TEXT DEFAULT '',
  posted_at TEXT NOT NULL
);
```
Schema comment: **KHÔNG UNIQUE**, đăng lại 1 video = 2 dòng; khác `channel_videos` (queue bị xoá/upsert). Offset `0x02071d4d`.

### `scheduled_posts` + `schedule_batches` — Lịch tháng MP4
```sql
CREATE TABLE scheduled_posts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  batch_id INTEGER,
  profile_id INTEGER NOT NULL,
  local_path TEXT NOT NULL,
  title TEXT DEFAULT '',
  duration_sec REAL DEFAULT 0,
  scheduled_at INTEGER NOT NULL,           -- mili-giây epoch
  upload_mode TEXT DEFAULT 'api',          -- api | browser
  render_mode TEXT DEFAULT 'render',       -- render | direct
  use_ai INTEGER DEFAULT 0,
  ai_lang TEXT DEFAULT '',
  caption TEXT DEFAULT '',
  hashtags TEXT DEFAULT '',
  status TEXT DEFAULT 'pending',           -- pending | posting | posted | error | missed
  attempts INTEGER DEFAULT 0,
  error TEXT DEFAULT '',
  posted_at INTEGER,
  created_at INTEGER NOT NULL,
  source TEXT DEFAULT 'local',
  video_url TEXT DEFAULT '',
  video_id TEXT DEFAULT '',
  render_style TEXT DEFAULT 'subseg',
  publish_at INTEGER DEFAULT NULL,         -- native TikTok schedule_time (GIÂY); NULL = app tự canh
  delete_after INTEGER DEFAULT 0
);
```
Index: `idx_sp_status_at(status,scheduled_at)`, `idx_sp_at(scheduled_at)`, `idx_sp_path(local_path)`.

### `auto_channels` — autopost theo kênh
```sql
CREATE TABLE auto_channels (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  channel_url TEXT NOT NULL,
  channel_id TEXT DEFAULT '',
  channel_title TEXT DEFAULT '',
  profile_id INTEGER NOT NULL,
  caption TEXT DEFAULT '',
  hashtags TEXT DEFAULT '',
  use_ai INTEGER DEFAULT 0,
  ai_lang TEXT DEFAULT 'ja',
  ai_override INTEGER DEFAULT 0,
  enabled INTEGER DEFAULT 1,
  last_seen_video_id TEXT DEFAULT '',
  created_at TEXT DEFAULT '',
  windows TEXT DEFAULT '[]',               -- JSON ["19:00-19:30", ...]
  last_window_key TEXT DEFAULT '',         -- 'YYYY-MM-DD HH:MM' khung đã có bài
  interval_min INTEGER DEFAULT 0,          -- >0: quét cả ngày mỗi N phút
  watch_since TEXT DEFAULT ''              -- ISO; chỉ đăng video ra sau mốc này
);
```
Comment schema: **1 profile ↔ nhiều kênh = nhiều dòng**; cấu hình xử lý là **chung toàn app** ở `config`; bảng này chỉ giữ gán profile + caption/hashtag + AI + khung giờ. Offset `0x020724f6`, comment `0x020727ba`.

### `auto_profile_settings` — ghi đè theo profile
```sql
CREATE TABLE auto_profile_settings (
  profile_id INTEGER PRIMARY KEY,
  enabled INTEGER DEFAULT NULL,            -- NULL = theo global
  mode TEXT DEFAULT NULL,                  -- render | merge
  min_minutes REAL DEFAULT NULL,
  max_minutes REAL DEFAULT NULL,
  split_enabled INTEGER DEFAULT NULL,
  split_over_minutes REAL DEFAULT NULL,
  part_minutes REAL DEFAULT NULL,
  first_part_enabled INTEGER DEFAULT NULL,
  first_part_minutes REAL DEFAULT NULL,
  force_min_duration INTEGER DEFAULT NULL,
  use_ai INTEGER DEFAULT NULL,
  ai_lang TEXT DEFAULT NULL
);
```
Comment: `resolveProfileAutopostConfig` trộn `override ?? global`. Offset `0x02072b4e`.

### `dedup_watch` / `dedup_log` — tự xoá video trùng
```sql
CREATE TABLE dedup_watch (
  profile_id INTEGER PRIMARY KEY, added_at INTEGER NOT NULL,
  last_check_at INTEGER, next_check_at INTEGER,
  last_status TEXT DEFAULT '', last_error TEXT DEFAULT '',
  checked_count INTEGER DEFAULT 0, deleted_count INTEGER DEFAULT 0,
  paused INTEGER DEFAULT 0
);
CREATE TABLE dedup_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, profile_id INTEGER,
  channel TEXT DEFAULT '', aweme_id TEXT NOT NULL, group_id TEXT DEFAULT '',
  desc TEXT DEFAULT '', create_time INTEGER DEFAULT 0,
  detected_at INTEGER NOT NULL, deleted_at INTEGER,
  action TEXT DEFAULT 'delete',            -- delete | hide
  status TEXT NOT NULL,                    -- detected | deleted | error
  error TEXT DEFAULT ''
);
CREATE UNIQUE INDEX idx_dedup_log_uniq ON dedup_log(profile_id, aweme_id);
```
Comment: mỗi video trùng bị phát hiện = 1 dòng; `group_id` = video gốc; xoá bài `group_id != aweme_id` trong **48h**; UNIQUE để 1 video chỉ xử lý/log 1 lần. Offset `0x02072f6d`.

### `posted_videos` — legacy
```sql
CREATE TABLE posted_videos (profile_id INTEGER NOT NULL, video_id TEXT NOT NULL,
  scheduled_at TEXT, posted_at TEXT, PRIMARY KEY (profile_id, video_id));
```
**0 dòng** trên M2; vẫn được query khi kiểm trùng trước khi thêm bài, nhưng không thấy INSERT.

## B.2. Câu SQL gốc (offset + ý nghĩa)

### Lịch ngày — lưu cấu hình
```sql
INSERT INTO profile_schedules (profile_id, enabled, youtube_url, content_type,
  time_slots, caption, hashtags, last_fired, video_source, folder_path,
  folder_render_mode, use_ai_content, ai_target_lang,
  split_enabled, split_over_minutes, split_part_minutes,
  post_order, min_views, max_views, split_mode, split_part_count,
  force_min_duration, split_random_one)
VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);
```
`0x0207a7e3` (23 cột). Sau đó app UPDATE riêng:
```sql
UPDATE profile_schedules SET <cột động> WHERE profile_id = ?;   -- 0x0207a7ae
UPDATE profile_schedules SET delete_after_upload = ? WHERE profile_id = ?; -- 0x0207a98f
UPDATE profile_schedules SET render_style = ? WHERE profile_id = ?;        -- 0x0207aa31
```
→ `schedule_save` là **upsert**: UPDATE động các trường gửi lên; nếu chưa có dòng thì INSERT đủ 23 cột.

### Lịch ngày — bật/tắt
```sql
UPDATE profile_schedules SET enabled = ? WHERE profile_id = ?;             -- 1 profile
UPDATE profile_schedules SET enabled = ?
 WHERE profile_id IN (SELECT id FROM profiles WHERE folder_id = ? AND deleted_at IS NULL);
-- 0x0207b3a2, 0x0207bf79
```

### Lịch ngày — chọn video kế tiếp
Bước 1: chốt thứ tự (`sort_seq`) theo `post_order`:
```sql
SELECT id FROM channel_videos
 WHERE profile_id = ? AND auto = 0 AND status = 'pending'
 ORDER BY <published_at ASC, id ASC | published_at DESC, id DESC |
           view_count DESC, published_at ASC, id ASC>;
UPDATE channel_videos SET sort_seq = ? WHERE id = ?;
```
`0x0207a413`, `0x0207a475`.

Bước 2: lấy video đầu hàng đợi:
```sql
SELECT * FROM channel_videos
 WHERE profile_id = ? AND status = 'pending' AND auto = 0
   [AND video_type = 'shorts']   -- nếu content_type='short'
   [AND video_type = 'video']    -- nếu content_type='video'
 ORDER BY sort_seq ASC, published_at ASC, id ASC
 LIMIT 1;
```
`0x0207bd12`. Các mảnh filter nằm ngay sau: `shorts`, `AND video_type='shorts'`, `AND video_type='video'`.

Bước 3: khi tới slot, ghi atomic:
```sql
UPDATE profile_schedules SET last_fired = ? WHERE profile_id = ?;          -- 0x0207a14d
UPDATE channel_videos SET status = 'posting', posted_at = NULL WHERE id = ?; -- 0x0207a18d
```
Lỗi atomic → `[DB] markScheduleFireAtomic failed` và **không dispatch**, tick sau thử lại (offset log `0x0207f...`).

### Lịch ngày — kết quả
```sql
UPDATE channel_videos SET status = ?, attempts = ?, posted_at = NULL WHERE id = ?; -- 0x0207a0fc
UPDATE channel_videos SET status = ?, posted_at = ? WHERE id = ?;                  -- 0x02079e4f
UPDATE channel_videos SET status = ?, posted_at = ? WHERE id = ? AND upload_mode = 'browser'; -- 0x02079e5f
UPDATE channel_videos SET status = 'pending', attempts = 0, posted_at = NULL WHERE id = ?; -- recovery
UPDATE channel_videos SET status = 'error' WHERE id = ?;                           -- max attempts
UPDATE channel_videos SET status = 'pending', attempts = 0 WHERE profile_id = ? AND status = 'error'; -- reset-errored
DELETE FROM channel_videos WHERE profile_id = ? AND auto = 0;                      -- clear queue (0x0207c03a)
```

### Lịch ngày — danh sách UI
```sql
SELECT * FROM channel_videos WHERE profile_id = ? ORDER BY
  CASE status WHEN 'posted' THEN 0 WHEN 'posting' THEN 1 WHEN 'pending' THEN 2 ELSE 3 END,
  sort_seq ASC, published_at ASC;
-- 0x0207aadd
```
→ UI xếp **đã đăng lên đầu**, rồi đang đăng, chờ, lỗi.

### Dashboard
```sql
SELECT s.*, p.name AS _profile_name
  FROM profile_schedules s JOIN profiles p ON p.id = s.profile_id
 WHERE s.enabled = 1 AND p.deleted_at IS NULL;

SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY profile_id
    ORDER BY sort_seq ASC, published_at ASC, id ASC) AS rn
  FROM channel_videos WHERE status = 'pending' AND auto = 0
) WHERE rn = 1;
```
`0x0207c5a8`, `0x0207cb29`.

### `post_history` — ghi + đọc
```sql
INSERT INTO post_history
 (profile_id, video_id, video_url, title, caption, hashtags, source, result, error, posted_at)
 VALUES (?,?,?,?,?,?,?,?,?,?);                                   -- 0x02070850

SELECT id, video_id, video_url, title, caption, hashtags, source, result, error, posted_at
  FROM post_history
 WHERE profile_id = ? [AND result = ?] [AND (title LIKE ? OR caption LIKE ?)]
 ORDER BY posted_at DESC, id DESC LIMIT ?;
```
`0x020707a8`.

### Autopost — kênh
```sql
-- Lấy kênh bật
SELECT c.id, c.profile_id, c.channel_id, c.channel_url, c.channel_title,
       c.windows, c.last_window_key, c.interval_min, c.watch_since
  FROM auto_channels c JOIN profiles p ON p.id = c.profile_id AND p.deleted_at IS NULL
 WHERE c.enabled = 1 AND c.channel_id != '';                     -- 0x0207a59f

-- Thêm/sửa kênh
INSERT INTO auto_channels (channel_url, channel_id, channel_title, profile_id,
  enabled, windows, interval_min, watch_since, created_at)
VALUES (?,?,?,?,1,?,?,?,?);                                      -- 0x0207b0f6
UPDATE auto_channels SET channel_url = ?, windows = ?, enabled = 1,
  channel_title = CASE WHEN ? != '' THEN ? ELSE channel_title END,
  watch_since = CASE WHEN ? > 0 AND (interval_min = 0 OR watch_since = '') THEN ? ELSE watch_since END,
  interval_min = ? WHERE id = ?;                                 -- 0x0207b0c1
UPDATE auto_channels SET last_window_key = ? WHERE id = ?;       -- 0x0207bfde
DELETE FROM channel_videos WHERE auto = 1 AND status = 'pending' AND auto_channel_id = ?;
DELETE FROM auto_channels WHERE id = ?;                          -- 0x0207b209
```

### Autopost — lấy video mới
```sql
SELECT * FROM channel_videos
 WHERE profile_id = ? AND status = 'pending' AND auto = 1
 ORDER BY cv.id ASC LIMIT ?;                                     -- 0x0207bf79

INSERT OR IGNORE INTO channel_videos
 (profile_id, video_id, video_url, title, published_at, video_type,
  source, duration_sec, auto, auto_channel_id)
VALUES (?,?,?,?,?,?, 'youtube', ?, 1, ?);                       -- 0x0207b928
```

### Autopost — cấu hình riêng
```sql
INSERT OR IGNORE INTO auto_profile_settings (profile_id) VALUES (?);
UPDATE auto_profile_settings SET <cột động> WHERE profile_id = ?; -- 0x0207b368
SELECT * FROM auto_profile_settings;                              -- 0x0207b73b
SELECT * FROM auto_profile_settings WHERE profile_id = ?;
```
`NULL` = kế thừa global.

### Autopost — thống kê / lịch sử
```sql
SELECT v.id, v.video_id, v.video_url, v.title, v.status, v.posted_at, v.attempts,
       v.duration_sec, v.published_at, v.auto_channel_id, c.channel_title, c.channel_url
  FROM channel_videos v LEFT JOIN auto_channels c ON c.id = v.auto_channel_id
 WHERE v.profile_id = ? AND v.auto = 1
 ORDER BY (v.posted_at IS NULL), v.posted_at DESC, v.id DESC LIMIT ?; -- 0x0207b5c0

SELECT profile_id, COUNT(*) AS channels, COALESCE(SUM(enabled),0) AS channels_enabled
  FROM auto_channels GROUP BY profile_id;                        -- 0x0207c118
```

### Calendar
```sql
-- Đến giờ
SELECT id FROM scheduled_posts WHERE status = 'pending' AND scheduled_at < ?; -- 0x02079e96
UPDATE scheduled_posts SET status = 'missed', error = 'App không chạy lúc tới giờ'
 WHERE id IN (...);                                               -- 0x02079ee4

-- Bắt đầu đăng
UPDATE scheduled_posts SET status = 'posting', error = '' WHERE id = ? AND status = 'pending'; -- 0x0207a202
SELECT 1 FROM scheduled_posts WHERE id = ? LIMIT 1;
SELECT attempts FROM scheduled_posts WHERE id = ?;

-- Kết quả
UPDATE scheduled_posts SET status = ?, attempts = ?, error = ?,
  scheduled_at = CASE WHEN ? = 'pending' THEN ? ELSE scheduled_at END
 WHERE id = ?;                                                    -- 0x0207a2c2
UPDATE scheduled_posts SET status = 'posted', error = '', posted_at = ? WHERE id = ?;

-- Thêm 20 cột
INSERT INTO scheduled_posts (batch_id, profile_id, local_path, title, duration_sec,
  scheduled_at, upload_mode, render_mode, use_ai, ai_lang, caption, hashtags,
  status, created_at, source, video_url, video_id, render_style, publish_at, delete_after)
VALUES (?,?,?,?,?,?,?,?,?,?,?,?, 'pending', ?, ?,?,?,?,?,?);      -- 0x0207c398

-- Huỷ batch / xoá
DELETE FROM scheduled_posts WHERE batch_id = ? AND status != 'posted';
DELETE FROM scheduled_posts WHERE status != 'posted' AND profile_id IN
 (SELECT id FROM profiles WHERE COALESCE(NULLIF(folder_id,0),1) = ?);
```
`0x0207acf8` — kiểm profile chưa bị xoá khi query lịch.

### Dedup
```sql
SELECT id, name, sec_uid, folder_id FROM profiles
 WHERE deleted_at IS NULL AND cookie <> ''
   AND id NOT IN (SELECT profile_id FROM dedup_watch)
 ORDER BY name COLLATE NOCASE ASC;                                -- 0x020b46f4

SELECT w.profile_id FROM dedup_watch w JOIN profiles p ON p.id = w.profile_id
 WHERE p.deleted_at IS NULL AND COALESCE(w.paused,0) = 0
   AND (w.next_check_at IS NULL OR w.next_check_at <= ?)
 ORDER BY w.next_check_at ASC;                                    -- 0x020b4b76

INSERT OR IGNORE INTO dedup_log
 (profile_id, channel, aweme_id, group_id, desc, create_time, detected_at, action, status)
VALUES (?,?,?,?,?,?,?,?, 'detected');                             -- 0x020b4a60
UPDATE dedup_log SET status = ?, deleted_at = ?, error = ?
 WHERE profile_id = ? AND aweme_id = ?;

UPDATE dedup_watch SET last_check_at = ?, next_check_at = ?, last_status = ?,
  last_error = ?, checked_count = checked_count + 1,
  deleted_count = deleted_count + ? WHERE profile_id = ?;         -- 0x020b4e12

INSERT INTO dedup_watch (profile_id, added_at, next_check_at)
 VALUES (?, ?, ?) ON CONFLICT(profile_id) DO NOTHING;
UPDATE dedup_watch SET paused = ? WHERE profile_id = ?;
UPDATE dedup_watch SET next_check_at = 0 [WHERE profile_id = ?];  -- chạy ngay
DELETE FROM dedup_watch WHERE profile_id = ?;                     -- gỡ theo dõi
```

## B.3. Điều kiện `enabled` / window / order

- Lịch ngày: `profile_schedules.enabled=1` **và** profile `deleted_at IS NULL` **và** `now` khớp một `time_slots` **và** `last_fired` chưa phải slot hôm nay. Không có “đăng bù” cho lịch ngày.
- Hàng đợi: `status='pending'`, `auto=0`, lọc `video_type` theo `content_type`, `ORDER BY sort_seq, published_at, id LIMIT 1`.
- Autopost: `auto_channels.enabled=1`, `channel_id != ''`, profile chưa xoá; ngoài ra **master** `autopost_enabled=1`, **license VIP**, **YouTube API key** (hoặc fallback scraper).
  - Chế độ khung: chỉ quét khi giờ máy nằm trong `windows`; mỗi khung tối đa **1 bài** nhờ `last_window_key`.
  - Chế độ liên tục: `interval_min>0` bỏ qua `windows`; chỉ đăng video có `published_at >= watch_since`; quét mỗi N phút.
- Calendar: `status='pending'` và `scheduled_at < now`; quá giờ khi app tắt → `missed`.
- Dedup: `paused=0`, `next_check_at <= now`; mỗi profile cách nhau `dedup_gap_sec` (mặc định 25s).

---

# (C) Endpoint / format

## C.1. Đăng API TikTok (đường M2 đang dùng)

Module: `src\post\api_post.rs` (offset chuỗi `0x0207cd00`).

### Bước 1 — kiểm session
```
https://www.tiktok.com/api/v1/video/upload/auth/?aid=1988
```
Offset `0x0207cdff`.
- Dùng cookie `sessionid` của profile (đọc từ DB cookie hoặc Chrome `Cookies` SQLite).
- Response có: `video_token_v5`, `access_key_id`, `session_token`, `secret_acess_key` (app ghi đúng typo này), `auth`, `multi_sids`, `store_region`.
- Log: `🔑 Kiểm tra phiên đăng nhập…` → `✓ Phiên hợp lệ (vùng FR/GB)`.
- Thiếu cookie: `⚠ Thiếu cookie đăng nhập (sessionid)`; profile không proxy: `⚠ Profile không có proxy → dùng IP máy`.

### Bước 2 — xin chỗ upload (AWS V4)
```
https://www.tiktok.com/top/v1?Action=ApplyUploadInner&Version=2020-11-19
  &SpaceName=tiktok&FileType=video&IsInner=1&X-Amz-Expires=604800
  &device_platform=web&business_tag=tiktok_video_submission_web
```
Offset `0x0207cf12`.
- Ký **AWS4-HMAC-SHA256**, region `us-east-1`, service `vod`.
- Header: `x-amz-security-token`, `Authorization: AWS4-HMAC-SHA256 Credential=..., SignedHeaders=..., Signature=...`.
- Response: `Result.InnerUploadAddress.UploadNodes[].StoreInfos[]` với `StoreUri`, `UploadHost`.

### Bước 3 — upload từng phần
```
https://{UploadHost}/upload/v1/{StoreUri}?uploadid={...}&device_platform=web
```
Offset `0x0207d017` → `0x0207d04f`.
- Header: `Authorization`, `x-storage-u`, `x-phase: stream`, `x-enable-upload-mode`,
  `x-size`, `x-upload-with-post`, `content-crc32`, `x-part-number`, `x-part-offset`,
  `x-enable-omit-init-upload`, `x-offset`, `crc32`.
- Có `UploadHeader`, `SDKParams`, `slice_count_web` → upload nhiều phần, hỗ trợ resume/omit-init.
- Response: `ResponseMetadata`.
- Log: `⬆ Đang upload {MB}MB…`, `⬆ Upload 25/50/75%`, `✔ Upload xong … (… MB/s)`.
- Retry: `↻ Mạng chập chờn → gửi lại một phần (lần N)`, `⏱ Upload chậm bất thường → gửi lại một phần`, `ERR_CANCELED`.

### Bước 4 — chờ TikTok xử lý
- Header/param: `x-phase`, `stream`, `x-enable-upload-mode`, `x-size`, `x-upload-with-post`, `upload`.
- Response có `post_upload_param`, `SessionKey`, `post_upload_resp`, `video_meta` (`Width`, `Height`).
- Log: `⏳ TikTok đang xử lý video…` → `✔ TikTok đã nhận video (1080x1920 · 17.3s)`.
- Retry mềm: `↻ Xử lý video lỗi tạm thời → thử lại (lần N)`, `⏳ Video lớn, TikTok vẫn đang xử lý… (lần N)`.

### Bước 5 — tạo bài
```
https://www.tiktok.com/tiktok/web/project/post/v1/?app_name=tiktok_web
  &channel=tiktok_web&device_platform=web&aid=1988
  &tz_name={TZ}&msToken={msToken}&X-Bogus={...}&X-Gnarly={...}
```
Offset `0x0207db5d`; `X-Bogus=` `0x0207dc1a`; `X-Gnarly=` `0x0207dc25`.
- `Content-Type: application/json, text/plain, */*`
- Referer: `https://www.tiktok.com/tiktokstudio/upload?from=webapp`
- User-Agent: UA của profile.
- `tz_name`: timezone trong fingerprint (M2 FR/GB).
- `msToken`: cookie/phiên.
- `X-Bogus`, `X-Gnarly`: **service ký ngoài** (xem C.2).

Body (các key đọc được):
```
post_common_info
single_post_req_list
single_post_feature_info
schedule_time              // nếu hẹn giờ native
feature_common_info_list
geofencing_regions
vedit_common_info
privacy_setting_info
allow_content_reuse
content_check_id
Duration, poster_delay
cloud_edit_video_height, cloud_edit_video_width, cloud_edit_is_use_video_canvas
has_original_audio, is_upload_audio_track
start_time_in_ms, video_track_time_range_list
mature_theme_type, enter_post_page_from
{"commerce_toggle_info":{}}
```
Response:
```json
{"single_post_resp_list":[{"status_code":0,"item_id":"...","status_msg":""}]}
```
- `status_code != 0` → lỗi; app log `Bước 5 (đăng): {json} [code {n}]`.
- Không phải JSON → `Bước 5: phản hồi không phải JSON: {text}`.
- Thành công → `✅ Đã đăng: https://www.tiktok.com/video/{item_id}`.

### Hẹn giờ native
- `schedule_time` (giây) phải trong **[15 phút, 30 ngày]**; app làm tròn **mốc 5 phút** và yêu cầu **≥15 phút tới**.
- Chuỗi: `— đã chỉnh cho TikTok nhận (mốc tròn 5 phút, ≥15 phút tới)` (`0x0207da0d`), `Mọi mốc hẹn ngoài khoảng [15 phút, 30 ngày] — TikTok không nhận` (`0x0207f0d3`), `⏰ Đã hẹn giờ đăng — TikTok sẽ tự đăng vào giờ đã đặt.`
- DB: `scheduled_posts.publish_at` = giây; `NULL` = app tự canh `scheduled_at` (ms).

## C.2. Service ký web

- Log lỗi thật: `Service ký web không kết nối được: error sending request for url (https://sign.ngon.dev/sign)`.
- Lỗi khác: `Service ký web trả dữ liệu hỏng (HTTP 530 <unknown status code>)`, `HTTP 502 Bad Gateway`, `Service ký web trả X-Bogus rỗng`.
- Chuỗi binary: `xBogus`, `xGnarly`, `Service ký web trả X-Bogus rỗng` (`0x020b9c0a`).
- Endpoint/service bị **obfuscate** trong `src\tiktok\ttsign.rs` (vùng `0x020bc450` có blob mã hoá); không giải/không in blob.
- Đây là **single point of failure**: 5/412 bài fail vì service này.

## C.3. Nguồn video

### YouTube Data API v3 (autopost/calendar)
```
GET https://www.googleapis.com/youtube/v3/channels?part=snippet&forUsername=... / &forHandle=...
GET https://www.googleapis.com/youtube/v3/playlistItems?part=snippet,contentDetails&maxResults=...&playlistId=UU...
GET https://www.googleapis.com/youtube/v3/videos?part=contentDetails,snippet&id=...
GET https://www.googleapis.com/youtube/v3/search?part=snippet&q=...&type=video&maxResults=...&videoDuration=short&pageToken=...
```
- Parse duration ISO-8601 `(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?`.
- Key pool: `QUOTA_EXCEEDED`, `NO_API_KEY`, `API_KEY_INVALID`.
- Fallback scraper/InnerTube (`youtube.com/youtubei/v1/...`, `navigation/resolve_url`, `browseId`).

### yt-dlp
```
yt-dlp --flat-playlist --no-warnings --encoding utf-8
  --print "%(id)s\t%(title)s\t%(upload_date)s\t%(view_count)s"
```
Offset `0x0207f9c6`.
- Tải: `--concurrent-fragments 4` (offset `0x0208431e`), `--buffer-size 16K`,
  format `bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4] / bv*+ba/b`.
- Có proxy YouTube riêng (`ytextract_proxy_list`, `ytextract_proxy_enabled`).
- yt-dlp auto-update từ GitHub `yt-dlp/yt-dlp` releases.

### dlsrv
- API tải có ký + Cloudflare challenge + “giải Cap” lấy session token.
- Lỗi thường: `SESSION_NOT_READY` (HTTP 403), `HTTP 401` token hết hạn, `HTTP 429` khi nhiều cửa sổ.
- Log: `⏳ Chờ slot tải dlsrv (tránh 429 khi nhiều cửa sổ)...`, `→ Pass Cloudflare challenge...`, `→ Chờ trang giải Cap + lấy session token...`.

### VISIONOS
- Tự trích link tươi từ `/player`; chọn `itag` video + audio.
- Lỗi: `Sign in to confirm you're not a bot` → **cho proxy nghỉ 30 phút**, thử proxy khác; `This video is not available` → lỗi video, giữ proxy.

## C.4. Timeout / giới hạn đọc được

| Hạng mục | Giá trị / bằng chứng |
|---|---|
| Scheduler tick | **30 giây** (`Scheduler started (interval: 30s)` `0x020801ec`) |
| Autopost poll trong khung | **2 giây** (`autopost_window_poll_sec` mặc định `"2"`) |
| AutoDedup tick | **30 giây** (`[AutoDedup] Scheduler started (check mỗi 30s)`) |
| Calendar tick | **30 giây** (`✅ Lịch MP4 started (30s)`) |
| Autopost interval | **1–1440 phút** (`intervalMin`) |
| Native schedule | **15 phút – 30 ngày**, làm tròn 5 phút |
| Tải video | **16 luồng · mảnh 6MB** (266 dòng log) |
| Upload | Không thấy max size; đã đăng thành công **304,8 MB** |
| Video ra | **1080×1920** (398/398 lần) |
| AI | 8 ngôn ngữ; log M2: 411 lần `NO_TOKEN`, **0 thành công** |
| Proxy YouTube | nghỉ **30 phút** sau bot block |
| Calendar `publish_at` | giây; `scheduled_at` mili-giây |
| `upload_wait_timeout_min` | config `0` (browser mode, 0 = mặc định nội bộ) |
| `get_job.wait_seconds` | tối đa 55s |
| `post_history.limit` | tối đa 2000 |
| `check_post.count` | tối đa 100 |

---

# (D) Luồng đăng video (theo log thật + chuỗi)

## D.1. Scheduler → chọn video → dispatch
1. Tick 30s; nếu tick trước còn chạy → `⏭️ Bỏ qua tick — lượt trước còn đang chạy` (`0x02080165`).
2. So slot; khớp → `⏰ Profile {id} ({name}) — slot HH:MM matched` (`0x02080309`).
3. Kiểm tra profile đang đăng dở chuỗi phần → `⏳ Profile … — slot … chờ chuỗi phần trước đăng xong (tối đa N phút)` (`0x0207f73f`).
4. Ghi atomic `last_fired` + `status='posting'`; lỗi → `❌ Atomic fire failed … skipping dispatch, will retry next tick`.
5. Chọn video theo `sort_seq`; log `→ Video: [video|shorts] {title} ({video_id})`.
6. AI content (nếu bật): `🪄 Đang tạo content AI (DeepSeek, {lang})...`; lỗi → `⚠️ Tạo content AI lỗi — dùng tiêu đề gốc`.
7. Dispatch: `✅ Job dispatched (youtube) for profile X` hoặc `✅ Job dispatched (youtube · ✂️ chia phần — tải & đo trong nền) for profile X`.
8. Manual: `🚀 Manual trigger — Profile X` (`0x0207f78e`) — bỏ qua slot.

## D.2. Tải nguồn
Thứ tự thực tế (theo chuỗi + trace):
1. **Trực tiếp** nếu có `video_url`/`audio_url` trong JSON pre-extracted (`⚡ Tải TRỰC TIẾP...`).
2. **VISIONOS** (`🧲 Tự trích link tươi...`) — chọn itag video/audio; proxy pool.
3. **dlsrv** (`🎯 Tải qua dlsrv...`) — Cloudflare + cap token + ký.
4. **yt-dlp** (`⬇️ Tải bằng yt-dlp...`) — 4 fragment, 1080p mp4 + m4a, buffer 16K.
5. **yt_scraper** fallback khi yt-dlp trả 0 video (`⚠️ yt-dlp returned 0 videos — trying yt_scraper fallback...`).
6. Nếu tất cả fail: `❌ Không thể tải video — tải trực tiếp, dlsrv lẫn yt-dlp đều thất bại!` (`0x0208444b`).

Sau tải:
- `✅ Tải xong (dlsrv/yt-dlp...)`, `✅ VISIONOS: {res}p itag=... + audio itag=...`
- `🔗 Mux video+audio (copy, không encode) → input_raw.mp4...`
- Xoá file partial dlsrv trước khi yt-dlp (`🗑 Đã xoá file partial...`).

## D.3. Render / chia phần
- Encoder: `detected_encoder=nvenc` (config), fallback `h264_qsv`/`h264_amf`/`libx264`; GPU lỗi 3 lần liên tiếp → CPU đến khi restart.
- Render style:
  - `pure`: “Giữ nguyên” — chỉ khung 9:16 + cắt theo giây, không crop/speed/pitch, giữ fps.
  - `subseg`: “Chia đoạn nhỏ” — cắt ở chuyển cảnh, mỗi đoạn crop góc, speed 0.9–1.1, bỏ vài khung mối nối, xuất 60fps.
- Split:
  - `count`: chia đúng `splitPartCount` phần.
  - `minutes`: chỉ chia khi dài hơn `splitOverMinutes`, mỗi phần ~`splitPartMinutes`.
  - `splitRandomOne=true`: `🎲 Chia N phần → chỉ đăng NGẪU NHIÊN phần X/N`.
  - `false`: `✂️ Chia N phần (video Xs) — đăng TUẦN TỰ`.
- Nếu video ngắn hơn ngưỡng: `ℹ️ Video Xs không đủ điều kiện chia → đăng nguyên` (301 lần).
- `renderMode=direct`: `⚡ Đăng trực tiếp — bỏ qua render pipeline`; chỉ với `localFile`/file local.
- Output: `render_output\video_<epoch_ms>_<8hex>.mp4`; xoá sau upload (`[Upload] Deleted rendered file: ...`).
- Cache: `preview_cache`, `render_input_cache`.

## D.4. Upload API
1. `🔌 Đăng API (không mở trình duyệt)…`
2. `🔑 Kiểm tra phiên đăng nhập…` → `✓ Phiên hợp lệ (vùng FR/GB)`.
3. `⬆ Đang upload {MB}MB…` → progress 25/50/75% → `✔ Upload xong {MB} trong {s}s ({MB/s} MB/s)`.
4. `⏳ TikTok đang xử lý video…` → `✔ TikTok đã nhận video (WxH · duration)`.
5. `📤 Đang đăng bài…` → `✅ Đã đăng: https://www.tiktok.com/video/{id}`.
6. Ghi `post_history`; `UPDATE channel_videos status='posted'`; xoá file render.

## D.5. Upload browser (khi không VIP / chọn browser)
- Mở Chrome profile, vào `https://www.tiktok.com/tiktokstudio/upload?from=creator_center&tab=video`.
- Chờ editor `div.public-DraftEditor-content`; bơm file vào `input[type=file]` (không hộp thoại).
- Chờ cover; chờ nút Post `button[data-e2e="post_video_button"]` enabled.
- Retry: editor load N lần, upload element N lần, fresh URL lần cuối, post confirm 1 lần, grace 5s.
- Lỗi: `ACCOUNT_DEAD_COOKIE`, `EDITOR_NOT_LOADED`, `VIDEO_POLICY_VIOLATION`, `BROWSER_CONNECT_FAILED`, `post_url_not_confirmed`, `browser_closed_before_post_confirmed`.
- Không chắc đã lên: `⚠ Không rõ bài đã lên chưa — kiểm tra kênh TikTok, KHÔNG tự đăng lại` (`0x02079510`).
- M2: **0 lần** browser upload (100% API).

---

# (E) Luồng lịch / autopost / calendar / dedup

## E.1. Lịch ngày (`profile_schedules` + `channel_videos`)
- 1 dòng/profile; `time_slots` JSON; `last_fired` = slot datetime.
- Tick 30s; khớp `HH:MM`; `last_fired` chặn đăng lại trong ngày.
- **Không đăng bù** nếu app tắt qua slot (khác Calendar).
- `schedule_enable` bật/tắt tất cả hoặc theo folder; chỉ UPDATE dòng đã có.
- `schedule_trigger` đăng ngay video kế tiếp, không chờ slot.
- `schedule_videos`:
  - `list`: UI order posted→posting→pending→error.
  - `reset-errored`: đưa `error` về `pending`, `attempts=0`.
  - `clear`: `DELETE FROM channel_videos WHERE profile_id=? AND auto=0` — **xoá cả posted**, chỉ còn `post_history`.
- `schedule_import_channel`: nạp YouTube vào queue; `INSERT ... ON CONFLICT DO UPDATE view_count`; giữ `UNIQUE(profile_id,video_id)`.
- `schedule_import_folder`: `INSERT OR IGNORE ... source='local', local_path, render_mode`.
- Import có thể **ghi đè `content_type`** (bẫy đã ghi trong `01_REA_lich_dang.md`); sau import nên `schedule_save` lại.

## E.2. Lịch tháng MP4 (`scheduled_posts`)
- Mỗi dòng = 1 file + 1 thời điểm; `batch_id` nhóm.
- Tick 30s; `pending` + `scheduled_at < now` → `posting`.
- App tắt quá giờ → `missed` + `App không chạy lúc tới giờ`; chờ “Đăng bù”.
- `upload_mode=api` (VIP) hoặc `browser`; `render_mode=render/direct`; `delete_after`.
- `publish_at` = native schedule (giây), NULL = app timer.
- Chống trùng: kiểm `local_path`/`video_id` trong `scheduled_posts` + `channel_videos`.
- Không có MCP tool tạo; chỉ UI tab “Lịch tháng”.
- M2: 0 dòng.

## E.3. Autopost (`auto_channels` + `auto_profile_settings`)
- Điều kiện chạy: master `autopost_enabled=1`, license VIP, có YouTube API key (hoặc fallback scraper), kênh `enabled=1`, profile chưa xoá.
- Log gate: `[AutoPost] không phải VIP — tạm dừng canh`, `[AutoPost] công tắc tổng TẮT — tạm dừng canh`, `chưa kích hoạt license`, `chưa có YouTube API key`.
- Chế độ khung:
  - `windows=["HH:MM-HH:MM"]`; trong khung quét mỗi **2s**.
  - Có video mới → tải + đăng ngay; **1 bài/khung**; `last_window_key='YYYY-MM-DD HH:MM'` (đầu khung) bền qua restart.
  - Ngoài khung không quét.
- Chế độ liên tục:
  - `interval_min>0` bỏ qua windows; quét cả ngày mỗi N phút.
  - Chỉ đăng video ra sau `watch_since` (đặt khi bật chế độ); `last_seen_video_id` tránh lặp.
- Lọc độ dài: `min_minutes`/`max_minutes`; ngoài khoảng → `bỏ {video} · profile {p} ({duration}s ngoài khoảng độ dài) — canh tiếp`.
- Xử lý: `mode=render` (render đầy đủ) hoặc `merge` (gộp, không render — `_mergeOnly`); `split_*`, `first_part_*` (`_keepFirstSec`), `force_min_duration` (`_forceMinSec`), `use_ai`/`ai_lang`, `render_style`.
- Defaults thật (MCP `autopost_status`, 08/12):
```json
{"autopost_enabled":"0","autopost_mode":"render","autopost_min_minutes":"0",
 "autopost_max_minutes":"0","autopost_split_enabled":"0",
 "autopost_split_over_minutes":"10","autopost_part_minutes":"5",
 "autopost_force_min_duration":"0","autopost_first_part_enabled":"0",
 "autopost_first_part_minutes":"3","autopost_window_poll_sec":"2",
 "autopost_default_use_ai":"1","autopost_default_ai_lang":"ja",
 "autopost_render_style":"subseg"}
```
- M2: `enabled=false`, `gate=off`, 0 kênh, 0 dòng `auto_channels`; 33 lần “không phải VIP”, 32 lần “công tắc tổng TẮT”.

## E.4. Tự xoá trùng (`dedup_watch`/`dedup_log`)
- AutoDedup tick 30s; lấy profile tới hạn (`paused=0`, `next_check_at<=now`), giãn cách **25s** (`dedup_gap_sec`), chu kỳ mặc định **30 phút** (`dedup_interval_min`).
- Đọc bài TikTok qua reader; phát hiện video trùng (cùng `group_id`, khác `aweme_id`) trong **48h**; hành động `delete` (“🗑️ Xoá video”) hoặc `hide` (“🙈 Ẩn video”).
- Ghi `dedup_log` (UNIQUE profile+aweme, status detected→deleted/error); cập nhật `dedup_watch` (`checked_count`, `deleted_count`, `next_check_at`).
- M2: 0 watch, 0 log; không dùng.

---

# (F) Lỗi / retry / giới hạn

## F.1. Retry
| Tình huống | Hành vi |
|---|---|
| Tick trước còn chạy | Bỏ tick, không chồng |
| Atomic fire fail | Không dispatch, tick sau thử lại |
| Tải/render lỗi | `attempts++`; video về `pending` để **slot sau** thử lại; quá max → `error` |
| Đã lên ≥1 phần split | **Không retry** (tránh trùng) → `error`; nếu chưa phần nào → `pending` |
| Upload mạng chập chờn/chậm | Gửi lại **một phần** (retry từng part); log “lần 1” |
| TikTok xử lý lỗi tạm thời | Thử lại (đếm “lần N”); video lớn chờ tiếp |
| Không rõ bài đã lên | **Không tự đăng lại**; báo kiểm tra kênh |
| Calendar quá giờ | `missed`; “Đăng bù” thủ công |
| `schedule_videos reset-errored` | `status='pending', attempts=0` |
| Dedup lỗi | Ghi `last_error`, hẹn `next_check_at` |

**Số lần max** trước `parked as 'error' after max attempts` (`0x02079806`) **chưa xác định**; DB M2 max `attempts=1`, chưa dòng nào bị park. Không tìm thấy hằng số trong chuỗi.

## F.2. Mã lỗi / chuỗi lỗi
- API: `status_code` + `status_msg`; app hiển thị `Bước 5 (đăng): ... [code N]`; `single_post_resp_list` rỗng → `lỗi không rõ`.
- Signer: `HTTP 502`, `HTTP 530`, `Response not JSON (HTTP ...)`, `X-Bogus rỗng`, `không kết nối được`.
- Session: `Thiếu cookie đăng nhập (sessionid)`, `ACCOUNT_DEAD_COOKIE`, `proxy authorization required`.
- Browser: `EDITOR_NOT_LOADED`, `VIDEO_POLICY_VIOLATION`, `BROWSER_CONNECT_FAILED`, `post_url_not_confirmed`, `browser_closed_before_post_confirmed`, `browser_disconnected_before_post_confirmed`.
- dlsrv: `SESSION_NOT_READY`, `HTTP 401/403/429`.
- YouTube: `QUOTA_EXCEEDED`, `NO_API_KEY`, `API_KEY_INVALID`; `This video is not available`; `Sign in to confirm you're not a bot`.
- TikTok policy: `Video vi phạm chính sách TikTok — không đăng được!` (`policy_violation`).
- Lịch: `Khung giờ không hợp lệ: "..." (dạng 19:00-19:30)`, `Khung A và B chồng nhau`, `số phút quét phải là số nguyên 1–1440`, `URL kênh không hợp lệ`.

## F.3. Giới hạn nghiệp vụ
- **VIP** bắt buộc cho API upload + autopost. Không VIP → browser.
- **Signer** là SPOF.
- **Proxy YouTube** hết → dùng IP máy (rủi ro).
- **AI** cần token DeepSeek; M2 token rỗng → 0 content AI.
- **Import** không thấy cap cứng: có profile 488 video (92), 246 (75), 145 (59); nhiều profile đúng 100 (có thể kênh chỉ có 100 hoặc cap mềm).
- **`content_type`** có thể lệch `video_type`; cần kiểm sau import.
- **`post_history`** append-only; `clear` queue không xoá lịch sử.

---

# (G) Bằng chứng log (app.log, không timestamp)

## G.1. Tổng quan
- 56.928 dòng; **33 lần khởi động** app (version 3.4.2 → 3.4.20; 7 bản).
- `[Scheduler]` 10.734 dòng; `[Upload]` 4.899; `[MCP]` 35.599; `[AutoPost]` 65; `[Render]` 36; `[AutoDedup]` 33; `[Calendar]` 33.
- `✅ Scheduler started (interval: 30s)` 33 lần; `[Calendar] ✅ Lịch MP4 started (30s)` 33; `[AutoDedup] Scheduler started (check mỗi 30s)` 33.
- **412 slot fires**, 46 profile, **92 cặp (profile, slot)**; giờ nhiều nhất 08h (62), 09h (53), 20h (46), 10h (42), 07h (40), 21h (37), 18h (32).
- `📥 video/audio` progress 2.399 + 1.903 dòng; `📥 yt-dlp` 484.
- `✔ Upload xong` **398**; `✅ Đã đăng` **393**; `🔌 Đăng API` 399; `🔑 Kiểm tra phiên` 399.
- `post_history` 412 = 393 success + 19 failed.
- AI: `DeepSeek content lỗi: NO_TOKEN` **411**; `✅ Content AI` **0**; `Title refreshed` 5.
- Split: `chia phần — tải & đo trong nền` **313**; `không đủ điều kiện chia` **301**; `chỉ đăng NGẪU NHIÊN` **10**.
- `VISIONOS /player không OK` **102** (86 bot + 14 unavailable + 2 khác); `YouTube chặn IP proxy` **86**; `cả N proxy đều không dùng được` **95** (80×20, 15×10); `SESSION_NOT_READY` **60** (log đang tăng); `yt-dlp returned 0 videos` **44**; `Proxy die` **10**.
- `checkPost ... reader rỗng (... [bdturing])` **47** — lỗi đọc API, không phải đăng.
- Autopost: 33 “không phải VIP”, 32 “công tắc tổng TẮT”.

## G.2. Upload thực tế
- 398 lần thành công; **1080x1920** 398/398.
- Size: min 4,6 MB / median **52,5 MB** / max **304,8 MB**.
- Thời gian upload: min 2,8s / median **10,8s** / max 123s.
- Tốc độ: min 0,2 / median **5,0** / max 9,9 MB/s.
- Clip duration: min 6,1s / median 16,4s / max 136,4s.
- Vùng session: **FR 355**, **GB 43**.
- Mẫu: 98.5MB / 11.5s / 8.6 MB/s / 1080×1920 17.3s.

## G.3. Trace thật (rút gọn, 07:48–08:52)
```
[Scheduler] ⏰ Profile 63 (FR 10) — slot 07:48 matched
[Scheduler]   → Video: [video] Pampering You On The Plane ... (GkK_LmO4Ew4)
[Scheduler]   🪄 Đang tạo content AI (DeepSeek, en)...
[Scheduler]   ⚠️ DeepSeek content lỗi: NO_TOKEN
[Scheduler]   ✅ Job dispatched (youtube) for profile 63
[Scheduler] ↻ Video DB id=651 về 'pending' để thử lại slot sau: ❌ Không thể tải video ...
...
[Scheduler] ⏰ Profile 69 (FR 16) — slot 08:12 matched
[Upload] 🔌 Đăng API (không mở trình duyệt)…
[Upload] 🔑 Kiểm tra phiên đăng nhập…
[Upload] ✓ Phiên hợp lệ (vùng FR)
[Upload] ⬆ Đang upload 98.5MB…
[Upload] ✔ Upload xong 98.5MB trong 11.5s (8.6 MB/s)
[Upload] ⏳ TikTok đang xử lý video…
[Upload] ✔ TikTok đã nhận video (1080x1920 · 17.3s)
[Upload] 📤 Đang đăng bài…
[Upload] ✅ Đã đăng: https://www.tiktok.com/video/7714879471563590934
[Upload] Deleted rendered file: ...\render_output\video_1796260354363_c1e89485.mp4
```
- Trace 08:52 (split): VISIONOS fail 3 proxy (bot) → dlsrv `SESSION_NOT_READY` → yt-dlp 100% → `ℹ️ Video 10s không đủ điều kiện chia → đăng nguyên` → upload API.
- 19:12 → 19:13:08: profile 69 slot `19:12`, `post_history` success lúc `19:13:08` (muộn ~56 giây).
- 19:28:49: profile 71 slot `19:28`, `last_fired=19:28`, `status='posting'` → xác nhận ghi `last_fired` **trước khi đăng xong**.

## G.4. Lỗi thực tế trong `post_history`
| Lỗi | Số dòng |
|---|---:|
| `❌ Không thể tải video — tải trực tiếp, dlsrv lẫn yt-dlp đều thất bại!` | 13 |
| `Đăng bài: Service ký web trả dữ liệu hỏng (HTTP 530 ...)` | 3 |
| `Đăng bài: Service ký web trả dữ liệu hỏng (HTTP 502 ...)` | 1 |
| `Đăng bài: Service ký web không kết nối được: ... sign.ngon.dev/sign` | 1 |
| `Kiểm tra phiên: connect error: ... proxy authorization required` | 1 |
| **Tổng** | **19** |

---

# (H) Điều chưa xác định

1. **Số lần retry tối đa** trước `parked as 'error'` (không thấy hằng số; DB max `attempts=1`).
2. **Cửa sổ trễ** của lịch ngày: app tắt qua slot rồi mở lại có đăng bù không? (Calendar có `missed`; lịch ngày chưa thấy).
3. **Chunk size upload API** và số retry/timing cụ thể (chỉ thấy header `slice_count_web`, retry message; không thấy hằng số).
4. **Format request/response của `sign.ngon.dev/sign`** (bị obfuscate trong `ttsign.rs`; log chỉ lộ URL và lỗi).
5. **Mapping `status_code` TikTok** → thông báo cụ thể (chỉ thấy `[code N]`).
6. **`mode=merge` autopost** chạy thế nào (gộp video mới? gộp với filler?); `_mergeOnly` có trong chuỗi nhưng chưa có dữ liệu chạy.
7. **`first_part_*`** (chỉ lấy N phút đầu?) — suy ra từ `_keepFirstSec`, chưa có mẫu.
8. **Ngưỡng `missed`** của Calendar (bao nhiêu phút sau `scheduled_at` thì coi là lỡ).
9. **Filter `content_type` vs `video_type`** — có vẻ lệch nhãn; cần test trên nick `/shorts`.
10. **Browser mode** trên 3.4.20 — M2 100% API, không có mẫu thực tế.
11. **Giới hạn import** mỗi kênh (488 video lớn nhất; không thấy cap).
12. **`⏸ Bỏ qua đăng API — bản Rust chưa cắm bộ ký (SIGNER.md)`** (`0x020793a8`) — chuỗi còn sót nhưng API vẫn chạy; chưa rõ nhánh nào dùng.

---

## Phụ lục — offset chuỗi gốc

| Offset | Chuỗi |
|---|---|
| `0x0207cdff` | `https://www.tiktok.com/api/v1/video/upload/auth/?aid=1988` |
| `0x0207cf12` | `...Action=ApplyUploadInner&Version=2020-11-19&SpaceName=tiktok&FileType=video&IsInner=1&X-Amz-Expires=604800...` |
| `0x0207d017` | `/upload/v1/` |
| `0x0207d053` | `x-storage-u` |
| `0x0207d0a6` | `slice_count_web` |
| `0x0207d34b` | `x-enable-omit-init-upload` |
| `0x0207d818` | `single_post_resp_list ... status_code item_id status_msg` |
| `0x0207da0d` | `— đã chỉnh cho TikTok nhận (mốc tròn 5 phút, ≥15 phút tới)` |
| `0x0207db5d` | `/tiktok/web/project/post/v1/` |
| `0x0207dc1a` / `0x0207dc25` | `X-Bogus=` / `X-Gnarly=` |
| `0x0207f0d3` | `15 phút, 30 ngày` |
| `0x0207f9c6` | `yt-dlp --flat-playlist --no-warnings --encoding utf-8 --print ...` |
| `0x02080165` | `⏭️ Bỏ qua tick — lượt trước còn đang chạy` |
| `0x020801ec` | `✅ Scheduler started (interval: 30s)` |
| `0x02080309` | `⏰ Profile ... — slot ... matched` |
| `0x02084148` | `⚡ Tải TRỰC TIẾP... / 🧲 Tự trích link tươi (VISIONOS)... / 🎯 Tải qua dlsrv...` |
| `0x0208444b` | `❌ Không thể tải video — tải trực tiếp, dlsrv lẫn yt-dlp đều thất bại!` |
| `0x02079510` | `⚠ Không rõ bài đã lên chưa — kiểm tra kênh TikTok, KHÔNG tự đăng lại` |
| `0x02079806` | `parked as 'error' after max attempts` |
| `0x0207982f` | `↻ Video DB id=..., về 'pending' để thử lại slot sau` |
| `0x0207a413` | `SELECT id FROM channel_videos ... ORDER BY ...` |
| `0x0207bd12` | `SELECT * FROM channel_videos ... status='pending' ... ORDER BY sort_seq...` |
| `0x0207a7e3` | `INSERT INTO profile_schedules (...)` |
| `0x0207a14d` | `UPDATE profile_schedules SET last_fired = ?` |
| `0x02070850` | `INSERT INTO post_history (...)` |
| `0x0207b0f6` | `INSERT INTO auto_channels (...)` |
| `0x0207b3ce` | `autopost_window_poll_sec` |
| `0x0207c398` | `INSERT INTO scheduled_posts (...)` |
| `0x02079ee4` | `UPDATE scheduled_posts SET status='missed', error='App không chạy lúc tới giờ'` |
| `0x020b4a60` | `INSERT OR IGNORE INTO dedup_log (...)` |
| `0x020b4b76` | `SELECT w.profile_id FROM dedup_watch ...` |

## Nguồn
- `C:\Users\8\AppData\Local\Tiktok Manager\TiktokManager2.exe` (40.285.696 byte; PE `.text` RVA 0x1000, `.rdata` RVA 0x1738000).
- `%APPDATA%\tiktokmanager\profiles.db` (mode=ro), `logs\app.log` (2.468.401 byte), `mcp-cache.json`, `mcp-endpoint.json`.
- `%LOCALAPPDATA%\dev.ngon.tiktokmanager.rust\EBWebView\Default\Code Cache\js\*` (194 file).
- Repo: `scripts/mcp.py`, `db_app.py`, `xep_gio.py`, `them_gio.py`, `luu_lich68.py`, `bat_lich_ds.py`, `tat_lich_ds.py`, `tinh_hinh_dang_bai.py`, `kiem_gian_cach_0311.py`.
