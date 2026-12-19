---
name: nick-dung-im-bien-phap-1912
description: "19/12 người dùng: phải có biện pháp cho TOÀN BỘ nick đứng im/lên chậm — đã gỡ kẹt luật tăng bài + đổi kênh; đổi kênh đang A/B tới 27/12"
metadata:
  node_type: memory
  type: project
  originSessionId: 4eba61ff-1a6d-4bda-90d0-a89e79868131
  modified: 2026-12-19T15:27:39.150Z
---

19/12/2026 người dùng: "phải có biện pháp cho toàn bộ nick đứng im và lên chậm" (M1 591/976 nick đứng im, M2 166/760). Họ muốn biện pháp phủ HẾT các nick đó, không phải vài nick/ngày.

Đã làm: luật tăng bài (7 ngày sạch → 2 bài, ngôi sao 3) bị kẹt vì mọi lịch split bị tính chiếm 25' → gỡ (M1 71 nick lên bài từ 20/12). Luật đổi kênh chết view chuyển sang task 10:40+14:40, chạy khi đo view xong (trước đó gần như không chạy).

**Why:** Đo M1 09–18/12: 56 nick đã đổi kênh tăng ngang 56 nick không đổi được (+fl/ngày 0,93 vs 0,85) → đổi kênh chưa chứng minh có ích; đòn bẩy rõ hơn là số bài/ngày (M1: nick ~2 bài +7,2 fl/ngày vs 1 bài +1,3 — tương quan).

**How to apply:** A/B tới 27/12 trong data/thi_nghiem_doi_kenh_1912.json (id lẻ đổi, id chẵn giữ) — 27/12 so +fl/ngày T vs C rồi quyết giữ/bỏ luật đổi kênh. Nick đứng im mà <7 ngày từ bài đầu là bình thường (tuổi nick là yếu tố mạnh nhất), đừng tính là lỗi. Liên quan [[ke-hoach-10k-luat-thuong-truc]], [[nick-ngon-cam-doi-kenh]], [[muc-tieu-toi-cao-tang-fl]].
