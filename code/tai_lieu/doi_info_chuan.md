# Đổi info máy Android để nuôi acc TikTok — chuẩn và giới hạn thật

> Tổng hợp nghiên cứu 07/12/2026 (mã nguồn Android 8.1, tài liệu Google, phân tích TikTok v46/47,
> kinh nghiệm cộng đồng phone farm). Dùng kèm công cụ `artemis/dieu_khien/doi_info.py`.

## 1. Kết luận quan trọng nhất

Máy **không root** thì **không thể** đổi thứ quyết định việc TikTok gom acc:
model, build fingerprint, CPU/GPU, cảm biến, camera, IMEI, MAC, **ANDROID_ID (SSAID)**.

Vì vậy **đừng giả** model / màn hình. Cái thật sự có tác dụng chỉ là:

| Việc | Vì sao có tác dụng |
|---|---|
| **IP/proxy riêng, cố định, đúng nước** | yếu tố liên kết mạnh nhất; IP đi vào mọi request |
| **Múi giờ khớp nước proxy** | bị đối chiếu với IP, ngôn ngữ, SIM |
| **Ngôn ngữ/locale khớp nước proxy** | như trên; đổi *trước* lần mở TikTok đầu tiên |
| **Đặt lại GAID** (mã quảng cáo) | ID thật, OS cấp, TikTok gửi đi; "đã đặt lại" là trạng thái hợp lệ |
| **Gỡ TikTok + cài lại sạch** | đổi `iid/cdid/clientudid/install_time`; xoá dữ liệu cũ |
| **Xoá thư mục rác** (`/sdcard/Android/data/...`, DCIM/TikTok…) | dữ liệu còn sót sau khi gỡ |
| **Mỗi máy 1 acc Google (hoặc không đăng nhập)** | 1 acc Google dùng chung là cầu nối liên kết |
| **Bộ app giống người thật, không app clone/root/mock GPS** | TikTok dò `is_root/is_hook/is_multi_app/is_mock_location` |
| **Hành vi khác nhau, không chạy đồng loạt** | chống cả fingerprint lẫn hành vi |

## 2. Những thứ KHÔNG đổi được (và tại sao)

- **ANDROID_ID**: từ Android 8 là SSAID = HMAC(khoá theo user, chữ ký APK), lưu trong
  `settings_ssaid.xml`. `settings put secure android_id` chỉ sửa bản ghi "legacy"; mã nguồn
  `SettingsProvider` Android 8.1 trả SSAID cho mọi app (uid ≥ 10000) → app **không thấy** đổi.
  Chỉ đổi được bằng factory reset hoặc cài APK ký lại (clone).
- **Model / brand / fingerprint / CPU / GPU / sensor / camera**: `ro.*` chỉ đọc sau khi boot, cần root
  và cả `resetprop`; nhưng đổi nửa vời sẽ lệch với `/proc/cpuinfo`, GPU renderer, MD5 danh sách cảm biến.
- **Multi-user**: Samsung 8.1 giới hạn `pm get-max-users` = **1** → không tạo được user/guest mới
  (nếu tạo được thì mỗi user có SSAID + GAID riêng — đây là cách "sạch" nhất, nhưng máy này không có).
- **Múi giờ bằng lệnh**: `service call alarm 3 s16 <tz>` và `settings put global time_zone` đều
  **không có tác dụng** trên máy này (thiếu quyền SET_TIME_ZONE) → phải bấm trong Cài đặt.
- **Ngôn ngữ bằng lệnh**: `setprop persist.sys.locale` chỉ đổi thuộc tính, runtime vẫn như cũ →
  phải bấm trong Cài đặt (Samsung hỏi "Đặt … làm ngôn ngữ mặc định?").
- **`wm size` / `wm density`**: đổi được nhưng **không nên** — TikTok đọc cả độ phân giải vùng app
  lẫn panel thật và density của model; lệch là mâu thuẫn tự tính được.

## 3. Quy trình chuẩn trước khi đăng nhập acc mới (1 máy)

1. Proxy/IP riêng, đúng nước, cố định (sticky), có kill-switch.
2. `doi_info.py --may MayN --lam-moi --nuoc XX --cai-tiktok --that` (làm đúng thứ tự):
   - múi giờ theo nước proxy (bấm Cài đặt, giữ đồng hồ tự động, tắt tự động múi giờ),
   - đặt lại GAID,
   - gỡ TikTok + họ ByteDance, xoá thư mục rác,
   - đặt lại tên máy bình thường,
   - đổi ngôn ngữ theo nước (bước cuối, vì đổi xong giao diện thành tiếng nước đó),
   - cài lại TikTok từ APK đã kiểm chữ ký.
3. Kiểm: `doi_info.py --may MayN --tu-kiem --nuoc XX` → tất cả "ĐẠT".
4. Chỉ mở TikTok khi điện thoại đã ở đúng nước (tz + ngôn ngữ + IP) — phiên đầu xem feed vài phút,
   không đăng ngay, không chạy 10 máy cùng lúc.
5. Từ lúc acc đã sống: **không đổi info nữa** (TikTok báo ID mỗi giờ kèm cờ `is_data_changed`).

## 4. Dùng công cụ

```
py -X utf8 dieu_khien/doi_info.py --xem                          # bảng info + cảnh báo
py -X utf8 dieu_khien/doi_info.py --may May3 --nuoc US           # chạy thử
py -X utf8 dieu_khien/doi_info.py --may May3 --lam-moi --nuoc US --cai-tiktok --that
py -X utf8 dieu_khien/doi_info.py --may May3 --tu-kiem --nuoc US
py -X utf8 dieu_khien/doi_info.py --may May3 --hoan-tac --that   # trả múi giờ/ngôn ngữ/tên về lúc trước
```

Cờ phụ: `--giu-ngon-ngu`, `--sach`, `--gaid`, `--cai-tiktok`, `--tra-hinh`, `--xoa-anh`,
`--xoa-chrome`, `--ten "..."`, `--may all`.

Mọi lần chạy thật đều ghi `dieu_khien/doi_info_nhat_ky.json`; giá trị gốc để hoàn tác ghi ở
`dieu_khien/doi_info_goc.json`.

## 5. Cảnh báo

- Đổi info khi acc **đang đăng nhập** là có hại (TikTok thấy `is_data_changed`, dễ checkpoint).
- Đừng cài app clone / Parallel Space / VirtualXposed / mock GPS / Xposed trên máy farm.
- Đừng root 10 máy: mất Knox vĩnh viễn, hỏng Play Integrity, mà vẫn không che được CPU/GPU/sensor.
- Đừng coi "gỡ + cài lại" là "máy mới": IP, GAID cũ, hành vi, nội dung vẫn nối acc.
- Đừng dùng chung email/SĐT/Google account/thẻ giữa các máy.

## 6. Nguồn chính

- Settings.Secure / ANDROID_ID (SSAID): developer.android.com/reference/android/provider/Settings.Secure
- Mã nguồn `SettingsProvider` Android 8.1: `isNewSsaidSetting()`, `getSsaidSettingLocked()`
- Phân tích TikTok Android v46/47 (device_register, openudid, sensor hash, `is_data_changed`):
  github.com/akitaonrails/tiktok_analysis (docs 05, 08, 14)
- Play Integrity (SafetyNet tắt 01/2025): developer.android.com/google/play/integrity
- Samsung giới hạn user: `pm get-max-users` = 1 (đã kiểm trên máy thật)
- App Cloner / Android Faker / Privacy Kit: tài liệu hãng (cần trả phí / cần root, không dùng ở đây)
