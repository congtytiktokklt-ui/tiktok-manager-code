# QTV Hub — nghiên cứu & tích hợp vào app điện thoại (09/12/2026, M2)

Cách làm: chỉ đọc (thư mục cài, DB bản sao, log, giao diện, Tài liệu API trong app). Không sửa gì trong QTV Hub.

## 1. QTV Hub là gì
- App desktop `C:\Users\8\AppData\Local\QTV Hub\profmanag-desktop.exe` (v0.4.4, Rust + WebView), tài khoản cloud `api.qtvhub.net`, dữ liệu ở `%LOCALAPPDATA%\ProfManag\`.
- 2 mảng:
  1. **Hồ sơ trình duyệt** antidetect (Chromium 155 riêng `tbrowser\`), vân tay, proxy, sao lưu, tự động hoá Playwright. (Cùng loại Tiktok Manager — không cần.)
  2. **Hồ sơ Android = máy Android 14 ẢO** chạy trong WSL (gói `android-vip` 2.3.6: vm-base/vm-engine/vm-identity, mã hoá). Mỗi máy giả 1 mẫu thật (vd **Galaxy A52 5G**), server cấp **IMEI/serial/MAC/SIM riêng**, ngôn ngữ/múi giờ/SIM theo nước của proxy. Máy này gợi ý **tối đa 14 máy mở cùng lúc**.
- Đang có 2 máy ảo: "1" và "tiktok1" (proxy: trực tiếp = IP nhà VN).
- MAY 11 (`127.0.0.1:6200`) trong app điện thoại chính là máy ảo QTV lúc được mở → app tưởng là máy thật.

## 2. Tính năng điện thoại của QTV Hub (từ giao diện + tên module trong exe)
| Tính năng QTV | App điện thoại của mình | Ghi chú |
|---|---|---|
| Lưới nhiều máy, xem hình trực tiếp (scrcpy) | ✅ có | |
| Đồng bộ thao tác (bấm 1 máy, máy khác làm theo) | ✅ có (ĐỒNG BỘ, F8) | |
| Bấm/vuốt/gõ chữ/phím, chụp màn, đọc chữ màn hình | ✅ có (nút + soi_man) | |
| **Xoá máy → Thùng rác, khôi phục** | ✅ **thêm 09/12** | `🗑 Xóa máy`, `♻ Thùng rác máy` |
| **Máy ảo Android (danh tính riêng)** | ✅ **nối 09/12** qua Local API (`src/qtv_hub.py`) | cần API key |
| Kho ứng dụng: cài APK cho nhiều máy | ❌ chưa | đáng làm (gỡ WARP / cài SocksTun hàng loạt) |
| Dọn cache, tắt âm thanh, chế độ nghỉ khi không xem | ❌ chưa | |
| Lấy/Quét TikTok Device ID | ❌ chưa | |
| Thay proxy hàng loạt, xoay proxy | ⚠ có gắn proxy hàng loạt; KHÔNG xoay (luật: không đổi IP nick đã đăng nhập) | |
| Camera giả (ffmpeg), GPS, clipboard tự đồng bộ | ❌ | không cần cho nuôi |

## 3. Local API (đường tích hợp sạch, không đụng code/ảnh máy của QTV)
- `http://127.0.0.1:51789/v1/...` (cổng ở bảng `settings.api` của QTV), header `Authorization: Bearer <key>`; key: QTV Hub → Cài đặt → Local API. Chỉ nghe máy này. Có cả MCP endpoint.
- Máy Android: `GET /phone-presets`, `GET /proxies`, `GET /phones`, `GET /phones/{id}` (state, phase, error, **adb**), `POST /phones` (name, preset_id, apps[chrome,tiktok,…], proxy{scheme http|socks5,host,port,user,pass} hoặc proxy_id, cpu_cores, memory_mib, folder, tags), `PATCH /phones/{id}` (kèm revision, máy phải tắt), `DELETE /phones/{id}?revision=` (vào thùng rác QTV), `POST /phones/{id}/start|stop|recover`, `POST /phones/{id}/adb/tap|swipe|text|key|open-app|open-url|screenshot|ui`.
- Máy `running` có địa chỉ ADB cố định (vd `127.0.0.1:6220`) → `adb connect` là app điện thoại thấy và dùng như máy thật.

## 4. Đã tích hợp (09/12)
- `phone_tiktok/src/kho_du_lieu.py`: `xoa_may / khoi_phuc_may / xoa_han_may / ds_thung_rac_may` (khoá `thung_rac_may` trong du_lieu.json); máy trong thùng rác KHÔNG tự hiện lại khi quét; máy ADB qua TCP đặt tên **ẢO NN** (`la_may_ao`).
- `phone_tiktok/src/giao_dien.py`: nút `🗑 Xóa máy` (máy đang tích, hỏi lại, liệt kê nick/proxy; dừng relay + trả lượt Nord + dừng hình) và `♻ Thùng rác máy` (khôi phục / xoá hẳn). Thẻ máy ảo hiện tên máy QTV khi rê chuột.
- `phone_tiktok/src/qtv_hub.py`: client API + dòng lệnh `ds | mau | bat | tat | tao (chạy THỬ, --that)`. Key: `PROFMANAG_API_KEY` hoặc `phone_tiktok/data/qtv_api_key.txt` (có mật — không gửi đi).
- Đã thử: logic thùng rác trên bản sao dữ liệu (không tự hiện lại, khôi phục không trùng số/cổng); app thật: xoá MAY 11 → vào thùng rác, danh sách còn 10. API: chưa thử có key (401 = đúng là cần key).

### Thêm 09/12 chiều
- Nút **☁ Máy ảo QTV** trong app điện thoại: ô dán API key (lưu `data/qtv_api_key.txt`), bảng máy ảo (tên, trạng thái, ADB, mẫu, proxy — cảnh báo "TRỰC TIẾP (IP nhà)"), Mở (chờ running → `adb connect` → hiện ẢO NN trong lưới), Tắt (trả lượt Nord trước), Tạo máy ảo (tên + proxy socks5 tuỳ chọn).
- Mỗi lần quét: máy ảo đang chạy mà adb chưa thấy → tự `adb connect`.
- **Sửa lỗi thật**: máy rớt USB rồi cắm lại → mất `adb reverse tcp:81xx` → SocksTun không tới cầu nối → Kiểm IP báo "không đọc được IP" (09/12: 5 máy 02/03/04/05/07). Thêm `tun_manager.dam_bao_reverse()` chạy mỗi lần quét, tự nối lại.
- Gỡ Cloudflare WARP khỏi cả 10 máy (người dùng duyệt). MAY 01 còn Surfshark.

## 4b. MCP của QTV (cho Claude điều khiển thẳng)
- Local API cũng là MCP server (Streamable HTTP) `http://127.0.0.1:51789/mcp`, cùng key. Công cụ Android: `list_phones, get_phone, create_phone, update_phone, delete_phone, start_phone, stop_phone, recover_phone, list_phone_presets, phone_screen_text, phone_screenshot, phone_tap, phone_swipe, phone_type_text, phone_press_key, phone_open_app, phone_open_url`; khác: `get_status, list_proxies, check_proxy`; + bộ công cụ hồ sơ trình duyệt.
- Cài (người dùng tự chạy, vì có key): `claude mcp add --scope user --transport http qtv-hub http://127.0.0.1:51789/mcp --header "Authorization: Bearer <KEY>"` → mở phiên Claude mới là có. KHÔNG ghi key vào `.mcp.json` của dự án (kho chung đẩy lên GitHub).
- Chỉ Claude Code trên máy này gọi được (claude.ai/cloud không tới 127.0.0.1).

## 5. Dùng máy ảo QTV làm thêm GIƯỜNG (đề xuất, chưa làm — cần người dùng quyết)
- Ý: mỗi máy ảo QTV = 1 giường. Proxy máy ảo trỏ **socks5 127.0.0.1:81xx** (cầu nối Nord của app điện thoại) → vẫn xếp lượt Nord chung với PC, không lộ IP nhà.
- Chưa biết (phải thí nghiệm 1 máy trước): (a) máy ảo trong WSL có tới được 127.0.0.1 của Windows không (proxy do QTV phía host xử lý hay trong VM); (b) TikTok có nhận ra máy ảo không (QTV quảng cáo cho TikTok, nhưng chưa có số đo của mình); (c) RAM/CPU máy này chạy được bao nhiêu máy cùng app khác.
- Giả thuyết người dùng "nick chỉ cần đăng vài video là xuất viện" → đo trên đợt đầu (máy thật trước), không áp ngay.

## 6. Đã THỬ máy ảo làm giường (09/12 16:00–16:15, máy ảo "2" trống)
- Proxy QTV = socks5 127.0.0.1:<cổng cầu nối app> → QTV tự đẩy MỌI kết nối TCP của máy ảo qua cầu nối (KHÔNG cần SocksTun, lần thử cài SocksTun trong máy ảo thì tun0 không lên).
- IP trong máy ảo: Nord US Seattle (PacketHub). QTV tự đặt vùng en-US / America/Los_Angeles / SIM us T-Mobile; `language` phải PATCH riêng (mặc định vi-VN) — app tự đặt theo nước.
- Khoá cầu nối (hết lượt Nord): máy ảo mất mạng hẳn (TCP 443 chặn, kiểm IP lỗi). Ping 8.8.8.8 "thông" 0.5 ms = trả lời GIẢ của QTV, không phải ra thẳng. UDP bị chặn (relay đếm udp_chan).
- DNS: whoami.akamai.net → Cloudflare Seattle (DNS đi qua cầu nối tới 1.1.1.1) → không rò DNS.
- QTV kiểm proxy lúc MỞ máy → cầu nối đang khoá thì máy ảo KHÔNG mở được → app xin lượt Nord khi mở, chạy xong khoá lại.
- QTV giữ CỐ ĐỊNH cổng ADB mỗi máy ảo (`%LOCALAPPDATA%/ProfManag/phone-ports.json`); app nhớ `qtv_id` trong hồ sơ, máy ảo bị xóa mà cổng cấp cho máy mới → hồ sơ cũ tự vào Thùng rác máy.

## 7. Trong app (09/12 chiều, bản 3)
- ☁ Máy ảo QTV: cột Mạng (✅ Nord của app / ⛔ TRỰC TIẾP / ⚠ proxy lạ), 🔗 Gắn Nord (dùng chung hộp Gắn proxy của điện thoại: chọn acc/server Nord, xin lượt, kiểm IP), ▶ Mở (CHỈ khi đã đi Nord của app), ■ Tắt (trả lượt), ＋ Tạo (proxy trỏ cổng chết → không bao giờ ra IP nhà), 🗑 Xóa máy ảo (vào thùng rác QTV).
- `so_le.bat_dau_luot`: máy ảo chưa gắn Nord → từ chối mọi việc cần mạng.
- Thẻ máy ảo: trạng thái riêng (đang TẮT / CHƯA đi Nord / Khoá mạng / An toàn); hết spam "rớt hình" khi máy ảo tắt.
- Kiểm IP 6 điểm: tiêu chí riêng cho máy ảo (proxy QTV trỏ cầu nối), không học "IP nhà" từ máy ảo (bản cũ đã ghi nhầm 1 lần, đã gỡ), đọc ngôn ngữ bỏ tiền tố mcc/mnc.
- CHƯA: reg acc; VÀO ACC MỚI / nuôi trên máy ảo chưa thử.
