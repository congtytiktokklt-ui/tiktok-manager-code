# Theo dõi TikTok & kiểm soát nick — Tiktok Manager

> Ngày: 08/12/2026. Mục đích: trả lời "có cần xây hệ thống giám sát mới không, làm lâu không, và kiểm soát nick thế nào".
> Kết luận trước: **không cần xây mới**. Dự án đã có sẵn 80–90% thứ cần theo dõi; chỉ thiếu một chỗ gộp PC + điện thoại + license và vài cảnh báo.

---

## 0. Trả lời nhanh

| Câu hỏi | Trả lời |
|---|---|
| Có cần làm dashboard mới không? | **Không cấp thiết.** Đã có web `8686`, `tom_tat.md`, `suc_khoe_nick`, `tinh_hinh_dang_bai`, `canh_app`, `canh_gac`. |
| Làm lâu không? | Dùng cái có sẵn: **0 ngày**. Gộp thêm 1 trang read-only PC + phone + license: **1–2 ngày**. Real-time + lịch sử + alert: **1–2 tuần** — chưa cần. |
| Có cần thiết không? | Chỉ **3 việc thật sự cần**: license trước 28/12, tắt WARP trên điện thoại, theo dõi queue/407. Còn dashboard là tiện, không bắt buộc. |
| Kiểm soát nick thế nào? | Dùng MCP read/write có sẵn + script chuyên trách; tuân luật 10 browser, 1 acc Nord, 407 nghỉ 15 phút, không đụng acc đã bán. |

---

## 1. Cần theo dõi những gì?

### 1.1. Thông tin tài khoản

| Chỉ số | Ý nghĩa | Nguồn |
|---|---|---|
| `@handle`, tên, vùng | Danh tính nick | `check_info`, `profiles_get` |
| Follower | Tăng/giảm, mốc 100/500/1k/10k | `check_info`, `quet_hang_ngay.py` |
| Số video | Tổng video công khai | `check_info`, `check_post` |
| Email ẩn, loại tài khoản, tick xanh | Hồ sơ nâng cao | `check_user` |
| Cookie/session còn sống | Nick còn đăng nhập được | `check_info` |
| Trạng thái nick | Thành phẩm / sắp đạt / sao / khỏe / chậm / bóp / jail / ngâm / chết / chưa setup | `suc_khoe_nick.py` |

### 1.2. Đăng bài & hàng đợi

| Chỉ số | Nguồn |
|---|---|
| Bài OK/lỗi 24h, % lỗi | `post_history`, `tinh_hinh_dang_bai.py` |
| Lỗi theo nhóm (tải video, sign, 407, login, ban, HTTP) | `tinh_hinh_dang_bai.py` |
| Khoảng lặng >45 phút không đăng | `tinh_hinh_dang_bai.py`, `canh_app.py` |
| Nick bật lịch nhưng 48h không có bài OK | `tinh_hinh_dang_bai.py` |
| Queue còn bao nhiêu video, video kế tiếp | `schedule_dashboard`, `schedule_get`, `channel_videos` |
| Slot/ngày, giờ đăng, `last_fired` | `schedule_get`, `profile_schedules` |
| Bài lỗi có thể reset | `schedule_videos action=reset-errored` |

### 1.3. Hiệu suất video

| Chỉ số | Nguồn |
|---|---|
| View từng video, like/comment/share/save | `check_post` → `awemeList` |
| View trung vị, view 3 ngày, video 0 view | `do_luot_xem.py`, `web_video.py` |
| Video bị ẩn / Only me / Content under review | `soi_studio.py` (Studio API) |
| Video bị gắn cờ vi phạm, lý do | `check_violations_detail`, `check_account checks=["violations"]` |
| Cờ shadow/riskWarn/penaltyFlag/isPrivate/isDelete | `check_post` |
| Top video, xu hướng tăng/giảm | `cong_ty.py`, `web_video.py` |

Lưu ý: **không tin ô follower/`check_account` mặc định của app** — skill ghi rõ app từng báo “sạch” khi nick có 18 video bị gõ. Follower phải đọc bằng `check_info`/“profile đọc”; vi phạm phải đọc Studio của chính nick.

### 1.4. Tiền & Creator Rewards

| Chỉ số | Nguồn |
|---|---|
| Ví, dashboard, RPM | `check_account checks=["money"]` |
| Trạng thái bật kiếm tiền | `check_account checks=["creativeRewards"]` |
| KYC, phương thức rút | `check_account checks=["kyc","payment"]` |
| Doanh thu từng video (quvv, Standard, Additional, RPM) | `video_revenue` |

### 1.5. Kỹ thuật / hạ tầng

| Chỉ số | Nguồn |
|---|---|
| App sống/treo, API trả lời | `app_info`, `canh_app.py`, `canh_gac.py` |
| Số browser đang mở (≤10) | `browser_running`, `tool_profile/dieu_phoi.py` |
| Proxy sống/chết, 407 | `post_history`, `canh_gac.py`, `sproxy` |
| Dung lượng ổ profile | `canh_gac.py` (<5 GB cảnh báo) |
| Task Windows lỗi | `canh_gac.py` |
| License còn hạn | `license/cache.json` (đọc) — **28/12/2026** |
| Proxy YouTube chết | `canh_app.py` (≥30% hoặc ≥8 lỗi tải/60') |

### 1.6. Điện thoại

| Chỉ số | Nguồn |
|---|---|
| ADB device, pin, Wi-Fi | `adb_core`, cửa sổ Tình trạng/phone app |
| TUN/proxy, IP thật trong máy, nước, múi giờ | `adb_core.kiem_ip_trong_may`, `tun_manager` |
| TikTok đã cài, đã đăng nhập, tên nick | `adb_core`, `giao_dien` |
| 6 điểm an toàn (TUN, IP, múi giờ, ngôn ngữ, app rác, màn hình/Google) | `don_may.kiem_an_toan_tiktok` |
| Lần đăng cuối / trạng thái | `du_lieu.json`, UI phone |

---

## 2. Hệ thống đang có sẵn (không cần xây mới)

| Thành phần | Việc nó làm | Tần suất |
|---|---|---|
| `scripts/cong_ty.py` | Gộp số liệu toàn máy: `tom_tat.md`, `bang_dieu_khien.html`, `chi_so.jsonl`, `so_lieu.json` | Mỗi giờ / theo lệnh |
| `scripts/web_bang.py` | Web 8686 + Cloudflare: Tổng quan, Hôm nay, Báo cáo, Nhật ký, Bài học, Lịch, Sổ tay | 24/24 |
| `scripts/web_tong_quan.py` | Trang tổng quan dễ hiểu + biểu đồ | Theo web |
| `scripts/web_video.py` | Tab Video & View: bài OK/lỗi, view, 0-view | Theo web |
| `scripts/tinh_hinh_dang_bai.py` | 24h so với N ngày, nhóm lỗi, khoảng lặng, nick cần xem | Theo lệnh / báo cáo |
| `scripts/quet_hang_ngay.py` | Quét follower + đếm video hụt + tình hình đăng bài (~45 phút/1.000 nick) | Hằng ngày |
| `scripts/suc_khoe_nick.py` | Thẻ sức khoẻ từng nick: giai đoạn, ngâm bao lâu, bước tiếp, ai lo | Hằng ngày |
| `scripts/soi_studio.py` | Đọc Studio để biết video bị ẩn/review/vi phạm | Khi cần / Chủ nhật |
| `scripts/soi_0view.py` | Phát hiện 0-view jail, tạm dừng | Hằng ngày |
| `scripts/nick_chet.py` | Tắt lịch nick chết, lưu trạng thái | Khi cần |
| `scripts/dieu_tiet_bai.py` | Giảm/tăng bài theo sức khoẻ nick | 08:10, 13:10 |
| `scripts/canh_app.py` | App tắt, lịch đứng 90', proxy YouTube, AI quá hạn | Mỗi giờ |
| `scripts/canh_gac.py` | App chết (tự mở), lịch kẹt 4h, 407, task lỗi, ổ đĩa | Mỗi 30 phút |
| `scripts/kiem_trang_thai.py` | 24h/48h, 407, sức chứa | Khi cần |
| `data/cong_ty/so_lieu.json` | Đã có sẵn: `nick_doc`, `tang_fl`, `ok24/loi24`, `view_tv`, `ty_bop`, `slot_ngay`, `ram_pct`, `o_trong_gb`, `top_video`, `loi_dang` | Mỗi giờ |

**Nghĩa là:** những gì bạn muốn “theo dõi TikTok” đã có người làm rồi. Vấn đề chỉ là **mở đúng chỗ** và **đọc đúng số**, không phải viết thêm.

---

## 3. Kiểm soát nick TikTok — làm được những gì?

### 3.1. Đọc / kiểm tra (an toàn)

| Việc | Tool |
|---|---|
| Danh sách, tìm nick | `profiles_list` |
| Chi tiết 1 nick (proxy, cookie, tiền, KYC…) | `profiles_get` |
| Đọc lại thông tin TikTok (handle, follower, vùng, video) | `check_info` |
| Đọc tiền / vi phạm / Creative Rewards / KYC / PTTT | `check_account` |
| Đọc hồ sơ nâng cao (email ẩn, Pro/Business, tick) | `check_user` |
| Danh sách video + view/like/comment/shadow/riskWarn | `check_post` |
| Danh sách video bị gắn cờ + lý do | `check_violations_detail` |
| Doanh thu từng video | `video_revenue` |
| Nick đang mở browser | `browser_running` |

### 3.2. Ghi / điều khiển (cần cẩn thận)

| Việc | Tool | Lưu ý |
|---|---|---|
| Sửa email / mật khẩu email / user / pass TikTok | `profiles_edit` | Chỉ lưu DB, không đăng nhập |
| Ghi chú, đặt “đăng gần nhất” | `profiles_set_note`, `profiles_set_last_posted` | Nhãn, không đăng |
| Chuyển folder | `profiles_move_folder` | Không chuyển acc đã bán |
| Bật/tắt upload bypass | `profiles_set_bypass` | M2 đang 0/122 |
| Đổi proxy hàng loạt | `proxy_set` | Mỗi acc Nord 1 profile, tránh trùng server |
| Cập nhật geo/timezone/vân tay theo proxy | `proxy_refresh` | Từng nick, cách 5 giây |
| Mở/đóng browser | `browser_open`, `browser_close` | Tối đa 10; 1 acc Nord = 1 browser |
| Lưu lịch, bật/tắt, đăng ngay | `schedule_save`, `schedule_enable`, `schedule_trigger` | `schedule_trigger` là đăng thật |
| Quản queue | `schedule_videos` | `clear` xoá cả posted |
| Import kênh / folder | `schedule_import_channel`, `schedule_import_folder` | Có thể lật content_type; kiểm lại |
| Đăng video | `post_video` | Đăng thật, khó gỡ |
| Tạo/import/xoá mềm/khôi phục | `profiles_create`, `profiles_import`, `profiles_trash`, `profiles_restore` | Thùng rác khôi phục được |
| Thao tác sâu trong browser | `browser_call` | Toàn quyền, dễ sai |

### 3.3. Luật an toàn (đã có trong skill, phải giữ)

1. Tối đa **10 browser** mở cùng lúc; mỗi acc Nord **1 browser**.
2. Gặp **407 / Proxy die** → nghỉ **15 phút**, không dò proxy hàng loạt.
3. Không đụng acc **đã bán** (folder có “BÁN” + `data/da_ban.json`).
4. Không sửa lịch trong **±15 phút** quanh giờ đăng; không đổi hồ sơ từ 8 phút trước đến 25 phút sau giờ đăng.
5. Không tin số follower/`check_account` mặc định; đọc bằng `check_info`/Studio.
6. Chạy **THỬ** trước, `--that` sau; sao lưu trước khi sửa dữ liệu.
7. Việc hàng loạt (>20 nick) phải hỏi lại; không tự tắt/bật lịch, chuyển folder, đổi kênh, xoá.

---

## 4. Nhịp theo dõi đề xuất (không cần code)

### Hằng ngày
- Mở web **8686** → tab Tổng quan / Hôm nay: `ok24/loi24`, `view_tv`, `ty_bop`, `slot_ngay`, `canh_bao`.
- Đọc `data/cong_ty/tom_tat.md` (nếu không mở web).
- Xem `data/canh_app/canh_bao_<ddmm>.md` + `data/canh_gac/canh_bao_<ddmm>.md`.
- Chạy `tinh_hinh_dang_bai.py` nếu cần báo cáo 24h.
- Điện thoại: mở cửa sổ Tình trạng/Trung tâm acc, kiểm ADB/TUN/IP; đảm bảo WARP đã tắt.

### Hằng tuần
- `suc_khoe_nick.py` (thẻ sức khoẻ, nick nào ngâm, bước tiếp).
- `soi_studio.py` Chủ nhật (video ẩn/review/vi phạm).
- Kiểm license, dung lượng ổ, backup.
- So `chi_so.jsonl` tuần này với tuần trước.

### Hằng tháng
- Tổng kết tháng, cập nhật điều khoản TikTok, rà ngách/kênh, backup USB.

---

## 5. Còn thiếu gì? Có nên làm dashboard không?

### Đang thiếu (nhỏ)
1. **Một chỗ gộp PC + điện thoại + Nord + license** — hiện web 8686 chủ yếu PC, phone app riêng.
2. **Cảnh báo license sắp hết** (28/12/2026).
3. **Cảnh báo WARP/Surfshark trên điện thoại** (6/10 máy đang bật).
4. **Cảnh báo Nord pool**: acc nào quá tải, server trùng PC/phone, 407.
5. **Lịch sử follower/view theo ngày** đã có `chi_so.jsonl` nhưng chưa gộp phone.

### Có nên làm dashboard?
- **Nếu chỉ để nhìn**: không cần. Web 8686 + báo cáo đã đủ.
- **Nếu muốn một màn hình duy nhất** cho PC + phone + Nord + license: làm **1 trang read-only 1–2 ngày**; không ghi app, không rủi ro.
- **Nếu muốn real-time + alert + lịch sử**: 1–2 tuần; chỉ đáng khi vận hành >100 nick hoặc nhiều máy.

### 3 việc đáng làm hơn dashboard
1. Gia hạn license trước 28/12 + lưu installer 3.4.20.
2. Tắt WARP/Surfshark trên 10 máy.
3. Đặt cảnh báo queue <10, 407, lịch đứng — đã có `canh_app`/`canh_gac`, chỉ cần đọc.

---

## 6. Kết luận

- **Theo dõi TikTok**: đã có đủ tool và báo cáo; không cần xây mới. Quan trọng là đọc đúng nguồn: `check_info`/`check_post`/`check_account`/Studio, không tin ô follower mặc định.
- **Kiểm soát nick**: đã có MCP đọc/ghi + script chuyên trách; giữ luật 10 browser, 1 acc Nord, 407 nghỉ 15 phút, không đụng acc bán.
- **Dashboard**: tiện, không bắt buộc; 1–2 ngày nếu chỉ read-only, 1–2 tuần nếu real-time. Để sau cũng được.
- **Việc gấp thật**: license, WARP, queue/407, backup — không phải code.

---

## 7. Nguồn / lệnh nhanh

```powershell
# Web tổng quan
py -X utf8 scripts/web_bang.py            # http://localhost:8686

# Báo cáo nhanh
py -X utf8 scripts/tinh_hinh_dang_bai.py
py -X utf8 scripts/suc_khoe_nick.py --in

# Kiểm tra app / MCP
py -X utf8 scripts/mcp.py app_info
py -X utf8 scripts/mcp.py list check

# Kiểm tra 1 nick
py -X utf8 scripts/mcp.py check_info '{"profiles":[55]}'
py -X utf8 scripts/mcp.py check_post '{"profile":55,"count":10}'
py -X utf8 scripts/mcp.py check_account '{"profiles":[55],"checks":["money","violations","creativeRewards"]}'

# Canh báo
Get-Content data\canh_app\canh_bao_<ddmm>.md
Get-Content data\canh_gac\canh_bao_<ddmm>.md
```

> Tài liệu này chỉ để hiểu/giám sát; **không sửa gì trong app hay phone_tiktok**.
