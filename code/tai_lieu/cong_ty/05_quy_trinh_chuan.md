# Quy trình chuẩn kiểu công ty truyền thông + vòng đánh giá liên tục (06/12/2026)

> (26/12) TÀI LIỆU LỊCH SỬ 06/12: phòng ban, giờ họp, số M1/M2 và bảng việc M2 trong này đã cũ. Lịch và người làm hiện hành: `00_tong_quan.md` mục 2–3. Còn dùng: ý "đo → so → thử → chốt" và `so_may.py`.

Người dùng (06/12, ở M2): "học hỏi máy 1, nghiên cứu lại quy trình làm việc cho chuẩn công ty truyền thông chuyên nghiệp, nghiên cứu tối ưu đánh giá liên tục".
Sơ đồ phòng ban + lịch giờ vẫn ở `00_tong_quan.md` (nguồn duy nhất). File này thêm 4 thứ mà một agency nội dung chuyên nghiệp luôn có, còn công ty mình đang thiếu hoặc làm lỏng.

## 1. Bốn chuẩn của agency nội dung chuyên nghiệp → áp vào xưởng nick

| Chuẩn agency | Nghĩa là | Ở công ty mình | Trạng thái |
|---|---|---|---|
| **Content pillars** (trụ nội dung) | Mỗi kênh có 3–5 trụ chủ đề cố định, % phân bổ rõ, trụ yếu bị cắt theo số | `danh_gia_chu_de.json` (trọng số) + Phòng Nội dung 20:00 | Có — M2 có trụ riêng (nấu ăn, thú cưng, satisfying…) |
| **Creative QA trước khi xuất bản** | Không bài nào lên sóng thiếu caption chuẩn, hashtag, đúng độ dài, không vi phạm | Caption = nguyên tiêu đề YouTube, **0 hashtag** (AI caption không chạy: app chưa có token DeepSeek) | **THIẾU** — xem mục 3 |
| **Test-and-learn** | Mọi thay đổi là 1 thí nghiệm: giả thuyết, nhóm thử + đối chứng, chỉ số, ngày chốt, cách hoàn tác | `03_so_thi_nghiem.md`, luật ≤3 thay đổi/tuần (`01_bo_chi_so.md`) | Có ở M1; **M2 chưa có thí nghiệm riêng nào** |
| **Nhịp họp/báo cáo** | Daily stand-up (số + sự cố), weekly review (KPI, nhân rộng/cắt), monthly strategy | Trưởng ca sáng 07:40, trưởng ca tối 21:30, giám đốc tuần CN, báo cáo tháng | Có |
| **Benchmark nội bộ** | So các team/kênh với nhau trên cùng thước đo chuẩn hoá, team yếu học team mạnh | **Mới thêm 06/12:** `scripts/so_may.py` | Mới |
| **Definition of Done** | "Xong" = đã kiểm bằng số, nói rõ còn lại gì | Từng báo "xử lý xong" rải IP khi mới làm lô thử 5/25 nick | **Mới thêm luật** (`luat_bao_cao.md` mục 6) |

## 2. Vòng đánh giá liên tục (mỗi máy chạy giống nhau)

```
ĐO (07:00 quét + đo view/bóp)  →  SO (so_may.py: máy này vs máy kia, chuẩn hoá theo nick)
   ↑                                         ↓
CHỐT (CN: giữ/nhân rộng/cắt)    ←  THỬ (chỉ số KÉM → 1 thí nghiệm nhỏ có đối chứng)
```

- **Mỗi sáng** (trưởng ca sáng): `so_may.py` → dòng "So máy kia: KÉM rõ ở …". Chỉ số KÉM chưa ai lo → thêm 1 mục `data/cho_duyet.json`.
- **Mỗi tối** (trưởng ca tối): khoảng cách hẹp lại hay rộng ra so với hôm qua (`data/so_may/lich_su.jsonl`). Rộng ra 2 ngày liền → VÀNG.
- **Mỗi CN** (giám đốc tuần): chỉ số KÉM không hẹp lại sau 7 ngày → đề xuất "máy X làm theo máy Y" (so cấu hình lịch + bài học máy tốt hơn), thử nhóm nhỏ.
- Thước đo chuẩn hoá (so được máy to/nhỏ): +fl/nick/ngày, view trung vị, % bóp, % lỗi đăng, viral/100 nick, % nick đứng yên, sắp 1k, bài/nick/ngày.
- Chênh lệch giữa 2 máy là TƯƠNG QUAN (khác tuổi nick, nước, chủ đề) → tìm nguyên nhân bằng số trước khi sửa (`luat_bao_cao.md` mục 5).

## 3. M2 so với M1 — 06/12 (chẩn đoán lần đầu)

| Chỉ số | M2 | M1 |
|---|---:|---:|
| +fl/nick/ngày | 0.11 | 1.8–2.4 |
| View trung vị | 211 | 356 |
| % video bị bóp | 27% | 5% |
| % lỗi đăng 24h | 2.7% | 1.4% |
| Viral 7 ngày / 100 nick | 0 | 15 |

Nguyên nhân tìm được (số của M2, đo 06/12, 46 nick bật lịch):
1. **Nick UK chết từ bài đầu: 5/7 nick UK, mọi video 0 view, "không lên FYP"** (Pháp: 11/39). Lỗi ở tài khoản/IP, không phải nội dung. → Theo luật M1: đổi kênh 1 lần, vẫn 0 view thì tắt lịch (`nick_chet.py`).
2. **IP dùng chung**: 25/46 nick chung 8 IP Nord (tới 7 nick/IP) → TikTok dễ liên kết nick. Bị bóp: 10/25 nick chung IP vs 6/21 nick IP riêng. **Đã rải 06/12** (5 nick lô thử 00:47 + 15 nick 11:08); còn #80 (sát giờ đăng) + UK 3 (cần server Anh).
3. **0 hashtag + caption = tiêu đề YouTube** cho 100% bài (AI caption cần token DeepSeek, `generate_content` trả "Chưa cấu hình token DeepSeek"). Sổ tri thức M1: 0 hashtag kém nhất (view TV 199 vs 645 với 3–5 tag). M1 cũng bị, nhưng M2 không có gì bù.
4. **Kênh nguồn lớn**: 30/46 nick M2 dùng kênh ≥ 50k sub (8 kênh ≥ 1M). Sổ tri thức M1: kênh < 50k thắng rõ (view TV 645 vs 275, Trùng 5% vs 20%); M2 Trùng 28%.
5. Nick M2 còn rất non (đăng bài từ 02–05/12) → +fl thấp một phần là do tuổi; so lại khi cùng tuổi.

## 4. Việc của M2 (thứ tự, mỗi việc có cách đo)

| # | Việc | Ai | Đo bằng | Trạng thái |
|---|---|---|---|---|
| 1 | Rải IP: 1 nick/IP | Claude | % bóp nhóm từng chung IP sau 3 ngày | 20/22 xong 06/12; #80, UK 3 còn |
| 2 | Nick UK 0-view: đổi kênh 1 lần → vẫn chết thì tắt | Claude, **người dùng duyệt** | view 48h bài sau đổi kênh | chờ duyệt |
| 3 | Bật AI caption: nhập token DeepSeek vào app (Cài đặt → AI) | **Người dùng tự nhập** (Claude không được nhập khoá API) | % bài có hashtag, view TV | chờ người dùng |
| 3b | Nếu chưa có token: điền 3–4 hashtag chủ đề vào lịch 20 nick (thí nghiệm M1 đã duyệt 05/12) | Claude, **người dùng duyệt** | 20 thử / đối chứng, 7 ngày | chờ duyệt |
| 4 | Kênh lớn → kênh < 50k cùng trụ, 10 thử / 10 đối chứng | Phòng Nội dung M2, **người dùng duyệt** (đổi kênh) | view TV, % Trùng, 7 ngày | chờ duyệt + chờ kết quả thí nghiệm kênh nhỏ M1 (14/12) |
| 5 | Theo dõi khoảng cách M2–M1 mỗi ngày | task AI (tự) | `data/so_may/lich_su.jsonl` | chạy từ 07/12 |
