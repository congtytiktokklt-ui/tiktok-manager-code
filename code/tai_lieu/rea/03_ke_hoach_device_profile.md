# Kế hoạch nghiên cứu “hồ sơ thiết bị” cho TikTok app

> Lập 09/12/2026. **Chưa triển khai** — đây là kế hoạch để trả lời câu hỏi:
> “Có thể đóng gói thông tin máy + nick thành một hồ sơ, sau chọn mở lại như một điện thoại không?”
> Đọc kèm `doi_info_chuan.md` (giới hạn máy không root) và `02_REA_api_sql_bang_chung.md` (những gì đã dịch ngược được của app PC).

## 0. Kết luận trước

- **Làm được một phần ngay, an toàn:** lưu/khôi phục **cấu hình kiểm soát được** — proxy/Nord, nước, múi giờ,
  ngôn ngữ, GAID, tên máy, hình nền, phiên bản TikTok, nick, ngách, lịch, ghi chú. Đây là “hồ sơ giường”.
- **Không làm được trên máy không root:** model, brand, build fingerprint, CPU/GPU, cảm biến, camera, IMEI, MAC,
  **SSAID**. `wm size` đổi khung hình được nhưng TikTok đọc cả panel thật + density → lệch là mâu thuẫn.
- **Muốn “một điện thoại ảo” đúng nghĩa** (đổi cả model/khung hình, snapshot, mở lại) phải dùng:
  root + Magisk/prop spoof + reset SSAID/GAID + snapshot app data, **hoặc** emulator/cloud phone.
  Cả hai là cuộc chiến cat-and-mouse; **không có bảo đảm**, không nên đặt cược nick giá trị.

## 1. Hiện có gì

| Lớp | Đã có | Thiếu |
|---|---|---|
| PC anti-detect | `profiles` lưu `user_agent`, `device_params`, `device_id`, `install_id`, `sec_uid`, cookie, proxy; mở lại đúng profile | Chưa có “hồ sơ thiết bị” cho app điện thoại |
| API TikTok | Đã dịch ngược upload (`ApplyUploadInner`, AWS4, chunk), SQL, V8 cache (`02_REA...`) | Chưa bắt `device_register`/`app_log` của app |
| Điện thoại | 10 J7 Prime, app `phone_tiktok`, 6 điểm an toàn, nhật ký, IP Nord | Tất cả cùng model/build; không có user thứ 2 (`Maximum supported users: 1`) |
| Nhân bản app | Không dùng (Parallel Space/VirtualXposed bị dò `is_multi_app`) | — |

## 2. TikTok thu gì (theo Privacy Policy 15/07/2026)

- **Thiết bị:** device ID, model, hệ điều hành, màn hình, app/file names, pin, âm thanh, nhịp gõ phím,
  advertising ID (GAID), device IDs dùng để nhận diện hoạt động **xuyên thiết bị**.
- **Mạng:** IP, nhà mạng, loại mạng, múi giờ, vị trí gần đúng (SIM/IP/thiết bị).
- **Tài khoản:** email/SĐT, ngày sinh, thanh toán; mỗi SĐT/email chỉ 1 nick.
- **Hành vi:** xem/like/post, thời điểm; các nick follow/like nhau nhanh là pattern.
- **Chính sách:** nick vi phạm nặng/tìm cách lách có thể bị ban **“all accounts, including associated accounts”**
  (Community Guidelines 24/09/2026). Đăng xuất **không xóa** dấu thiết bị.

## 3. Những gì cần bắt (nếu làm nghiêm túc)

1. `device_register` / `app_log` / login / feed: các trường `iid`, `cdid`, `openudid`, `clientudid`, GAID, SSAID,
   model/build, màn hình, danh sách app, cảm biến, pin, âm thanh, `install_time`.
2. Chữ ký/thuật toán của request (sign, X-Gorgon/X-Khronos tùy phiên bản) — chỉ để hiểu, không vượt kiểm tra.
3. Cách TikTok ghép nick: device graph, IP, hành vi; không có tài liệu công khai, phải đo bằng thực nghiệm.

## 4. Pilot đề xuất (không dùng 10 máy đang cứu)

- **1 máy J7 Prime dự phòng** (không phải 10 máy đang nuôi nick), root + Magisk/PIF/Shamiko,
  Frida + mitmproxy trong môi trường thử nghiệm, TikTok 48.0.3.
- **2 nick rẻ** (nick mới, không phải 16 nick FR/UK), mỗi nick 1 IP riêng, 2–4 tuần.
- Đo: checkpoint khi login, 0 view, tỷ lệ bài bị cờ, ban, có kéo theo nick khác không.
- **Cổng quyết định:** nếu 2 nick sống bình thường ≥ 4 tuần và không có dấu hiệu liên kết → mới cân nhắc scale.
  Nếu có checkpoint/0 view → dừng, không mở rộng.

## 5. “Hồ sơ giường” — việc nên làm ngay (1–2 ngày, an toàn)

Lưu JSON theo từng máy/nick:
```json
{
  "may": "MAY 01", "serial": "...", "pid_pc": 61,
  "proxy": {"loai": "nord", "nuoc": "US", "server": "us....proxy.nordvpn.com"},
  "mui_gio": "America/Los_Angeles", "locale": "en-rUS",
  "gaid_reset_luc": "2026-12-09 01:00", "ten_may": "...", "hinh_nen": "...",
  "tiktok": "48.0.3", "ngach": "...", "che_do": "xoay_3_ngay",
  "ngay_vao": "...", "ghi_chu": "..."
}
```
- Nút **Lưu hồ sơ** / **Khôi phục hồ sơ**: tự set lại proxy, múi giờ, ngôn ngữ, GAID, tên máy, cài lại TikTok.
- Không lưu mật khẩu; không hứa đổi được model/SSAID.

## 6. Rủi ro / giới hạn

- **Play Integrity:** Android 13+ đòi bootloader khóa + hardware; Android 8.1 yếu hơn nhưng TikTok có bộ dò riêng.
- **Root/hook:** Zygisk/Shamiko có thể giấu, nhưng cảm biến/GPU/pin/nhịp gõ vẫn lộ; TikTok xóa 14,6 triệu nick giả Q2/2026.
- **Cloud phone/emulator:** cần pilot; không có vendor nào chứng minh “qua TikTok” bằng test công khai.
- **Điều khoản:** automation nhiều nick có thể vi phạm TikTok; rủi ro pháp lý/khóa nick là của người vận hành.

## 7. Kết luận

- **“Hồ sơ giường”** (cấu hình) làm được ngay, an toàn, đúng nhu cầu mở lại.
- **“Một điện thoại ảo” đầy đủ** chỉ làm được bằng root/emulator/cloud phone; phải pilot nick rẻ, không đặt cược
  16 nick FR/UK hay nick giá trị. Không ai bảo đảm 100%.
- Việc trước mắt vẫn là: 10 giường sạch 6/6, 1 nick/máy, 1 IP; sau đó mới chạy pilot nếu muốn.
