# Phân tích LMS · Đại học Đà Lạt

## Mở và cập nhật

Giữ nguyên cấu trúc thư mục và mở **LMS.pbip** trong Power BI Desktop. Nếu mở từ tệp nén, giải nén toàn bộ trước. Chọn **Home → Refresh** sau mỗi đợt mô phỏng. Báo cáo dùng chế độ Import và trình điều khiển MariaDB ODBC 3.2 64-bit trên máy có MariaDB tại 127.0.0.1, cổng 3306, cơ sở dữ liệu lms_simulation. Nếu được hỏi, chọn Database và nhập tài khoản có quyền SELECT. Để trống phần tùy chọn. Không đưa mật khẩu vào các tệp báo cáo.

Dùng các tab dưới màn hình để đổi trang. Trong chế độ soạn thảo có thể giữ Ctrl khi bấm nút điều hướng. Chọn **Xóa bộ lọc** để đặt lại các slicer trên trang hiện tại. Nếu còn bộ lọc riêng, kiểm tra cả trang **Tham số** và khung Filters. Để xem lớp, nhấp phải tên lớp trong một bảng và chọn **Drill through → Hồ sơ lớp**. Tương tự, nhấp phải tên sinh viên trên **Cần hỗ trợ** để mở **Hồ sơ SV**. Trở về qua nút mũi tên. Xuất từng bảng qua dấu ba chấm và lệnh Export data khi quyền truy cập cho phép.

## Đọc các chỉ số

- Thẻ lớn dùng phạm vi đã chọn. Dòng thay đổi so hai cửa sổ 30 ngày kết thúc vào ngày cuối có hoạt động trong phạm vi thời gian. Trang nguy cơ so với 7 ngày trước. Dải nhỏ là 12 tuần cho chỉ số có đủ dữ liệu theo thời gian. Với cấu hình cố định, thẻ hiển thị phạm vi thay cho biến động. Dấu gạch ngang là thiếu dữ liệu phù hợp.
- Chỉ số có mục tiêu dùng ✓ khi đạt, ! khi cần theo dõi và × khi vượt ngưỡng xấu. Các ngưỡng và trọng số chính đặt tại trang Tham số. Khi không chọn giá trị, số trong ngoặc là mặc định. Đặt mức cảnh báo cao lớn hơn mức cần theo dõi. Không đặt cả nhóm trọng số về 0.
- Năm sự kiện bám ngày của từng nghiệp vụ. Học kỳ lấy từ danh mục, mã khóa nhận diện theo chuỗi K và hai chữ số trong tên lớp. Nhóm môn tách theo phần trước dấu gạch ngang. Cần thêm lịch đào tạo và mã môn chính thức để đối chiếu đúng kỳ tương ứng. So sánh theo tháng và năm dương lịch thay thế khi thiếu lịch. Mức sử dụng dựa vào bài nộp và Quiz, không thể suy ra lượt đăng nhập, lượt đọc tài liệu, công suất thật hoặc lỗi máy chủ.
- Thời gian chấm là khoảng giữa lúc nộp và cập nhật điểm hiển thị hợp lệ theo cặp hoạt động và người học. Lần sửa điểm có thể làm tăng thời gian này. Tỷ lệ đạt lấy điểm tổng hợp lệ, so với mức giả lập 5/10 có thể thay đổi. Mức mặc định này không phải quy định học vụ của trường. Điểm Quiz theo lần làm là điểm thô. So sánh trong cùng đề.
- Mỗi lớp ở trang hỗ trợ được xét theo 13 mốc tuần gần nhất của toàn bộ dữ liệu, độc lập với năm sự kiện. Không hoạt động tính từ lần học cuối hoặc ngày ghi danh. Điểm nguy cơ của một SV là điểm cao nhất giữa các lớp được chọn. Phần thiếu bài xét bài có hạn từ khi ghi danh. Điểm chưa chấm không bị phạt ở yếu tố điểm. Thành phần Quiz đạt mức tối đa ở ba lượt dở. Cần kiểm tra ngày kết thúc lớp trước khi liên hệ. Thiếu lịch sử can thiệp nên thay đổi nhóm chỉ phản ánh diễn biến của dữ liệu.
- Các bảng kiểm kê và ngoại lệ dùng toàn nguồn. Các ngoại lệ có thể trùng đối tượng. Mốc nạp báo cáo khác lịch nạp ETL của nhà trường. Bộ lọc năm không thay đổi các chỉ số cấu hình tĩnh.

## Bảo vệ dữ liệu

Bản dự án không cung cấp mật khẩu. Bản PBIX hoặc bộ nhớ đệm sau Refresh chứa dữ liệu cấp người học. Chỉ lưu nội bộ và không gửi bản chứa tên cho người không được phép. Bốn vai trò có sẵn để thử qua **Modeling → View as**. Kỹ thuật bị chặn bảng danh tính, phân công và lịch sử nguy cơ. Cố vấn bị chặn tên giảng viên. Khoa và Quản trị viên xem đầy đủ. Chưa có bảng ánh xạ tài khoản với lớp, khoa hoặc cố vấn nên hai vai trò có quyền xem sinh viên chưa được giới hạn theo từng lớp. Chưa gán người dùng trên dịch vụ. Vai trò không bảo vệ bản tệp cục bộ khi người nhận có quyền sửa. Xem [hướng dẫn RLS của Microsoft](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security).

## Kịch bản demo 5 phút

1. **0:00 – 0:45** Mở Tổng quan, kiểm tra ngày tham chiếu, so sánh các tỷ lệ, chọn một học kỳ.
2. **0:45 – 1:30** Chọn lớp có cảnh báo, mở hồ sơ lớp và giải thích năm tiêu chí thiết kế.
3. **1:30 – 2:20** Mở Bài tập, chọn nhóm tồn trên 14 ngày. Giải thích hạn gốc, bài nộp lại và điểm ẩn.
4. **2:20 – 3:05** Mở Nhịp hoạt động và Trắc nghiệm, so sánh giờ đông với công suất giả định.
5. **3:05 – 4:10** Xem Điểm số, thay mức đạt trong Tham số. Chỉ mở hồ sơ sinh viên khi người xem được phép và tránh trình chiếu họ tên trước công chúng.
6. **4:10 – 5:00** Mở Chất lượng, chỉ ra ngoại lệ, xóa bộ lọc và kết luận bằng một việc cụ thể cần giao cho khoa hoặc kỹ thuật.

## Tài liệu đi kèm

[DAX](Doi-chieu/Chi-so.dax) · [SQL chỉ đọc](Doi-chieu/Nguon.sql) · [Bố cục, trường và kiểm thử](Doi-chieu/Dac-ta.md) · [Đối chiếu](Doi-chieu/Kiem-tra.md). Tham khảo [dự án PBIP](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [trình kết nối ODBC](https://learn.microsoft.com/en-us/power-query/connectors/odbc), [nút xóa bộ lọc](https://learn.microsoft.com/en-us/power-bi/create-reports/buttons-apply-all-clear-all-slicers) và [biểu trưng Trường Đại học Đà Lạt](https://dlu.edu.vn/wp-content/uploads/2023/06/cropped-DLU-Logo-full-New-192x192.png).