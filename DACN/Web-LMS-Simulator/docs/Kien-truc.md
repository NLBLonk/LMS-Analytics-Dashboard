# Kiến trúc và quy tắc dữ liệu

Trình duyệt dùng HTML, CSS, JavaScript, Chart.js và Lucide. Flask cung cấp JSON dưới /api, kèm cờ ok và data hoặc error. Mỗi POST từ trình duyệt dùng mã CSRF trong phiên, mã yêu cầu riêng và xác nhận khi ghi. Phiên đăng nhập sử dụng HTTP Basic nếu có ADMIN_PASSWORD. Dữ liệu hiển thị chỉ dùng mã sinh viên. Không lưu thông tin đăng nhập vào nhật ký.

## Luồng ghi

app.py nhận yêu cầu và kiểm tra đầu vào. services/validator.py chuẩn hóa tham số. simulators/lms.py thực hiện bốn nghiệp vụ trên cùng lớp dữ liệu database.py. Mỗi lệnh thủ công hoặc chu kỳ là một giao dịch. Trong MariaDB, khóa GET_LOCK tuần tự hóa ghi và kiểm tra tên đích, tài khoản, bảng InnoDB. Các tham số dữ liệu đi qua placeholder. Chỉ tên bảng và cột cố định mới được đưa vào câu SQL.

services/engine.py quản lý một luồng nền, khóa khởi động và trạng thái trong một tiến trình. Tải lại trang không tạo luồng mới. Tạm dừng có hiệu lực sau chu kỳ hiện tại. Chu kỳ mặc định 10 giây, 1–5 sự kiện, tỷ lệ 10/40/30/20. Khi xử lý từng mục, máy chủ đọc giờ Việt Nam (UTC+7) từ config.now(). Thời gian tạm dừng chỉ bị trừ khi tính thời lượng chạy. Các giá trị time và speed từ cấu hình cũ được bỏ qua. Chế độ hàng loạt ghi theo nhóm tối đa 50, có thể dừng giữa các nhóm. Khi lỗi, nhóm đang mở được rollback, các nhóm đã commit còn nguyên. Không chạy nhiều bản Flask trỏ cùng mô hình. Nếu máy chủ bị tắt cưỡng bức giữa phiên, cần kiểm tra trạng thái phiên dang dở trước khi tiếp tục.

Chạy thử thủ công chỉ tính giá trị đề xuất. Chạy thử tự động chụp 10 bảng sang SQLite trong RAM để nghiệp vụ sau đọc được kết quả của nghiệp vụ trước. Khởi tạo bản chụp có thể mất vài giây tùy mạng và dung lượng. Kết quả gần nhất ở bộ nhớ máy chủ, không xuất hiện trong nhật ký bền vững. Hệ thống không tự chuyển sang DEMO khi đang ghi MariaDB.

## Ngữ nghĩa nghiệp vụ

- Sinh viên có ít nhất một ghi danh LaSinhVien=1 và không có ghi danh LaGiangVien=1 ở bất kỳ lớp nào. Áp dụng khi tra cứu, đếm sĩ số và chọn người để mô phỏng. Giữ nguyên vai trò lưu trong dữ liệu lịch sử. Kiểm tra cặp người dùng và lớp, trạng thái hoạt động và thời hạn hiệu lực. Sinh viên mới hoàn toàn chưa có vai trò trong dữ liệu không nằm trong danh sách.
- Bài cá nhân theo assign, số lần bắt đầu từ 0. Bản nháp được cập nhật tại chỗ khi nộp. Nộp lại tạo dòng mới và bỏ cờ mới nhất ở dòng trước. Hạn gốc đối chiếu epoch. Web chỉ mô phỏng bài cá nhân. Khi chuẩn hóa nền, bản ghi bài nhóm có thể được bổ sung mã nhóm và người đại diện cùng lớp.
- Quiz dùng inprogress và finished, lần đầu bằng 1. Không mở hai lượt đồng thời. Không có ngân hàng câu hỏi, thang điểm mục Quiz làm giới hạn giả lập cho điểm thô, mặc định 10 khi thiếu giới hạn. Không có cấu hình giới hạn lượt của Moodle trong 10 bảng.
- Mục điểm định lượng loại mod, kiểu 1, gắn hoạt động hoàn thành. Không ghi điểm bị loại trừ hoặc ẩn. Quy đổi 10 × (điểm − tối thiểu) / (tối đa − tối thiểu). Cập nhật đúng cặp mục điểm và sinh viên.
- Sáu hồ sơ hành vi trong simulators/student_behavior.py là giả định. Hạt giống giữ lựa chọn ổn định trên cùng dữ liệu và trình tự. Thời điểm chạy có thể ảnh hưởng đến tình trạng ghi danh và hạn nộp.
- Bảng Ngay bắt đầu 26/07/2024, năm-tháng YYYY-MM, thứ 1–7 từ thứ Hai. services/dates.py mở rộng đến ngày sự kiện trước khi ghi. Chất lượng dữ liệu kiểm tra khoảng trống lịch bên trong.
- Chất lượng dữ liệu tính NULL trên tổng số ô, kiểm tra khóa nghiệp vụ và tham chiếu. Chỉ điền ngày có điểm dựa vào epoch hoặc hoạt động đã hoàn tất. Việc gán sinh viên đòi hỏi bài cá nhân đã nộp, ghi danh phù hợp và không trùng. Mục điểm cần liên kết duy nhất cùng lớp, loại và tên. Quy tắc này áp dụng cho nút Bổ sung trên web. Công cụ complete_dashboard.py chuẩn hóa nền trước phiên đầu tiên theo [quy ước dashboard](BI.md). Mỗi sự kiện mới phải có đủ trường nghiệp vụ. Các trường vòng đời phiên như thời gian hoàn tác vẫn được phép trống.

## Truy vết và hoàn tác

PhienMoPhong lưu cấu hình, thời gian và số đếm trước/sau. NhatKyMoPhong lưu sự kiện. BanGhiMoPhong lưu khóa, ảnh trước/sau, phương pháp và giờ thay đổi. Phiên IMPUTE là lịch sử bổ sung. Đếm lần ghi có thể lớn hơn số sự kiện vì một sự kiện có thể mở rộng lịch và cập nhật dòng cũ.

Chỉ phiên có thay đổi mới nhất còn hiệu lực được hoàn tác. Duyệt từ cuối về đầu, so sánh dòng hiện tại với ảnh sau, phục hồi dòng cũ hoặc xóa đúng dòng phiên tạo. Khóa ngoại và transaction bảo vệ khi có phụ thuộc. Nếu dữ liệu đã thay đổi bên ngoài, dừng và rollback toàn bộ yêu cầu. Giữ nhật ký để kiểm toán. Dùng sql/reset_session.sql để xem trước. Không thao tác trực tiếp lên dữ liệu nền từ công cụ khác trong khi chạy.
