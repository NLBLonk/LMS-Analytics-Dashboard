# Kịch bản trình diễn khoảng 5 phút

## 1. Giới thiệu dữ liệu

Mở Tổng quan. Nêu mục tiêu theo dõi hoạt động LMS để phục vụ quản trị. Chỉ ra nhãn kết nối và công tắc Chạy thử. Trong 2.984 tài khoản, 2.972 có ghi danh sinh viên. Sau khi xếp 14 tài khoản kiêm giảng viên vào danh sách giảng viên, web hiển thị 2.958 sinh viên và 24 giảng viên. Hai tài khoản còn lại không có hai vai trò này. Bốn bảng nghiệp vụ ban đầu có tổng cộng 260.882 dòng. Biểu đồ thời gian đếm dòng theo ngày nghiệp vụ, không bao gồm các dòng thiếu ngày.

## 2. Một sinh viên, bốn sự kiện

Vào **Mô phỏng sự kiện**, chọn **Trình diễn 4 bước** rồi nhấn **Bắt đầu**. Nếu đang chạy thử, chờ ứng dụng nạp bản chụp. Cùng một sinh viên được ghi danh, nộp bài, hoàn thành Quiz rồi nhận điểm bài tập. Xem giờ thực hiện từng bước trong bảng sự kiện. Lượt Quiz trình diễn kéo dài một giây để minh họa trình tự. Nên bật Chạy thử khi giới thiệu để lượt này không ảnh hưởng đến thống kê tốc độ làm Quiz.

Mở Tổng quan và chuyển bộ chọn biểu đồ sang Sự kiện mô phỏng. Chỉ vào bảng thay đổi. Mỗi bảng tăng một dòng trong kịch bản này. Nếu cập nhật điểm đã có, số bản ghi điểm có thể không tăng. Chạy thử không ghi lịch sử vào MariaDB.

## 3. Chứng minh bằng SQL

Nếu cần ghi thật vào lms_simulation, kiểm tra tại Cấu hình hệ thống. Ghi KPI ban đầu, tắt Chạy thử và xác nhận, sau đó chạy lại chế độ Trình diễn. Lưu mã phiên. Chạy sql/verify_data.sql trên bản mô phỏng. Chọn bộ lọc ngày bao gồm ngày mới và làm mới bản sao báo cáo theo [hướng dẫn BI](BI.md). Nếu chưa có workbook kết nối, chỉ trình bày kết quả SQL đã kiểm chứng.

## 4. Kiểm tra chất lượng

Vào Chất lượng dữ liệu, nhấn Xem trước. Xem bảng Nguồn điểm, phân biệt điểm đã có, điểm giả lập, điểm ghi qua web và điểm chưa chấm. Chỉ ra các bản ghi ChuaCham bị loại khỏi điểm trung bình. Xem lịch mới trong Cấu hình hệ thống.

## 5. Kiểm tra kết quả

Quay lại Tổng quan, xem các sự kiện gần nhất và so sánh số liệu trước và sau mô phỏng. Bật lại Chạy thử.

Có thể trình diễn thêm chu kỳ tự động 10 giây, 1–5 sự kiện, 10% ghi danh, 40% nộp bài, 30% Quiz và 20% điểm. Thử Tạm dừng, Tiếp tục và Dừng. Giải thích sự khác nhau giữa sự kiện thành công, bị bỏ qua và thất bại.
