# Áp dụng cơ chế Nord của Tiktok Manager vào `C:\code\phone_tiktok`

> Ngày: 08/12/2026. Đích: phần mềm **Quản Lý Điện Thoại TikTok** (10 máy J7 Prime, TUN `hev.sockstun` + relay SOCKS5 `127.0.0.1:8101..8110`).
> Tài liệu REA gốc: `00_REA_nord_tiktok_manager.md` (cùng thư mục).
> Nguyên tắc: **không lưu mật khẩu Nord vào file dữ liệu**, chỉ đọc từ `profiles.db` của Tiktok Manager (mode=ro).

---

## 0. Kết luận ngắn — việc gấp

0. **Hiện tại KHÔNG máy nào đi Nord.** Khảo sát lúc 18:30–18:45: **6/10 máy đang bật Cloudflare WARP**, 4/10 đi Wi-Fi Việt Nam trực tiếp; relay 8101–8110 không chạy; `du_lieu.json` cả 10 máy `proxy=null`. Nếu đăng nhập/đăng video lúc này, 6 máy ra IP Cloudflare, 4 máy ra IP Việt Nam — không phải Nord.
   - Nguy hiểm hơn: `tun_dang_bat()` chỉ kiểm `tun0` có UP/198.18 → **WARP cũng bị coi là SocksTun**. `cau_hinh_va_bat_tun()` gặp `tun_dang_bat()` đúng thì **return luôn**, nên flow "VÀO ACC MỚI" trên máy WARP **bỏ qua SocksTun**.
   - **Phải tắt/gỡ WARP + Surfshark trên 10 máy trước khi gán Nord.**
1. **Hiện tại 10 máy nhưng chỉ có 1 tài khoản Nord trên M2.** Mọi máy đều được gán `nords[0]` → tất cả dùng chung 1 acc. Với luật thật của Nord (10 thiết bị/acc) + PC đang dùng cùng acc, **không thể chạy an toàn 10 máy**.
2. **Chọn server đang không sắp theo load**: `chon_server_nord()` lấy phần tử đầu API, không sort, và nếu hết server "sạch" thì **quay lại dùng server đã dùng** (`or hs`) → dễ trùng IP.
3. **Không chống trùng server với profile PC**: danh sách `da_dung` chỉ gồm proxy của 10 điện thoại, **không đọc** `profiles.proxy_host` của Tiktok Manager. Một máy có thể nhận đúng server PC đang dùng → TikTok thấy cùng IP.
4. **Không có xử lý 407**: relay có đếm `upstream_407` nhưng không ai đọc/không có cooldown, không đổi acc/server.
5. **Không có lịch sử server**: server vừa nhả cho máy này có thể gán ngay cho máy khác/nick khác → cùng IP cho 2 TikTok account.
6. **Lỗi `nord_account_id`**: trường này trong DB **luôn NULL**, nhưng `lay_upstream_tu_profile_pc()` lại dựa vào nó → fallback về **acc đầu tiên**. Phải map bằng `proxy_username`.

**Khuyến nghị:** làm module `nord_pool.py` (chia acc + giữ server + cooldown 407 + nghĩa địa server) và sửa 4 điểm tích hợp. Trước khi code, cần người dùng chốt **số tài khoản Nord** (mục 4).

---

## 1. Hiện trạng `phone_tiktok` (file:dòng)

### 1.1. Luồng hiện tại

```
giao_dien.gan_proxy()
  → _tao_proxy_cfg_cho_may()          # chọn server + acc
      → NP.chon_server_nord(nuoc, da_dung)
      → nords[0]["id"]                # ❗ mọi máy cùng acc đầu
  → tun_manager.gan_va_xac_minh_proxy()
      → NP.giai_ma_upstream_day_du()  # điền user/pass Nord từ DB
      → SocksRelay.bat_hoac_doi()     # mở relay TCP
      → cau_hinh_va_bat_tun()         # bật TUN trên điện thoại
      → adb.kiem_ip_trong_may()       # kiểm IP thật trong máy
      → K.cap_nhat_proxy()            # lưu proxy (không lưu pass)
```

### 1.2. Các điểm cần sửa

| File:dòng | Hiện tại | Vấn đề |
|---|---|---|
| `src/nguon_proxy.py:197-209` | `chon_server_nord()`: lấy list API, `sach[0]` | Không sort load; `or hs` dùng lại server đã dùng |
| `src/nguon_proxy.py:40-63` | `ds_tai_khoan_nord()` đọc toàn bộ pool | Không phân biệt acc PC vs acc điện thoại |
| `src/nguon_proxy.py:143-188` | `lay_upstream_tu_profile_pc()` dùng `nord_account_id` | Trường luôn NULL → fallback acc đầu; phải join `proxy_username` |
| `src/nguon_proxy.py:95-141` | `ds_profile_pc()` trả `nord_account_id` (NULL) | UI/log dựa vào đó sẽ sai |
| `src/giao_dien.py:941-974` | `_tao_proxy_cfg_cho_may()`: `nords[0]`, `da_dung_nord` | Không chia acc; không đọc server PC; không chống trùng lịch sử |
| `src/giao_dien.py:986-994` | `da_dung` chỉ từ `K.ds_may_sap_xep()` | Bỏ sót `profiles.proxy_host` của PC |
| `src/giao_dien.py:1057-1065` | Cùng logic cho "đổi proxy" | Như trên |
| `src/socks_relay.py:99` | `self.loi[f"upstream_{ma}"] += 1` | Chỉ đếm, không báo 407/không cooldown |
| `src/tun_manager.py:249-296` | Gán + xác minh IP | Có thể hook `confirm/fail` |
| `src/tun_manager.py:299-305` | `go_proxy()` | Không nhả lease |
| `src/tun_manager.py:309+` | `khoi_phuc_tat_ca_relay()` | Khôi phục relay nhưng không kiểm lease/trùng server |
| `src/kho_du_lieu.py:133-146` | `cap_nhat_proxy()` lưu proxy (bỏ pass) | Chưa lưu `account_id/server_lease` |
| `src/cau_hinh.py:150-170` | `NORD_COUNTRY_ID` đủ US/GB/CA/AU/DE/FR/JP/KR/VN | Tốt, giữ nguyên |

### 1.3. Điểm mạnh đã có (không phá)

- Đọc DB app **chỉ đọc**, không lưu mật khẩu Nord vào `du_lieu.json` (`kho_du_lieu.py:133-146`).
- Relay TLS tới Nord cổng 89 + Basic Auth đúng (`socks_relay.py:_noi_upstream_http`).
- Chặn UDP/QUIC, IPv6, remote DNS, xoá `http_proxy` (chống rò IP Việt Nam).
- Kiểm IP **từ bên trong điện thoại** và xác thực traffic đi qua relay (`adb_core.kiem_ip_trong_may`, `tun_manager.py:275-296`). Đây là thứ Tiktok Manager không có (nó kiểm từ PC).

### 1.4. Lỗi an toàn nghiêm trọng (ngoài Nord, phải sửa trước/song song)

| # | Lỗi | Bằng chứng | Hậu quả |
|---|---|---|---|
| 1 | **WARP giả làm SocksTun** | `tun_manager.py:43-45` chỉ kiểm `tun0` UP/198.18; `:99-102` return sớm | 6 máy WARP bỏ qua SocksTun; IP không phải Nord; 6/6 có thể báo sai |
| 2 | **VÀO ACC MỚI không ép cấu hình lại** | `giao_dien.py:1066-1073` gọi `quy_trinh_vao_acc_moi` không truyền `ep_cau_hinh_lai` | Trên máy WARP, flow chính không bật SocksTun |
| 3 | **`profile_pc` / proxy 1 dòng dùng chung 1 IP** | `giao_dien.py:943-961`: `idx % len(ds)`; profile PC trả cùng server cho mọi máy | 10 máy cùng IP → TikTok liên kết |
| 4 | **Đóng app không tắt TUN** | `giao_dien.py:1253-1262` chỉ dừng relay | Điện thoại mất mạng nhưng `tun0` vẫn bật; lần sau `tun_dang_bat` báo sai |
| 5 | **Trạng thái xanh giả** | `giao_dien.py:777-788` chỉ cần proxy + tun_up + múi giờ | Relay chết/407 nhưng bảng vẫn xanh |
| 6 | **Không force-stop TikTok khi đổi/gỡ proxy** | `don_may.py:323-329`, `giao_dien.py:1007-1018` | TikTok giữ kết nối/IP cũ |
| 7 | **Nút "Kiểm IP thật" không kiểm relay** | `giao_dien.py:1020-1044`; `don_may.py:255` | WARP vẫn đạt 6/6 |
| 8 | **`tun_dang_bat` không kiểm package/cổng** | `tun_manager.py:43-45` | Không phân biệt SocksTun với WARP/Surfshark |

**Thứ tự ưu tiên thực tế:**
1. Gỡ/tắt WARP + Surfshark trên 10 máy.
2. Sửa `tun_dang_bat` (kiểm `hev.sockstun` đang chạy + `tun0` route + cổng 81xx) và luôn `ep_cau_hinh_lai=True` khi VÀO ACC MỚI.
3. Sửa `profile_pc` / proxy 1 dòng: mỗi máy 1 server, không dùng chung.
4. Thêm pool Nord + 407 + chống trùng (mục 3).
5. Sửa trạng thái xanh, force-stop TikTok, đóng app tắt TUN.

---

## 2. Đối chiếu Tiktok Manager ↔ phone_tiktok

| Tính năng | Tiktok Manager | phone_tiktok hiện tại | Việc cần làm |
|---|---|---|---|
| Pool nhiều acc Nord | Có (`nord_accounts`) | Đọc được nhưng dùng acc đầu | **Chọn acc theo tải** |
| Chia đều theo profile | `id % N`, trần 250 | Không | Chia theo **thiết bị**, trần riêng |
| 1 server / 1 profile | Có (bắt buộc) | Có 1 server/máy nhưng có thể trùng PC | **Gộp mọi host đang dùng (PC + phone + nghĩa địa)** |
| Chọn server load thấp | Sort load ≤ 50 | Không sort, fallback dùng lại | **Sort + lọc + không fallback bẩn** |
| Chống trùng lịch sử | Có (bản cũ `doi_server_chan_ip`) | Không | **Nghĩa địa server 7–30 ngày** |
| 407 → nghỉ 15 phút | Có (toàn máy + theo acc) | Không | **Cooldown theo acc + cảnh báo** |
| 1 acc = 1 trình duyệt | Có (điều phối) | Không (TUN luôn mở) | **Giới hạn số máy/acc** |
| Đổi server giữ acc | Có | Chưa có nút | **Nút "Đổi server"** |
| Kiểm IP thật | PC (ipgeo) | **Điện thoại (ip-api)** — tốt hơn | Giữ |
| Chống trùng server giữa máy | Chưa có (lỗ hổng) | Chưa có | **Ghi file chung/registry nếu >1 PC** |
| Không lưu password vào data | Có (DB) | Có | Giữ |
| Cảnh báo acc sắp hết | Có (đếm profile) | Không | **Đếm slot + cảnh báo** |

---

## 3. Thiết kế `nord_pool.py` (mới, không sửa relay cốt lõi)

### 3.1. Mục tiêu

- Mỗi điện thoại nhận **1 lease** = `(account_id, server_host, country, city?, assigned_at)`.
- **Không 2 máy nào dùng cùng server** (bất kể cùng acc hay khác acc) — vì cùng IP sẽ liên kết TikTok.
- **Không tái sử dụng server** trong `N` ngày sau khi nhả (mặc định 30) — tránh cùng IP cho nick khác.
- **Không vượt trần** `max_devices` mỗi acc (mặc định 2–3; trừ hao slot cho PC).
- Acc đang **cooldown 407** không nhận máy mới; máy đang dùng acc đó được cảnh báo/đổi.
- **Không lưu mật khẩu**; chỉ lưu id/username/server/trạng thái.

### 3.2. File trạng thái `data/nord_pool.json`

```json
{
  "phien_ban": 1,
  "cau_hinh": {
    "toi_da_thiet_bi_moi_acc": 3,
    "giu_cho_pc": 2,
    "load_max": 50,
    "ngay_khong_dung_lai_server": 30,
    "nghi_407_giay": 900
  },
  "tai_khoan": {
    "1": {"nhan": "PHONE 1", "nghi_den": 0, "loi_cuoi": "", "cap_nhat": 0}
  },
  "thue": {
    "330040d09c74b3af": {
      "ten_may": "MAY 01",
      "acc": 1,
      "server": "us1234.proxy.nordvpn.com",
      "nuoc": "US",
      "thanh_pho": "Seattle",
      "luc": 1796720000,
      "xac_nhan_luc": 1796720010,
      "loi_lien_tiep": 0
    }
  },
  "nghia_dia": {
    "us1234.proxy.nordvpn.com": {"nhả_luc": 1796720000, "ly_do": "doi_server"}
  }
}
```

Không có trường mật khẩu. Khi cần kết nối, `nguon_proxy.tim_thong_tin_nord(acc_id)` đọc DB app.

### 3.3. API module

```python
# src/nord_pool.py
class NordPool:
    def danh_sach_acc(self) -> list[dict]          # đọc DB app, lọc nhãn PHONE nếu có
    def host_dang_dung(self) -> set[str]           # lease + proxy PC (DB) + nghĩa địa còn hạn
    def chia(self, serial: str, nuoc: str) -> dict # trả proxy_cfg (không password)
    def xac_nhan(self, serial: str, ip_info: dict) # lưu IP, đánh dấu ok
    def loi(self, serial: str, loi: str) -> None   # 407/Proxy die → cooldown acc
    def nha(self, serial: str, ly_do: str) -> None # trả lease, đưa server vào nghĩa địa
    def doi_server(self, serial: str) -> dict      # giữ acc, đổi server
    def tinh_trang(self) -> dict                   # cho UI: acc, tải, cooldown, cảnh báo
```

### 3.4. Thuật toán chọn acc

```
ung_vien = [acc for acc in pool
            if acc.id not in nghỉ_407
            and acc.label bắt đầu bằng "PHONE" (nếu có ít nhất 1 acc như vậy)]
tải(acc) = số lease đang gán cho acc + giữ_cho_pc
còn(acc) = max_devices - tải(acc)
chọn acc có còn(acc) lớn nhất; hòa → tải nhỏ hơn; hòa → id nhỏ hơn
nếu mọi acc còn <= 0: báo "Hết slot Nord — cần thêm acc hoặc dùng proxy riêng"
```

### 3.5. Thuật toán chọn server

```
ds = nord_servers(nuoc)                      # app MCP hoặc API trực tiếp
ds = [s for s in ds if s.load <= load_max]
ds = [s for s in ds if s.hostname not in host_dang_dung()]
ds.sort(key=(load, số_máy_cùng_thanh_pho, hostname))
chọn s đầu tiên; nếu không còn: báo lỗi rõ (không fallback dùng lại server bẩn)
```

Khác biệt cốt lõi so với code hiện tại: **không có `or hs`**, **có sort load**, **có nghĩa địa**.

### 3.6. Vòng đời lease

```
chia()        -> ghi lease (write-ahead) -> trả cfg
xac_nhan()    -> lưu IP thật, reset lỗi
loi(407)      -> acc.nghi_den = now+900; lease.loi_lien_tiep += 1
nha()         -> xoá lease; server vào nghĩa địa
doi_server()  -> nha(server cũ) + chia(acc cũ, server mới)
khởi động lại -> đọc lease cũ, kiểm server còn tồn tại, không chia lại bừa
```

### 3.7. Xử lý 407

- `socks_relay.CongRelay` thêm callback:
  ```python
  self.on_407 = None  # callable(serial, upstream, host)
  ...
  if ma != "200":
      self.loi[f"upstream_{ma}"] += 1
      if ma == "407" and self.on_407:
          self.on_407(self.serial, self.upstream, host)
  ```
- `QuanLyRelay` truyền callback → `NordPool.loi(serial, "407")`.
- Chống spam: mỗi acc chỉ ghi cooldown 1 lần/60 giây.
- Không tự động đổi giữa phiên (dễ làm TikTok checkpoint); hiện **cảnh báo đỏ** + nút "Đổi server/acc". Nếu muốn tự động, chỉ làm khi máy chưa đăng nhập TikTok.

### 3.8. Đổi server (rotation)

- Chỉ đổi khi: (a) máy chưa đăng nhập nick, (b) người dùng bấm nút, (c) 407 kéo dài.
- Giữ acc, nhả server cũ vào nghĩa địa, chọn server mới cùng nước.
- Cập nhật relay + `adb reverse` + TUN; kiểm IP lại; nếu IP sai nước → cảnh báo.
- Ghi lịch sử vào `du_lieu.json` (không password).

### 3.9. Chống trùng với PC

`host_dang_dung()` phải gồm:
1. Server của 10 điện thoại (lease).
2. **`select proxy_host from profiles where deleted_at is null and proxy_host like '%nordvpn.com'`** (DB app, chỉ đọc).
3. Server trong nghĩa địa còn hạn.
4. Nếu có nhiều PC: đọc thêm `data/server_may_khac.json` (hiện chưa có — xem mục 7).

### 3.10. Bảo mật

- Không log `proxy_password`/`password`.
- `du_lieu.json` chỉ lưu `nord_account_id`, `server`, `nuoc` — đúng như hiện tại.
- Nếu log lỗi có URL proxy kèm user/pass, phải mask trước khi ghi.

### 3.11. Module mẫu đã kiểm

Kèm theo tài liệu này là `nord_pool_mau.py` — bản rút gọn, stdlib-only, đã tự kiểm bằng acc/server giả:
- chia đều, trần slot, 407 cooldown, nghĩa địa server, đổi server giữ acc, lưu file nguyên tử.
- Chạy thử: `python -X utf8 tai_lieu/nord/nord_pool_mau.py` → in `TU KIEM OK`.
- Khi tích hợp, thay `ds_acc`/`lay_server`/`host_pc` bằng hàm thật của `phone_tiktok`.

### 3.12. Bài học từ binary app (đừng dựa vào tính năng ẩn)

- App có **`nord:redistribute`** (tab Nord Proxy) chia vòng tròn toàn bộ profile `https:89`, **giữ server**, nhưng:
  - không có trần slot/acc,
  - không bỏ qua profile đang mở / folder "BÁN" / gần giờ đăng,
  - có thể gán credential Nord cho proxy https:89 không phải Nord.
  → **Không dùng** cho điện thoại; chỉ dùng để backfill `nord_account_id` khi cần.
- **`nord:update`** (sửa credential) chỉ cascade theo `nord_account_id`; cột này NULL với profile do script tạo → đổi password trong UI có thể làm profile cũ 407. Nếu người dùng đổi service credential, phải chạy `chia_acc_nord.py` (hoặc redistribute) để cập nhật toàn bộ.
- **`nord:test`** chỉ test qua server US + `ipinfo.io`, không phản ánh đúng acc đang dùng FR/JP. Phone project nên tự test bằng relay + `ip-api` từ trong máy (đã có `kiem_ip_trong_may`) theo đúng nước đang gán.
- App **không xử lý 407**; `browser_open` vẫn báo OK khi proxy chết. Vì vậy phone project phải tự cooldown/đổi như thiết kế, không tin app.

---

## 4. Sizing — cần bao nhiêu tài khoản Nord?

### 4.1. Giới hạn thật

- **10 thiết bị / tài khoản** (official).
- **Cùng server + cùng giao thức = 1 slot**. HTTP proxy là 1 giao thức → 2 máy cùng acc + cùng server = chắc chắn 407.
- PC M2 đang dùng **1 acc** cho 122 profile (đăng bài ngắn, ít đồng thời) + browser khi cần.
- Điện thoại dùng TUN liên tục → mỗi máy chiếm **1 slot thiết bị** trên acc.

### 4.2. Bảng chọn

| Phương án | Acc Nord | Máy/acc | Tổng slot dùng | Chừa cho PC | Đánh giá |
|---|---|---|---|---|---|
| A. Hiện tại | 1 | 10 | 10/10 | 0 | ❌ Không chạy được cùng PC |
| B. Tiết kiệm | 2 | 5 | 10/10 | 0–2 | ⚠️ Rất sát trần, dễ 407 |
| C. Cân bằng | **3** | **3–4** | 10/10 | 2/acc = 6 slot | ✅ Nên thử |
| D. An toàn | **5** | **2** | 10/10 | 2/acc = 10 slot | ✅ Khuyến nghị |
| E. Tối đa | 10 | 1 | 10/10 | 2/acc | ✅ An toàn nhất, tốn tiền |
| F. Kết hợp | 3 Nord + 5 máy 9Proxy | 3–4/Nord, 1/9Proxy | — | — | ✅ Nếu muốn tiết kiệm |

**Khuyến nghị thực tế:** bắt đầu **5 acc Nord × 2 máy** (hoặc 3 acc × 3-4 máy nếu tiết kiệm), chạy thử 24–48 giờ, đo `upstream_407`:
- 0 lỗi → giữ hoặc tăng 3 máy/acc.
- Có 407 → giảm 1 máy/acc hoặc tăng acc.

> Lưu ý: luật "1 acc Nord = 1 trình duyệt" của PC là **kinh nghiệm**, không phải giới hạn chính thức. Với điện thoại, 2–3 máy/acc có thể chạy được nếu **mỗi máy 1 server riêng**. Phải đo, không đoán.

### 4.3. Cách tách acc PC và acc điện thoại

Khuyến nghị:
1. Trong Tiktok Manager, thêm các acc Nord mới với nhãn **`PHONE 1`, `PHONE 2`…** (người dùng tự nhập service credential trong UI app).
2. Sửa bộ script PC để **bỏ qua acc có nhãn bắt đầu `PHONE`** khi tạo/chia profile:
   - `scripts/tao_lo_3acc.py:23` `ACC_THEO_DU` → lọc `where label not like 'PHONE%'`.
   - `scripts/chia_acc_nord.py:11`, `chia_lai_acc.py:24` → cùng lọc.
3. `phone_tiktok` chỉ chọn acc nhãn `PHONE%`; nếu chưa có thì fallback toàn bộ (cảnh báo).
4. Không dùng chung acc giữa PC và điện thoại.

Nếu không muốn sửa script PC: dùng **file credential riêng** cho điện thoại (không khuyến nghị — phải lưu mật khẩu ngoài DB, vi phạm nguyên tắc bảo mật).

---

## 5. Kế hoạch sửa code (từng bước, có thể rollback)

### Bước 0 — Chuẩn bị (bắt buộc)

- **Gỡ/tắt Cloudflare WARP + Surfshark trên cả 10 máy** (kiểm `pm list packages | grep -E 'cloudflare|surfshark'`), tắt VPN trong Settings, khởi động lại máy nếu cần. Không làm bước này thì mọi bước sau đều vô nghĩa.
- Dừng app điện thoại (`chay.pyw`) trước khi sửa.
- Sao lưu:
  ```
  Copy-Item C:\code\phone_tiktok\src C:\code\phone_tiktok\_sao_luu_src_0812 -Recurse
  Copy-Item C:\code\phone_tiktok\data\du_lieu.json C:\code\phone_tiktok\data\du_lieu.bak_0812.json
  ```
- Giữ khoá việc: `py -X utf8 scripts/khoa_viec.py giu <phien> "nord phone_tiktok" --file C:/code/phone_tiktok/src/nord_pool.py --file C:/code/phone_tiktok/src/nguon_proxy.py ... --gio 3`

### Bước 0.5 — Sửa lỗi an toàn (trước khi gán Nord)

- `tun_manager.tun_dang_bat()`: kiểm **`hev.sockstun` đang chạy** (`pidof`/`dumpsys activity services`) + `tun0` có route + đúng cổng 81xx. Không chỉ kiểm `tun0` UP.
- `don_may.quy_trinh_vao_acc_moi()`: luôn truyền `ep_cau_hinh_lai=True` (hoặc tự gọi `tat_tun` trước khi bật).
- `closeEvent`: gọi `TM.tat_tun()` cho tất cả máy trước khi dừng relay (hoặc hỏi người dùng).
- `giao_dien`: force-stop TikTok trước khi đổi/gỡ proxy.
- `profile_pc`/proxy 1 dòng: không cho gán cùng 1 server cho nhiều máy; báo lỗi "cần 1 server/máy".
- Trạng thái xanh: thêm điều kiện relay `giay_truoc` < 60s và không có `upstream_407` gần đây.

### Bước 1 — Thêm `src/nord_pool.py`

- Không import PySide6; chỉ stdlib + `nguon_proxy`, `kho_du_lieu`, `cau_hinh`.
- Unit test bằng acc/server giả (không gọi mạng).

### Bước 2 — Sửa `nguon_proxy.py`

- `chon_server_nord()`: sort load, lọc `load_max`, bỏ `or hs`; thêm tham số `city=None`.
- Thêm `host_dang_dung_pc()` đọc `profiles.proxy_host`.
- Thêm `acc_theo_username(username)` map đúng acc (thay `nord_account_id`).
- `lay_upstream_tu_profile_pc()`: dùng `proxy_username` join, không dùng `nord_account_id`.

### Bước 3 — Sửa `giao_dien.py`

- `_tao_proxy_cfg_cho_may(nguon, da_dung, idx, serial)` nhận `serial`.
- Nhánh `nord_nuoc`: gọi `POOL.chia(serial, nuoc)` thay vì `chon_server_nord` + `nords[0]`.
- `da_dung` khởi tạo = `POOL.host_dang_dung()` (đã gồm PC + nghĩa địa).
- Hiển thị cảnh báo nếu `POOL.tinh_trang()["canh_bao"]`.

### Bước 4 — Sửa `tun_manager.py`

- Sau `K.cap_nhat_proxy` thành công: `POOL.xac_nhan(serial, ip_info)`.
- Khi `gan_va_xac_minh_proxy` lỗi: `POOL.loi(serial, lỗi)`; nếu lỗi chứa 407 → cooldown acc + gợi ý đổi.
- `go_proxy`: `POOL.nha(serial, "go_proxy")`.
- `khoi_phuc_tat_ca_relay`: kiểm lease còn hợp lệ; nếu server trùng → cảnh báo/đổi.

### Bước 5 — Sửa `socks_relay.py`

- Thêm `serial` + `on_407` vào `CongRelay`.
- Trong `_noi_upstream_http`, khi `ma == "407"` gọi callback (thread-safe qua `loop.call_soon_threadsafe`).
- Không log password.

### Bước 6 — UI (tối thiểu)

- Bảng relay thêm cột: **Acc Nord**, **Server**, **Nước**, **Tuổi lease**, **Tải acc (x/max)**, **407**.
- Nút: **"Chia acc Nord"** (gán lại các máy đã chọn), **"Đổi server"**, **"Kiểm tra Nord"**.
- Banner đỏ khi: hết slot, acc cooldown, server trùng PC, IP sai nước.

### Bước 7 — Kiểm thử

| Test | Cách | Đạt |
|---|---|---|
| Chia 10 máy / 1 acc max 2 | unit test | Báo hết slot sau 2 máy, không gán bừa |
| Trùng server | unit test | Không bao giờ cấp server đã có trong lease/PC/nghĩa địa |
| 407 | giả lập callback | Acc vào cooldown 900s; máy không nhận acc đó |
| Đổi server | 1 máy thật | IP mới, khác nước cũ, TikTok vẫn qua TUN |
| Khởi động lại | tắt/mở app | Lease cũ được giữ, không cấp trùng |
| PC + phone | đọc DB | Không cấp server PC đang dùng |
| WARP | máy đang bật WARP | `tun_dang_bat` phải trả **False**; VÀO ACC MỚI phải bật SocksTun |
| Đóng app | tắt app | TUN tắt hoặc có cảnh báo; không để máy mất mạng âm thầm |
| Đổi proxy | đang mở TikTok | TikTok bị force-stop trước khi đổi |
| Trạng thái | relay chết | Bảng không còn xanh |
| 24h | 2 máy/acc | 0 `upstream_407`, IP đúng nước |

### Bước 8 — Rollout

1. Chạy 2 máy / 1 acc PHONE riêng trong 24h.
2. Nếu sạch → 5 máy / 2 acc.
3. Nếu sạch → 10 máy / 5 acc.
4. Nếu 407 → giảm tải hoặc thêm acc.

### Rollback

- Khôi phục `src` từ `_sao_luu_src_0812`.
- Khôi phục `du_lieu.json` từ bản backup.
- Tắt cờ `NORD_POOL=0` (nếu có) để quay về luồng cũ.

---

## 6. Những việc **không** nên làm

1. **Không** chạy 10 máy cùng 1 acc Nord khi PC cũng dùng acc đó.
2. **Không** để 2 máy cùng server (dù khác acc) — TikTok thấy cùng IP.
3. **Không** tái dùng server vừa nhả cho nick khác trong vài ngày.
4. **Không** tự động đổi server khi máy đang đăng nhập TikTok (dễ checkpoint).
5. **Không** lưu mật khẩu Nord vào `du_lieu.json`/log.
6. **Không** dò proxy hàng loạt khi gặp 407 — chờ 15 phút.
7. **Không** dùng `nord_account_id` (luôn NULL) để xác định acc.

---

## 7. Lỗ hổng chung của cả hệ (nên sửa sau)

1. **Chống trùng server giữa 2 PC**: hiện `data/server_may_khac.json` không tồn tại; `trao_doi_may.py` không có. Nếu sau này có nhiều PC chạy phone farm, phải có registry chung (qua `kho_chung` hoặc API nội bộ).
2. **Bản đồ thành phố chỉ US**: nếu điện thoại chạy FR/JP/KR, cần map động từ API hoặc mở rộng `nord_thanh_pho_us.json`.
3. **Config chết**: `loai_proxy`, `muc_kho_profile`, `toi_da_profile_moi_acc_nord` trong `data/cau_hinh.json` không được đọc. Nếu muốn chỉnh bằng config, phải sửa code đọc.
4. **`nord_account_id`**: nên backfill hoặc bỏ hẳn để tránh code mới đọc nhầm.
5. **Log app không ghi 407 Nord**: khó điều tra sau này; nên thêm log mã lỗi + acc (không password).

---

## 8. Việc cần người dùng quyết (trước khi code)

1. **Số acc Nord cho điện thoại**: 3 (tiết kiệm) / 5 (khuyến nghị) / 10 (an toàn nhất) / kết hợp 9Proxy?
2. **Có đồng ý thêm acc Nord vào Tiktok Manager với nhãn `PHONE ...`** và sửa script PC để loại các acc này không?
3. **Có cho phép tôi sửa trực tiếp `C:\code\phone_tiktok`** (có backup + khoá việc) hay chỉ dừng ở bản thiết kế?
4. **Khi 407: chỉ cảnh báo hay tự động đổi acc/server?** (khuyến nghị: cảnh báo + nút bấm; tự động chỉ khi máy chưa đăng nhập).

---

## 9. Tóm tắt một câu

> Muốn 10 điện thoại chạy Nord ổn định: **tách acc Nord riêng cho điện thoại, mỗi máy 1 server riêng không trùng PC/lịch sử, mỗi acc 2–3 máy, gặp 407 nghỉ 15 phút** — đó chính là 5 luật của Tiktok Manager, chỉ đổi "profile" thành "điện thoại".
