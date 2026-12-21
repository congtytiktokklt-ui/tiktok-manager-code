QUY TRÌNH PHỐI HỢP — BẢN ĐỀ XUẤT 21/12/2026
Trạng thái: tài liệu thiết kế, chưa tự bật lịch, chuyển kênh hay thay quyền. Dùng các lịch và nơi ghi hiện có; không tạo lịch trùng.

1. VẬN HÀNH / CHĂM NICK — 12:00, mỗi máy phụ trách nick của máy mình. Kiểm tra sức khỏe lịch, lỗi đăng, nguồn và hàng đợi; phân loại theo bằng chứng, không coi thiếu dữ liệu là 0. Ghi ngắn vào data/van_hanh/<ddmm>.md: máy, thời điểm, số kiểm được, lỗi, đã xử lý hoặc còn chặn, nguồn kiểm tra. Không đổi kênh, bật/tắt lịch hoặc xử lý hàng loạt khi chưa có quyết định phù hợp.


2. NGHIÊN CỨU / TĂNG TRƯỞNG — 15:30, một máy phụ trách cả cụm. Đọc kết quả vận hành, số liệu nghiên cứu và thử nghiệm hiện có trên hai máy. Đầu ra: chủ đề, mẫu và nhóm đối chứng, kỳ đo, số liệu, nguồn/ngày, giới hạn dữ liệu, bước đề xuất. Phân biệt quan sát với nguyên nhân; thiếu dữ liệu thì ghi chưa kết luận. Không mở thử nghiệm mới hay nhân rộng khi thử nghiệm hiện tại chưa đủ điều kiện.

3. GEMINI / TÌM KÊNH — nhận chủ đề ưu tiên, trả ứng viên kèm nguồn, thời điểm, lý do và trạng thái kiểm tra. Kiểm tra kênh còn hoạt động, phù hợp nội dung, quyền sử dụng và trùng lặp trước khi đề xuất; kết quả AI là gợi ý, không tự đổi nguồn hay lịch. Khi API hết hạn mức hoặc gặp xác minh nền tảng, dừng và ghi chặn; không vượt giới hạn.

4. QUYẾT ĐỊNH / BÀN GIAO — tập hợp vào Cần quyết hoặc mục theo dõi hiện có, tránh tạo mục trùng. Mỗi việc có một người/máy chịu trách nhiệm, bằng chứng, lựa chọn, phạm vi, rủi ro, quyết định, hạn kiểm lại và trạng thái chờ/đang làm/xong/chặn. Chỉ coi xong khi đã kiểm lại kết quả. Thay kênh, lịch, nhóm thử nghiệm hay áp dụng diện rộng giữ ở trạng thái đề xuất đến khi có quyết định.

5. ĐÁNH GIÁ — theo dõi theo máy, tuổi nick và kỳ đo; so nhóm thử với nhóm đối chứng, ghi cỡ mẫu và trường hợp thiếu số liệu. Kiểm tra lỗi, tồn kho, số nick tăng và kết quả thay đổi; nếu có chặn, quay lại vận hành hoặc đưa Cần quyết. Không thay nhóm đang thử chỉ vì một quan sát ngắn hạn.

VIỆC CẦN XÁC MINH TRƯỚC TRIỂN KHAI: bản nguồn, kho chung và tác vụ cài M1/M2 đang khác; chưa chứng minh đồng bộ bền hay cơ chế chỉ một máy chạy và điều kiện M2 thay thế. Đối chiếu trực tiếp lịch thực cài, nhật ký và bản nguồn trên cả hai máy; thử an toàn chỉ đọc, không chạy bù. Không coi tài liệu này là khóa chống trùng hoặc bằng chứng các lịch đã phối hợp thành công.