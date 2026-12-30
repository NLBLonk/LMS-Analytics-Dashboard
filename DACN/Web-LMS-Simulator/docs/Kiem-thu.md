# Biên bản kiểm tra Web LMS Simulator

Môi trường Windows, Python 3.14.7, Flask 3.1.3, MariaDB 12.3.3 trên máy cục bộ. Khảo sát nguồn bằng phiên SQL chỉ đọc. Đích lms_simulation đã được khởi tạo riêng bằng prepare.py. Khóa chính, khóa ngoại, chỉ mục, kiểu cột, mặc định và giá trị rỗng được kiểm tra bằng sql/inspect_schema.sql. Các khóa chính nghiệp vụ do ứng dụng cấp theo giá trị lớn nhất hiện có, không dựa vào AUTO_INCREMENT của nguồn.

| Bảng | Nguồn | Bản sao ban đầu |
|---|---:|---:|
| NguoiDung | 2.984 | 2.984 |
| LopHocPhan | 173 | 173 |
| Ngay | 840 | 840 |
| HoatDong | 6.442 | 6.442 |
| GhiDanh | 10.850 | 10.850 |
| NopBai | 79.384 | 79.384 |
| LanLamQuiz | 6.735 | 6.735 |
| MucDiem | 2.725 | 2.725 |
| Diem | 163.913 | 163.913 |
| ThongTinDuLieu | 14 | 14 |
| Tổng | 274.060 | 274.060 |

Các bảng nguồn thực tế dùng utf8mb4_uca1400_ai_ci theo SHOW CREATE TABLE, khác với thông tin trong db.opt. Bản sao giữ cấu trúc cột và collation của từng bảng. Database đích có mặc định utf8mb4_unicode_ci.

## Giải thích số liệu trước khi chuẩn hóa

- Ngay liên tục từ 26/07/2024 đến 12/11/2026. ThuTrongTuan theo ISO từ 1 đến 7. NamThang có dạng YYYY-MM.
- Trong 10.850 lượt ghi danh, 10.613 lượt có LaSinhVien=1, tương ứng 2.972 tài khoản phân biệt. Loại 14 tài khoản kiêm giảng viên khi hiển thị và mô phỏng sinh viên, còn 2.958 sinh viên và 24 giảng viên. Tổng số dòng GhiDanh không phải số sinh viên.
- 127.132 dòng Diem thiếu ngày cập nhật đều thiếu điểm chính thức và không có epoch dương để suy ra ngày.
- 3.662 dòng NopBai thiếu người dùng gồm 3.629 dòng ở hoạt động nhóm và 33 dòng ở hoạt động cá nhân trạng thái new.
- 173 dòng MucDiem thiếu hoạt động gồm 166 mục course và 7 mục manual. Không có mục mod thiếu liên kết.
- Theo quy tắc thận trọng, bản sao ban đầu không có dòng đủ căn cứ để tự điền. Không ép NULL thành 0. Kiểm tra dương tính cho điền ngày, tính tái lập và hoàn tác trên bộ dữ liệu mẫu độc lập.

## Phạm vi đã xác minh

- Flask Test Client và pytest trên SQLite tạm kiểm tra API, chống gửi lặp, CSRF, chặn nguồn và root, bốn nghiệp vụ, giới hạn điểm, lượt làm, chất lượng, phiên, lịch năm nhuận, tạm dừng, tiếp tục, dừng, chế độ chạy thử, lỗi mất kết nối giả lập và rollback.
- tests/maria_check.py thực hiện bốn nghiệp vụ trong một giao dịch InnoDB, kiểm tra số lượng tăng đúng, hoàn tác rồi rollback toàn bộ giao dịch. Dữ liệu và số dòng nhật ký không đổi.
- tests/browser_check.py dùng Chrome và Playwright để kiểm tra 8 trang điều hành, nghiệp vụ và cấu hình cùng đường dẫn cũ, biểu đồ, xem trước, bộ lọc thời gian, kiểm tra cấu trúc, chạy thử trình diễn và lỗi console. Đã kiểm tra Tổng quan ở 1366 × 768, 1536 × 864, 1920 × 1080 và 390 × 844. Các trang còn lại được kiểm tra ở 1366 và 390 px.
- Bổ sung 2 bài kiểm tra danh bạ cho tìm kiếm, phân trang, lọc lớp và vai trò kép. Tổng cộng 10 bài pytest đạt. Kiểm thử riêng 3 trang danh bạ bằng tests/directory_check.py trên Chrome ở 1366 × 768 và 390 × 844. Chrome không ghi nhận lỗi console trong kịch bản tự động.
- Chạy thử 5.000 sự kiện trên bản chụp trong RAM với seed 42. Cả 5.000 thành công, 0 lỗi và 0 bỏ qua. Quét sau lô không có liên kết hỏng, khoảng trống lịch hay nhóm trùng khóa nghiệp vụ đã kiểm tra. Số bản ghi và nhật ký trên MariaDB giữ nguyên. Đã chạy sql/verify_data.sql và sql/reset_session.sql trên bản sao.

## Chưa kiểm chứng

Chưa có workbook Tableau hay Power BI trong thư mục DACN. Chưa đo đường kết nối tới máy Duy qua Tailscale, đồng bộ BI, lịch refresh hoặc phản ứng khi ngắt mạng vật lý giữa giao dịch. Không dùng kết quả kiểm thử cục bộ để khẳng định hoạt động trên máy khác.


## Bản nền dashboard sau chuẩn hóa

Đã kiểm tra 10 bảng nghiệp vụ ngày 17/12/2026. Tổng số ô NULL từ 626.746 còn 0. Số dòng HoatDong tăng từ 6.442 lên 6.615 để liên kết mục tổng kết và thủ công. Số dòng chín bảng còn lại không đổi. Không phát hiện lỗi tham chiếu, trùng khóa nghiệp vụ, ngày thiếu, lỗi thang điểm hoặc sai ngày so với epoch theo các truy vấn hiện hành.

Lô thử trên RAM gồm 5.000 sự kiện thành công, 0 bỏ qua, 0 lỗi, không có giảng viên được chọn làm sinh viên. Đối chiếu sau chạy không phát sinh ô NULL trong 10 bảng. Đã thử ghi, hoàn tác rồi rollback giao dịch kiểm tra trên lms_simulation. Đã thử chuyển điểm ChuaCham thành MoPhong và hoàn tác trên bản chụp.
