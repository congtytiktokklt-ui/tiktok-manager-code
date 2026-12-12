---
name: hai-may-ngang-nhau
description: "06/12: các máy NGANG HÀNG, như nhau, học hỏi nhau, chung 1 web; thêm máy cũng vậy — không còn chính/phụ (phía M1 đã làm xong)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: c0ca286b-0862-4cab-b466-fa7c857e858e
  modified: 2026-12-05T18:35:37.984Z
---

06/12/2026 người dùng: "2 máy ngang nhau, như nhau, học hỏi nhau và cùng dùng chung web báo cáo, sau này có thêm máy cũng làm vậy" (trước đó: "chẳng qua máy này được tối ưu tốt hơn").

**Why:** người dùng coi mọi máy bình đẳng; muốn kinh nghiệm máy này sang máy kia, xem tất cả ở một chỗ.
**How to apply:**
- Không gọi "máy chính/phụ", gọi M1/M2.
- Việc chung cả cụm KHÔNG gán cứng: `cum.py phu-trach <viec>` (máy đầu đang bật làm, tắt thì máy sau). Giao việc cho máy cụ thể: cum.json `phan_viec`.
- Máy nào cũng sửa code được; `kho_chung.py` gộp code/skill/bài học/tri thức/lời dặn AI (`tac_vu_ai/`) mỗi sáng.
- Web chung: Cloudflare (trang Cả cụm + `may/<mã>/`), hoặc `:8686/ca-cum`.
- Thêm máy: máy bất kỳ chạy `dong_goi_cum.py`, máy mới chạy `vao_cum.py --noi`.
- 06/12: M2 đã sang 6:15, M1 về 6:00. M2 chưa đăng nhập Cloudflare (không bắt buộc) → chỉ M1 đẩy được web chung.

Liên quan [[cum-nhieu-may]], [[web-cloudflare]], [[web-bang-dieu-khien]].
