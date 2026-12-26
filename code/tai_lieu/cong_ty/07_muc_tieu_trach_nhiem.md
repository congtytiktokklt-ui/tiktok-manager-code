# Mục tiêu + trách nhiệm + hậu quả (09/12/2026)

> (26/12) Mục tiêu số 09/12 và tên phòng đã cũ: đích hiện hành là 50 nick 10k tới ~23/01/2027, chỉ còn 2 AI (Vận hành, Tăng trưởng). Xử lý nick đứng im theo skill `references/03_hang_ngay.md` mục 5: tắt lịch là ĐỀ XUẤT, không tự làm.

Người dùng 09/12: *"lúc nào cũng phải đi lên, việc nhiều acc đứng im là báo động, làm việc phải có hậu quả và mục tiêu thì mới đi lên được, như các công ty lớn."*

Trước 09/12 công ty có báo cáo, có thí nghiệm, có kế hoạch 10k đã duyệt, nhưng **không ai chịu trách nhiệm về một con số**. Ví dụ: kế hoạch duyệt "nick qua 7 ngày lên 2 bài/ngày" mà 103 nick trưởng thành vẫn 1 bài; luật "tự đổi kênh nick chết view" đặt ngưỡng quá chặt nên mỗi ngày chỉ đổi 2 nick trong khi 64 nick đứng im.

## 1. Mục tiêu tối cao (North Star)
**+Follower mỗi ngày của cả máy.** Ngày 09/12: +1.273 (M1). Mục tiêu: **+1.600/ngày trước 16/12**, rồi +20% mỗi tuần.

## 2. Mỗi chỉ số một chủ (chấm tự động mỗi sáng: `py -X utf8 scripts/bang_trach_nhiem.py --that`)
| Chỉ số | 09/12 | Mục tiêu | Chủ chịu trách nhiệm |
|---|---|---|---|
| +Follower/ngày | 1.273 | ≥ 1.600 | Giám đốc điều hành (CN) + Trưởng ca |
| % nick ≥7 ngày đứng im 3 ngày (+0 fl) | 20,3% | ≤ 12% | Chuyên gia sức khoẻ nick |
| Nick đứng im quá 48h chưa xử lý | 0 (bắt đầu đếm) | 0 | Chuyên gia sức khoẻ nick |
| % nick ≥7 ngày dưới 300 view/bài | 25% | ≤ 20% | Phòng Nội dung |
| Follower / 1.000 view | 0,26 | ≥ 0,35 | Phòng Tối ưu tiêu đề & lịch |
| % bài đăng lỗi 24h | 10,3% | ≤ 5% | Phòng Kỹ thuật |
| Phòng Nghiên cứu | — | mỗi tuần ≥ 1 đòn bẩy được ÁP ra ≥ nửa máy, có số +FL đo được | Phòng Nghiên cứu (giám đốc chấm CN) |

Đèn: 🟢 đạt · 🟡 chưa đạt nhưng tốt hơn lần chấm trước · 🔴 chưa đạt và không tiến bộ. Mục tiêu sửa ở `CHI_SO` trong script + bảng này.

## 3. Hậu quả
1. **🔴 2 lần chấm liền** → web "Cần bạn quyết" hiện `truot_<chỉ số>`; phòng chủ, phiên kế tiếp, **phải nộp kế hoạch khắc phục trước mọi việc khác**: nguyên nhân (có số), 3 việc làm ngay, ngày đo lại. Ghi `data/trach_nhiem/khac_phuc_<phòng>_<ddmm>.md`.
2. **🔴 cả tuần** → Giám đốc điều hành (CN) **viết lại quy trình / lời dặn của phòng đó** (như thay quản lý), ghi `02_so_quyet_dinh.md`.
3. **Không được báo "ổn"** khi chỉ số của mình đỏ. Báo cáo phòng nào cũng mở đầu bằng dòng chỉ số của phòng + đèn.
4. Phòng 🟢 cả tuần → được ưu tiên tài nguyên (nick mới, slot, kênh tốt) cho việc phòng đó đề xuất.

## 4. Nick: "lên hoặc ra" (mỗi nick đứng im phải có hành động trong 48 giờ)
Kết quả nghiên cứu 09/12 (304 nick đăng ≥7 ngày, lịch bật; quét 06→09/12):
- **Follower đi theo view.** Nick view trung vị ≥2k: chỉ 3% đứng im, trung vị +11 fl/3 ngày. Nick <300 view: ~40% đứng im, +1 fl/3 ngày. Tỷ lệ follow chỉ ~0,26 fl/1k view.
- **64 nick đứng im**: 27 nick <200 view/bài, 21 nick 200–500, **16 nick ≥500 view mà không ai follow**. 11 nick có cờ bóp. Không nick nào ngừng đăng → không phải lỗi đăng.
- Nick đăng video dài cắt phần đứng im 32% vs nick Shorts 17%. Nick 3 bài/ngày (không cờ): trung vị +42 fl/3 ngày, view 1.274 (đây là nhóm ngôi sao, đã có view sẵn → tương quan, chưa phải nhân quả).
- Chi tiết: `data/nghien_cuu/dung_im_0912.md`.

Thang xử lý (Chuyên gia sức khoẻ nick quyết, Phòng Nội dung làm):
| Tình trạng nick ≥7 ngày | Hành động trong 48h |
|---|---|
| Đứng im, <300 view/bài | Đổi kênh (Shorts nhỏ, chủ đề mạnh) — luật tự đổi kênh |
| Đứng im lần 2 sau đổi kênh | Đổi CHỦ ĐỀ sang chủ đề đang thắng |
| Đứng im lần 3 | Tắt lịch, nhường chỗ/proxy cho nick mới (báo người dùng) |
| ≥500 view mà không follow | Không đổi kênh. Sửa hồ sơ khớp chủ đề + câu mời theo dõi + hẹp ngách |
| Có cờ bóp | Giữ 1 bài/ngày (điều tiết), soi Studio |
| View ≥2k, đang lên | Ngôi sao: 3 bài/ngày, cấm đổi kênh |

## 5. Việc cần người dùng duyệt (áp >20 nick)
1. Nới luật tự đổi kênh: "chết view" = ≥7 ngày + view trung vị **<300** (đang <150 và 0 video ≥1k) → ~48 nick vào diện.
2. 103 nick ≥7 ngày còn 1 bài/ngày: nick KHÔNG cờ bóp (94) lên 2 bài/ngày ngay.
3. 16 nick có view mà không follow: Phòng Hồ sơ sửa hồ sơ + Phòng Tối ưu thêm câu mời (ngoài thí nghiệm CTA).

## Sửa quy trình chấm (10/12/2026, người dùng: "xử lý hết, làm quy trình cho chuẩn")
- **Mục tiêu theo MÁY**: `data/may.json` → `"muc_tieu": {"fl_ngay": N}` đặt riêng; máy lab (`ty_le_test` ≥ 0.5, như M2) không chấm +Follower/ngày theo mốc 1600 của M1 → hiện ⚪ THEO DÕI (mốc 1600 không bao giờ đạt được ở máy 10 nick bật lịch → đỏ vĩnh viễn, che tín hiệu thật).
- **Mẫu tối thiểu**: % nick đứng im / ít view / fl-1k cần ≥ 20 nick trưởng thành, không thì ⚪ "mẫu nhỏ" (6 nick: 4 im = 66,7% chỉ là nhiễu). % lỗi đăng cần ≥ 50 bài: 24h không đủ → mở 72h → 7 ngày (M2 ~20 bài/ngày: 2 lỗi = 10%; 72h thực tế 6/103 = 5,8%; 7 ngày 14/425 = 3,3%).
- **Trượt ≠ việc của người dùng**: 🔴 2 lần liền → mục `truot_<chỉ số>` loại **theo_doi** (phòng AI tự nộp kế hoạch khắc phục `data/trach_nhiem/khac_phuc_*.md`); chỉ lên "Cần bạn quyết" khi 🔴 ≥ 7 lần liền (cả tuần → giám đốc CN viết lại quy trình phòng, cần người dùng chốt).
- Nick đứng im vẫn bị bắt bằng SLA 48 giờ (`qua_han`) — không phụ thuộc cỡ mẫu.
