---
name: mang-m2-100mbps
description: "25/12 ĐÃ HẾT (card M2 đạt 1 Gbps). Cũ: 20/12 đo lúc máy làm việc — nghẽn duy nhất là card mạng M2 chỉ chạy 100 Mbps (dây/cổng), lúc đăng video ping 1→400 ms, web chậm; CPU/RAM/đĩa dư; chờ người dùng thay dây"
metadata:
  node_type: memory
  type: project
  originSessionId: 4b570b40-a92d-40fd-8879-614b5bdd2129
  modified: 2026-12-20T07:24:36.571Z
---

20/12/2026 người dùng đòi "khi hoạt động cũng phải mượt". Đo bằng `scripts/do_muot.py` (chỉ đọc, `--phut 30`, xem lại `--xem <tệp>`; kết quả ở data/do_muot/) lúc M2 đăng ~41 bài/giờ: CPU ≤50% (ffmpeg ~17 nhân), RAM trống ≥54 GB, đĩa <2 ms → không phải điểm nghẽn. Điểm nghẽn = card mạng M2 (Realtek, Speed&Duplex = Auto) chỉ đạt 100 Mbps trong khi M1 cùng modem 192.168.1.1 đạt 1 Gbps → dây hoặc cổng modem kém. Lúc M2 tải video lên (64–81 Mbps, app đăng đi thẳng mạng nhà, không qua proxy) ping modem nhảy 1→401 ms, web qua Cloudflare tới 1,2 s. Khi M1 đăng 100 bài/giờ, ping Internet từ M2 vẫn 23 ms → đường Internet chung không nghẽn. Thử 14:25: M2 gửi 80 MB sang M1 chỉ trong mạng nhà = 84 Mbps, ping modem <1 → ~170 ms suốt lúc gửi ⇒ chắc chắn nghẽn ở dây/cổng M2. M2 còn cổng "Ethernet 2" trống (M1 dùng cổng 2, đạt 1 Gbps). Đã đưa cho_duyet `day_mang_m2`.

Giờ đăng bài M2 dày: 0h–11h và 18h–23h; 13h–17h gần như 0 bài → đo "lúc làm việc" phải chọn giờ dày, không đo buổi chiều.

**Why:** người dùng nhìn web trên điện thoại — web chậm khi máy bận vì đường mạng, không phải vì máy yếu.
**How to apply:** người dùng báo đã thay dây → kiểm `Get-NetAdapter` LinkSpeed M2 = 1 Gbps rồi đo lại `do_muot.py` giờ dày, xong `cho_duyet.py xong day_mang_m2`. Máy lag lần sau: chạy do_muot trước khi đoán. Liên quan [[mat-dien-va-che-do-nguon]].

**Cập nhật 25/12/2026:** `Get-NetAdapter` M2 báo "Ethernet 2" 1 Gbps, đo 19:19–19:42 ping modem lớn nhất 2 ms → nghẽn dây đã hết, đừng nhắc thay dây nữa.
