# Tin cho M2 — học cách làm của M1 (06/12 ~15:00, người dùng: "cho máy 2 học hỏi máy 1 luôn đi")

Claude ở M2 đọc file này khi mở phiên. Đây là việc **người dùng đã duyệt** (lời người dùng gửi qua M1). Trước khi làm từng việc: đọc lại DB của M2, giữ chỗ bằng `py -X utf8 scripts/khoa_viec.py giu ...`, chạy THỬ trước rồi mới `--that`. Xong ghi `tasks/todo.md` của M2 và xoá dòng "CHƯA" tương ứng ở cuối file này.

## Số hai máy (06/12 14:20)
| | M1 | M2 |
|---|---|---|
| Nick đọc được | 499 | 44 |
| Tổng FL | 6.904 | 21 |
| FL tăng / nick / ngày | 2,44 | 0,11 |
| % video bị bóp | 4,9% | **26,9%** |
| View trung vị | 359 | 209 |

M2 đang bị bóp gấp ~5 lần M1. Cách M1 kéo bóp từ ~15% xuống 5% là mấy việc dưới đây.

## M1 đã chứng minh (số liệu M1, dùng làm giả thuyết mạnh cho M2 — M2 vẫn đo lại theo lô ngày)
1. **Kênh nguồn NHỎ thắng kênh lớn**: kênh <50k sub: view TV 645, 0-view 6%, Trùng 5%; kênh 50–200k: 275 / 20% / 20%. Kênh ≥100k sub: +1,4 fl/nick/ngày, kênh <20k sub: +3,8. Video gốc đã >1 triệu view YouTube thì ít lên (bị reup tràn lan → Trùng).
2. **Chỉ Short ≤60 giây**: 31–60s +4,2 fl/nick/ngày, >2 phút +0,9. Kênh phải có ≥30 Shorts trong 60 video mới nhất (`kho_kenh.SHORTS_TOI_THIEU`).
3. **Nick top có điểm chung** (`data/nghien_cuu/diem_chung_nick_top_0612.md`): caption >80 ký tự + ≥3 hashtag; đăng giờ Mỹ 12–14h; Chrome 158. (Tương quan, chưa nhân quả.)
4. **Chrome 158 tốt hơn 150** cùng lô ngày: view TV 622 vs 246, 0-view 1% vs 6%, bóp 2,2% vs 7%. Còn nhiễu lô acc.
5. **Nick mới soft-start**: gán kênh xong chờ 2 ngày mới bật, 1 bài/ngày (`cau_hinh` `nick_moi_*`, `scripts/dieu_tiet_bai.py`).
6. **Bắt 0-view jail**: `scripts/soi_0view.py` (task 8h20): nick ≥3 video ≥48h mà ≥80% <5 view → tạm dừng 3 ngày rồi tự bật lại.
7. **Ngách mạnh trên M1** (+fl/nick/ngày): quân sự 6,95 · thiên nhiên 3,0 · DIY 2,7 · vẽ 2,3 · ảo thuật (nick top +85/ngày). Yếu: nấu ăn 1,3 · satisfying 1,1 · xe 0,95. Chủ đề kém KHÔNG phải do shadowban (nấu ăn cờ 0,1%) mà do video dài cắt khúc + kênh lộ mặt người.
8. **Lỗi hay gặp đã có cách xử**: `tasks/lessons_M1.md` (đọc hết — nhất là: cookie phải có expires; acc outlook của shop thiếu mail khôi phục; đề xuất cũ phải đọc lại DB; kênh tên unicode phải `unquote` khi so).

## Việc M2 nên làm (theo thứ tự)
1. CHƯA — **Kho kênh Shorts của M2 trống** → chạy tìm kênh với từ khoá ngách hẹp kiểu kênh nhỏ (M1 vừa thêm 130 từ khoá vào `data/tu_khoa_tim_kenh.json`, đã sang M2 qua kho chung). Nhớ M2 chỉ lấy kênh hợp nước M2 nhắm (`data/may.json` của M2).
2. CHƯA — **Nick M2 bị bóp/0-view**: đổi sang kênh <50k sub, chỉ Short ≤60s (cách làm: `scripts/doi_kenh_42nick_0612.py` + plan json — sao script, đổi PLAN). Giữ 1 nhóm đối chứng nếu đang làm thí nghiệm.
3. CHƯA — Bật task `soi 0view 8h20` + `dieu tiet bai` nếu M2 chưa có (`py -X utf8 scripts/vao_cum.py --tac-vu --that`).
4. CHƯA — Nick mới M2: tạo bằng Chrome 158 cho nửa lô TEST (M2 100% TEST thì chia đôi 150/158 để đo).
5. CHƯA — Áp luật chống phiên giẫm nhau (CLAUDE.md mục "Chống phiên giẫm nhau", skill luật 13, `scripts/khoa_viec.py`).
6. CHƯA — Đăng nhập Cloudflare ở M2 (`npx.cmd wrangler login`, người dùng bấm) để M2 thay M1 đẩy web khi M1 tắt.
7. CHƯA — Cho M1 điều khiển từ xa: thêm khoá SSH công khai của M1 (`C:\Users\gleee\.ssh\id_ed25519.pub` ở M1) vào `authorized_keys` của M2 (người dùng làm ở M2; SSH Server của M2 đã bật nhưng đang từ chối khoá M1). Xong thì ở M1 chạy `py -X utf8 scripts/may_kia.py` để thử.

## Báo lại
Mỗi việc xong: ghi vào `tasks/lessons.md` của M2 những gì KHÁC M1 (nước khác, chủ đề khác) — M1 sẽ nhận qua kho chung để học ngược lại.
