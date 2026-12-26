# REA — Toàn bộ cơ chế Nord VPN trong Tiktok Manager 3.4.20

> Ngày khảo sát: 08/12/2026. Máy khảo sát: **M2** (Máy 2), đối chiếu **M1** qua SSH.
> Cách làm: chỉ đọc (DB `mode=ro`, MCP tool chỉ đọc, log, file cấu hình); không ghi vào app, không in mật khẩu.
> Tài liệu này để trả lời: **"Tiktok Manager chia Nord như thế nào, vì sao phải chia như vậy, và bê nguyên cơ chế đó sang dự án điện thoại ra sao."**

---

## 0. Tóm tắt cho người không đọc code (10 dòng)

1. App Tiktok Manager giữ một **pool tài khoản Nord** (bảng `nord_accounts`). Mỗi dòng là một **service credential** (user/pass riêng cho proxy), không phải email/mật khẩu đăng nhập Nord.
2. Mỗi profile TikTok được gán **1 server Nord riêng** (host `*.proxy.nordvpn.com`, cổng **89**, giao thức **HTTPS proxy**), không bao giờ 2 profile dùng chung 1 server.
3. App **không tự chia đều tài khoản**. Việc chia đều do bộ script bên ngoài làm: **`id profile % số tài khoản`**, mỗi tài khoản tối đa **250 profile** (con số tự đặt, không phải giới hạn Nord).
4. Khi tạo profile, app tự gọi API Nord công khai, chọn server **load thấp nhất** theo quốc gia/thành phố, rồi **kiểm tra server sống** bằng cách đi qua proxy tới `ipgeo.iphey.com`. Server chết → báo lỗi sau ~15 giây và khuyên đổi server/tài khoản.
5. App có 2 tool đọc Nord: `nord_accounts` (pool + số profile mỗi acc + test gần nhất) và `nord_servers` (server theo nước/thành phố, xếp theo load). **Không có tool MCP để thêm/sửa/xoá/test tài khoản Nord** — việc đó làm trong UI app.
6. Cột `profiles.nord_account_id` **luôn NULL** (122/122 ở M2, 676/676 ở M1). Quan hệ thật là `profiles.proxy_username = nord_accounts.username`. Code nào tin `nord_account_id` là sai.
7. Giới hạn thật của Nord (theo tài liệu chính thức): **10 thiết bị / tài khoản**; trên **cùng một server** chỉ được **1 kết nối cho mỗi giao thức** (HTTP proxy là 1 giao thức) → cùng acc + cùng server + cùng HTTP proxy = dễ 407. Vì vậy mới có luật "1 server riêng cho mỗi profile".
8. Khi gặp **407 / "Proxy die" / "stream has been aborted"**, bộ script cho **cả máy nghỉ 15 phút**, không dò proxy hàng loạt. Một số script còn theo dõi riêng từng tài khoản (nghỉ 15 phút, tạm chuyển sang acc còn sống rồi đổi lại sau).
9. Mỗi tài khoản Nord chỉ thuộc **1 máy**. Chống trùng server giữa các máy **đã bổ sung 10/12**: `scripts/trao_doi_may.py` + API `/api/nord-server` (xem mục 9.3).
10. Bản đồ thành phố `data/nord_thanh_pho_us.json` chỉ có **55 thành phố / 2.444 server Mỹ**; FR/UK/JP/KR không có bản đồ tĩnh, phải gọi API hoặc dùng tên thành phố truyền tay.

---

## 1. Nguồn & phạm vi

| Nguồn | Đường dẫn | Dùng để |
|---|---|---|
| App đang chạy | `TiktokManager2.exe` v3.4.20 — **Rust + Tauri 2 + WebView2**, MCP nội bộ `127.0.0.1:47821` | Hành vi thật, tool schema, chuỗi backend |
| DB app | `%APPDATA%\tiktokmanager\profiles.db` (M2), `C:\Users\gleee\AppData\Roaming\TiktokManager\profiles.db` (M1) | Schema, số liệu, quan hệ |
| Log app | `%APPDATA%\tiktokmanager\logs\app.log` | Bằng chứng tạo profile, kiểm geo, lỗi server |
| Bộ script | `C:\code\du-an-tool-profile v2\scripts\`, `tool_profile\` | Thuật toán chia, xoay, 407, điều phối |
| API Nord công khai | `https://api.nordvpn.com/v1/servers/...` | Danh sách server, load, quốc gia |
| Tài liệu Nord | support.nordvpn.com (bài "How many devices…") | Giới hạn 10 thiết bị, 1 giao thức/server |

---

## 2. Mô hình dữ liệu

### 2.1. Bảng `nord_accounts` — pool tài khoản Nord

| Cột | Kiểu | Ý nghĩa thực tế |
|---|---|---|
| `id` | INTEGER PK | Dùng làm `accountId` khi gọi `profiles_create` |
| `label` | TEXT | Nhãn hiển thị ("Acc 1", "Acc 2"…) |
| `username` | TEXT | **Service username** của Nord (không phải email) |
| `password` | TEXT | **Service password** của Nord |
| `created_at` | INTEGER | Epoch **mili-giây** |
| `last_test_at` | INTEGER | Lần test gần nhất (ms) |
| `last_test_status` | TEXT | `ok` / lỗi |
| `last_test_ip` | TEXT | IP thoát lúc test (ví dụ test ra IP Brazil dù acc dùng server Mỹ) |
| `last_test_error` | TEXT | Lỗi test gần nhất (MCP **không trả** trường này) |

Ghi chú:
- Một dòng = một **service credential**. Nord cho phép tạo nhiều service credential cho cùng một tài khoản, nhưng **giới hạn 10 thiết bị là theo tài khoản**, không phải theo credential.
- App **không lưu** ngày hết hạn, email đăng nhập, loại gói. Muốn biết acc còn hạn phải test hoặc đăng nhập dashboard Nord.

### 2.2. Bảng `profiles` — các cột liên quan Nord

```
proxy_type      TEXT     -- thực tế luôn 'https'
proxy_host      TEXT     -- vd 'us14001.proxy.nordvpn.com'
proxy_port      INT      -- 89
proxy_username  TEXT     -- = nord_accounts.username
proxy_password  TEXT     -- = nord_accounts.password (plaintext)
nord_account_id INT      -- LUÔN NULL (xem 2.4)
profile_json    TEXT     -- vân tay: proxy, geoLocation, timezone, webrtc, license_key
```

- `profile_json.proxy` chứa **lặp lại** host/port/user/pass; `profile_json.geoLocation`, `timezone`, `webrtc.fakePublicIP` là phần app đồng bộ theo proxy.
- `proxy_set` **chỉ ghi DB**, không sửa `profile_json`. Vì vậy có thể có tình trạng **DB đã đổi server nhưng vân tay vẫn giữ IP/geo cũ**. Khảo sát M2: **115/197 profile** (kể cả đã xoá) có `profile_json.proxy` lệch với `profiles.proxy_*`. Chỉ khi mở trình duyệt hoặc gọi `proxy_refresh` mới đồng bộ.
- `upload_bypass` = đăng thẳng không qua proxy (không liên quan Nord, nhưng ảnh hưởng việc "IP nào TikTok thấy").
- Không có index trên `profiles.proxy_host` / `profiles.proxy_username` → mọi phép đếm/so trùng account phải quét bảng.

### 2.3. Bảng `proxies` — kho proxy chung

Có schema (`type, host, port, username, password, label, geo, status, last_check, assigned_profile_id`) nhưng **0 dòng** ở M2. Nord **không** đi qua bảng này; nó đi thẳng vào `profiles.proxy_*`. Đừng nhầm.

### 2.4. Cột `nord_account_id` là cột chết

Bằng chứng:
- M2: `select count(*) from profiles where nord_account_id is not null` → **0/122**.
- M1: **0/676**.
- Log app: `[DB] Added profiles.nord_account_id` (migration thêm cột), nhưng `profiles_create`/`proxy_set` không ghi giá trị.
- Tool `nord_accounts` tính `profileCount` bằng **`proxy_username`**, không dùng `nord_account_id`.

**Kết luận:** mọi code phải map `profiles.proxy_username → nord_accounts.username`. Đọc `nord_account_id` sẽ ra NULL.

### 2.5. File dữ liệu

| File | Nội dung | Ghi chú |
|---|---|---|
| `data/nord_thanh_pho_us.json` | `{thành phố: [{hostname}]}` — 55 thành phố, 2.444 server Mỹ | Chỉ US; dùng cho chọn thành phố/kiểm giãn cách |
| `data/sheet_tt_us/nord_host_city.json` | `{tiền tố: thành phố}` — 2.462 mục | Bổ sung server mới |
| `data/ket_qua_tao_*.jsonl` | Log tạo: `ten,id,host,city,acc,acc_dich,nord_account_id` | `nord_account_id` luôn `null` |
| `data/rai_proxy_*.json`, `data/doi_server_chan_ip_*.json` | Bản cũ để hoàn tác/đối chiếu | Chứa host, không chứa mật khẩu |
| `data/cau_hinh.json` | `loai_proxy`, `muc_kho_profile`, `toi_da_profile_moi_acc_nord` | **Cả 3 khoá này không script nào đọc** — code hardcode 250/50 |
| `data/server_may_khac.json` | (KHÔNG TỒN TẠI) | `tao_lo_3acc.py` đọc nếu có; hiện không có cơ chế chống trùng server giữa máy |

---

## 3. Bề mặt điều khiển (MCP)

App expose 66 tool MCP. Liên quan Nord:

| Tool | Tham số | Trả về / hành vi |
|---|---|---|
| `nord_accounts` | `{}` | `{count, accounts:[{id,label,username,profileCount,lastTestStatus,lastTestIp}]}` — **không password** |
| `nord_servers` | `country` (tên/mã), `city`, `limit` 1..30 | `{country,total,servers:[{hostname,load,city}]}`; bỏ trống country → `{countries:[{name,code,servers,cities}]}` (150 nước) |
| `profiles_create` | `name`, `folderId`, `chromeVersion`, `proxy`, **`nordVpn:{country*, city, accountId}`** | Tạo profile + vân tay + tải Chrome; `nordVpn` tự chọn server live load thấp nhất; `accountId` bỏ trống = **acc đầu tiên** |
| `proxy_lookup` | `proxy: host:port[:user:pass]` | Kiểm 1 proxy sống/chết + IP/quốc gia/thành phố/múi giờ |
| `proxy_set` | `items:[{profile, proxy}]` | Đổi proxy hàng loạt, **chỉ ghi DB**; geo/timezone/license đồng bộ lần mở sau |
| `proxy_refresh` | `profiles:[id...]` | Dò lại vị trí, cập nhật IP WebRTC + geo/timezone/license; báo sống/chết |
| `browser_open` | `profiles:[...]` | Mở Chrome antidetect; app tự đồng bộ proxy/geo/timezone/license trước khi mở |
| `profiles_get` | `profile` | Trả proxy dạng `https://host:89` — **không kèm user/pass** |

**Không có** tool MCP để:
- Thêm/sửa/xoá tài khoản Nord.
- Test 1 tài khoản Nord (chỉ UI app làm; DB lưu `last_test_*`).
- Đọc `last_test_error`.
- Lấy mật khẩu Nord.
- Xoay server tự động (phải ghép `proxy_set` + `proxy_refresh`).

### 3.1. Tính năng ẩn trong app (dịch ngược binary `TiktokManager2.exe`)

Ngoài MCP, app có **tab "Nord Proxy"** và một loạt lệnh nội bộ không expose ra MCP. Đây là phần quan trọng nhất của REA vì nó cho thấy app **đã có sẵn** cơ chế chia lại và test acc.

#### a) Các lệnh nội bộ (chuỗi trong binary)

| Lệnh | Chức năng suy ra |
|---|---|
| `nord:list` | Liệt kê pool + `profile_count` + test gần nhất |
| `nord:create` | Thêm account (label, username, password) |
| `nord:update` | Sửa label/user/pass; cập nhật profile theo `nord_account_id` |
| `nord:delete` | Xoá account; nếu là acc cuối và đang có profile dùng → **từ chối**; nếu còn acc khác → **chuyển profile sang acc khác rồi xoá** |
| `nord:test` | Test credential qua server **US** + kiểm IP thoát bằng `ipinfo.io` |
| `nord:redistribute` | **Chia lại toàn bộ profile https:89 cho các account** (bản built-in của `chia_acc_nord.py`) |
| `nordvpn:get-countries` | Danh sách nước có `proxy_ssl` |
| `nordvpn:get-servers` | Server theo `country_id` + `country_city_id` |
| `nordvpn:get-server` | Chi tiết 1 server |
| `proxypool:import`, `pool:import-used-proxy`, `proxypool:auto-distribute`, `proxypool:assign`, `proxypool:unassign`, `proxypool:delete`, `proxy:batch-lookup`, `proxypool:check-progress` | Kho proxy chung (bảng `proxies`) — **không phải Nord**, nhưng cùng cơ chế "import proxy đang dùng" và "tự chia proxy cho profile chưa có" |

#### b) `nord:test` — test tài khoản

Chuỗi/SQL chứng minh:
```
https://api.nordvpn.com/v1/servers/recommendations
  ?filters[servers_technologies][identifier]=proxy_ssl
  &filters[country_id]=228&limit=5
No US Nord proxy server found
https://ipinfo.io/json
IP không phải US (got ...)
407
```
- Luôn test qua **server US** (country_id=228), bất kể acc đang dùng nước nào.
- Kiểm IP thoát bằng `https://ipinfo.io/json`; nếu không phải US → đánh dấu lỗi.
- Ghi `last_test_at/status/ip/error`.
- Hệ quả: một acc dùng cho FR/JP vẫn test qua US; nếu US server chết/test lỗi, acc bị đánh dấu lỗi dù vẫn dùng được ở nước khác.

#### c) `nord:redistribute` — chia lại tài khoản (built-in)

SQL chứng minh:
```sql
SELECT id, username, password FROM nord_accounts ORDER BY id ASC;
SELECT id FROM profiles
 WHERE proxy_type = 'https' AND proxy_port = 89 AND deleted_at IS NULL
 ORDER BY id ASC;
UPDATE profiles SET nord_account_id = ?, proxy_username = ?, proxy_password = ?
 WHERE id = ?;
```
Suy ra thuật toán:
1. Lấy **tất cả** account theo id tăng dần.
2. Lấy **tất cả** profile `https:89` (kể cả không phải Nord — chỉ lọc type/port).
3. Duyệt profile theo id, gán lần lượt `account[i % số_account]`, cập nhật cả `nord_account_id`, `proxy_username`, `proxy_password`.
4. **Giữ nguyên server** (không đổi `proxy_host`).

Điểm mạnh: đơn giản, đúng ý `chia_acc_nord.py`, có backfill `nord_account_id`.
Điểm yếu so với script ngoài:
- **Không có trần 250 profile/acc**.
- **Không bỏ qua** profile đang mở, folder "BÁN", hoặc gần giờ đăng (±15 phút).
- **Không kiểm acc bị chặn 407** trước khi gán.
- Có thể gán credential Nord cho profile `https:89` **không phải Nord** (nếu có).
- Không có sao lưu/hoàn tác.

Vì vậy bộ script ngoài vẫn cần cho vận hành hàng loạt; còn `nord:redistribute` dùng được khi muốn "chuẩn hoá" nhanh và backfill `nord_account_id`.

#### d) `nord:delete` — xoá tài khoản

Chuỗi:
```
SELECT COUNT(*) FROM profiles WHERE proxy_username = ? AND deleted_at IS NULL
SELECT 1 FROM profiles WHERE proxy_username = ? LIMIT 1
"Đây là Nord account cuối cùng và đang được N profile dùng. Thêm account khác trước khi xoá."
SELECT id, username, password FROM nord_accounts WHERE id != ? LIMIT 1
UPDATE profiles SET nord_account_id = ?, proxy_username = ?, proxy_password = ? WHERE proxy_username = ?
DELETE FROM nord_accounts WHERE id = ?
```
- Nếu là acc **cuối cùng** và còn profile dùng → chặn xoá.
- Nếu còn acc khác → **chuyển toàn bộ profile sang acc khác** (giữ server) rồi xoá.
- Đây là cơ chế "đổi acc hàng loạt" an toàn có sẵn trong app.

#### e) `nord:update` — sửa credential có bug

Chuỗi:
```
UPDATE nord_accounts SET label=?, username=?, password=? WHERE id=?
UPDATE profiles SET proxy_username=?, proxy_password=? WHERE nord_account_id=?
```
- App cập nhật profile theo **`nord_account_id`**.
- Nhưng cột này **NULL** với profile do script tạo (`profiles_create` không set) → **profile không được cập nhật credential mới**.
- Hệ quả: đổi service password trong UI có thể làm **profile cũ 407** vì DB profile vẫn giữ password cũ, trong khi pool đã đổi.
- Cách chữa: chạy `nord:redistribute` (backfill `nord_account_id`) trước/sau khi đổi, hoặc dùng `chia_acc_nord.py` (cập nhật theo `proxy_username`).

#### f) Seed từ cấu hình cũ

Chuỗi:
```
SELECT COUNT(*) FROM nord_accounts
nordvpn_username
nordvpn_password
Default
INSERT INTO nord_accounts (label, username, password, created_at) VALUES (?, ?, ?, ?)
UPDATE profiles SET nord_account_id = ?
 WHERE proxy_username = ? AND proxy_type='https' AND proxy_port=89 AND nord_account_id IS NULL
[DB] Seeded nord_accounts from legacy config; linked N profile(s)
```
- App cũ có `nordvpn_username/nordvpn_password` trong config; khi nâng cấp, app tạo 1 dòng pool "Default" và backfill `nord_account_id` cho profile https:89 khớp username.
- Đây là lần duy nhất `nord_account_id` được ghi tự động. Profile tạo sau đó **không** được ghi.

#### g) API Nord mà app dùng

- Quốc gia: `https://api.nordvpn.com/v1/servers/countries?filters%5Bservers_technologies%5D%5Bidentifier%5D=proxy_ssl`
- Server: `.../recommendations?filters[servers_technologies][identifier]=proxy_ssl&limit=N&filters[country_id]=ID&filters[country_city_id]=CITY_ID`
- Xử lý response qua `locations`, `station`.
- Test acc: `country_id=228&limit=5` + `ipinfo.io/json`.
- Tạo profile: kiểm geo qua `ipgeo.iphey.com` (log).

---

## 4. Cơ chế app (phần dịch ngược từ hành vi + log)

### 4.1. Tạo profile bằng Nord (`profiles_create` + `nordVpn`)

Thứ tự thực tế:

1. Chọn tài khoản: nếu `accountId` có → dùng; không → **acc đầu tiên** trong pool (theo id). App **không** tự cân bằng tải acc.
2. Gọi API Nord lấy server theo `country` (+ `city` nếu có), lọc công nghệ `proxy_ssl` (cổng 89), chọn **load thấp nhất**, kiểm server "live".
3. Ghi proxy vào DB: `proxy_type='https'`, `proxy_host=<host>.proxy.nordvpn.com`, `proxy_port=89`, `proxy_username/password` từ acc.
4. Kiểm tra vị trí thật bằng cách đi qua proxy tới `https://ipgeo.iphey.com/` (log app). Nếu timeout → hủy tạo, báo:
   > "Dò vị trí thất bại: Request timed out (server Nord us13409.proxy.nordvpn.com không kết nối được — thử nord_servers để chọn server khác, hoặc account pool khác)"
5. Sinh vân tay (`profile_json`) gồm `proxy`, `geoLocation`, `timezone`, `webrtc.fakePublicIP`, `license_key`.
6. Trả về `id`, `nord.server.hostname`…

Bằng chứng log app:
- `profiles_create OK 2.0–2.7s` (đa số).
- Một ca server chết: `profiles_create LỖI 15309ms — Dò vị trí thất bại ... us13409...`.
- `[Browser] Proxy die for profile 24: error sending request for url (https://ipgeo.iphey.com/)`.

**Ý nghĩa:** app có kiểm server sống, nhưng **không kiểm trùng server với profile khác** và **không cân bằng tài khoản**. Hai việc đó do script ngoài làm.

### 4.2. Mở profile (`browser_open`)

- Trước khi mở, app đồng bộ proxy/geo/timezone/license theo `profile_json`.
- Nếu proxy chết: app ghi log `[Browser] Proxy die for profile X: ...` nhưng **vẫn trả `browser_open OK`** (log thực tế 15,4 giây). App không chặn, không đổi proxy, không báo account.
- App **không** giới hạn 1 trình duyệt / tài khoản Nord, **không** có khái niệm acc bị 407, **không** nghỉ 15 phút. Toàn bộ các luật đó nằm ở `tool_profile/dieu_phoi.py` + các script ngoài.
- Vì `proxy_set` không sửa `profile_json`, lần mở đầu sau khi đổi server có thể vẫn dùng geo/timezone cũ cho tới khi app sync xong; nếu lookup fail, profile có thể mở với vân tay cũ.

### 4.3. `proxy_refresh`

- Chạy **từng profile**, cách ~5 giây (theo `rai_proxy_dn.py`), vì gọi nhiều profile cùng lúc dễ bị "Proxy die" do một acc Nord.
- Cập nhật `geoLocation`, `timezone`, `webrtc.fakePublicIP`, `license_key` theo vị trí proxy mới.
- Nếu proxy chết → trả lỗi; script chờ 15 phút rồi gọi lại từng nick.

### 4.4. Test tài khoản Nord

- Chỉ thấy trong UI app; DB lưu `last_test_at/status/ip/error`.
- `last_test_ip` là IP thoát của lần test (có thể khác nước với server đang dùng — ví dụ test ra Brazil).
- Không có lịch test tự động trong log/repo.

---

## 5. Thuật toán chia của bộ script (phần quan trọng nhất)

### 5.1. Hằng số

| Hằng số | Giá trị | Nơi khai báo |
|---|---|---|
| `TOI_DA_MOI_ACC` | **250 profile/acc** (tự đặt) | `scripts/tao_lo_3acc.py:24` |
| `ACC_THEO_DU` | `{i: account_id}` từ `select id from nord_accounts order by id` | `tao_lo_3acc.py:22-23` |
| `NGHI_MOT_ACC` | 270 giây (nhịp chung cho 1 acc) | `tao_lo_3acc.py:21` |
| `CHO_LOI` | 900 giây | `tao_lo_3acc.py:21` |
| `LOAD_MAX` | 50 | `tao_lo_3acc.py:21`, `doi_server_chan_ip.py:18`, `rai_proxy_*.py` |
| `NGHI_SAU_407` | 900 giây | `tool_profile/dieu_phoi.py:33` |
| `TOI_DA_TRINH_DUYET` | 10 (mặc định) | `dieu_phoi.py:57-59` |
| `NE_TRUOC/NE_SAU` | 20/15 phút | `chia_lai_acc.py:20-21` |

### 5.2. Công thức chia tài khoản

```python
# tao_lo_3acc.py:103-113
dich = ACC_THEO_DU[pid % len(ACC_THEO_DU)]          # pid = id profile dự kiến
if acc_day(dich):                                    # >= 250 profile
    dich = con_cho[pid % len(con_cho)]               # dồn sang acc còn chỗ
if acc_bi_chan(dich) and con_acc_song:
    acc = song[(pid // len(ACC_THEO_DU)) % len(song)]  # tạm dùng acc sống
```

- `acc_bi_chan(acc)` = tạo profile bị `"aborted"` trong 30 phút **hoặc** lượt đăng gần nhất trong 60 phút có kết quả rõ (`success` / lỗi chứa `407`) là lỗi.
- Profile tạo tạm bằng acc khác được ghi `acc_dich`; chạy `--doi-ve-acc-dich` để `proxy_set` về acc đích (giữ nguyên server).
- `acc_day(acc)` đếm bằng `join nord_accounts on username = profiles.proxy_username`, không dùng `nord_account_id`.

### 5.3. Công thức chọn server

```python
# tao_lo_3acc.py:71-73
servers = nord_servers(country, city, limit=30)
servers = sorted(servers, key=lambda s: s["load"])
servers = [s for s in servers if s["load"] <= 50 and s["hostname"] not in da_dung]
```

`da_dung` = mọi `profiles.proxy_host` trong DB **hợp** host trong `data/server_may_khac.json` (nếu có). Mục tiêu:
- 1 server / 1 profile;
- load ≤ 50;
- không trùng server với **bất kỳ** profile nào trên máy (và máy khác nếu có file).

Chọn thành phố:
- Đếm số profile hiện tại theo `host → city`;
- Chỉ giữ thành phố còn server trống;
- Sắp `(số profile trong thành phố, tên thành phố)` tăng dần → thành phố ít profile được ưu tiên;
- Con trỏ xoay vòng; lỗi thì nhảy thành phố kế.

Chống app chọn trùng:
- App có thể trả về một host đã có người dùng;
- Script gọi `proxy_set` sang server trống **cùng thành phố**, giữ user/pass (`tao_lo_3acc.py:141-146`).

Nhịp tạo:
- `sleep(270 / số_acc_còn_sống)` giữa 2 profile. 3 acc sống → 90 giây; 2 acc → 135 giây.
- Mục đích: tránh Nord rate-limit/407 khi tạo hàng loạt.

### 5.4. Chia lại khi thêm/bớt tài khoản

`chia_lai_acc.py`:
- Chia theo nhóm **(tình trạng lịch × lô)** để không làm xáo trộn oan.
- Trong mỗi nhóm: `base, dư = divmod(tổng, số_acc_sống)`; acc đang giữ nhiều nhất nhả bớt trước.
- Chọn profile phải nhả **rải đều theo id**: `ds[int((i+0.5)*len(ds)/n)]`.
- Giữ nguyên server, chỉ đổi user/pass (an toàn IP).
- Né profile đang mở hoặc có slot đăng trong `[now-20, now+15]` phút.
- Có **sao lưu** + `--hoan-tac`.
- Cảnh báo: hàm `doc()` lấy mọi profile có proxy, kể cả proxy không phải Nord → có thể gán user/pass Nord cho proxy khác (bug tiềm ẩn).

`chia_acc_nord.py`:
- Bản đơn giản: `pid % N`, giữ server, chỉ đổi user/pass.
- Bỏ qua folder "BÁN", profile đang mở, lịch ±15 phút.
- **Không có sao lưu/hoàn tác** (khác `chia_lai_acc.py`).

### 5.5. Xoay server / đổi IP

| Script | Khi nào | Cách chọn | An toàn |
|---|---|---|---|
| `rai_proxy_fr.py` | Nick chưa đăng nhập, server đang bị ≥2 nick dùng | Paris + Marseille xen kẽ; load ≤ 50; loại server đang dùng; 1 server/nick | Mặc định chạy thử, `--that` mới ghi |
| `rai_proxy_dn.py` | Nick đã đăng nhập bị dồn IP; FR/UK; `--sang-my` = New York/Los Angeles | Như trên; né slot ±30 phút; né folder khác `folder_chinh` | Chạy thử mặc định; sau khi ghi gọi `proxy_refresh` từng nick cách 5s |
| `doi_server_chan_ip.py` | Profile bị Microsoft chặn IP (429) | Giữ user/pass; ưu tiên cùng thành phố; loại server **đã từng đổi** (IP đã bị chặn); `--tranh-lich=N` | Có bản cũ + đọc lại DB |

Điểm chung:
- **Không đổi tài khoản**, chỉ đổi server → giữ nguyên "danh tính" acc Nord.
- Luôn loại server đang dùng bởi **mọi** profile (không chỉ nick đang xử lý).
- `proxy_refresh` từng nick, cách 5 giây, vì gọi chùm dễ "Proxy die".

### 5.6. Luật giãn cách theo giờ đăng (ảnh hưởng đến chọn server/thành phố)

- Cùng **server**: cách nhau ≥ **20 phút**.
- Cùng **thành phố**: cách nhau ≥ **5 phút**.
- Toàn máy: ≤ **6 slot / 3 phút**.
- Profile chia phần (split) chiếm **25 phút** kể từ giờ hẹn.
- Nguồn: `kiem_gian_cach_0311.py:7`, `chia_2110.py:5-6`.

Đây là lý do script chọn thành phố ít profile và né thành phố có lịch gần giờ đăng.

### 5.7. Điều phối khi mở trình duyệt (1 acc = 1 trình duyệt)

`tool_profile/dieu_phoi.py` gắn tự động vào mọi `browser_open`/`browser_close`:

- Khoá theo `sha1(proxy_username)[:10]` → mỗi tài khoản Nord chỉ 1 trình duyệt mở.
- Tổng ≤ 10 trình duyệt (đọc `toi_da_trinh_duyet`, mặc định 10), tính cả profile người dùng mở tay và app đang mở.
- Chờ tối đa 45 phút; chỗ treo >3 phút bị dọn.
- Gặp 407 → ghi `nghi_den = now + 900`; **mọi** lượt xin chỗ sau đó chờ 15 phút.

Đây là "van an toàn" chính giúp 4 acc Nord chạy 4 luồng song song thay vì 1 luồng.

---

## 6. Vòng đời và xử lý lỗi

### 6.1. 407 là gì trong hệ này

- 407 = `Proxy Authentication Required`. Với Nord proxy, thực tế gặp khi:
  - sai/ hết hạn service credential;
  - **cùng acc + cùng server + cùng giao thức** đã có kết nối (vi phạm luật 1 giao thức/server);
  - vượt **10 thiết bị / tài khoản**;
  - Nord tạm chặn tài khoản do mở quá nhiều.
- Trong repo, 407 còn được nhận diện qua `"stream has been aborted"` / `"Proxy die"` (cùng nhóm lỗi proxy).
- **App Tiktok Manager không xử lý 407**: chuỗi `407` trong EXE chỉ nằm ở nhánh test account; đăng bài lỗi chỉ ghi `post_history`, không đụng `nord_accounts`, không nghỉ, không đổi proxy. Đây là lý do toàn bộ cơ chế cooldown phải nằm ở script ngoài.

### 6.2. Cách bộ script phản ứng

| Mức | Hành vi | Nguồn |
|---|---|---|
| Toàn máy | Nghỉ 15 phút sau lần 407 đầu tiên | `dieu_phoi.py:173-177` |
| Theo acc (một số script) | Nghỉ 15 phút; profile đầu lỗi → bỏ cả lượt | `doi_hang_loat.py`, `chay.py`, `nuoi_profile.py` |
| Tạo profile | Acc bị "aborted" trong 30 phút → tạm dùng acc khác; 60 phút sau tự đổi về | `tao_lo_3acc.py:85-94`, `155-174` |
| Cảnh báo | ≥5 bài lỗi proxy/30 phút theo acc → cảnh báo, **không tự đổi proxy** | `canh_gac.py:60-66` |
| Kiểm tra | Không quét chữ "407" trên toàn JSON (dễ nhầm số view); chỉ xét khi kết quả không thành công | `lessons.md:34,50` |

### 6.3. Vì sao nghỉ 15 phút?

- Tránh biến một lỗi tạm thời thành lỗi tài khoản diện rộng.
- Không dò proxy hàng loạt vì nhà cung cấp có thể chặn cả tài khoản cả giờ.
- Đây là luật vàng số 2 của dự án.

### 6.4. Kiểm IP

- `mcp_client.proxy_song(pid)` đọc **user/pass từ DB** rồi gọi `proxy_lookup` (không dùng `profiles_get` vì thiếu xác thực).
- Sau khi đổi server: `proxy_refresh` từng nick, cách 5 giây.
- App tự kiểm proxy mỗi lần `browser_open`.

---

## 7. Bằng chứng số liệu (08/12/2026)

### 7.1. M1 (máy chính)

| Chỉ số | Giá trị |
|---|---|
| Tài khoản Nord | **4** (`Acc 1`…`Acc 4`), test gần nhất đều `ok` |
| Profile đang dùng | **676** |
| Phân bổ | **169 / 169 / 169 / 169** — đúng `id % 4` |
| Quốc gia | **100% US** |
| Server | **676 host khác nhau** (1 server/profile) |
| `nord_account_id` | **0/676** có giá trị |
| Proxy type/port | 100% `https:89` |

### 7.2. M2 (máy này)

| Chỉ số | Giá trị |
|---|---|
| Tài khoản Nord | **1** (`Acc 1`), test gần nhất `ok` (08/12 16:56), IP test `187.15.95.x` |
| Profile đang dùng | **122** |
| Quốc gia | **US 84, FR 31, UK 7** |
| Server | **122 host khác nhau** |
| `nord_account_id` | **0/122** |
| Proxy type/port | 100% `https:89` |
| Tổng profile từng tạo | **197** (122 sống + **75 trong thùng rác**) |
| Host khác nhau | **197/197** — không có host nào bị dùng lại, kể cả profile đã xoá |
| Vân tay lệch DB | **115/197** profile có `profile_json.proxy` khác `profiles.proxy_*` (do `proxy_set` chỉ ghi DB) |
| Lịch sử đăng 7 ngày | **392 thành công / 19 lỗi** |
| Lỗi 407 trong đăng bài 7 ngày | **0** (chỉ 1 lỗi `proxy authorization required` ngày 06/12) |

Nhận xét:
- Posting qua API dùng kết nối ngắn, ít chạm trần 10 thiết bị → gần như không 407.
- 407 chủ yếu xảy ra khi **mở nhiều trình duyệt cùng acc** hoặc **trùng server** — đúng như luật điều phối.
- M2 chỉ 1 acc nên mọi việc mở browser bị tuần tự hoá 1 luồng; đây là nút thắt hiệu năng, không phải lỗi code.

### 7.3. Log app

- `profiles_create OK 2.0–2.7s` — tạo nhanh khi server sống.
- `profiles_create LỖI 15309ms — Dò vị trí thất bại ... us13409` — server chết, app báo rõ.
- `[Browser] Proxy die for profile ... ipgeo.iphey.com` — kiểm geo thất bại.
- Không có log test Nord định kỳ.

---

## 8. Giới hạn thật của Nord (đối chiếu tài liệu chính thức)

Nguồn: https://support.nordvpn.com/hc/en-us/articles/19476515228305 (truy cập 08/12/2026)

> "You can connect up to **10 devices** to a single NordVPN account at the same time… If you connect the devices to the **same server**, you have to choose **different VPN protocols**… a total of **five devices** can be connected to one server at the same time: through **HTTP proxy, SOCKS5, NordLynx, NordWhisper, OpenVPN TCP, OpenVPN UDP**."

Suy ra cho hệ này:
1. **Trần cứng: 10 thiết bị / tài khoản** (proxy connection tính là 1 thiết bị).
2. **Cùng server + cùng giao thức = 1 slot**. HTTP proxy là 1 giao thức → 2 profile cùng acc + cùng server + cùng HTTP proxy **chắc chắn** đụng 407.
3. Muốn nhiều thiết bị trên cùng server phải khác giao thức (HTTP proxy / SOCKS5 / VPN…) — nhưng **cùng IP** thì TikTok vẫn liên kết acc. Vì vậy hệ này chọn **1 server / 1 profile** và **không dùng chung IP**.
4. 250 profile/acc là **con số tự đặt** để quản lý, không phải giới hạn Nord. Giới hạn thật là 10 **kết nối đồng thời**, không phải 10 profile.
5. Acc Nord **không được dùng ở 2 máy** (luật dự án) vì sẽ cộng dồn slot và dễ 407.

---

## 9. Điều chưa có / không đáng tin (phải biết khi bê sang dự án khác)

1. **`nord_account_id` luôn NULL** — dùng `proxy_username`.
2. **Không có MCP CRUD/test tài khoản Nord** — thêm acc phải làm trong UI app.
3. ~~**Không có chống trùng server giữa 2 máy**~~ — **đã bổ sung 10/12**: `scripts/trao_doi_may.py` hỏi `/api/nord-server` của các máy trong `data/cum.json`, ghi `data/server_may_khac.json`; `tao_lo_3acc.py`, `doi_server_chan_ip.py`, `rai_proxy_fr.py`, `rai_proxy_dn.py` đọc file này. Máy tắt/không mạng → dùng bản nhớ lần cuối.
4. **Bản đồ thành phố chỉ có US** (55 thành phố/2.444 server); FR/UK/JP/KR không có. Các luật "cùng thành phố" bỏ sót các nước này.
5. **`nord_servers` tối đa 30 server/lần**; US `total=500` (theo app), không phải 2.444. Thành phố đông có thể "hết server trống" trong 30 kết quả đầu.
6. **Config chết**: `loai_proxy`, `muc_kho_profile`, `toi_da_profile_moi_acc_nord` trong `data/cau_hinh.json` không được đọc; code hardcode.
7. **`chia_lai_acc.py` có thể gán user/pass Nord cho profile proxy không phải Nord** (giữ host cũ) — bug tiềm ẩn.
8. **Không có test tự động** cho luồng Nord; mọi script mặc định chạy THỬ.
9. **Bảo mật**: mật khẩu Nord nằm plaintext trong DB (`nord_accounts.password`, `profiles.proxy_password`). Không in ra log/transcript. Nếu đã lộ, đổi service credential trong dashboard Nord rồi cập nhật pool (việc này phải đổi password cho toàn bộ profile đang dùng acc đó — `chia_lai_acc`/`proxy_set`).
10. **Không có cơ chế "reserve slot cho PC"**: PC và phone dùng chung acc sẽ cộng dồn 10 slot. Cần tách acc hoặc đặt trần riêng.
11. **Test account chỉ chạy US**: `nord:test` hardcode `country_id=228`, kiểm exit IP bằng `ipinfo.io`. Acc dùng FR/JP vẫn bị test qua US; nếu US lỗi thì status sai.
12. **`nord:update` có bug**: cascade credential chỉ theo `nord_account_id`, mà cột này NULL với profile do script tạo → sửa password trong UI không cập nhật profile cũ. Phải chạy `nord:redistribute` hoặc dùng `chia_acc_nord.py` trước/sau khi đổi.
13. **Không có index** trên `profiles.proxy_host`/`proxy_username`; mọi đếm/so trùng account phải quét bảng (với 676 profile M1 vẫn nhanh, nhưng là điểm cần biết).
14. **Chưa rõ `nordvpnGetLaunchCount` / `nordvpn-launches.txt`**: có hàm frontend + tên file trong EXE nhưng không thấy file trên máy; chưa rõ đếm launch theo account hay profile, dùng làm gì.
15. **Chưa rõ `last_test_status` ngoài `ok`**: code có nhánh 407 và "IP không phải US", nhưng dữ liệu hiện chỉ thấy `ok`.
16. **`browser_open` trả OK dù proxy chết**: log cho thấy app vẫn báo mở thành công sau 15,4 giây. Không được tin `browser_open OK` là proxy sống; phải kiểm IP riêng.

---

## 10. Checklist tái lập (đọc lại khi cần)

```powershell
# 1. App đang mở, MCP sống
py -X utf8 scripts/mcp.py app_info

# 2. Pool Nord
py -X utf8 scripts/mcp.py nord_accounts

# 3. Server theo nước/thành phố
py -X utf8 scripts/mcp.py nord_servers '{\"country\":\"US\",\"city\":\"Seattle\",\"limit\":5}'

# 4. Danh sách nước + số server
py -X utf8 scripts/mcp.py nord_servers '{}'

# 5. Phân bổ thật trong DB (chỉ đọc)
py -X utf8 -c "import sys; sys.path.insert(0,'scripts'); import db_app; c=db_app.ket_noi(); print(list(c.execute('select substr(proxy_host,1,2),count(*),count(distinct proxy_host) from profiles where deleted_at is null group by 1')))"

# 6. Đang giữ chỗ mở trình duyệt
py -X utf8 -m tool_profile.dieu_phoi

# 7. Server Nord các máy khác đã dùng (chống trùng IP)
py -X utf8 scripts/trao_doi_may.py
py -X utf8 scripts/kiem_trung_nord.py
```

> Chạy chia ở **máy nào thì đứng ở máy đó** (mỗi máy pool Nord riêng). Quy trình ngắn + cách kiểm máy khác: skill `references/06_nord.md`. `chia_acc_nord.py` đã hiểu cả 2 dạng `browser_running` (danh sách id số hoặc dict) — bản cũ crash trên M1.

---

## 11. Bản đồ file:dòng quan trọng

### Điều phối / 407
- `tool_profile/dieu_phoi.py:33-35` (hằng số), `:57-59` (tối đa trình duyệt), `:71-79` (khoá theo acc), `:125-157` (xin chỗ), `:173-183` (407 + regex)
- `tool_profile/mcp_client.py:14-17`, `:31-51`, `:107-146`, `:194-197`
- `scripts/mcp.py:33-56`

### Chia acc / tạo profile
- `scripts/tao_lo_3acc.py:21-24`, `:65-81`, `:85-113`, `:115-153`, `:155-174`, `:176-199`
- `scripts/chia_acc_nord.py:11`, `:16-28`, `:34-40`
- `scripts/chia_lai_acc.py:20-21`, `:48-50`, `:53-81`, `:96-128`
- `scripts/chia_2110.py:35-40`, `:65-91`
- `scripts/buoi_sang.py:25-26`, `:145-165`, `:215-232`, `:246-252`

### Xoay server / IP
- `scripts/doi_server_chan_ip.py:18`, `:28-31`, `:38-47`, `:53-92`, `:97-107`
- `scripts/rai_proxy_dn.py:16`, `:28-40`, `:43-57`, `:63-81`, `:92-110`
- `scripts/rai_proxy_fr.py:30-58`, `:60-80`
- `scripts/kiem_gian_cach_0311.py:7-11`

### Mở profile theo acc
- `scripts/soi_studio.py:100-112`, `:180-190`, `:204-208`
- `scripts/xoa_video_an.py:99-107`; `scripts/an_video_cu.py:104-133`
- `scripts/nuoi_profile.py:59-83`
- `scripts/nick_moi.py:137-153`
- `scripts/doi_hang_loat.py:74-115`, `:253-258`

### Dữ liệu / cấu hình
- `data/nord_thanh_pho_us.json` (55 thành phố/2.444 server)
- `data/sheet_tt_us/nord_host_city.json` (2.462 mục)
- `data/cau_hinh.json:16,27,28` (config chết)
- `data/server_may_khac.json` — **không tồn tại**
- `tool_profile/dieu_phoi.py` → `data/dieu_phoi/nghi_den.txt`, `cho_*.json`

### Tài liệu / bài học
- `tasks/lessons.md:5` (Nord chặn tài khoản khi mở nhiều), `:40` (2 profile/acc → 407)
- skill `references/07_bai_hoc.md` nhóm F (đừng lọc "407" toàn JSON)
- `tasks/todo.md:29` (profiles_get không có user/pass), `:350` (JP 119/KR 32 server), `:383` (M2 1 acc dùng chung), `:403` (sự cố lộ credential)
- `tai_lieu/cong_ty/00_tong_quan.md:73` (1 acc = 1 trình duyệt)
- `tai_lieu/cum/BAT_DAU_O_DAY.md:8,72` (1 acc Nord = 1 máy)

---

## 12. Kết luận REA

Cơ chế Nord của Tiktok Manager có thể tóm gọn thành 5 câu:

1. **Pool acc** (service credentials) + **1 server riêng / profile** + **https:89**.
2. **Chia đều bằng `id % N`**, trần 250 profile/acc, tạm né acc bị chặn rồi đổi lại sau.
3. **Chọn server theo load ≤ 50, không trùng host**, ưu tiên thành phố ít profile, né lịch đăng.
4. **1 acc = 1 trình duyệt**, toàn máy ≤ 10 trình duyệt, 407 → nghỉ 15 phút.
5. **Xoay server giữ acc**, gọi `proxy_refresh` từng nick cách 5 giây, luôn kiểm IP thật.

Phần "áp dụng cho dự án điện thoại" đã cất: `data/luu_tru/tai_lieu/nord/01_ap_dung_phone_tiktok.md`.
