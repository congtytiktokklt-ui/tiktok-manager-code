---
name: video-duoi-1-phut-uu-tien-short
description: "Video TikTok trần 3 phút (01/12 nâng từ <1p): ≤3p đăng nguyên, >3p cắt 1 khúc 3p; ưu tiên short; đủ >1p cho Creator Rewards"
metadata:
  node_type: memory
  type: project
  originSessionId: e1886dc0-6d54-429f-b530-de8a6e01b75e
  modified: 2026-12-01T10:08:02.674Z
---

Từ 30/11/2026 người dùng chốt: **chỉ up TikTok video dưới 1 phút, ưu tiên lấy Short** của kênh YouTube nếu kênh có short. Đã đổi config toàn bộ 321 nick BẬT:
- **Nick CÓ short (243):** `contentType='short'` + tắt cắt phần (split off) → chỉ đăng short.
- **Nick KHÔNG có short (78):** `contentType='both'` + cắt khúc 1 phút (`splitEnabled=True, splitMode=minutes, splitOverMinutes=1, splitPartMinutes=1, splitRandomOne=True`) → video dài ra 1 khúc ~1 phút.

**Why:** tool trước đó làm nhiều video dài (90 nick cắt 5 phút + `both` kéo cả tab /videos). `forceMinDuration` KHÔNG dùng (đó là ép ≥1 phút, ngược ý). `duration_sec` trong DB rỗng nên không lọc theo giây được → dựa vào video_type='shorts' (lưu dạng số nhiều) trong hàng chờ.

**How to apply:** khi setup/thay kênh mới, theo mặc định MỚI này chứ đừng dùng contentType='both' như reference cũ (02_setup_acc.md chưa cập nhật — hỏi người dùng nếu muốn sửa chuẩn). Giữ `post_order` khi sửa (đừng phá [[thi-nghiem-newest-chong-trung]]). Script scripts/video_duoi_1p_3011.py, sao lưu data/sao_luu_video1p_3011.json (hoàn tác được).

**01/12: đã dọn xong** ~8083 video dài khỏi 67 nick short (don_video_dai_3011.py). BẪY: `nap68.nap` (import contentType='both') LẬT content_type của lịch sang 'both' split=False → sau mọi đợt clear+nap phải TRẢ LẠI content_type đúng (nick ≥9 short→'short' bằng tra_ve_short_3011.py; nick <9 short→both+cắt 1p bằng chuyen_it_short_3011.py). Kiểm bằng DB (đếm content_type) trước khi báo xong. 18 nick ít short đã chuyển sang both+cắt1p để khỏi cạn.

**01/12 ĐỔI CHÍNH SÁCH → TRẦN 3 PHÚT (mới nhất, thắng mọi cái <1 phút ở trên):** người dùng nhận ra cắt short hay 2-3 phút thành 1 khúc 1 phút làm người xem hụt, ít follow → **nâng trần 1→3 phút cho MỌI nick**. Mới: `splitEnabled=True, splitMode=minutes, splitOverMinutes=3, splitPartMinutes=3, splitRandomOne=True` — video (short hay dài) **≤3 phút đăng NGUYÊN**, >3 phút cắt 1 khúc 3 phút ngẫu nhiên. Áp cho cả nick 'short' (short 2-3p trọn vẹn) VÀ 'both' (video dài cắt 3p thay vì 1p). Lợi: trọn vẹn hơn + vẫn >1 phút đủ Creator Rewards ([[muc-tieu-cong-ty]]).
- Script áp toàn bộ: **scripts/tran_3p.py** (--that), sao lưu data/sao_luu/cfg_tran_3p_0112.json (hoàn tác được).
- Nick mới: đã sửa mặc định **chuoi_89.py** (CHIA + config cơ bản) sang over=3/part=3/randomOne=True; cat_1p_nick_short.py MOI cũng đổi sang 3p. SKILL danh-gia-cuoi-ngay đã cập nhật.
- contentType giữ nguyên (short nick vẫn chỉ lấy short; both nick lấy video dài). Giữ post_order [[thi-nghiem-newest-chong-trung]].

(Lịch sử: 30/11 từng chốt <1 phút, 01/12 sáng ép ≤1 phút cả short bằng cat_1p_nick_short.py → chiều 01/12 nâng lên 3 phút.)
