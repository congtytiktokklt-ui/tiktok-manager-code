# CỤM NHIỀU MÁY — BẮT ĐẦU Ở ĐÂY

Hình dung: **nhiều cửa hàng ngang hàng của cùng một công ty**. Máy nào cũng như nhau: cùng bộ code, cùng nhân viên AI, cùng luật. Mỗi máy nuôi nick của riêng nó. Mỗi sáng các máy **học hỏi nhau**: gộp code, bài học, tri thức (kênh đã duyệt, chủ đề, từ khoá) và lời dặn nhân viên AI qua kho chung trên GitHub. Bạn xem **mọi máy ở một web chung** (link Cloudflare, hoặc `http://<máy bất kỳ>:8686/ca-cum`).

Việc nào cả cụm chỉ cần làm một lần (tìm kênh đêm, nghiên cứu chủ đề, giám đốc tuần, đẩy web chung) thì máy nào cũng có lịch. Tới giờ, **máy đứng đầu đang bật** sẽ làm (thứ tự M1, M2, M3…, đổi được trong `data/cum.json` mục `phan_viec`). Máy đó tắt thì máy sau tự làm thay.

## Cho người dùng (máy mới chưa cần có gì)
1. Cài **Tiktok Manager** trên máy mới, mở app. Thêm **tài khoản Nord RIÊNG** cho máy này. Một tài khoản Nord **không được** dùng ở 2 máy.
2. Ở **máy bất kỳ** đang chạy trong cụm, nhờ Claude chạy `py -X utf8 scripts/dong_goi_cum.py`. Chép thư mục `goi_cum_may_moi` (hoặc file zip) trên Desktop máy đó sang **Desktop** máy mới bằng USB. Giải nén nếu là zip.
3. Bấm đúp **`CAI_DAT.bat`**. Gặp hộp hỏi quyền thì bấm **Yes**. Chờ tới chữ **XONG**.
4. Mở **Claude Desktop** → tab **Code** → chọn thư mục `C:\code\du-an-tool-profile v2` → gõ:
   > Đọc BAT_DAU_O_DAY.md trong goi_cum_may_moi trên Desktop, cho máy này vào cụm.
5. **Các máy KHÁC MẠNG** (khác nhà/khác wifi) → cài **Tailscale** (mạng riêng ảo, miễn phí) trên MỌI máy:
   tải ở https://tailscale.com/download/windows → cài → bấm biểu tượng Tailscale góc phải dưới → **Log in** bằng **CÙNG MỘT** tài khoản (vd cùng Gmail) ở mọi máy.
   Xong mỗi máy có địa chỉ dạng **100.x.y.z** (bấm biểu tượng Tailscale là thấy). Cùng một wifi thì không cần Tailscale.
   Điện thoại cài Tailscale (cùng tài khoản) thì xem web ở bất cứ đâu: `http://<100.x của máy bất kỳ>:8686/ca-cum`. Hoặc mở link web Cloudflare chung.
6. (Không bắt buộc) Muốn máy mới cũng **đẩy được web chung** khi các máy trước tắt: ở máy mới chạy `npx wrangler login` (đăng nhập cùng tài khoản Cloudflare), rồi chép `data/cloudflare.json` từ máy đang đẩy sang.

Nick mua cho máy nào thì bỏ file vào `Downloads\Acc tik tok` **của máy đó**. Không bỏ cùng một file vào 2 máy.

---

## Cho Claude ở máy mới (làm lần lượt, báo người dùng tiếng Việt đơn giản sau mỗi bước)

### 1. Kiểm cài
```powershell
cd "<thư mục goi_cum_may_moi vừa chép sang, vd trên Desktop>"   # Desktop có thể nằm trong OneDrive
powershell -NoProfile -ExecutionPolicy Bypass -File .\cai_dat_may_moi.ps1 -ChiKiem
```
Thiếu gì thì chạy lại không có `-ChiKiem`. `python` không nhận thì dùng `py`. Tiktok Manager chưa mở → nhờ người dùng mở. Không có `mcp-endpoint.json` → bản app cũ, DỪNG.
`C:\code\du-an-tool-profile v2` đã có từ trước mà không phải bộ này → hỏi người dùng, không tự xoá.

### 2. Vào cụm
Hỏi người dùng **mã máy** (M2, M3… không trùng máy khác; xem trang Cả cụm trên web) và **địa chỉ của MỘT máy bất kỳ** đang chạy (cuối file này có danh sách lúc đóng gói).
Khác mạng → dùng địa chỉ **Tailscale 100.x**. Máy này cũng phải đã cài + đăng nhập Tailscale cùng tài khoản; thử mở `http://<100.x>:8686/api/cum` trước. Rồi chạy thử trước, thật sau:
```powershell
cd "C:\code\du-an-tool-profile v2"
py -X utf8 scripts/vao_cum.py --ma M3 --ten "Máy 3" --noi <IP-một-máy>:8686
py -X utf8 scripts/vao_cum.py --ma M3 --ten "Máy 3" --noi <IP-một-máy>:8686 --that
py -X utf8 scripts/cum.py            # phải thấy các máy khác SỐNG + bảng "Việc chung ... máy nào phụ trách"
py -X utf8 scripts/kho_chung.py      # chạy THỬ gộp kho chung (cần git + quyền đẩy GitHub — xem mục 2b)
```
Script này ghi `data/may.json`, `data/cum.json`, `.mcp.json`, tạo **đủ bộ task Windows giống mọi máy** (giờ lệch theo số máy, vd "nick mới" M1 :00, M2 :20, M3 :40; kho chung M1 6:00, M2 6:15, M3 6:30), mở cổng 8686 và **báo danh với mọi máy** trong cụm. Máy nào chưa nghe thì sẽ biết qua lần hợp danh sách sáng hôm sau.
Không mở được cổng (cần admin) → đưa người dùng đúng lệnh `netsh` script in ra, nhờ chạy "Run as administrator".
Cài Tailscale sau khi đã vào cụm: `py -X utf8 scripts/cum.py dia-chi --that` (tự báo địa chỉ mới cho mọi máy).

### 2b. Kho chung (GitHub)
Kho: `congtytiktokklt-ui/tiktok-manager-code`. Máy cần git đẩy được lên kho (đăng nhập GitHub trong Git Credential Manager — người dùng tự đăng nhập khi git hỏi lần đầu). Chạy thử `py -X utf8 scripts/kho_chung.py`, ổn thì `--that`. Lần đầu máy mới chỉ tính phần nó sửa sau thẻ `goc`.

### 3. Màn hỏi đáp phần riêng máy
Đọc skill `tiktok-manager-van-hanh` → `references/00_hoi_dap.md`, nhưng **chỉ hỏi phần riêng máy**. Các lựa chọn chung (xưng hô, 2 bài/ngày, khán giả Mỹ, quyền tự bật lịch…) đã chép trong `data/cau_hinh.json`.
- Tạo 3 folder đúng tên trong `data/cau_hinh.json` (đang nuôi / ĐÃ BÁN / tắt lịch).
- **Tiền tố tên profile phải khác các máy khác** để không nhầm, ví dụ máy M3 dùng `M3US` (sửa `tien_to_ten_profile`).
- Tạo profile đọc (proxy Mỹ, không đăng nhập), ghi ID vào `data/sheet_tt_us/profile_doc.txt`.
- Kiểm tài khoản Nord trong app: `py -X utf8 scripts/doc_may.py`.

### 4. Nhân viên AI (giống mọi máy)
Đọc `tac_vu_ai/tac_vu_ai.json`. Tạo **TẤT CẢ** task trong đó bằng công cụ scheduled-tasks (`create_scheduled_task`): taskId, cronExpression, title, description như file, prompt = nội dung `tac_vu_ai/<taskId>.md`.
- `"may": "ca"`: việc mỗi máy tự làm cho nick của mình (báo cáo sáng/tối, kỹ thuật, hồ sơ, tháng).
- `"may": "mot"`: việc chung — prompt đã có BƯỚC 0 `cum.py phu-trach <viec>`, máy không phụ trách tự dừng. Vẫn phải tạo để khi máy đứng trước tắt thì máy này làm thay.
Ghi lịch đã tạo vào `data/cong_ty/lich_ai.json` để web hiện. Từ đó lời dặn được giữ giống nhau mỗi sáng (`kho_chung.py`); máy nào sửa lời dặn thì máy khác nhận. `data/kho_chung/ai_thieu.txt` có tên task = máy này còn thiếu task đó → tạo thêm.

### 5. Thử 1 vòng nhỏ
`py -X utf8 scripts/cong_ty.py`, rồi mở http://localhost:8686 — thấy tab Tổng quan, dải nút "🏢 Cả cụm | 🖥 M1 | 🖥 M2 …" ở đầu trang, và `http://localhost:8686/ca-cum` hiện mọi máy là được. Ghi mọi việc vào `tasks/todo.md`.

---

## Luật cụm (mọi máy như nhau)
1. **Máy nào cũng được sửa code, skill, lời dặn nhân viên AI.** Mỗi sáng `scripts/kho_chung.py --that` gộp 3 chiều qua GitHub: sửa khác chỗ thì tự gộp; hai máy sửa cùng một chỗ thì DỪNG, ghi `data/kho_chung/xung_dot.txt` → báo người dùng. Bản cũ giữ ở `data/sao_luu_code/kho_chung_*`. Xoá tệp ở một máy không lan sang máy khác (muốn xoá hẳn: xoá trong nhánh `chung`).
2. **Học hỏi nhau:** bài học máy khác ở `tasks/lessons_<mã>.md` (đọc cả, web tab Bài học hiện đủ). Tri thức chung (kênh đã duyệt, đánh giá kênh, link…) gộp mỗi sáng. Tri thức có chủ (chủ đề thử, điểm chủ đề, từ khoá) do máy đang phụ trách nghiên cứu chủ đề ghi, máy khác nhận nguyên bản.
3. **Việc chung chỉ 1 máy làm** (tim_kenh, nghien_cuu_chu_de, phong_nghien_cuu, toi_uu_tieu_de, bao_cao_tuan, day_web): máy đứng đầu đang bật làm, tắt thì máy sau làm. Xem ai đang làm: `py -X utf8 scripts/cum.py`. Muốn giao việc cho máy khác: thêm vào `data/cum.json` `"phan_viec": {"phong_nghien_cuu": "M2"}` (giữ tim_kenh và nghien_cuu_chu_de cùng một máy).
4. **Một tài khoản Nord chỉ ở một máy.** Một file nick chỉ bỏ vào một máy.
5. **Chống trùng kênh**: trước khi gán kênh, máy nào cũng hỏi kênh của các máy khác (`kho_kenh.kenh_trong_app()` tự làm). Máy kia tắt thì dùng danh sách nhớ lần cuối.
6. **Web chung**: máy phụ trách `day_web` (đầu tiên đang bật và đã cài Cloudflare) gom trang của mọi máy, 2 tiếng/lần. Máy tắt → web hiện bản nhớ lần cuối, ghi "số lúc …".
7. Mỗi máy vẫn giữ đủ luật vàng của skill (tối đa 10 profile mở, 407 chờ 15 phút…). Các luật này tính **riêng từng máy**.
8. Thêm máy: máy bất kỳ chạy `py -X utf8 scripts/dong_goi_cum.py` để có gói mới nhất, rồi làm lại từ đầu file này.
