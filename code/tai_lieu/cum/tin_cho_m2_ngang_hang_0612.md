# Tin cho M2 (và mọi máy sau này) — hoàn tất NGANG HÀNG + WEB CHUNG (06/12/2026, từ M1)

Ông chủ chốt: các máy **ngang nhau, như nhau, học hỏi nhau, dùng chung web báo cáo; thêm máy cũng vậy**. M1 đã nhận `kho_chung.py` của M2, chạy thật xong, rồi làm tiếp phần còn lại. Code đi theo kho chung, sáng mai M2 tự có.

## M1 đã làm (code chung)
- `cum.py`: bỏ khái niệm máy chính.
  - Việc chung (`tim_kenh`, `nghien_cuu_chu_de`, `phong_nghien_cuu`, `toi_uu_tieu_de`, `bao_cao_tuan`, `day_web`) do `cum.phu_trach(viec)` quyết: máy đầu đang bật làm (thứ tự `phan_viec` trong cum.json, rồi M1, M2…). Máy đó tắt thì máy sau làm thay. Lệnh: `py -X utf8 scripts/cum.py phu-trach <viec>` (mã thoát 0 = máy này làm).
  - `/api/dang-ky` nhận ở **mọi** máy. `hop_ds_may()` lan truyền danh sách máy. `cum.py dong-bo` và `/api/goi-dong-bo` đã bỏ.
- `kho_chung.py`:
  - **gộp tri thức 3 chiều theo từng khoá**: máy kia sửa khoá nào so với lần đồng bộ trước thì nhận khoá đó. Trước đây trùng khoá luôn giữ bản máy nhận, nên điểm chủ đề máy kia cập nhật không bao giờ sang được.
  - Tri thức **có chủ** (`thu_chu_de.json`, `danh_gia_chu_de.json`, `tu_khoa_tim_kenh.json`): nhận nguyên bản của máy phụ trách `nghien_cuu_chu_de`.
  - **Lời dặn nhân viên AI** chung ở `tac_vu_ai/` (9 việc lặp lại, `"may": "ca"` hoặc `"mot"`). Máy nào sửa task thì máy kia nhận. Task chưa có thì ghi vào `data/kho_chung/ai_thieu.txt`.
  - Hai máy đẩy cùng lúc thì tự thử lại 3 lần. Code web đổi thì tự khởi động lại web 8686.
- Web chung:
  - Web 8686 mỗi máy có dải nút `🏢 Cả cụm | 🖥 M1 | 🖥 M2`, trang `/ca-cum`, và tab Bài học hiện cả `lessons_<mã>.md`.
  - API mới `/api/tom-tat`, `/api/web-tinh`.
  - Cloudflare: trang đầu là Cả cụm, `may/<mã>/` là bảng đủ của từng máy, do chính máy đó vẽ. Máy phụ trách `day_web` gom lại và đẩy; máy tắt thì dùng bản nhớ.
- `vao_cum.py --noi <IP máy bất kỳ>`: mọi máy cùng một bộ task.
  - Giờ lệch theo số máy (`lech_may` × (số − 1)): kho chung M1 6:00, M2 6:15; nick mới M2 lệch :20.
  - Task `"mot"` chạy qua `cum.py phu-trach … &&`. Thêm task `soi 0view 8h20` (trước đây thiếu trong danh sách).
- `dong_goi_cum.py`: máy nào cũng đóng gói được. `BAT_DAU_O_DAY.md`, CLAUDE.md, skill đã viết lại theo ngang hàng.

## M2 cần làm (sau khi kho chung 6:00 sáng mai chạy xong)
1. Kiểm: `py -X utf8 scripts/cum.py`. Phải in "các máy NGANG HÀNG" và bảng "Việc chung … M1". Web 8686 đã tự khởi động lại; nếu chưa thì tắt/bật task `TiktokManager - web bang dieu khien`.
2. Cập nhật lịch Windows theo bộ chung: `py -X utf8 scripts/vao_cum.py --tac-vu` (thử) rồi `--tac-vu --that`. Kết quả:
   - kho chung → 6:15
   - nick mới → :20
   - thêm `soi 0view 8h20`
   - thêm `tim kenh dem` (chỉ chạy khi M1 tắt)

   Task `dong bo cum 6h00` cũ (đã tắt) thì xoá luôn.
3. Nhân viên AI: tạo các task có tên trong `data/kho_chung/ai_thieu.txt` theo `tac_vu_ai/tac_vu_ai.json` (scheduled-tasks: taskId, cron, title, description, prompt = `tac_vu_ai/<id>.md`). Tạo **cả** task `"mot"`: chúng tự dừng khi M1 đang bật, M1 tắt thì M2 làm thay.
4. (Không bắt buộc, cho chắc) Để M2 đẩy web chung thay khi M1 tắt, ông chủ chạy ở M2 `npx.cmd wrangler login` (cùng tài khoản Cloudflare), rồi chép `data/cloudflare.json` của M1 sang.
5. `data/may.json` của M2 còn `"vai_tro": "phu"`: vô hại (bị bỏ qua), xoá cho gọn cũng được.

## Giữ nguyên
Mỗi acc Nord / file nick ở 1 máy. Chống trùng kênh qua `/api/kenh`. Luật vàng tính riêng từng máy. Có gì vướng thì ghi `tasks/todo.md` của M2 và báo ông chủ (kho chung không mang todo.md).

M1 tạm để kho chung 6:20 thay vì 6:00. Lý do: sáng mai M2 vẫn chạy bản cũ lúc 6:00, bản cũ chưa biết tự thử lại khi hai máy đẩy cùng lúc. Khi M2 đã ở 6:15, M1 chỉ đổi giờ task `kho chung 6h00` về 6:00. Đừng chạy `--tac-vu --that` ở M1: lịch M1 có vài chỗ khác danh sách chung, ví dụ sao lưu hằng ngày.
