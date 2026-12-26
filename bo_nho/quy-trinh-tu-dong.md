---
name: quy-trinh-tu-dong
description: Từ 29/11/2026 cả ngày vận hành Tiktok Manager chạy tự động (Windows task + Claude task); quyền người dùng đã cho
metadata:
  node_type: memory
  type: project
  originSessionId: 5ad5c8eb-176c-4eff-bc10-3c1410e401d5
  modified: 2026-12-03T12:58:20.305Z
---

Từ 29/11/2026 người dùng muốn mọi việc hằng ngày tự động, "giải quyết nhanh trong ngày", và tối có báo cáo nghiên cứu/đánh giá.
Người dùng đã cho phép: TỰ BẬT lịch nick mới đủ điều kiện, TỰ XOÁ video bị gõ status 141 — **BỎ từ 03/12**: người dùng chốt GIỮ video bị gõ ở "Only me", không xoá (cau_hinh tu_xoa_video_bi_go=false). Nick chết (0 view từ bài đầu, đổi kênh vẫn chết): người dùng chốt 03/12 TỰ TẮT LỊCH luôn (scripts/nick_chet.py trong buoi_sang), folder vẫn hỏi. Tên/@/bio: từ 01/12 TỰ ĐỔI không cần duyệt (người dùng: "sau không cần duyệt đâu"; vẫn kiểm @ trống, luật khoá 30/7 ngày). Chủ đề: chọn theo hiệu quả (trọng số data/danh_gia_chu_de.json). Kho 50 profile trống, tối đa 250 profile/acc Nord, quá thì báo. Mỗi ngày tắt/mở app 1 lần (04:00 từ 23/12, quét sáng 04:30). 01/12 người dùng duyệt thêm canh_app.py mỗi giờ (chỉ mở lại app khi tắt + cảnh báo) và sao lưu CN.

Cập nhật 29/11 chiều: hộp thư nick = C:\Users\gleee\Downloads\Acc tik tok; KHÔNG dùng canh gác 30 phút (người dùng bỏ); Chrome tạo profile = 150 (158 chưa chứng minh — chỉ đổi khi có số liệu ≥ 7 ngày của nhóm đối chứng Chrome 158 = US202–US269, id 203–270, 68 profile; so bằng chrome_version trong DB).

**Why:** người dùng không biết code, vận hành hàng trăm nick, muốn 1 ngày làm xong mua nick → chạy.
**How to apply:** lịch chi tiết ở `tai_lieu/cong_ty/00_tong_quan.md` mục 3 (giờ thật: `scripts/tac_vu_cum.json`). Trước khi chạy tay việc mở profile hàng loạt, kiểm khoá data/buoi_sang/dang_chay.lock, data/nick_moi/dang_chay.lock. Chạy python bằng `py`, không phải `python` (stub Windows chặn).
