---
name: huong-cat-video-dai-beta
description: "31/12/2026 người dùng chốt hướng cho 18 nick beta: cắt dựng lại video dài kiểu #333 và #504, mỗi nick một nội dung xuyên suốt"
metadata:
  type: project
---

31/12/2026 người dùng chốt: 18 nick beta còn lại đi theo hướng cắt dựng lại từ video dài, dạng bài như #333 (hầm gỗ 4 phút 33, không lời, trọn một câu chuyện) và #504 (cứu xe bão tuyết, giọng thật, chia phần): "khá ổn, khá ưng". Việc tiếp theo là tìm thêm chủ đề để mỗi kênh làm MỘT nội dung xuyên suốt.
Không động tới: #74 #486 (Cuba – Mỹ) và 5 nick m2 #127 #226 #296 #316 #457.
18 nick: #29 33 40 42 59 108 110 126 133 162 250 279 333 438 490 504 594 885.

**Why:** hai bài này không bị trùng và là loại người dùng ưng; đăng lại clip dài của người khác bị loại tiền.
**How to apply:** chủ đề không cần giống chủ đề cũ của nick (đã nói 30/12). Người dùng bảo "báo lại trước sau đó tôi giao việc tiếp": đừng tự tìm nguồn hay dựng khi chưa được giao. Liên quan: [[mau-tuan-tu-do]], [[tap-trung-nick-beta]], [[ghep-bang-giong-that]], [[nhom-m2-noi-dung-tu-lam]].

**31/12 chiều, bị chê chậm:** "cả chiều làm đc mỗi 1 video", trong khi còn cả danh sách 17 nick. **Why:** dựng tay từng cảnh, chăm một nick quá lâu. **How to apply:** dùng dây chuyền chung `data/tam/day_chuyen_3112/dc.py` (đọc GHI_CHU.txt cạnh nó), làm vài nick song song, ưu tiên nick đang trống video, đo giờ thật rồi mới báo.

**31/12 tối, người dùng dặn:** "quan trọng nhất là đoạn mở đầu phải thật hay, thật cuốn nếu không muốn phí công sức", và "đừng quên tự tối ưu tự học hỏi, video sau phải làm tốt hơn video trước". **Why:** bài tự làm tốn công, người ta lướt ngay giây đầu là mất hết. **How to apply:** trước khi dựng đọc mục BAI HOC MO DAU trong GHI_CHU.txt; sau mỗi đợt đăng, xem số giữ chân giây 3 của bài tự làm rồi ghi thêm vào đó. Nick beta đăng video ngắn khác chủ đề kênh thì tắt lịch (đã tắt #29, #59; giữ #33, #42 vì cùng chủ đề).

**31/12 tối, dặn thêm (qua phiên phụ):** "làm xong thì gửi để xem luôn nhé". **How to apply:** xong video nào gửi video đó ngay, không gom; ghi bài học của video đó liền vào sổ "SO BAI HOC TUNG VIDEO" trong GHI_CHU.txt và đọc lại trước khi dựng video kế. Gửi xem không phải là được đăng, vẫn chờ gật từng video.

**Bị chê (31/12 tối):** cắt phim nửa tiếng, một tiếng thành 1 video hơn 1 phút "thì truyền tải được nội dung gì, người xem họ có hiểu không", "đi học 2 ngày rồi mà làm vẫn như mèo mửa". **Why:** nén quá, mất câu chuyện. **How to apply:** đừng mặc định 65–104 giây; giữ cảnh dài hơn, giữ lý do và con người, xem báo cáo Gemini ở `data/tam/day_chuyen_3112/cham/bc/`. Người dùng dặn chờ họ giao việc rồi mới sửa. Liên quan: [[mau-tuan-tu-do]].

**01/01/2027:** xem 3 tập dài #133, người dùng nói cách dựng đã ổn, vấn đề là chọn video gốc chưa hay.
**Áp dụng:** dồn sức chọn video gốc trước khi cắt; đừng sửa thêm cách dựng vì điểm Gemini.

**01/01/2027, chia phần:** người dùng muốn tôi TỰ đánh giá phim nào nên chia phần, để làm gọn, mỗi ngày tối ưu hơn, video sau tốt hơn video trước.
**Áp dụng:** tự quyết theo mục LUAT CHIA PHAN trong GHI_CHU.txt, gửi video kèm một câu lý do, đừng đẩy câu hỏi "chia hay không" về cho họ.

**01/01/2027, dặn làm cẩn thận:** "video sau làm cẩn thận hơn nhé, đỡ phải soát đi soát lại" (sau khi #29 bị lỗi tiếng).
**Áp dụng:** chạy `kiem.py truoc` rồi `kiem.py sau` (data/tam/day_chuyen_3112), phải ĐẠT mới gửi; phim không lời trộn tiếng bằng `tieng_moc.py`.
