# 06 — Chia acc Nord (dùng được ở mọi máy)

> Đọc file này khi người dùng nói **"chia Nord"**, **"chia đều acc Nord"**, **"kiểm pool Nord"**, **"máy khác chia Nord"**, hoặc khi thêm/bớt acc Nord, profile tăng lệch, nhận bàn giao máy mới.
> Tài liệu gốc đầy đủ: `tai_lieu/nord/00_REA_nord_tiktok_manager.md` (cơ chế + bằng chứng, khảo sát 08/12/2026).
> Áp dụng cho điện thoại: `tai_lieu/nord/01_ap_dung_phone_tiktok.md`. Module mẫu: `tai_lieu/nord/nord_pool_mau.py`.

## 1. Năm điều phải thuộc (không đoán lại)

1. **Ưu tiên 1 profile = 1 server Nord riêng**, `https` cổng `89`. **Từ 16/12 người dùng CHO PHÉP 2 nick chung 1 server** khi hết server Mỹ thường (tối đa 2/server, khác giờ đăng ≥60′) — dùng `scripts/chung_server_nord.py` (THỬ trước, `--id=` cho từng nick). 20/12 đo: nick chung server không kém fl hơn nick riêng.
   - **Không dùng** server nhóm "Dedicated IP" (407 với mọi acc) và `socks-*`.
   - **Server bị Nord GỠ khỏi danh sách** → nick báo "Kiểm tra phiên: timeout"/`Proxy die` liền nhiều lượt (20/12: 11 nick kẹt 1–4 ngày). Thấy ≥3 lỗi phiên liền → đối chiếu server với danh sách Nord rồi `chung_server_nord.py --id=<nick>` (hỏi người dùng nếu >20 nick).
2. **Chia đều = `id profile % số acc Nord`** (acc xếp theo `id` tăng dần). Chia lại **giữ nguyên server**, chỉ đổi `proxy_username` + `proxy_password`.
3. **Trần tự đặt: 250 profile/acc**. Giới hạn thật của Nord: **10 thiết bị/acc**; cùng server + cùng giao thức (HTTPS proxy) chỉ được **1 kết nối**. Vì vậy cùng server thì 2 nick không được mở/đăng cùng lúc (giờ đăng cách ≥60′).
4. **Mỗi acc Nord chỉ thuộc 1 máy.** Không dùng chung acc giữa 2 máy, không "san acc" từ máy này sang máy kia. Mỗi máy tự chia pool của máy mình.
5. Gặp **407 / `Proxy die` / `stream has been aborted`** → **nghỉ 15 phút cả máy**, không dò proxy hàng loạt, không đổi acc liên tục.

## 2. Máy này là ai — kiểm trước khi làm

- `data/may.json` cho biết máy đang chạy là M1, M2… Mỗi máy có **Tiktok Manager + DB + pool Nord riêng**.
- Chỉ chạy chia trên **đúng máy sở hữu pool đó**. Không chạy `--that` cho máy khác khi chưa được người dùng đồng ý.
- App Tiktok Manager của máy đó **phải đang mở** (MCP sống) trước khi chạy.

## 3. Kiểm hiện trạng (chỉ đọc, làm trước)

```powershell
# Pool + số profile mỗi acc (MCP, không in mật khẩu)
py -X utf8 scripts/mcp.py nord_accounts

# Phân bổ thật trong DB (chỉ đọc)
py -X utf8 -c "import sys; sys.path.insert(0,'scripts'); import db_app; c=db_app.ket_noi(); print(*c.execute('select n.label, count(*) from profiles p join nord_accounts n on n.username=p.proxy_username where p.deleted_at is null group by 1 order by 1'), sep='\n')"
```

Cách đọc: số profile các acc phải **gần bằng nhau** (lệch 1–2 do profile mới). Ví dụ 10/12/2026: M1 `187/186/187/187`, M2 `31/29/31/31` (sau khi chia 09/12).

- Nếu `nord_accounts` trả `count: 0` → máy chưa có acc Nord; phải thêm trong **UI app (tab Nord Proxy)** rồi bấm **Test**. MCP **không có** tool thêm/sửa/test acc Nord.
- Nếu số lệch nhiều (một acc ôm hàng trăm profile) → mới cần chia lại.

## 4. Chạy chia (trên máy sở hữu pool)

```powershell
# 1) Chạy THỬ: in từng profile sẽ đổi + lý do bỏ qua, KHÔNG ghi
py -X utf8 scripts/chia_acc_nord.py

# 2) Người dùng đồng ý (>20 profile phải hỏi lại 1 câu) → làm thật
py -X utf8 scripts/chia_acc_nord.py --that
```

Script `scripts/chia_acc_nord.py` làm đúng như sau:
- Đọc pool `nord_accounts` + profile `proxy_host like '%nordvpn.com'`.
- Đích = `ACC_THEO_DU[pid % len(ACC_THEO_DU)]` (bảng lấy từ DB, không sửa tay).
- **Bỏ qua**: folder có chữ `BÁN`, profile đang mở, profile có slot đăng trong ±15 phút.
- Chỉ gọi `proxy_set` (đổi user/pass), **giữ nguyên host/port**; đọc lại DB báo số sai (phải `0`).

Sau khi chạy: kiểm lại mục 3, số phải gần đều; nếu có profile bị bỏ qua thì chạy lại lúc khác.

## 5. Điều script KHÔNG làm — phải biết

- **Không có trần 250**: nếu tổng profile > 250 × số acc, chia sẽ vượt trần. Dừng lại, báo người dùng **thêm acc Nord** hoặc bớt profile; đừng cố chia.
- **Không sao lưu/hoàn tác** (khác `chia_lai_acc.py`). Muốn an toàn hơn thì chụp DB trước bằng một lệnh riêng.
- **Chống trùng server giữa các máy: ĐÃ CÓ từ 10/12** — xem mục 7. Vẫn phải chạy `trao_doi_may.py` sau khi cài để có dữ liệu máy khác; máy tắt thì dùng bản nhớ lần cuối.
- **Không dùng nút "Chia lại" (`nord:redistribute`) trong UI app** thay cho script: bản app không bỏ qua folder BÁN / profile đang mở / gần giờ đăng, không có trần 250, có thể gán credential Nord cho proxy `https:89` không phải Nord.
- **`nord:update` có bug**: sửa password trong UI chỉ cascade theo `nord_account_id` — cột này **luôn NULL** với profile do script tạo. Đổi service credential trong UI xong phải chạy `chia_acc_nord.py --that` để đẩy password mới xuống profile, nếu không profile cũ sẽ 407.

## 6. Máy khác / máy mới hiểu và làm được

Bộ code + skill + tài liệu được gộp tự động qua `scripts/kho_chung.py` (30 phút/lần). Máy khác nhận được:
- `scripts/chia_acc_nord.py` (dùng chung, đọc DB của chính máy đó);
- `tai_lieu/nord/*` (REA + áp dụng điện thoại + module mẫu);
- file này (`references/06_nord.md`) và dòng trỏ trong `SKILL.md`.

Kiểm máy kia đã có chưa (chỉ đọc):

```powershell
py -X utf8 scripts/may_kia.py M1 "Get-ChildItem tai_lieu\nord,scripts\chia_acc_nord.py -ErrorAction SilentlyContinue | Select-Object Name,Length,LastWriteTime"
py -X utf8 scripts/may_kia.py M1 "py -X utf8 scripts/mcp.py nord_accounts"
```

Quy tắc cho máy khác:
1. Chạy `py -X utf8 scripts/may_kia.py` trước để biết phiên đang ở máy nào; **"máy này" là `data/may.json`**, không phải máy người dùng đang ngồi.
2. Chỉ **đọc** trước (`nord_accounts`, DB). Chạy `chia_acc_nord.py --that` ở máy kia phải **hỏi người dùng** và chạy THỬ trước — việc này đổi credential của hàng chục/hàng trăm profile.
3. Nếu máy kia chưa có tài liệu/script: chạy `py -X utf8 scripts/kho_chung.py --that` ở máy đó (theo luật kho chung, giữ khoá việc), rồi kiểm lại.
4. Không chuyển acc Nord / profile giữa các máy để "chia đều". Mỗi acc chỉ 1 máy; chuyển acc là phải đổi credential + server + tính lại 10 thiết bị, rất dễ 407.

## 7. Chống trùng server giữa các máy (10/12)

Mỗi máy phơi danh sách server Nord **đã từng dùng** (kể cả profile đã xoá) ở `GET /api/nord-server` — chỉ hostname, **không credential**. `scripts/trao_doi_may.py` hỏi các máy trong `data/cum.json`, ghi `data/server_may_khac.json` = `{M1: [...], M2: [...]}`.

- `tao_lo_3acc.py` tự cập nhật trước khi tạo profile (tối đa 10 phút/lần) rồi loại server của máy khác.
- `doi_server_chan_ip.py`, `rai_proxy_fr.py`, `rai_proxy_dn.py` cũng đọc file này.
- Máy không trả lời → giữ bản nhớ lần cuối (an toàn hơn coi như chưa dùng).

```powershell
py -X utf8 scripts/trao_doi_may.py              # cập nhật + báo trùng
py -X utf8 scripts/kiem_trung_nord.py           # tóm tắt profile nào đang dùng host trùng
py -X utf8 scripts/kiem_trung_nord.py --chi-tiet
```

Kết quả đúng: `Không trùng server với máy khác.` Nếu báo trùng, lấy danh sách ID:

```powershell
py -X utf8 scripts/kiem_trung_nord.py --id-chua-dang-nhap   # ưu tiên đổi trước
py -X utf8 scripts/kiem_trung_nord.py --id-da-dang-nhap     # đổi sau, né giờ đăng
```

Đổi server cho nhóm trùng bằng `doi_server_chan_ip.py` (giữ acc Nord, chạy THỬ trước):

```powershell
py -X utf8 scripts/doi_server_chan_ip.py --id=<danh sách id> --tranh-lich=25
py -X utf8 scripts/doi_server_chan_ip.py --id=<danh sách id> --tranh-lich=25 --that
```

**Không tự đổi server của nick đã đăng nhập** khi chưa báo người dùng; ưu tiên nhóm **chưa đăng nhập**. Sau khi đổi, chạy lại `trao_doi_may.py` + `kiem_trung_nord.py` để kiểm.

Lưu ý: API chỉ mở trong mạng nhà/Tailscale (web 8686 đã lọc IP). Sau khi cài/cập nhật web phải khởi động lại web 8686 (`py -X utf8 -c "import sys; sys.path.insert(0,'scripts'); import cum; print(cum.khoi_dong_lai_web())"`), nếu không máy khác sẽ báo lỗi và dùng bản cũ.

## 8. Ví dụ tình huống thật (09/12/2026, M2)

- M2 thêm Acc 2/3/4 → chạy thử `chia_acc_nord.py`: 91 profile sẽ đổi (Acc1 29, Acc2 31, Acc3 31, Acc4 31), bỏ qua 0.
- Người dùng gật → `--that`: đổi 91, đọc lại DB sai `0`, kết quả `Acc1 31 / Acc2 29 / Acc3 31 / Acc4 31`, giữ nguyên server.
- Điện thoại (app `C:\code\phone_tiktok`) chia riêng bằng `chia_acc_dien_thoai.py` — không trộn với PC.

## 9. Câu chốt để trả lời người dùng

"Tiktok Manager không tự chia acc Nord. Bộ script chia đều bằng `id % số acc`, ưu tiên mỗi profile 1 server riêng (hết server Mỹ thì tối đa 2 nick/server), giữ server khi chia. Mỗi máy tự chia pool của máy đó; code + tài liệu đã có trên các máy qua kho chung. Chia lại chỉ đổi user/pass, không đổi IP."
