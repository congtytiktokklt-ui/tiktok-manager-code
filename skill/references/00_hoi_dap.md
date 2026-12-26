# 00 — MÀN HỎI ĐÁP (làm TRƯỚC mọi việc khác, 1 lần cho mỗi máy)

Mỗi người vận hành một kiểu: loại acc, proxy, cách đặt tên, khách mua cần gì… Skill này chỉ đưa **khung quy trình + luật an toàn**; cách làm cụ thể phải lấy từ chính người dùng. Chưa có `data/cau_hinh.json` → làm màn hỏi đáp này trước, không chạy việc nào khác (trừ các lệnh CHỈ ĐỌC ở bước 1).

## Cách hỏi
- Người dùng không biết code: hỏi bằng lời thường, mỗi lần **1 nhóm câu (tối đa 3–4 câu)**, có gợi ý đáp án để họ chọn. Có công cụ hỏi lựa chọn (AskUserQuestion) thì dùng.
- Cái gì **đọc được từ máy thì tự đọc, không hỏi** (bước 1).
- Câu trả lời của người dùng **thắng** mọi ví dụ/mặc định trong skill.
- Không đưa ví dụ về cách làm của người khác (tên miền mail, kiểu đặt @, tên folder của ai đó…) như thể đó là chuẩn — chỉ gợi ý chung.

## Bước 1 — Tự đọc máy (chỉ đọc, không hỏi)
```powershell
cd "C:\code\du-an-tool-profile v2"
py -X utf8 scripts/doc_may.py              # folder, số profile, đăng nhập, lịch, proxy, profile chưa đăng nhập
py -X utf8 scripts/tinh_hinh_dang_bai.py   # máy đang đăng bài thế nào
```
Tóm tắt cho người dùng 3–5 dòng: có bao nhiêu profile, bao nhiêu đã đăng nhập TikTok, bao nhiêu đang bật lịch, folder nào, proxy loại gì, máy đăng có đều không.

## Bước 2 — Hỏi (theo nhóm)

**Nhóm A — Làm việc với nhau**
1. Muốn tôi gọi bạn thế nào?
2. Việc nào tôi được tự làm, việc nào phải hỏi trước? (mặc định: mọi việc thay đổi lịch/folder/xoá/đổi kênh/acc đã bán đều hỏi trước)

**Nhóm B — Acc**
1. Acc mua về có dạng thế nào? Nhờ dán **1 dòng mẫu, đã che mật khẩu bằng \*\*\***, để xác định thứ tự cột (user, mật khẩu TikTok, email, mật khẩu email, email khôi phục, cột khác…).
2. Email của acc là loại gì? → Tool tự đăng nhập cần **@hotmail.com** hoặc **@outlook.com**; email loại khác thì phải đăng nhập tay.
3. **Đuôi mail khôi phục riêng**: tool thêm email khôi phục dạng `<tên hotmail><đuôi>@smvmail.com`. Nhờ người dùng tự nghĩ 1 đuôi 3–8 chữ thường/số, dễ nhớ, dùng cố định cho mọi acc (vd tên viết tắt + số). Không gợi ý đuôi cụ thể nào, không dùng lại đuôi của ai khác.
4. Các acc đang có trong app: đã đăng nhập bằng gì, còn giữ file acc gốc không? (cần để khớp acc ↔ profile, phục vụ bán acc về sau)

**Nhóm C — Proxy & profile**
1. Profile dùng proxy gì (NordVPN / proxy riêng / loại khác)? Mấy tài khoản? (đọc được `proxy_type` thì xác nhận lại thay vì hỏi mới)
2. Profile mới tạo đặt tên theo kiểu nào? (tiền tố + số, vd "Profile_12")
3. Folder: liệt kê folder đang có (bước 1), hỏi folder nào là **acc đang nuôi**, folder nào cho **acc đã bán**, **acc tắt lịch**. Chưa có thì đề xuất tạo (tên folder bán phải có chữ "BÁN", folder tắt lịch phải có chữ "tắt lịch" — script nhận theo chữ này).
4. **Profile đọc** (để quét follower): chọn 1 profile KHÔNG gắn acc TikTok. Liệt kê vài profile chưa đăng nhập để họ chọn, hoặc nhờ họ tạo 1 profile mới proxy Mỹ trong app rồi cho số.

**Nhóm D — Nội dung & lịch**
1. Khán giả nhắm nước nào? (để chọn giờ đăng theo giờ nước đó và ngôn ngữ kênh nguồn)
2. Mấy bài/ngày/profile? (gợi ý 2; nhiều hơn dễ bị bóp/chặn, kho kênh nguồn hết nhanh)
3. Ngách/chủ đề muốn làm? Có sẵn danh sách kênh YouTube nguồn chưa?

**Nhóm E — Bán acc** (bỏ qua nếu không bán)
1. Khách cần những thông tin gì, theo thứ tự nào? (chọn trong: @username, mật khẩu TikTok, email, mật khẩu email, email khôi phục)
2. Dòng tiêu đề viết tiếng gì / thế nào?
3. Gửi khách qua đâu? (Telegram → luôn bọc trong khối code hoặc gửi file, vì Telegram nuốt cặp dấu `*`)

**Nhóm F — Hằng ngày**
1. Mấy giờ quét follower mỗi ngày? Muốn máy tự chạy giờ đó (Task Scheduler) hay gõ lệnh?
2. Soi thấy video bị gõ (Content under review) thì: hỏi trước mỗi lần, hay cho tự xoá?

## Bước 3 — Ghi lại
1. Đọc lại toàn bộ câu trả lời cho người dùng xác nhận.
2. Ghi `data/cau_hinh.json` (khoá script dùng; giữ đúng tên khoá):
   ```json
   {
     "folder_chinh": "<tên folder acc đang nuôi>",
     "folder_da_ban": "<tên folder bán, có chữ BÁN>",
     "folder_tat_lich": "<tên folder tắt lịch, có chữ 'tắt lịch'>",
     "tien_to_ten_profile": "<tiền tố tên profile>",
     "duoi_mail_khoi_phuc": "<đuôi riêng người dùng chọn>",
     "so_bai_ngay": 2,
     "truong_ban": ["username", "mat_khau_tiktok", "email", "mat_khau_email"],
     "tieu_de_ban": "@Username|TikTok Password|Email|Email Password",
     "nuoc_khan_gia": "US",
     "loai_proxy": "nord",
     "tu_xoa_video_bi_go": false,
     "gio_quet": "07:00",
     "duoi_at_thay_the": ["_1", "_2"],
     "xung_ho": "bạn"
   }
   ```
   `gio_quet` chỉ để ghi nhớ; giờ chạy thật nằm ở `scripts/tac_vu_cum.json`. `truong_ban` chỉ nhận: `username`, `mat_khau_tiktok`, `email`, `mat_khau_email`, `email_khoi_phuc`; số cột `tieu_de_ban` phải bằng số trường.
3. Ghi số profile đọc vào `data/sheet_tt_us/profile_doc.txt`.
4. Tạo folder còn thiếu (hỏi trước), qua `folders_create`.
5. Ghi mục `## Hồ sơ máy (hỏi đáp <ngày>)` vào đầu `tasks/todo.md`: tóm tắt mọi câu trả lời (KHÔNG ghi mật khẩu).
6. Sang `00_cai_dat.md` mục D (thử 1 vòng nhỏ).

Người dùng đổi ý sau này → sửa `data/cau_hinh.json` + mục Hồ sơ máy, ghi lý do vào `tasks/lessons.md`.
