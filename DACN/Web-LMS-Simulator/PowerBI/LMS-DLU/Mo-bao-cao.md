# Phân tích LMS · Trường Đại học Đà Lạt

## Mở dự án

1. Nếu dùng bản ZIP, giải nén toàn bộ thư mục LMS-DLU. Giữ LMS.pbip cùng cấp với LMS.Report và LMS.SemanticModel.
2. Mở LMS.pbip bằng Power BI Desktop. Chọn Home → Refresh để nạp dữ liệu từ MariaDB đang chạy trên máy.
3. Khi Power BI hỏi quyền truy cập, chọn Database và dùng tài khoản có quyền SELECT trên 10 bảng nghiệp vụ của lms_simulation. Chỉ nhập mật khẩu trong hộp thoại Power BI. Kiểm tra các truy vấn SELECT ở Doi-chieu/Nguon.sql trước khi cho phép chạy truy vấn gốc.
4. Nếu cần một tệp riêng để trình chiếu sau khi nạp dữ liệu, chọn File → Save As → Power BI Desktop (*.pbix). Tệp này có thể chứa dữ liệu đã nạp, chỉ chia sẻ trong phạm vi được phép.

Nguồn Import dùng MariaDB ODBC 3.2 Driver 64-bit, 127.0.0.1, cổng 3306, cơ sở dữ liệu lms_simulation. Sau khi chạy mô phỏng trên web, bấm Refresh để cập nhật báo cáo. Tài khoản và mật khẩu không đi kèm dự án.

## Phạm vi giai đoạn 1

Trang quy chuẩn dùng sáu thẻ, hai biểu đồ và nhãn ngày lấy từ mô hình. Nền trang chứa các thành phần đồ họa tĩnh. Xem-truoc.png và Quy-chuan-LMS.pdf minh họa số liệu lúc thiết kế, không tự cập nhật. DLU-LMS.json là theme dùng lại cho các trang sau. Doi-chieu/Chi-so.dax ghi công thức và giải thích cách tính. Dự án chưa áp dụng phân quyền theo dòng.

Khi kiểm tra dữ liệu, ưu tiên vai trò giảng viên nếu cùng một tài khoản có cả hai vai trò. Chỉ tính bản nộp mới nhất đã gửi. Mốc ngày dùng hoạt động gần nhất theo giờ Việt Nam. Các chỉ số có thể thay đổi sau khi chạy mô phỏng.

## Tham khảo

Xem hướng dẫn Microsoft về [dự án Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) và [kết nối ODBC](https://learn.microsoft.com/en-us/power-query/connectors/odbc). [Biểu trưng Trường Đại học Đà Lạt](https://dlu.edu.vn/wp-content/uploads/2023/06/cropped-DLU-Logo-full-New-192x192.png) lấy từ trang của trường.