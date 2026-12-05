# 03 — Việc hằng ngày

| Giờ gợi ý (VN) | Việc | Ai làm | Lâu |
|---|---|---|---|
| Sáng | **A. Tình hình đăng bài** (đêm qua đăng có bình thường không, so với mọi hôm) | Claude chạy, người dùng đọc tóm tắt | 2 phút |
| Sáng | **B. Sửa lỗi** theo bảng `05_su_co.md` (việc nhạy cảm thì hỏi) | Claude | 30–90 phút |
| Chiều | **C. QUÉT HẰNG NGÀY**: follower + đếm video hụt | Máy tự chạy | ~45 phút / 1.000 nick |
| Sau C | **D. Soi Studio nick hụt** → (khi được lệnh) xoá video bị gõ | Claude | 10–40 phút |
| Tối | **E. Ghi sổ** | Claude | 5 phút |
| Chủ nhật | Soi Studio TOÀN BỘ nick (bước C chỉ bắt ~80%) | Claude, chạy qua đêm | ~65 nick/giờ |

Trước mọi lượt mở profile hàng loạt: kiểm không còn lượt nào khác đang chạy
(`Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Select ProcessId, CreationDate, CommandLine`) và ghi vào `tasks/todo.md` mình đang chạy gì.

---

## A. Tình hình đăng bài (chỉ đọc, không mở profile)
```powershell
python -X utf8 scripts/tinh_hinh_dang_bai.py            # so 24 giờ qua với TB 7 ngày trước
python -X utf8 scripts/tinh_hinh_dang_bai.py --ngay 14
```
Ra `data/tinh_hinh_dang_bai_<ddmm_HHMM>.md`, gồm 5 phần. Cách đọc:

| Phần | Bình thường | Bất thường thì |
|---|---|---|
| 1. Từng ngày | % lỗi ≤ 5% | Ngày nào vọt lên → so nhóm lỗi |
| 2. 24 giờ qua vs TB | Bài OK không giảm quá 15% | Có dòng ⚠ → báo người dùng đầu tiên |
| 3. Nhóm lỗi | Lẻ tẻ | "Lỗi tải video" hàng trăm → proxy/cookie YouTube (`05_su_co.md` dòng 8–9). "Proxy Nord chặn" dồn 1 acc → acc Nord đó (dòng 4–5). "Hết phiên" → đăng nhập lại (file 01). "Bị cấm đăng"/"khoá" → tắt lịch, báo |
| 4. Khoảng lặng > 45 phút | Không có | Mất điện / app tắt / lịch kẹt (thường do bấm backup tay) → `05_su_co.md` dòng 1–2 |
| 5. Profile cần xem | Ít, ca đã biết | 48 giờ không có bài OK, ≥ 2 lượt cuối liền lỗi, hết video / còn < 9 video → xử lý từng nhóm |

Báo người dùng 5–8 dòng: kết luận 1 câu → số bài OK/lỗi so với mọi hôm → lỗi chính → profile cần làm gì → câu hỏi cần họ quyết.

---

## C. QUÉT HẰNG NGÀY — follower + video hụt (không mở nick thật nào)

**Nguyên lý**: đọc trang TikTok CÔNG KHAI của từng @ bằng Chrome của "profile đọc" (profile không gắn acc, số ghi trong `data/sheet_tt_us/profile_doc.txt` — thiết lập ở `00_cai_dat.md` mục C). Lấy follower, tim, số video công khai.
**Video hụt** = số lần app đăng THÀNH CÔNG (sổ đăng của app, tới 30 phút trước lúc quét) − số video đang công khai − số video đã tự xoá (`data/xoa_tay.json`). Hụt > 0 = có video bị TikTok ẩn/gõ. Hụt TĂNG so với lần trước = video MỚI bị ẩn.

### Một lệnh (khuyên dùng)
```powershell
python -X utf8 -u scripts/quet_hang_ngay.py > data/sheet_tt_us/log_quet_<DDMM>.txt 2>&1    # chạy nền
```
Lệnh này làm: lập danh sách (tự loại acc đã bán) → mở profile đọc → đọc từng nick (~2,7 giây/nick) → **luôn đóng profile đọc** → đếm hụt so với file quét lần trước → báo cáo tình hình đăng bài.
- Báo "CHƯA ĐỦ" (TikTok chặn tạm, 3 lỗi liền) → **đợi 15 phút** rồi chạy lại đúng lệnh (tự đọc tiếp nick còn thiếu). KHÔNG tăng tốc, KHÔNG chạy 2 bản cùng lúc.
- Đã quét xong, chỉ muốn tính lại: `quet_hang_ngay.py --bo-quet`.
- Từng bước tay (khi cần gỡ lỗi): `lap_ds_quet_follower.py <ds.json>` → `doc_bio.py --mo` → `doc_bio.py <ds.json> <quet.jsonl>` → `doc_bio.py --dong` (LUÔN đóng) → `soi_video_an.py <quet mới> <quet trước>`.

### Kết quả
- `data/sheet_tt_us/quet_DDMM.jsonl`: mỗi dòng pid, uid_db, fl (follower), tim, vid (video công khai), nick, sig (bio), code.
- `data/sheet_tt_us/video_an_quet_DDMM.tsv`: bảng nick hụt.
- `data/vi_pham_studio/ds_hut_quet_DDMM.txt`: pid nick hụt ĐANG BẬT LỊCH → đầu vào bước D.

### Đọc kết quả — lỗi hay gặp khi báo cáo
- **So tăng trưởng trên CÙNG tập nick** với lần trước (nick vừa bán có ở lần trước mà không có lần này → so tổng thô sẽ sai).
- Nhóm theo mức follower: 0, 1–9, 10–99, 100–499, 500–999, ≥ 1.000. Nick vừa vượt 1.000 → ghi sổ (ứng viên bán). "Vừa vượt" chỉ khi lần quét NGAY TRƯỚC chưa vượt.
- Nick ra follower hàng triệu = @ trong DB của app bị sai (trùng người nổi tiếng) → LOẠI khỏi tổng, báo người dùng.
- `fl` trống, `code 10221` = TikTok không trả trang. Có thể bị ban, nhưng cũng có thể @ trong app là @ CŨ (nick đã đổi @). **Không kết luận "bị ban"**; nick mới ra 10221 → báo kèm @ trong DB để kiểm.
- **ĐỎ** = hụt tăng → có video MỚI bị ẩn → soi ở bước D, ưu tiên nick nhiều follower. **VÀNG** = hụt ≥ 1 không tăng → theo dõi. Cột `lịch` TẮT → chỉ ghi để biết.
- Nick có video đăng ngoài app (đăng tay bằng điện thoại) có hụt âm, che video bị gõ → bước C chỉ bắt ~80%, nên chủ nhật soi toàn bộ.
- Không đoán nguyên nhân tăng/giảm 1–2 follower.

---

## D. Soi Studio nick hụt (mở từng nick, CHỈ ĐỌC) → xoá khi được lệnh

**Nguyên lý**: mở Chrome của chính nick → `tiktok.com/tiktokstudio/content` → script đọc API danh sách bài của Studio → đóng. Mã:
- `visibility` 1 = Everyone, 2 = Only me.
- `status` **102 = bình thường**; **141 = BỊ GÕ** ("Content under review", TikTok tự chuyển Only me — thường là video viral nhất, nội dung có bản quyền); **140 = Only me do người dùng tự đặt → KHÔNG phải vi phạm, KHÔNG xoá**. Mã khác: báo lại, không đoán.

```powershell
# Soi các nick hụt (chạy nền; tự né ±20 phút giờ đăng, lỗi proxy tự chờ 15 phút, soi bù nick bị hoãn)
python -X utf8 -u scripts/soi_studio_ca_lo.py data/vi_pham_studio/ds_hut_quet_<DDMM>.txt > data/vi_pham_studio/soi_<DDMM>.log 2>&1
# Vài nick lẻ:
python -X utf8 scripts/soi_studio.py 100,980,93
```
- Ghi lại **mốc giờ bắt đầu soi** (vd `2026-11-24T15:00`) — cần cho lệnh xoá.
- Kết quả: `data/vi_pham_studio/studio_<yyyy-mm-dd>.jsonl` (qua nửa đêm sang tệp ngày mới). Mỗi dòng 1 nick: tong, bai, an (bài bất thường).
- `"status_msg": "...temporarily suspended"` → nick BỊ TẠM KHOÁ: báo NGAY, đề xuất tắt lịch; không tự tắt, không thử đăng nhập lại.
- `api_tra_ve_la` → chưa đọc được, thử lại sau. Nick không đọc được = **CHƯA KIỂM**, không phải "sạch".
- KHÔNG soi nick người dùng đang mở tay (script sẽ chuyển trang ngay trên tab đó).

### Xoá video bị gõ — CHỈ khi người dùng ra lệnh rõ "xoá"
```powershell
python -X utf8 scripts/xoa_sau_soi.py data/vi_pham_studio/studio_<ngày>.jsonl [tệp ngày kế] --tu <mốc bắt đầu soi>
```
- Chỉ xoá **vis=2 + status=141**. Script có chốt an toàn: đối chiếu mã video, lọc "Only me" trong Studio, chỉ bấm khi mọi dòng đang hiện là Only me và đúng số cần xoá, kiểm API sau mỗi lần xoá, tự ghi `data/xoa_tay.json` (để lần quét sau không tính là hụt).
- Script báo "DỪNG …" ở nick nào → để nguyên, BÁO người dùng. **TUYỆT ĐỐI không tự bấm tay trong giao diện Studio để lách.**
- Nick bị hoãn vì sát giờ đăng: chạy lại lệnh xoá sau 20–40 phút.
- Người dùng muốn "soi xong tự xoá luôn": `soi_studio_ca_lo.py <ds> --xoa-moi 60` (mỗi 60 phút dừng soi, xoá video 141 vừa tìm được, rồi soi tiếp) — chỉ dùng khi họ đã cho phép.
- 1 nick bị gõ nhiều video cùng chủ đề → đề xuất đổi kênh nguồn (file 02), để người dùng quyết.

### Soi TOÀN BỘ (chủ nhật, qua đêm)
```powershell
python -X utf8 scripts/lap_ds_soi_vi_pham.py data/vi_pham_studio/ds_soi_<DDMM>.txt --quet data/sheet_tt_us/quet_<DDMM>.jsonl [--fl 400]
python -X utf8 -u scripts/quet_vi_pham_nhanh.py data/vi_pham_studio/ds_soi_<DDMM>.txt --moc <mốc giờ> --truoc data/sheet_tt_us/quet_<lần trước>.jsonl [--xoa-truoc] [--xoa-moi 60]
```
Tự loại acc đã bán, acc tắt lịch, profile chưa đăng nhập, @ gắn nhầm người nổi tiếng; nick hụt lên đầu. `--xoa-*` chỉ khi được lệnh xoá. Trong lúc chạy KHÔNG chạy việc mở profile nào khác.

---

## Báo cáo hằng ngày (mẫu)
1. **Đăng bài**: 24 giờ qua X bài OK (mọi hôm ~Y), lỗi Z% (mọi hôm W%); lỗi chính; khoảng lặng nếu có.
2. **Follower**: đọc được N/M nick, tổng F (+T so với lần trước trên cùng tập nick); nhóm theo mức; nick mới vượt 1.000; nick không đọc được (10221) kèm @.
3. **Video hụt**: chép nguyên dòng `TỔNG: ...` của script; bảng ĐỎ trước, VÀNG sau: pid | @ | follower | đã đăng | công khai | hụt | hụt trước | tăng | lịch.
4. **Soi Studio** (nếu đã làm): số nick soi / chưa kiểm (lý do) / bị khoá; bảng video bị gõ: nick (pid + @ + follower), ngày đăng, view, tiêu đề ngắn, link `https://www.tiktok.com/@<uid>/video/<id>`; video Only me loại khác (status ≠ 141) ghi riêng.
5. **Đã xoá** (nếu có): nick nào mấy video, số bài trước → sau; nick script DỪNG và lý do.
6. **Cần bạn quyết**: …

## E. Ghi sổ (tối)
Thêm vào cuối `tasks/todo.md` mục `## dd/mm — Vận hành ngày`: tình hình đăng bài, tổng follower, ĐỎ/VÀNG, đã soi/xoá gì, việc để lại cho mai. Có bài học mới → `tasks/lessons.md`.

## ĐÃ CÀI (29/11): CẢ NGÀY TỰ ĐỘNG — người dùng chốt: tự bật lịch nick mới, ~~tự xoá video 141~~ (03/12: GIỮ "Only me", KHÔNG xoá — cau_hinh tu_xoa_video_bi_go=false), tên/@/bio gửi duyệt, chủ đề theo hiệu quả
**Lịch chuẩn + sơ đồ phòng ban: NGUỒN DUY NHẤT là `tai_lieu/cong_ty/00_tong_quan.md` mục 2–3** (sắp lại 04/12: mỗi việc chỉ 1 phòng). Tóm tắt:
| Giờ | Ai | Việc |
|---|---|---|
| 03:30 mỗi ngày | Windows | `sao_luu_tuan.py` (tên task vẫn "sao luu CN 3h30"): zip → `%USERPROFILE%\SaoLuu_TiktokManager`, giữ 14 bản |
| 06:15 | Windows | `lam_moi_app.py --that` |
| mỗi giờ | Windows | `canh_app.py --that` (app tắt → mở lại; treo → `data/canh_app/canh_bao_<ddmm>.md`), `cong_ty.py` thư ký (:50) |
| 07:00 | Windows | `buoi_sang.py --that`: quét → đo view → `nick_chet.py` → soi nick hụt (KHÔNG xoá, 141 giữ Only me) → sửa hàng chờ → tạo/nuôi kho 50 profile |
| 07:40 | Claude | `bao-cao-buoi-sang` — TRƯỞNG CA SÁNG: tin nhắn bắt buộc duy nhất (đèn + 5 chỉ số) |
| 14:00 | Claude | `phong-ky-thuat` — PHÒNG KỸ THUẬT: `ky_thuat.py` (xu hướng lỗi/Trùng/bóp/0 view/141 so 7 ngày), nguyên nhân, sổ `data/ky_thuat/viec_mo.json` (chỉ nhắn khi đỏ) |
| 15:30 | Claude | `phong-nghien-cuu` — PHÒNG NGHIÊN CỨU: 1 câu hỏi/ngày từ `data/nghien_cuu/cau_hoi.json`, tìm web + số liệu, đề xuất thí nghiệm |
| 08–22h mỗi giờ | Windows | `nick_moi.py --that`: acc mới → profile → đăng nhập → gắn kênh đã duyệt + bật lịch |
| 08:10, 13:10 | Windows | `dieu_tiet_bai.py --that` |
| 08:20 | Windows | `soi_0view.py --that`: nick 0-view jail (video sau ngày gắn kênh, ≥48h, ≥80% <5 view) → tạm dừng lịch 3 ngày rồi tự bật lại, trần 20 nick/lượt |
| 18:30 | Windows | `kho_kenh.py tim --muc 150` |
| 20:00 | Claude | `nghien-cuu-chu-de` — PHÒNG NỘI DUNG: trọng số chủ đề, chủ đề thử 6–8, duyệt kênh, từ khoá, lọc ngách (không nhắn chat) |
| 21:30 | Claude | `danh-gia-cuoi-ngay` — TRƯỞNG CA TỐI: sự cố, tự đổi tên/@/bio, chốt ngày (nhắn chỉ khi vàng/đỏ) |
| CN 00:30 / 04:30 | Windows | `soi_toan_bo.py --that` / `don_rac.py --that` |
| CN 19:00 | Claude | `bao-cao-tuan` — GIÁM ĐỐC ĐIỀU HÀNH: KPI tuần, thí nghiệm, ≤3 đề xuất, giữ sổ |
| ngày 1, 10:00 | Claude | `bao-cao-thang`: tổng kết + bảo trì + điều khoản TikTok (gộp 04/12) + chuyển nhật ký tháng cũ sang `tasks/luu_tru/` |
Việc chờ người dùng quyết: `data/cho_duyet.json` (nhắc 1 lần khi quá 3 ngày). Trạng thái: `data/buoi_sang/`, `data/nick_moi/` (trang_thai.json), `data/gan_kenh/`, `data/danh_gia_ngay/`. Kênh chỉ gắn khi có trong `data/kho_kenh_duyet.json` (ok).

## ĐÃ CÀI (29/11): buổi sáng tự động
- 07:00 Windows task `TiktokManager - buoi sang 7h` → `scripts/buoi_sang.py --that`: quét hằng ngày → đếm kho profile trống → tạo cho đủ 50 → nuôi → `data/buoi_sang/bao_cao_<ddmm>.md` (log `data/buoi_sang/log.txt`). Trần 250 profile/acc Nord (tao_lo_3acc.py tự né acc đầy, tất cả đầy thì dừng). Chạy thử: `py -X utf8 scripts/buoi_sang.py` (chỉ đếm, in kế hoạch).
- 07:40 Claude scheduled task `bao-cao-buoi-sang`: đọc báo cáo, báo người dùng, NHẮC MUA N nick, cảnh báo acc Nord sắp đầy.
- Người dùng gõ "QUÉT HẰNG NGÀY" trong ngày mà sáng đã quét → `quet_hang_ngay.py --bo-quet` hoặc đọc báo cáo sáng, không quét lại vô ích.
- Profile không muốn đưa vào kho (hỏng, giữ riêng): thêm id vào `data/buoi_sang/loai_tru.json` (mảng số).

## Chạy tự động mỗi ngày (cách cũ, tham khảo)
Tạo task Windows chạy quét lúc 13:30 mỗi ngày (máy phải bật, app phải mở); hôm sau Claude chỉ đọc kết quả + làm bước D:
```powershell
$py = (Get-Command python).Source
$a = New-ScheduledTaskAction -Execute $py -Argument '-X utf8 -u scripts\quet_hang_ngay.py' -WorkingDirectory 'C:\code\du-an-tool-profile v2'
Register-ScheduledTask -TaskName 'TiktokManager - quet hang ngay' -Action $a -Trigger (New-ScheduledTaskTrigger -Daily -At 13:30)
```
