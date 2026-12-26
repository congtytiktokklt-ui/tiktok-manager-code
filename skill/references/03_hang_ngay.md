# 03 — Việc hằng ngày (máy tự chạy — Claude chỉ kiểm đủ/đúng và chạy bù)

Giờ chạy: `tai_lieu/cong_ty/00_tong_quan.md` mục 3 (nguồn duy nhất). Buổi sáng, task "buoi sang 7h" (`buoi_sang.py --that`, log `data/buoi_sang/log.txt`) chạy NỐI TIẾP: quét follower + video hụt (`quet_hang_ngay.py`) → đo lượt xem + cờ bóp (`do_luot_xem.py`) → các bước sau (nick chết, soi Studio nick hụt — KHÔNG xoá…). Một bước chết giữa chừng thì các bước sau không chạy → mỗi sáng kiểm đầu ra (mục 1). Số liệu lên web/tóm tắt qua `cong_ty.py` (mỗi giờ :50).

## 1. Kiểm đầu ra có ĐỦ không (chỉ đọc)
| Bước | Đầu ra | Đủ khi |
|---|---|---|
| Quét follower | `data/sheet_tt_us/quet_DDMM.jsonl` | số dòng = `ds_quet_DDMM.json`; `code` ≠ 0 chỉ lẻ tẻ |
| Video hụt | `data/sheet_tt_us/video_an_quet_DDMM.tsv`, `data/vi_pham_studio/ds_hut_quet_DDMM.txt` | có tệp của hôm nay |
| Lượt xem | `data/luot_xem/DDMM.jsonl` + `diem_DDMM.json` | số nick = số trong log "Đo lượt xem N nick"; có `diem_` = đã chấm xong |
| Cả chuỗi | `data/buoi_sang/log.txt` | mỗi bước có dòng `>>>`, chạy tới bước cuối |

Log dừng ngang (không có dòng lỗi, tiến trình không còn) = bị ngắt → chạy bù (mục 3). Máy kia: `py -X utf8 scripts/may_kia.py M1 "Get-Content data\buoi_sang\log.txt -Tail 5 -Encoding UTF8"`.

## 2. Kiểm số có ĐÚNG không (chỉ đọc)
- Follower đọc từ trang TikTok CÔNG KHAI bằng Chrome của "profile đọc" (số trong `data/sheet_tt_us/profile_doc.txt`, không gắn acc) = đúng số người ngoài nhìn thấy, chốt lúc quét; trong ngày số thật cao hơn.
- Cách kiểm nhanh (20/12): so `vid` (video công khai) với số bài `success` trong `post_history` tới lúc quét (`luc`). Khớp đúng ≥ 80% nick = quét đúng nick, số mới. Ít hơn = video bị ẩn; nhiều hơn = bài đăng ngoài lịch / sổ app thiếu.
- `uid` ≠ `uid_db` → @ trong app cũ. `code 10221` = TikTok không trả trang: có thể bị ban HOẶC @ đã đổi → kiểm `check_user`, không kết luận "bị ban".
- Lượt xem (`check_post`, API app): nick toàn 0 view / 0 like dù trước đó có view → script tự ghi "ĐỌC LỖI", chạy lại sẽ đo lại.
- So tăng trưởng trên CÙNG tập nick. Nick ra follower hàng triệu = @ trùng người nổi tiếng → loại khỏi tổng. Không đoán nguyên nhân tăng/giảm 1–2 follower.

## 3. Chạy bù khi một bước hỏng
```powershell
py -X utf8 -u scripts/quet_hang_ngay.py >> data/sheet_tt_us/log_quet_<DDMM>.txt 2>&1   # quét follower + hụt (tự đọc tiếp nick còn thiếu)
py -X utf8 scripts/quet_hang_ngay.py --bo-quet     # đã quét xong, chỉ tính lại hụt + tình hình đăng bài
py -X utf8 -u scripts/do_luot_xem.py               # đo lượt xem (tự đọc tiếp nick chưa đo), xong tự chấm diem_DDMM.json
py -X utf8 scripts/do_luot_xem.py --tinh           # chỉ chấm lại điểm từ file đã đo
```
- "CHƯA ĐỦ" (TikTok chặn tạm profile đọc, 3 lỗi liền) / "DỪNG: lỗi proxy" → đợi 15 phút rồi chạy lại đúng lệnh. KHÔNG chạy 2 bản cùng lúc.
- Gỡ lỗi quét từng bước: `lap_ds_quet_follower.py <ds.json>` → `doc_bio.py --mo` → `doc_bio.py <ds.json> <quet.jsonl>` → `doc_bio.py --dong` (LUÔN đóng) → `soi_video_an.py <quet mới> <quet trước>`.
- Trước lượt mở profile hàng loạt: kiểm không còn lượt khác đang chạy (`Get-CimInstance Win32_Process -Filter "Name like 'python%'"`).

## 4. Video hụt + soi Studio
**Hụt** = số bài app đăng THÀNH CÔNG (tới 30 phút trước lúc quét) − số video công khai − số đã tự xoá (`data/xoa_tay.json`). Hụt TĂNG = video MỚI bị ẩn (ĐỎ) → máy tự soi Studio nick đó; hụt ≥ 1 không tăng = VÀNG, theo dõi. Bài đăng ngoài app che mất hụt → chủ nhật máy soi toàn bộ (`soi_toan_bo.py`).

Soi Studio = mở Chrome của chính nick, CHỈ ĐỌC. `visibility` 2 = Only me; `status` 102 bình thường, **141 = BỊ GÕ** ("Content under review"), 140 = tự đặt Only me (không phải vi phạm); mã khác: báo lại, không đoán.
```powershell
py -X utf8 -u scripts/soi_studio_ca_lo.py data/vi_pham_studio/ds_hut_quet_<DDMM>.txt > data/vi_pham_studio/soi_<DDMM>.log 2>&1
py -X utf8 scripts/soi_studio.py 100,980,93        # vài nick lẻ
```
- Kết quả `data/vi_pham_studio/studio_<yyyy-mm-dd>.jsonl`. `temporarily suspended` = nick bị khoá → đưa vào `cho_duyet` (đề xuất tắt lịch); không tự tắt, không đăng nhập lại để lách.
- Nick không đọc được = CHƯA KIỂM. Không soi nick người dùng đang mở tay.
- **Video 141 GIỮ "Only me", KHÔNG xoá** (`tu_xoa_video_bi_go=false`, người dùng chốt 03/12). Chỉ xoá khi người dùng ra lệnh rõ "xoá": `py -X utf8 scripts/xoa_sau_soi.py data/vi_pham_studio/studio_<ngày>.jsonl --tu <mốc bắt đầu soi>` (chỉ vis=2 + status=141, có chốt an toàn, tự ghi `xoa_tay.json`). Script báo "DỪNG …" → để nguyên, báo người dùng; TUYỆT ĐỐI không bấm tay trong Studio để lách.
- 1 nick bị gõ nhiều video cùng chủ đề → đề xuất đổi kênh (file 02) qua `cho_duyet`.

## 5. Nick 0 fl — tối ưu, đổi chủ đề, quá mức mới đề xuất bỏ (luật 23/12)
- Nick 0 fl (chưa có follower) KHÔNG cắt ngay: đủ điều kiện chết view (≥7 ngày từ gán kênh, ≥6 video ≥24h, view TV < 300 hoặc ≥14 ngày chưa clip ≥1k, không đang tăng) → `doi_kenh_tu_dong.py` (task 10:40 + 14:40) tự đổi **chủ đề khác** (`doi_kenh_1nick.py --khac-chu-de --tranh-chu-de`, không lặp chủ đề đã thử, ưu tiên ngạch mạnh, xếp trước). A/B đổi kênh / giữ kênh (id lẻ / chẵn) so ngày 28/12 (`AB_DEN` trong script); nick 0 fl không giữ làm đối chứng.
- Quá mức → đề xuất bỏ (KHÔNG tự tắt): tuổi nick ≥14 ngày + đã đổi kênh ≥1 lần + ≥7 ngày từ lần đổi cuối mà vẫn 0 fl, hoặc tuổi ≥21 ngày → `cho_duyet` mã `bo_nick_0fl` (web "Cần bạn quyết"). Người dùng duyệt bỏ → `py -X utf8 scripts/tat_lich_ds.py <ids> "người dùng bỏ nick 0 fl" --ngung --that` (không xoá, không chuyển folder).
- Xem nhanh: `py -X utf8 scripts/nick_0fl.py` (mới / chờ đổi / đang thử / đề xuất bỏ) — ngưỡng ở `data/nick_0fl/luat.json`, báo cáo `data/nick_0fl/bao_cao.json`.
