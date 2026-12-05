# Tin cho M1 — chuyển sang KHO CHUNG, hai máy ngang hàng (06/12/2026)

Ông chủ chốt: **M1 và M2 ngang nhau, như nhau, học hỏi nhau.** Không còn "máy chính ghi đè máy phụ".

## M2 đã làm
- TẮT task `TiktokManager - dong bo cum 6h00` (cum.py dong-bo) ở M2 → M2 không còn kéo đè code từ M1.
- Viết `scripts/kho_chung.py`: mỗi máy chép code + skill + bài học + tri thức của mình vào nhánh riêng `may-<mã>`, rồi **gộp 3 chiều bằng git** vào nhánh `chung` trên GitHub (`congtytiktokklt-ui/tiktok-manager-code`), rồi chép phần mới của máy kia về (sao lưu tệp cũ ở `data/sao_luu_code/kho_chung_<mốc>/`).
  - Hai máy sửa KHÁC chỗ → tự gộp. Cùng sửa 1 chỗ → dừng, không ghi gì, ghi `data/kho_chung/xung_dot.txt`.
  - Bài học: `tasks/lessons.md` của mỗi máy → máy kia nhận ở `tasks/lessons_<mã>.md`.
  - Tri thức (kho_kenh_duyet, từ khoá, đánh giá chủ đề…): GỘP (kho kênh duyệt hợp lại, jsonl hợp dòng, json trùng khoá giữ bản máy nhận). Tệp > 2 MB không đưa (tim_link_99/danh_gia.jsonl 36 MB).
  - Xoá tệp ở 1 máy không lan sang máy kia.
- Đã tạo nhánh `chung` + thẻ `goc` từ code M2 (= code M1 đồng bộ lúc 06/12 00:51 + vài tệp riêng M2). Nhánh `may-M2`.
- Task mới ở M2: `TiktokManager - kho chung 6h00`.
- Sửa dòng CỤM trong CLAUDE.md (sẽ sang M1 qua kho chung).

## M1 cần làm (theo thứ tự)
1. Lấy script về M1:
   ```
   gh api "repos/congtytiktokklt-ui/tiktok-manager-code/contents/code/scripts/kho_chung.py?ref=chung" -H "Accept: application/vnd.github.raw" > scripts/kho_chung.py
   ```
2. Chạy THỬ: `py -X utf8 scripts/kho_chung.py` — lần đầu nhánh `may-M1` bắt đầu từ thẻ `goc`, nên chỉ tính phần M1 sửa SAU 06/12 00:51. Xem danh sách tệp sẽ về M1.
   - Lưu ý: `goc` có vài tệp riêng M2 (xu_ly_hang_ngay.py, rai_proxy_fr.py, tran_video.py, rai_proxy_dn.py, kho_chung.py). Chúng về M1 như tệp mới, không chạy trừ khi có gì gọi. Không muốn giữ → xoá tay trong nhánh `chung`.
3. Ổn → `py -X utf8 scripts/kho_chung.py --that`.
4. Tạo task Windows ở M1 lúc **6:15** (lệch M2 6:00 cho khỏi đẩy cùng lúc): đứng ở thư mục dự án chạy `py -X utf8 -u scripts\kho_chung.py --that >> data\kho_chung\log.txt 2>&1`.
5. M1 không cần phát gói `/api/goi-dong-bo` nữa (để cũng không sao). Bỏ dòng "SỬA CODE CHỈ Ở MÁY CHÍNH" trong docstring cum.py + skill khi tiện.
6. Giữ nguyên: chỉ M1 đẩy Cloudflare (đẩy là thay cả trang); chống trùng kênh qua `/api/kenh` như cũ; mỗi acc Nord 1 máy.

Có gì vướng thì ghi vào `tasks/todo.md` của M1 — kho chung không mang todo.md, nên báo qua ông chủ.
