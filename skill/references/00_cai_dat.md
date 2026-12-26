# 00 — Cài đặt + kiểm máy

## A. Cài (máy trắng cũng được)
Bộ cài nằm ở gói zip (`goi_skill_tiktok_manager` trên Desktop): `CAI_DAT.bat` (người dùng bấm đúp) hoặc
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:USERPROFILE\Desktop\goi_skill_tiktok_manager\cai_dat_may_moi.ps1" [-ChiKiem]
```
Nó tự: cài Python 3.12 / Node.js LTS / Git nếu thiếu (winget, không có thì tải bản cài chính thức), chép skill, chép code vào `C:\code\du-an-tool-profile v2` (đã có thì không ghi đè), `pip install`, kiểm Tiktok Manager có cổng API. In `[OK]` / `[THIEU]` từng mục.
- Không có gói zip nữa mà cần cài lại thư viện: `cd "C:\code\du-an-tool-profile v2"; py -m pip install -r requirements.txt`.
- Mọi lệnh dùng `py -X utf8` (không dùng `python`). Vừa cài Python mà lệnh `py` chưa nhận: mở lại Claude Desktop (PATH mới chỉ có ở cửa sổ mới).
- `python` mở Microsoft Store: đó là lối tắt giả của Windows → dùng đường dẫn thật `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, hoặc tắt "App execution aliases" cho python trong Settings.

## B. Kiểm nối được app
```powershell
cd "C:\code\du-an-tool-profile v2"
py -X utf8 scripts/db_app.py                  # in đường dẫn DB + "có: True"
py -X utf8 scripts/mcp.py list browser        # phải có browser_open, browser_goto, browser_eval, browser_close, browser_running
py -X utf8 scripts/mcp.py list schedule       # schedule_get, schedule_save, schedule_import_channel...
py -X utf8 scripts/doc_may.py                 # tóm tắt máy (chỉ đọc)
```
- "KHÔNG thấy DB": app đã chuyển thư mục dữ liệu → tạo `%APPDATA%\tiktokmanager\datadir.txt`, dòng đầu là thư mục chứa `profiles.db`.
- "Không nối được Tiktok Manager": app chưa mở hoặc đang tự cập nhật → mở app rồi thử lại.

## C. Thiết lập theo người dùng → MÀN HỎI ĐÁP
Folder, profile đọc, kiểu tên profile, proxy, các trường khi bán acc… đều lấy từ người dùng: làm `00_hoi_dap.md`. Script đọc các lựa chọn này từ `data/cau_hinh.json` (`scripts/cau_hinh.py`).
- Script nhận folder theo TÊN: folder acc bán có chữ **"BÁN"**, folder tắt lịch có chữ **"tắt lịch"**.
- Proxy Nord: xem pool bằng `scripts/mcp.py nord_accounts`; chia lại bằng `scripts/chia_acc_nord.py` (`id % số acc`, giữ nguyên server) — đọc `06_nord.md` trước. `ACC_THEO_DU` trong `tao_lo_3acc.py` tự đọc DB, không sửa tay. Trần tự đặt 250 profile/acc; Nord thật cho 10 thiết bị/acc và 1 server chỉ 1 kết nối HTTPS proxy.
- Proxy YouTube (trang Proxy YouTube trong app): app tải video nguồn qua đây. Lỗi tải hàng loạt → `05_su_co.md`.

## D. Thử 1 vòng nhỏ trước khi chạy lớn
- `py -X utf8 scripts/soi_studio.py <1 pid đã đăng nhập, có nhiều video>` → phải in "N bài, M bị ẩn". Lỗi thì DỪNG, báo người dùng.
- `py -X utf8 scripts/tinh_hinh_dang_bai.py` → tóm tắt cho người dùng.

## Ghi chú về bộ code
- **Chạy ngay ở mọi máy**: `db_app`, `mcp`, `cau_hinh`, `doc_may`, `tinh_hinh_dang_bai`, `quet_hang_ngay`, `lap_ds_quet_follower`, `doc_bio`, `soi_video_an`, `lap_ds_soi_vi_pham`, `soi_studio`, `soi_studio_ca_lo`, `xoa_sau_soi`, `xoa_video_an`, `quet_vi_pham_nhanh`, `xuat_acc_ban`, `xuat_bang_tong`, `kiem_gian_cach_0311`, `doi_server_chan_ip`, `doi_hang_loat`, `kiem_at_trong`, `check_info_lai`, `tim_link_yt`, `kiem_tich_xanh`, `xuat_kho_link`, `kiem_rieng_tu`.
- **Bản mẫu** (có hằng số phải sửa trước khi chạy): `tao_lo_3acc`, `chia_lai_acc`, `ap_dung_2411`, `ap_dung_2110`, `luu_lich68`, `nap68`, `kiem_trang_thai`. Đọc docstring đầu file, chép ra file mới, sửa, chạy thử trước.
- `data/lo_*.json`, `Desktop\da_ban\*.txt` chứa **mật khẩu**: không gửi đi đâu, không dán vào chat ngoài, không in ra khi không cần.
