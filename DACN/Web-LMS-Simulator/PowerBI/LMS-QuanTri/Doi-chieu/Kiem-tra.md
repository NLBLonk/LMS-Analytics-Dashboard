# Báo cáo kiểm tra LMS

## Dữ liệu đối chiếu

Thời điểm hoạt động cuối là 12/11/2026. Mười bảng gốc trong lms_simulation đi qua 19 truy vấn ODBC chỉ đọc. Chín truy vấn bổ sung tạo các tập dữ liệu phân tích từ cùng nguồn. Các bảng còn lại thuộc nhóm tham số và nhóm phân tích. Dữ liệu gốc của thầy không được sửa.

| Chỉ tiêu | Kết quả đối chiếu |
|---|---:|
| Sinh viên sau khi ưu tiên vai trò giảng viên | 2.958 |
| Giảng viên phân biệt | 24 |
| Lớp học phần | 173 |
| Hoạt động dạy học sau khi bỏ liên kết tổng | 6.442 |
| Bản cuối đã gửi | 59.833 |
| Bài gửi đúng hạn / bài gửi có hạn | 42.065 / 53.869 |
| Lượt Quiz kết thúc / lượt hợp lệ | 6.693 / 6.712 |
| Tổng sự kiện học tập | 66.545 |
| Lượt phải nộp đã đến hạn | 92.856 |
| Đúng hạn / trễ / chưa nộp trong tập kỳ vọng | 41.935 / 11.494 / 39.427 |
| SV đồng thời cao nhất tại các mốc 15 phút | 439 |
| Dòng điểm thiếu cặp ghi danh | 44 |
| Tài khoản thiếu trong tệp nguồn | 1 |

Chênh lệch giữa hai số đúng hạn đến từ mẫu số. Trang Bài tập tính KPI theo bài thực sự đã gửi và có hạn. Biểu đồ kỳ vọng xét tất cả người học đủ điều kiện vào ngày hạn, kể cả chưa gửi, chỉ tính hạn từ lúc ghi danh đến mốc tham chiếu.

## Mốc tham khảo

Trên các lớp có ít nhất 10 lượt nộp hợp lệ kèm hạn, phân vị 25, 50 và 75 của tỷ lệ đúng hạn là 68,97%, 79,16% và 87,91%. Dùng 69% làm ranh giới đỏ và 80% làm mục tiêu ban đầu. Các ngưỡng khác là đề xuất vận hành và tham số mô phỏng, chưa được kiểm định như tiêu chuẩn học vụ. Giá trị ban đầu của điểm sức khỏe là 54,5/100. Không xem đây là đánh giá chính thức. Lớp cũ vẫn nằm trong mẫu số khi chọn toàn kỳ.

## Kiểm tra kỹ thuật

- Power BI Desktop nhận 52 bảng, 23 quan hệ và 4 vai trò. Bộ máy DAX đã chạy 407 biểu thức theo nhóm trên mô hình trước nạp. Sau nạp đã kiểm tra thêm 25 chỉ số tổng hợp, trong đó có tỷ lệ đúng hạn 78,1%, Quiz kết thúc 99,7% và 45 ngoại lệ.
- Đối chiếu cột và đọc trọn 19 truy vấn trên MariaDB bằng ODBC 64-bit. Tập theo dõi có 130.251 dòng sinh viên, lớp và tuần. Hạn nộp và thời gian Quiz chuẩn hóa UTC+7. Lần Refresh đầu có thể mất vài phút.
- Kiểm tra cấu trúc PBIR, tham chiếu trang, tài nguyên và hình học 551 thành phần trên 14 trang. Mô phỏng phép co theo khung 1366 × 768, 1536 × 864 và 1920 × 1080. Kiểm tra này chỉ đảm bảo các khung nằm trong trang, chưa kiểm thử thủ công mọi nhãn trên cả ba kích thước. Một số bảng cần cuộn ngang để đọc tên dài.
- Tổ chức trang dọc theo thanh bên và các tab. Dùng nút Clear all slicers của Power BI thay cho bookmark đặt lại. Dùng bộ lọc trực tiếp cho các nhóm nghiệp vụ. Phân bố điểm dùng bảng P25/P50/P75 để giữ biểu đồ gốc. Hồ sơ lớp dùng tỷ lệ 16:9, khi in hãy chọn A4 ngang và thu vừa trang.
- Thiếu lịch thi, mã khoa, hình thức ghi danh cụ thể, lịch sử can thiệp và log hệ thống. Chưa thể quy kết nguyên nhân, xác nhận thời gian bảo trì an toàn hay đánh giá hiệu quả can thiệp. Không sử dụng số giả cho các trường thiếu.
- Phân quyền là vai trò mẫu trong mô hình. Cần thử với người xem thật và thiết lập ánh xạ cố vấn/lớp nếu triển khai ra ngoài môi trường đồ án.

## Kiểm tra sau khi lưu và mở lại

Bộ nhớ đệm cục bộ giữ được dữ liệu sau khi đóng và mở lại Power BI Desktop. Bảng việc ưu tiên hiển thị đủ tên lớp, việc cần xử lý, số ngày chờ và điểm ưu tiên. Kiểm tra nhóm trong mô hình cho ra 168 ô thứ và giờ, 13 mốc tuần, 10.590 cặp SV và lớp, 2.958 SV duy nhất và 6 nhóm ngoại lệ. Đã kiểm tra được 4 vai trò trong mô hình cục bộ bằng cách đếm dòng, không xuất danh tính.

| Vai trò | Hồ sơ SV | Lớp có tên giảng viên | Dòng theo dõi tuần |
|---|---:|---:|---:|
| Quản trị viên | 2.958 | 162 | 130.251 |
| Khoa | 2.958 | 162 | 130.251 |
| Cố vấn học tập | 2.958 | 0 | 130.251 |
| Kỹ thuật | 0 | 0 | 0 |

Khi triển khai, cần thêm ánh xạ người dùng với đơn vị hoặc lớp trước khi cấp quyền cho cố vấn và khoa. Bảng phân quyền hiện chỉ tách theo loại vai trò. Dữ liệu mô phỏng và các ngưỡng cảnh báo không dùng làm căn cứ quyết định học vụ.
