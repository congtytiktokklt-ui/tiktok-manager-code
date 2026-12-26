# 06 — Acc Nord và server

Đọc khi: "chia Nord", "kiểm pool Nord", thêm/bớt acc Nord, nick chết proxy hàng loạt, hết server, máy mới. Tài liệu gốc (cơ chế + bằng chứng): `tai_lieu/nord/00_REA_nord_tiktok_manager.md`.

## 1. Phải thuộc
1. Proxy = server Nord Mỹ, `https` cổng `89`. **Ưu tiên 1 nick 1 server.** Hết server thường thì **tối đa 2 nick/server** (người dùng cho phép 16/12, cả nick mới 18/12), giờ đăng cách ≥60 phút.
2. **Không dùng** nhóm "Dedicated IP" (luôn 407) và `socks-*`.
3. **Chia đều = `id profile % số acc Nord`**, giữ nguyên server, chỉ đổi user/mật khẩu proxy. Trần tự đặt 250 profile/acc.
4. Nord cho 10 thiết bị/acc; cùng server cùng giao thức chỉ 1 kết nối.
5. **Mỗi acc Nord chỉ thuộc 1 máy.** Không san acc hay profile giữa hai máy. Máy nào tự chia pool máy đó.
6. **407 / Proxy die** → nghỉ 15 phút, không dò hàng loạt, không đổi acc liên tục. Trong `post_history` lỗi Nord ghi là "proxy authorization required", không có số 407.

## 2. Kiểm (chỉ đọc, trên đúng máy sở hữu pool, app đang mở)
```powershell
py -X utf8 scripts/mcp.py nord_accounts          # pool + số profile mỗi acc, không in mật khẩu
py -X utf8 scripts/trao_doi_may.py               # cập nhật server máy khác đang dùng
py -X utf8 scripts/kiem_trung_nord.py            # nick nào trùng server với máy khác (--chi-tiet, --id-chua-dang-nhap, --id-da-dang-nhap)
```
- Số profile các acc gần bằng nhau là đúng. `count: 0` = chưa có acc: người dùng thêm trong app (tab Nord Proxy) rồi bấm Test, API không thêm được.
- Hết hạn acc: app không lưu ngày hết hạn. `canh_nord.py` chỉ báo SAU khi acc đã ngừng.

## 3. Việc hay làm (chạy THỬ trước, `--that` sau; >20 nick hỏi 1 câu)
| Việc | Lệnh |
|---|---|
| Chia lại acc cho đều / đẩy mật khẩu Nord mới xuống profile | `py -X utf8 scripts/chia_acc_nord.py` |
| Nick kẹt vì server hỏng hoặc bị Nord gỡ (≥3 lỗi "Kiểm tra phiên: timeout" / Proxy die liền) | `py -X utf8 scripts/chung_server_nord.py --id=<id,...>` |
| Đổi server vì Microsoft chặn IP, hoặc trùng server máy khác | `py -X utf8 scripts/doi_server_chan_ip.py --id=<id,...> --tranh-lich=25` |
| Tạo profile mới khi thiếu server trống | `py -X utf8 scripts/tao_lo_3acc.py <từ> <đến> --chung-server` |

Trùng server giữa hai máy: đổi nhóm CHƯA đăng nhập trước; nick đã đăng nhập phải hỏi. Xong chạy lại `trao_doi_may.py` + `kiem_trung_nord.py`.

## 4. Bẫy
- `chia_acc_nord.py` tự bỏ qua folder BÁN, profile đang mở, nick có giờ đăng trong ±15 phút (chạy lại lúc khác). Nó KHÔNG tự chặn trần 250 và không có hoàn tác → tổng profile > 250 × số acc thì dừng, báo người dùng thêm acc.
- **Không bấm "Chia lại" trong app**: nó không né folder BÁN hay giờ đăng.
- Đổi mật khẩu Nord trong app KHÔNG xuống profile do script tạo → phải chạy `chia_acc_nord.py --that`.
- Web 8686 phải đang chạy bản mới thì máy khác mới đọc được danh sách server (`/api/nord-server`, chỉ có tên server). Máy kia tắt thì dùng bản nhớ lần cuối.
