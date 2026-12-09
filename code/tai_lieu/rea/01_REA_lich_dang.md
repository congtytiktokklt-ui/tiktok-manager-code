# REA — Luồng ĐĂNG LỊCH / TỰ ĐỘNG ĐĂNG của Tiktok Manager 3.4.20

> Ngày khảo sát: 08/12/2026. Máy: M2. App: Tiktok Manager 3.4.20 (Rust + Tauri 2). Chỉ đọc.
> Tài liệu liên quan: `00_REA_dang_video.md`, `02_REA_api_sql_bang_chung.md` (API/SQL/offset/bằng chứng), `../nord/00_REA_nord_tiktok_manager.md`.

---

## 0. Tóm tắt 12 dòng

1. Có **3 hệ lịch khác nhau**, đừng nhầm:
   - **Lịch ngày (daily slots)**: `profile_schedules.time_slots` + hàng đợi `channel_videos`; app quét **mỗi 30 giây**, đăng theo khung giờ lặp hằng ngày.
   - **Lịch tháng MP4**: `schedule_batches` + `scheduled_posts`; mỗi dòng = 1 file MP4 đăng 1 lần vào 1 thời điểm cụ thể; app quét **mỗi 30 giây**.
   - **Tự động đăng (autopost)**: `auto_channels`; canh kênh YouTube theo **khung giờ** hoặc **quét liên tục mỗi N phút**, đăng video mới ngay khi ra.
2. M2 hiện chỉ dùng **Lịch ngày**; Lịch tháng và autopost **0 dòng**.
3. Mỗi profile có thể có **1-2 slot/ngày**; mỗi slot đăng **1 bài** (khi `splitRandomOne=true`).
4. Trước khi đăng, scheduler chọn video từ `channel_videos` theo `postOrder`:
   - `oldest`: `published_at ASC, id ASC`
   - `newest`: `published_at DESC, id DESC`
   - `popular`: `view_count DESC, published_at ASC, id ASC`
5. Có thể lọc `content_type` (video/short/both), `minViews`, `maxViews`.
6. Khi tới slot: app ghi **atomic** `last_fired` + `channel_videos.status='posting'`, rồi giao job; nếu atomic fail → thử lại tick sau.
7. App **không chồng tick**: nếu lượt trước còn chạy → `Bỏ qua tick`.
8. Nếu profile đang đăng dở **chuỗi phần**, slot sau chờ tối đa N phút cho chuỗi xong.
9. Bộ script ngoài mới là nơi **tính giờ đăng** (`xep_gio.py`, `them_gio.py`, `gio_theo_khan_gia.py`, `dieu_tiet_bai.py`) — app chỉ lưu và chạy.
10. Luật giãn cách: **cùng server ≥20 phút, cùng thành phố ≥5 phút, profile chia phần chiếm 25 phút, ≤ `bai_moi_phut` bài/phút, ≤6 bài/3 phút**.
11. M2: 46 lịch (10 đang bật), 29 lịch 2 slot / 17 lịch 1 slot; slot so le **8 phút**; tối đa **2 bài/profile/ngày**.
12. Hàng đợi M2 (snapshot 19:28): **4.358 video chờ + 1 đang đăng**, 382 đã đăng; **412 bài** trong 6 ngày (393 OK / 19 lỗi).

---

## 1. Ba hệ lịch

### 1.1. Bảng so sánh

| | Lịch ngày | Lịch tháng MP4 | Tự động đăng |
|---|---|---|---|
| Bảng chính | `profile_schedules` + `channel_videos` | `schedule_batches` + `scheduled_posts` | `auto_channels` + `auto_profile_settings` |
| Đơn vị | Khung giờ lặp hằng ngày | 1 file MP4 + 1 thời điểm | Kênh YouTube + khung/quét |
| Nguồn | YouTube hoặc folder | File MP4 | YouTube |
| App quét | 30 giây | 30 giây | 2 giây/lần trong khung, hoặc mỗi `interval_min` |
| Trạng thái | pending/posting/posted/error | pending/posting/posted/error/missed | pending/posting/posted/error |
| M2 dùng | **Có** (46 lịch) | Không (0) | Không (0) |

### 1.2. Điểm dễ nhầm

- `scheduled_posts` **không phải** hàng đợi của lịch ngày. Lịch ngày dùng `channel_videos`.
- `schedule_videos` (MCP) chỉ quản `channel_videos`, không quản `scheduled_posts`.
- `schedule_import_channel` nạp vào `channel_videos`; `schedule_import_folder` nạp file local vào `channel_videos` (source=local).
- Lịch tháng MP4 hiện **không có tool MCP tạo**; làm trong UI tab "Lịch tháng".

---

## 2. Bề mặt MCP

### 2.1. Lịch ngày

| Tool | Tham số | Ý nghĩa |
|---|---|---|
| `schedule_dashboard` | `{}` | Tổng quan: ai bật, còn bao nhiêu video chờ, video kế tiếp |
| `schedule_get` | `profile` | Cấu hình + hàng đợi của 1 profile |
| `schedule_save` | `profile`, `enabled`, `youtubeUrl`, `timeSlots[]`, `caption`, `hashtags`, `contentType` (video/short/both), `videoSource` (youtube/local), `folderPath`, `useAiContent`, `aiTargetLang`, `postOrder` (oldest/newest/popular), `minViews`, `maxViews`, `splitEnabled`, `splitMode` (count/minutes), `splitPartCount`, `splitOverMinutes`, `splitPartMinutes`, `forceMinDuration`, `splitRandomOne` | Lưu cấu hình lịch; SQL là UPDATE động (chỉ cột gửi lên), nhưng repo luôn gửi đủ 20 field để tránh mất cấu hình. Schema **thiếu** `renderStyle`/`deleteAfterUpload` dù `schedule_get` trả ra. |
| `schedule_enable` | `enabled`, `folderId?` | Bật/tắt **tất cả** hoặc theo folder; **chỉ UPDATE dòng đã có** trong `profile_schedules`, không tạo lịch mới. Repo khuyến cáo **không dùng** để bật/tắt vài nick (dùng `schedule_save`). |
| `schedule_trigger` | `profile`, `useAiContent?`, `aiTargetLang?` | Đăng NGAY video kế tiếp (đăng thật); chưa rõ có bắt buộc `enabled=1`/có ghi `last_fired` không. |
| `schedule_videos` | `profile`, `action` (list/reset-errored/clear) | `list`: xem queue; `reset-errored`: error→pending, attempts=0; `clear`: xoá **tất cả** `channel_videos auto=0` của profile, **kể cả posted** (chỉ còn `post_history`). |
| `schedule_import_channel` | `profile`, `youtubeUrl?`, `contentType?` | Nạp video từ kênh YouTube vào queue |
| `schedule_import_folder` | `profile`, `folderPath`, `renderMode` (render/direct) | Nạp file MP4 local vào queue |

### 2.2. Tự động đăng

| Tool | Tham số | Ý nghĩa |
|---|---|---|
| `autopost_status` | `{}` | Tổng quan, cấu hình chung, trạng thái canh, quota key YouTube |
| `autopost_channels` | `{}` | Danh sách kênh đang theo dõi |
| `autopost_add_channel` | `profile`, `channelUrl`, `windows[]` ("HH:MM-HH:MM"), `intervalMin` 1..1440 | Thêm/sửa kênh |
| `autopost_remove_channel` | `id` | Gỡ kênh |
| `autopost_set_enabled` | `enabled` | Công tắc tổng (cần VIP) |
| `autopost_profile` | `profile`, `fields?` | Xem/ghi đè cài đặt riêng: `enabled`, `mode` (render/merge), `min_minutes`, `max_minutes`, `split_enabled`, `split_over_minutes`, `part_minutes`, `first_part_enabled`, `first_part_minutes`, `force_min_duration`, `use_ai`, `ai_lang` |
| `autopost_history` | `profile` | Lịch sử video tự động đăng |

### 2.3. Lịch tháng MP4

Không có tool MCP riêng. Bảng `scheduled_posts`/`schedule_batches` được UI tab "Lịch tháng" ghi trực tiếp. `schedule_import_folder` chỉ nạp vào `channel_videos` (queue lịch ngày) với `source='local'`.

### 2.4. Lệnh nội bộ trong binary (UI dùng)

| Nhóm | Lệnh (suy ra từ chuỗi, có thể bị cắt) |
|---|---|
| Lịch ngày | `schedule:get-dashboard`, `schedule:get-config`, `schedule:save-config`, `schedule:save-config-now`, `schedule:set-profile-enabled`, `schedule:set-folder-enabled`, `schedule:set-all-enabled`, `schedule:trigger-now`, `schedule:get-videos`, `schedule:clear-videos`, `schedule:reset-errored`, `schedule:import-channel`, `schedule:import-folder`, `schedule:scan-folder`, `schedule:sync-channel`, `schedule:update-video`, `schedule:log` |
| Autopost | `autopost:get-config`, `autopost:save-config`, `autopost:get-const`, `autopost:list-channels`, `autopost:live-status`, `autopost:history`, `autopost:profile-stats`, `autopost:all-profile-settings`, `autopost:set-profile-enabled`, `autopost:remove-profile`, `autopost:remove-channel`, `autopost:save-setup` |
| Lịch tháng | `calendar:create`, `calendar:inspect`, `calendar:post-now`, `calendar:scan-folder`, `calendar:update`, `calendar:yt-info`, `calendar:yt-load`, `calendar:tiktok-calendar`, `calendar:tiktok-download`, `calendar:cancel-*` |

---

## 3. Mô hình dữ liệu

### 3.1. `profile_schedules` — cấu hình lịch ngày

```sql
CREATE TABLE profile_schedules (
  profile_id INTEGER PRIMARY KEY,
  enabled INTEGER DEFAULT 0,
  youtube_url TEXT DEFAULT '',
  content_type TEXT DEFAULT 'both',       -- video | short | both
  time_slots TEXT DEFAULT '[]',           -- JSON ["08:00","20:30"]
  caption TEXT DEFAULT '',
  hashtags TEXT DEFAULT '',
  last_fired TEXT DEFAULT NULL,           -- "YYYY-MM-DD HH:MM" (giờ máy)
  video_source TEXT DEFAULT 'youtube',    -- youtube | local
  folder_path TEXT DEFAULT '',
  folder_render_mode TEXT DEFAULT 'render',
  use_ai_content INTEGER DEFAULT 0,
  ai_target_lang TEXT DEFAULT 'en',
  split_enabled INTEGER DEFAULT 0,
  split_over_minutes INTEGER DEFAULT 10,
  split_part_minutes REAL DEFAULT 5,
  post_order TEXT DEFAULT 'oldest',       -- oldest | newest | popular
  min_views INTEGER DEFAULT 0,
  max_views INTEGER DEFAULT 0,
  split_mode TEXT DEFAULT 'minutes',      -- count | minutes
  split_part_count INTEGER DEFAULT 3,
  force_min_duration INTEGER DEFAULT 0,
  split_random_one INTEGER DEFAULT 0,
  render_style TEXT DEFAULT 'subseg',     -- M2 dùng 'subseg'; còn giá trị 'pure' (chưa rõ khác biệt)
  delete_after_upload INTEGER DEFAULT 0
);
```

### 3.2. `channel_videos` — hàng đợi lịch ngày

Xem `00_REA_dang_video.md` mục 2.2. Điểm cần nhớ:
- `UNIQUE(profile_id, video_id)`.
- `status` pending/posting/posted/error.
- `view_count` dùng cho `postOrder=popular`.
- `duration_sec` thực tế **0** (đo lúc đăng), `published_at` thực tế **'' hoặc 'NA'**.

### 3.3. `scheduled_posts` — Lịch tháng MP4

Xem `00_REA_dang_video.md` mục 2.3. Điểm cần nhớ:
- `scheduled_at` là **mili-giây epoch**.
- `status`: pending → posting → posted | error | missed.
- `missed` = app tắt quá giờ; chờ "Đăng bù".
- `upload_mode` api/browser; `render_mode` render/direct; `delete_after`.

### 3.4. `auto_channels` — kênh tự động đăng

```sql
CREATE TABLE auto_channels (
  id, channel_url, channel_id, channel_title, profile_id,
  caption, hashtags, use_ai, ai_lang, ai_override,
  enabled INTEGER DEFAULT 1,
  last_seen_video_id TEXT DEFAULT '',
  created_at TEXT DEFAULT '',
  windows TEXT DEFAULT '[]',          -- JSON ["19:00-19:30", ...]
  last_window_key TEXT DEFAULT '',    -- 'YYYY-MM-DD HH:MM' của khung đã có bài
  interval_min INTEGER DEFAULT 0,     -- >0 = quét liên tục mỗi N phút
  watch_since TEXT DEFAULT ''         -- chỉ đăng video ra sau mốc này
);
```

- `last_window_key` đảm bảo **1 bài/khung**, bền qua restart.
- `interval_min > 0` bỏ qua `windows`, quét cả ngày mỗi N phút, đăng **mọi** video ra sau `watch_since`.
- `auto_profile_settings` ghi đè theo profile (enabled, mode render/merge, min/max minutes, split, first part, force min, AI).

---

## 4. Lịch ngày — thuật toán app

### 4.1. Vòng quét

- Scheduler chạy **mỗi 30 giây** (`✅ Scheduler started (interval: 30s)`).
- Nếu lượt trước còn chạy: `⏭️ Bỏ qua tick — lượt trước còn đang chạy`.
- Nếu lấy danh sách lịch lỗi: `❌ Tick aborted — getEnabledSchedules failed`.
- Có lịch bật → **chặn máy ngủ** (`☕ Có lịch đang bật — chặn máy tự ngủ...`); hết lịch → cho ngủ.

### 4.2. Khớp slot

- Với mỗi profile bật lịch, đọc `time_slots` + `last_fired`.
- Khi `now` khớp slot và slot chưa chạy hôm nay:
  ```
  ⏰ Profile <id> (<tên>) — slot HH:MM matched
  ```
- Dữ liệu M2: bài đăng cách slot **0-2 phút** (tick 30s + thời gian khởi động job).
- **Không đăng bù nếu app tắt qua slot** (theo binary/DB 19:28); chỉ Calendar có `missed`.
- `last_fired` được ghi **ngay lúc dispatch**, không phải lúc đăng xong. Nếu job fail sau đó, slot coi như đã dùng; video có thể về `pending` cho slot sau, nhưng slot hiện tại không chạy lại.

### 4.3. Ghi atomic trước khi giao job

```
UPDATE profile_schedules SET last_fired = ? WHERE profile_id = ?
UPDATE channel_videos SET status='posting' WHERE id = ?
```
- Nếu atomic fail: `❌ Atomic fire failed for profile X — skipping dispatch, will retry next tick`.
- Mục đích: không đăng trùng khi app restart/crash giữa chừng.

### 4.4. Chọn video

SQL suy ra từ binary:
```sql
SELECT id FROM channel_videos
WHERE profile_id = ? AND auto = 0 AND status = 'pending'
ORDER BY <post_order>
LIMIT ?;
```
`post_order`:
- `oldest`: `published_at ASC, id ASC`
- `newest`: `published_at DESC, id DESC`
- `popular`: `view_count DESC, published_at ASC, id ASC`

Ngoài ra:
- Lọc `content_type` (video_type).
- Lọc `min_views` / `max_views` nếu > 0.
- M2: 100% `post_order=popular`, min/max views = 0.
- **Quan trọng**: `sort_seq` được app **chốt lúc import/save** theo `postOrder`; lúc chọn video, app lấy theo `sort_seq`, **không tính lại view động**. Vì vậy `nextVideo` trong dashboard phản ánh thứ tự đã chốt (thường trùng view cao nhất lúc import).
- `min_views`/`max_views` được áp **lúc import** (chuỗi binary `bỏ N do lọc lượt xem`), không phải lúc chọn slot. M2 đặt 0.
- **Cảnh báo thực tế**: 9 nick `content_type='short'` chỉ có `video_type='video'` mà vẫn đăng đều → bộ lọc `content_type` có thể không chặn như mô tả, hoặc app ánh xạ `short→video`; cần test thêm.

### 4.5. Giao job + chuỗi phần

- `✅ Job dispatched (youtube) for profile X` (không chia phần).
- `✅ Job dispatched (youtube · ✂️ chia phần — tải & đo trong nền) for profile X` (chia phần).
- Nếu profile đang đăng dở chuỗi phần:
  ```
  ⏳ Profile X — slot Y chờ chuỗi phần trước đăng xong (tối đa N phút)
  ```
- Nếu một phần lỗi:
  ```
  ❌ Phần N lỗi: ... → DỪNG chuỗi, bỏ các phần sau
  ```
- Nếu chưa phần nào lên: video về `pending` để thử slot sau.
- Nếu đã lên ≥1 phần: không retry (tránh trùng) → `error`.

### 4.6. Cập nhật kết quả

- Thành công: `channel_videos.status='posted'`, `posted_at=now`; ghi `post_history` success.
- Thất bại: `attempts++`, `error`; quá max → `error`; nếu chưa lên phần nào → `pending`.
- Recovery khi app khởi động: các dòng kẹt `posting` được đưa về `pending`/`error`
  (`[Scheduler] Recovered N stuck 'posting' video(s)`).

---

## 5. Lịch tháng MP4 (Calendar)

- Scheduler riêng: `[Calendar] ✅ Lịch MP4 started (30s)`.
- Mỗi dòng `scheduled_posts` có `scheduled_at` (ms).
- Khi tới giờ:
  - `pending` → `posting` → `posted`/`error`.
  - Nếu app tắt quá giờ: `missed`, error `App không chạy lúc tới giờ`; chờ "Đăng bù" thủ công.
- `upload_mode`: `api` (VIP, không mở Chrome) hoặc `browser`.
- `render_mode`: `render` hoặc `direct`.
- `delete_after`: xoá file sau đăng.
- `publish_at` = native TikTok `schedule_time` (giây); NULL = app tự canh giờ; TikTok chỉ nhận mốc trong **[15 phút, 30 ngày]**.
- Chống trùng: `SELECT video_id FROM scheduled_posts WHERE status IN ...` + `SELECT local_path ...` trước khi thêm.
- M2: **0 dòng**; không có dữ liệu thực tế để kiểm.

---

## 6. Tự động đăng (autopost)

### 6.1. Công tắc

- Master `autopost_enabled` (config) + license VIP.
- M2: `enabled=false`, `không phải VIP`, 0 kênh.
- Log:
  ```
  [AutoPost] không phải VIP — tạm dừng canh
  [AutoPost] công tắc tổng TẮT — tạm dừng canh
  ```

### 6.2. Chế độ khung giờ

- `windows = ["HH:MM-HH:MM", ...]` (giờ máy).
- Trong khung: quét kênh **vài giây/lần** (`autopost_window_poll_sec=2`).
- Có video mới → tải + đăng ngay; **1 bài/khung**.
- Ngoài khung: không quét.
- `last_window_key` = `YYYY-MM-DD HH:MM` của khung đã có bài; bền qua restart.
- Validate: `Khung {} và {} chồng nhau`, `Khung giờ không hợp lệ: "{}" (dạng 19:00-19:30)`.
- Chưa rõ khung qua nửa đêm (23:00-01:00) có hợp lệ không.

### 6.3. Chế độ liên tục

- `interval_min > 0`: bỏ qua `windows`, quét cả ngày mỗi N phút.
- Đăng **mọi** video ra sau `watch_since` (mốc lúc bật chế độ).
- `last_seen_video_id` tránh đăng lại video cũ.
- **Cảnh báo**: nếu app tắt lâu, mở lại có thể đăng bù **toàn bộ** video mới sau `watch_since` (nguy cơ "xả" nhiều bài). Chưa có dữ liệu thực tế vì M2 không bật.

### 6.4. Cấu hình mặc định (M2)

| Key | Giá trị |
|---|---|
| `autopost_enabled` | `0` |
| `autopost_mode` | `render` |
| `autopost_min_minutes` / `max` | `0` / `0` |
| `autopost_split_enabled` | `0` |
| `autopost_split_over_minutes` | `10` |
| `autopost_part_minutes` | `5` |
| `autopost_force_min_duration` | `0` |
| `autopost_first_part_enabled` / `minutes` | `0` / `3` |
| `autopost_window_poll_sec` | `2` |
| `autopost_default_use_ai` / `ai_lang` | `1` / `ja` |
| `autopost_render_style` | `subseg` |

---

## 7. Bộ script tính giờ (thực tế vận hành)

### 7.1. `xep_gio.py` — xếp 2 bài/ngày cách 12 giờ

- Mỗi profile **2 bài/ngày** cách **12 giờ** (`x`, `x+720`).
- Chọn `x` trong 0..719 phút sao cho **điểm cao nhất**:
  ```
  điểm = hệ_số_giờ(x) + hệ_số_giờ(x+720)
         - 0.08 * (số bài đã xếp trong ±7 phút quanh x và x+720)
  ```
- **Hệ số giờ**:
  - Tiên nghiệm theo giờ ET (người Mỹ hay lướt TikTok): đêm thấp, tối cao.
  - Số liệu thật: view trung vị theo khung 3 giờ ET từ `data/luot_xem/*.jsonl`, video 36h-10 ngày tuổi.
  - Trộn Bayes: `(n*so_lieu + K*tien_nghiem)/(n+K)`, `K=40`; ít dữ liệu → nghe tiên nghiệm, nhiều → nghe số liệu.
- Ràng buộc:
  - Cùng server ≥20 phút.
  - Cùng thành phố ≥5 phút.
  - Profile chia phần chiếm 25 phút.
  - Cùng phút ≤ `bai_moi_phut` bài (config hiện 2).
  - Khung 3 phút ≤ `max(6, 3*bai_moi_phut)` bài.
- ET = VN - 12 (giờ mùa đông).
- Trần lý thuyết theo `bai_moi_phut=2`, 2 bài/nick: `2×1440/2×0.98 ≈ 1.411 nick` (không phải 720 như công thức cũ).

### 7.2. `them_gio.py` — thêm slot cho nick đang có lịch

- Thêm khung khi người dùng duyệt tăng bài/ngày.
- Khung mới cách mỗi khung cũ của chính nick **≥ 0.6 × 1440 / tổng số bài** phút.
- Điểm = hệ số giờ - phạt tải; cùng ràng buộc server/thành phố/25 phút/3 phút.

### 7.3. `gio_theo_khan_gia.py` — đặt giờ theo follower hoạt động

- Nguồn: `data/khan_gia/khan_gia.jsonl` (đọc Studio > Followers > giờ hoạt động, đổi sang giờ VN).
- Điểm 1 khung `x` = trung bình hoạt động follower trong **2 giờ kể từ x**, chia cho giờ cao nhất (0..1).
- Giữ nguyên số bài/ngày (1-2); 2 bài cách ≥5 giờ.
- Giữ luật giãn cách như `xep_gio`.
- Chỉ đổi khi điểm mới hơn điểm cũ **≥0.10**.
- An toàn: chỉ nick đang bật lịch; bỏ acc đã bán/BETA; bỏ nick đang thí nghiệm; không sửa ±15 phút quanh giờ đăng; chỉ đổi `timeSlots`, giữ field khác; đọc lại DB.

### 7.4. `dieu_tiet_bai.py` — giảm/tăng số bài

- **Giảm 2 → 1 bài/ngày** khi:
  - ≥2 trong 6 video gần nhất bị bóp (không lên FYP/penalty/riskWarn), hoặc
  - có video bị gỡ (status 141) trong 7 ngày, hoặc
  - nick mới <7 ngày (soft-start 1 bài/ngày tuần đầu).
- Giữ khung giờ tốt hơn theo hệ số giờ, bỏ khung kia.
- **Trả lại 2 bài** khi đã giảm ≥7 ngày, có ≥3 video mới, 0 bóp, không 141.
- An toàn: bỏ acc đã bán/BETA; chỉ nick đang bật; không sửa ±15 phút quanh giờ đăng; đọc lại DB.

#### 7.4.1. `tang_bai.py` — tăng 1 → 2 (và nhóm "ngôi sao" 3)

- Luật 1: nick sạch ≥7 ngày, đang 1 khung, không trong `dieu_tiet`, ≥3 video ≥24h, ≤1/6 video bị bóp, không 141 → thêm khung lên 2 bài/ngày.
- Luật 2: nhóm "ngôi sao" (video ≥10k view hoặc +≥10 follower/ngày) chia T/C: T = 3 bài/ngày, C = 2 bài/ngày; so kết quả 15/12.
- Thêm slot bằng `them_gio.them`.

#### 7.4.2. `xep_1000.py` — quy hoạch 1000 profile (không ghi app)

- Mô hình 3 bài/ngày theo chu kỳ 8 giờ: `b`, `b+480`, `b+960`.
- Quy hoạch động trên vòng 480 phút, mỗi cửa sổ 3 phút ≤ trần; dựng lịch với `TRAN=7`, rót đều 7 phút.
- Gán thành phố/server tránh cùng thành phố <5 phút; kiểm lại toàn bộ; chỉ ghi JSON kế hoạch, không gọi `schedule_*`.

### 7.5. `kiem_gian_cach_0311.py` — kiểm luật giãn cách

- Cùng server ≥20 phút; cùng thành phố ≥5 phút; ≤6 slot/3 phút.
- Profile chia phần chiếm 25 phút.
- Chỉ đọc, in vi phạm.

### 7.6. Bẫy import kênh (đã xảy ra thật)

- `schedule_import_channel` có thể **ghi đè `content_type`** (ví dụ nick Shorts bị lật sang `both`), làm **video dài lọt vào nick không chia phần**.
- Vì vậy sau khi import, script phải `schedule_save` lại với `contentType` đúng (`short` cho nick Shorts, `both` cho nick chia phần) rồi đọc lại DB kiểm.
- Với nick Shorts, app có thể gán `video_type='video'` dù video lấy từ tab `/shorts`; script đếm mọi dòng là shorts.
- `schedule_import_channel` chạy nền, trả `jobId`; script poll `get_job` (tối đa ~40 lần × 55 giây) rồi `schedule_get` xem `videoCount`/`byStatus`.
- `tu_kiem.py` có kiểm tra: nick `split_enabled=0` mà có `channel_videos.video_type='video'` status pending → **lỗi**.
- `nap68.py` từng nạp `both` + diệt `/videos`; 13/61 nick Shorts bị lọt video dài (bài học 30/11-02/12).
- **Giới hạn nạp**: 29 profile có đúng **100 video**; #92 = 488, #75 = 246, #59 = 145 (nạp nhiều lần) → nhiều khả năng **~100 video/lần nạp**, chưa có hằng số công khai.
- **Import xếp lại toàn bộ queue** theo `postOrder` (chốt `sort_seq`); muốn Shorts trước phải giữ queue chỉ gồm Shorts đến gần hết, không thể nạp Shorts trước rồi thêm video dài.
- Import dùng `INSERT ... ON CONFLICT(profile_id,video_id) DO UPDATE SET view_count=...` → không đổi status cũ; `schedule_import_folder` chống trùng theo `local_path`.

### 7.7. `chia_2110.py` — chia kênh + xếp 2 slot/acc

- Mỗi kênh → 1 acc; chia đều theo lô, xen kẽ acc Nord.
- Xếp 2 slot/acc cách 11-13 giờ (ưu tiên 12).
- Luật: cùng server ±20 phút, cùng thành phố ±5 phút, ≤5 slot khác trong ±2 phút, chọn chỗ thua nhất.

---

## 8. Bằng chứng số liệu (M2, 08/12/2026)

### 8.1. Cấu hình lịch

| Chỉ số | Giá trị |
|---|---:|
| Tổng `profile_schedules` | **46** |
| Đang bật | **10** |
| `video_source` | 46 youtube |
| `content_type` | 44 short, 2 both |
| `split_enabled` | 46 |
| `split_mode` | 46 minutes |
| `split_over_minutes` | 42 × 2 phút, 4 × 3 phút |
| `split_part_minutes` | 42 × 1.5, 1 × 2.0, 3 × 3.0 |
| `split_part_count` | 46 × 3 |
| `split_random_one` | 45 × 1, 1 × 0 |
| `use_ai_content` | 46 × 1 |
| `post_order` | 46 popular |
| `force_min_duration` | 46 × 0 |
| `delete_after_upload` | 46 × 0 |
| Slot | 29 lịch 2 slot, 17 lịch 1 slot |
| Slot cách nhau | **660 phút (11 giờ)** với 27/29 lịch 2 slot; 720 phút (12 giờ) với 2 lịch còn lại |
| Slot so le giữa profile | **8 phút** (07:00, 07:08, 07:16…); 10 nick bật hiện tại 07:08–11:56 và 18:08–22:56 |
| Tổng slot/ngày (10 bật) | **20 slot** |
| Kiểm luật 08/12 | 0 vi phạm server <20'; 0 vi phạm city <5'; **4 cặp <25'** do bật split: NY 24' (#74→#57), LA 16' (#66→#86), lặp lại buổi tối |

### 8.2. Hàng đợi

| Chỉ số | Giá trị |
|---|---:|
| `channel_videos` | **4.741** |
| pending | **4.358** |
| posting | **1** |
| posted | **382** |
| Profile có queue | 46 |
| Top queue | profile 92: 488 video |
| `view_count` | 0 → 167.000.000 (trung bình 355.753) |
| `duration_sec` | 0 (toàn bộ) |
| `published_at` | '' 3.768, 'NA' 973 |
| `attempts` | 0: 4.725, 1: 16 |

### 8.3. Kết quả đăng

| Chỉ số | Giá trị |
|---|---:|
| `post_history` | **412 (393 success / 19 failed)** |
| Bài/ngày | 70-79 (03-07/12), **32** (08/12 đến 12:13 UTC) |
| Tối đa/profile/ngày | **2** |
| Khoảng cách 2 bài | phổ biến 7-8 phút (do so le) |
| Giờ UTC cao điểm | 00-04, 11-15 (VN: 07-11, 18-22) |

### 8.4. Autopost / Calendar

| Chỉ số | Giá trị |
|---|---:|
| `auto_channels` | 0 |
| `auto_profile_settings` | 0 |
| `scheduled_posts` | 0 |
| `schedule_batches` | 0 |
| Log Calendar | 33 lần start, 0 bài |
| Log AutoPost | 65 lần "không VIP"/"công tắc tắt" |

---

## 9. Điều chưa rõ / cần kiểm

1. **Đăng bù lịch ngày**: **KHÔNG thấy cơ chế đăng bù** nếu app tắt qua slot (kết luận từ binary/DB của subagent 19:28). Repo `lam_moi_app.py`/`doi_hang_loat.py` tin là có (29/11, né −8…+25 phút), có thể chỉ đúng khi app mở lại **sát slot 1–2 phút**. Calendar mới có `missed` + "Đăng bù" thủ công. Cần test tắt 30 phút/2 giờ rồi mở.
2. **Cửa sổ khớp slot**: khớp đúng phút hay có dung sai ±N phút? Dữ liệu cho thấy đăng 0-2 phút sau slot.
3. **`last_fired` với 2 slot**: lưu 1 giá trị; logic so sánh date+slot; cần test.
4. **Số lần retry tối đa** trước `parked as error`.
5. **`min_views`/`max_views`**: áp **lúc import** (binary `bỏ N do lọc lượt xem`), không phải lúc chọn slot; M2 đặt 0 nên chưa kiểm được hành vi thực.
6. **Giới hạn import**: nhiều khả năng **~100 video/lần** (29 profile đúng 100; #92 488, #75 246, #59 145 do nạp nhiều lần); chưa có hằng số/MCP docs xác nhận.
7. **Lịch tháng MP4**: không có tool MCP; UI tạo batch; chưa có dữ liệu thực tế.
8. **Autopost**: chưa từng chạy (0 kênh, không VIP); logic windows/interval suy từ schema + mô tả, chưa có log thực.
9. **`render_style`**: `subseg` khác gì `pure`; M2 chỉ dùng `subseg`.
10. **Máy ngủ**: app chặn ngủ khi có lịch bật; nếu app crash, lịch có chạy bù không.
11. **`schedule_save` partial**: SQL là UPDATE động (chỉ cột gửi lên) nhưng repo luôn gửi đủ 20 field; chưa test gửi thiếu.
12. **`videoSource`**: schema enum `youtube/local`, mô tả `folderPath` lại ghi "khi videoSource=folder" — giá trị thật là `local`.
13. **`schedule_trigger`**: có bắt buộc `enabled=1`? có ghi `last_fired`/đánh dấu slot không? có thể đăng trùng nếu gọi sát slot?
14. **`schedule_videos clear`**: xoá cả dòng `posted` trong `channel_videos` (chỉ còn `post_history`); UI có cảnh báo không?
15. **`content_type` vs `video_type`**: 9 nick `short` chỉ có `video_type='video'` vẫn đăng → cần test app ánh xạ `short→video` hay bỏ lọc.

---

## 10. File:dòng / nguồn

- MCP schema: `%APPDATA%\tiktokmanager\mcp-cache.json` (tool `schedule_*`, `autopost_*`).
- DB: `%APPDATA%\tiktokmanager\profiles.db` — `profile_schedules`, `channel_videos`, `scheduled_posts`, `schedule_batches`, `auto_channels`, `auto_profile_settings`.
- Log: `%APPDATA%\tiktokmanager\logs\app.log` — `[Scheduler]`, `[Calendar]`, `[AutoPost]`.
- Binary: `C:\Users\8\AppData\Local\Tiktok Manager\TiktokManager2.exe` — SQL, chuỗi `markScheduleFireAtomic`, `schedule:*`, `autopost:*`.
- Script: `scripts/xep_gio.py`, `them_gio.py`, `gio_theo_khan_gia.py`, `dieu_tiet_bai.py`, `tang_bai.py`, `xep_1000.py`, `kiem_gian_cach_0311.py`, `chia_2110.py`, `gan_kenh_moi.py`, `nap68.py`, `lam_moi_app.py`, `tinh_hinh_dang_bai.py`.

---

## 11. Gợi ý áp dụng cho dự án điện thoại (CHƯA làm — chỉ ghi nhận)

1. **Bộ xếp giờ chạy trên PC**, không chạy trên điện thoại: mỗi máy có 1-2 slot/ngày; slot so le 8 phút; tôn trọng cùng server ≥20 phút, cùng thành phố ≥5 phút, 25 phút cho chuỗi phần.
2. **Hàng đợi riêng từng máy**: video_id, đường dẫn file, tiêu đề, caption, hashtag, thời lượng, trạng thái; không để 2 máy cùng video.
3. **Điều kiện trước khi đăng**: TUN + proxy sống + IP đúng nước + TikTok đã đăng nhập; nếu không → bỏ slot, không đăng bù mù.
4. **1 slot = 1 bài** (nếu chia phần ngẫu nhiên 1 phần); nếu đăng tuần tự nhiều phần thì chờ chuỗi xong mới sang slot sau.
5. **Theo dõi kết quả**: sau khi mở share sheet/bấm đăng, đọc lại profile; chỉ ghi "đã đăng" khi thấy video mới; lỗi thì đưa về pending cho slot sau, tránh retry nếu đã lên.
6. **Điều tiết**: nick mới <7 ngày → 1 bài/ngày; bị bóp/gỡ → giảm còn 1; sạch ≥7 ngày → trả 2.

## 12. Kết luận REA đăng lịch

1. App có **3 hệ lịch tách biệt**; vận hành thực tế dùng **lịch ngày**.
2. App chỉ là **bộ chạy lịch**: tick 30s, khớp slot, atomic `last_fired`, chọn video theo `postOrder`, giao job, retry có kiểm soát trùng.
3. **Bộ script ngoài mới là "bộ não" xếp giờ**: tối ưu theo giờ ET + view thật + follower, tuân thủ giãn cách server/thành phố/25 phút/3 phút.
4. M2 hiện: 46 lịch, 10 bật, **4.358 video chờ + 1 đang đăng**, **412 bài** (393 OK), 2 bài/profile/ngày; autopost và lịch tháng chưa dùng.
5. Muốn bê sang dự án điện thoại: cần tái tạo **3 phần** — (a) hàng đợi video, (b) bộ chọn video theo `postOrder` + split, (c) bộ xếp giờ theo ràng buộc; không chỉ copy UI.
