# CỤM NHIỀU MÁY — BẮT ĐẦU Ở ĐÂY

Hình dung: **một chuỗi cửa hàng**. Máy chính là **trụ sở**: giữ code gốc, tìm và duyệt kênh YouTube, nghiên cứu chủ đề, có giám đốc đánh giá tuần. Mỗi máy phụ là **một chi nhánh**: nuôi nick của riêng nó, sáng nào cũng lấy code và kiến thức mới từ trụ sở. Bạn xem cả chuỗi ở web máy chính, tab **🖥 Cụm máy**.

## Cho người dùng (máy mới chưa cần có gì)
1. Cài **Tiktok Manager** trên máy mới, mở app. Thêm **tài khoản Nord RIÊNG** cho máy này. Một tài khoản Nord **không được** dùng ở 2 máy.
2. Chép thư mục `goi_cum_may_moi` (hoặc file zip) từ máy chính sang **Desktop** máy mới bằng USB. Giải nén nếu là zip.
3. Bấm đúp **`CAI_DAT.bat`**. Gặp hộp hỏi quyền thì bấm **Yes**. Chờ tới chữ **XONG**.
4. Mở **Claude Desktop** → tab **Code** → chọn thư mục `C:\code\du-an-tool-profile v2` → gõ:
   > Đọc BAT_DAU_O_DAY.md trong goi_cum_may_moi trên Desktop, cho máy này vào cụm.
5. **Hai máy KHÁC MẠNG** (khác nhà/khác wifi) → cài **Tailscale** (mạng riêng ảo, miễn phí) trên CẢ HAI máy:
   tải ở https://tailscale.com/download/windows → cài → bấm biểu tượng Tailscale góc phải dưới → **Log in** bằng **CÙNG MỘT** tài khoản (vd cùng Gmail) ở mọi máy.
   Xong mỗi máy có địa chỉ dạng **100.x.y.z** (bấm biểu tượng Tailscale là thấy). Dùng địa chỉ 100.x của máy chính thay cho 192.168…
   Cùng một wifi thì không cần Tailscale. Máy chính phải luôn bật (máy phụ lấy code từ đó lúc 6:00).
   Điện thoại cài Tailscale (cùng tài khoản) thì xem web ở bất cứ đâu: http://<100.x máy chính>:8686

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
Hỏi người dùng **mã máy** (M2, M3… không trùng máy khác; xem tab Cụm máy trên web máy chính) và **IP máy chính**.
Khác mạng → IP máy chính là địa chỉ **Tailscale 100.x** (máy chính chạy `py -X utf8 scripts/cum.py dia-chi` sẽ in ra). Máy này cũng phải đã cài + đăng nhập Tailscale cùng tài khoản; thử `tailscale ping <100.x máy chính>` hoặc mở http://<100.x>:8686/api/cum trước. Rồi chạy thử trước, thật sau:
```powershell
cd "C:\code\du-an-tool-profile v2"
py -X utf8 scripts/vao_cum.py --ma M2 --ten "Máy 2" --chinh <IP-máy-chính>:8686
py -X utf8 scripts/vao_cum.py --ma M2 --ten "Máy 2" --chinh <IP-máy-chính>:8686 --that
py -X utf8 scripts/cum.py            # phải thấy máy chính SỐNG
py -X utf8 scripts/cum.py dong-bo    # phải in "0 tệp khác" hoặc vài tệp
```
Script này ghi `data/may.json`, `data/cum.json`, `.mcp.json`, tạo các task Windows (máy phụ: thêm "đồng bộ cụm 6h00", bỏ "tìm kênh đêm", buổi sáng lệch 7:10, nick mới lệch :30), mở cổng 8686 và báo danh với máy chính.
Không mở được cổng (cần admin) → đưa người dùng đúng lệnh `netsh` script in ra, nhờ chạy "Run as administrator".
Script tự lấy IP Tailscale 100.x của máy này nếu có (dòng "IP trong cụm … (Tailscale)"). Nếu nó báo "mạng nhà" mà 2 máy khác mạng → Tailscale chưa đăng nhập, sửa rồi chạy lại. Cài Tailscale sau khi đã vào cụm: `py -X utf8 scripts/cum.py dia-chi --that`.

### 3. Màn hỏi đáp phần riêng máy
Đọc skill `tiktok-manager-van-hanh` → `references/00_hoi_dap.md`, nhưng **chỉ hỏi phần riêng máy**. Các lựa chọn chung (xưng hô, 2 bài/ngày, khán giả Mỹ, quyền tự bật lịch…) đã chép từ máy chính trong `data/cau_hinh.json`.
- Tạo 3 folder đúng tên trong `data/cau_hinh.json` (đang nuôi / ĐÃ BÁN / tắt lịch).
- **Tiền tố tên profile phải khác máy chính** để không nhầm, ví dụ máy M2 dùng `M2US` (sửa `tien_to_ten_profile`).
- Tạo profile đọc (proxy Mỹ, không đăng nhập), ghi ID vào `data/sheet_tt_us/profile_doc.txt`.
- Kiểm tài khoản Nord trong app: `py -X utf8 scripts/doc_may.py`.

### 4. Nhân viên AI
Đọc `tac_vu_ai/tac_vu_ai.json`. Máy phụ chỉ tạo các task có `"may": "ca"`, bằng công cụ scheduled-tasks: taskId như file, cron như file, prompt = nội dung `tac_vu_ai/<taskId>.md`. Thêm câu đầu prompt: "Đây là MÁY PHỤ <mã> trong cụm: không sửa code, không tìm/duyệt kênh hàng loạt; việc của cả cụm do máy chính làm."
Ghi lịch đã tạo vào `data/cong_ty/lich_ai.json` để web hiện.

### 5. Thử 1 vòng nhỏ
`py -X utf8 scripts/cong_ty.py`, rồi mở http://localhost:8686, thấy tab Tổng quan + Cụm máy là được. Ghi mọi việc vào `tasks/todo.md`.

---

## Luật cụm (mọi máy)
1. **Sửa code CHỈ ở máy chính.** Máy phụ bị ghi đè lúc 6:00. Bản cũ được giữ ở `data/sao_luu_code/`. Máy phụ phát hiện lỗi code → ghi vào `tasks/todo.md` + báo người dùng, để máy chính sửa.
2. **Một tài khoản Nord chỉ ở một máy.** Một file nick chỉ bỏ vào một máy.
3. **Chống trùng kênh**: trước khi gán kênh, máy nào cũng hỏi kênh của các máy khác (`kho_kenh.kenh_trong_app()` tự làm). Máy kia tắt thì dùng danh sách nhớ lần cuối.
4. Tìm kênh đêm, nghiên cứu chủ đề, giám đốc tuần: **chỉ máy chính** chạy. Máy phụ nhận kết quả qua đồng bộ (danh sách kênh đã chấm, đã duyệt, trọng số chủ đề).
5. Mỗi máy vẫn giữ đủ luật vàng của skill (tối đa 10 profile mở, 407 chờ 15 phút…). Các luật này tính **riêng từng máy**.
6. Thêm máy: chạy `py -X utf8 scripts/dong_goi_cum.py` ở máy chính để có gói mới nhất, rồi làm lại từ đầu file này.
