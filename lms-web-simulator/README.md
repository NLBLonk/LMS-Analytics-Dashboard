# Web LMS Simulator

Đồ án chuyên ngành, Khoa Công nghệ Thông tin, Trường Đại học Đà Lạt

**Xây dựng dashboard trực quan hóa dữ liệu hệ thống LMS phục vụ công tác quản trị hệ thống LMS**

Nguyễn Lê Bảo Long (2312678), Phạm Thái Ngọc Duy (2312604), Cil Ha Ly Gơs (2312606). Mốc hoàn thành 25/12/2026.

## Chạy trên Windows

1. Máy đã cài đặt chỉ cần nhấp đúp **run.bat**. Giữ cửa sổ máy chủ mở. Truy cập [http://127.0.0.1:5000](http://127.0.0.1:5000).
2. Nếu có hộp thoại đăng nhập, tên là **admin**. Mật khẩu là giá trị ADMIN_PASSWORD bạn đã đặt trong .env, khác với DB_PASSWORD. Không gửi tệp này qua chat hoặc Git.
3. Mỗi lần tải lại trang bắt đầu ở **Chạy thử**. Nút Bắt đầu trên Tổng quan dùng cấu hình mặc định. Trong Mô phỏng sự kiện, chọn Trình diễn để xem bốn sự kiện liên kết. Chạy thử không ghi vào cơ sở dữ liệu, Tableau và Power BI sẽ không thấy các thay đổi dự kiến.
4. Muốn lưu, tắt Chạy thử, xác nhận rồi thực hiện nghiệp vụ. Xem kết quả ở Tổng quan hoặc ngay trong biểu mẫu vừa dùng. Dừng phiên trước khi đóng cửa sổ máy chủ bằng Ctrl+C.

Trên máy mới dùng Python 3.11 trở lên (đã thử 3.14), bỏ qua .venv, .env, logs, runtime và tệp bộ nhớ đệm khi sao chép. Chạy **setup.bat** một lần có mạng để tạo môi trường và cài requirements.txt. Có thể dùng `python -m venv .venv` và `.venv\Scripts\python.exe -m pip install -r requirements.txt`. Chart.js và Lucide được lưu cục bộ. Có thể chạy trực tiếp `.venv\Scripts\python.exe app.py`.

## Hai nguồn dữ liệu

- **DEMO** dùng USE_MARIADB=false. Ứng dụng tự tạo runtime/demo.sqlite từ dữ liệu tổng hợp. Phiên mẫu minh họa có lịch sử trong SQLite. Không đưa dữ liệu này vào báo cáo của trường.
- **MariaDB** dùng USE_MARIADB=true. Cấu hình DB_HOST, DB_PORT, DB_USER, DB_PASSWORD và DB_NAME=lms_simulation trong .env. Dùng tài khoản riêng có quyền tối thiểu. Không sử dụng root để chạy Flask. Sau khi sửa cấu hình kết nối, khởi động lại ứng dụng. Giữ DRY_RUN=true. Giao diện luôn khởi động an toàn kể cả khi khai báo sai giá trị này.
- Nếu kết nối bị mất, tác vụ dừng ghi. Kiểm tra dịch vụ và Tailscale, nhấn Kiểm tra kết nối. Kiểm tra các sự kiện gần nhất và số đếm SQL trước khi chạy phiên mới. Không tự phát lại giao dịch có kết quả chưa rõ.
- APP_HOST và APP_PORT mặc định là 127.0.0.1 và 5000. Chạy Web trên máy Long, đặt DB_HOST thành IP Tailscale hoặc tên máy Duy khi dùng máy Duy làm máy chủ. Tài khoản MariaDB phải được máy chủ cho phép từ đúng địa chỉ máy Long. Không mở rộng quyền ra mọi máy. Chỉ cần kết nối cơ sở dữ liệu qua Tailscale, có thể giữ Web cục bộ.
- Nếu mở web cho người khác, bắt buộc ADMIN_PASSWORD mạnh, kết nối được mã hóa và kiểm soát người truy cập. Ứng dụng dùng một tài khoản quản trị và một tiến trình Flask cho đồ án. Không công khai cổng Flask hoặc MariaDB ra Internet.

## Chuẩn bị một máy chủ mới

**Không chạy lại trên máy đã có lms_simulation.** Lệnh chuẩn bị dừng nếu database đích tồn tại. Trên máy chủ mới cần sẵn nguồn lms_cntt_du_lieu_thay_v2 có 10 bảng như tài liệu. Quản trị viên có thể chạy sql/inspect_schema.sql sau khi chọn đúng nguồn, chỉ lấy metadata và thống kê. inspect_db.py yêu cầu tài khoản riêng được đọc nguồn. Tài khoản vận hành không cần quyền đó.

Đặt thông tin tài khoản chuẩn bị có quyền SELECT trên nguồn, tạo database, bảng và cấp quyền vào .env riêng trước khi chạy `.venv\Scripts\python.exe prepare.py --create`. Script dùng sql/setup_simulation.sql và sql/support.sql, khôi phục khóa ngoại, so sánh số dòng, tạo tài khoản ứng dụng giới hạn theo máy khách và thay DB_USER, DB_PASSWORD trong .env. DDL của MariaDB có thể tự commit. Nếu gián đoạn, quản trị viên cần kiểm tra bản sao dở dang. Script không xóa hay ghi đè database cũ. Không di chuyển, sửa hoặc nạp trực tiếp .frm, .ibd, db.opt.

## Kiểm thử và tài liệu

- `.venv\Scripts\python.exe -m pytest -q` kiểm tra API, mô phỏng, lịch, dữ liệu thiếu, phục hồi và lỗi kết nối bằng SQLite tạm.
- `.venv\Scripts\python.exe tests\maria_check.py` chỉ khi lms_simulation đang rảnh. Ghi thử trong một transaction rồi hoàn tác, giữ nguyên số dòng. Bộ đếm AUTO_INCREMENT của bảng nhật ký có thể nhảy số.
- Để kiểm tra giao diện, cài tùy chọn `.venv\Scripts\python.exe -m pip install playwright` và dùng Chrome đã cài. Chạy web rồi chạy `.venv\Scripts\python.exe tests\browser_check.py`. Kịch bản dùng chế độ chạy thử.
- [Kiến trúc và dữ liệu](docs/Kien-truc.md) · [Kịch bản bảo vệ](docs/Trinh-dien.md) · [Đối chiếu BI](docs/BI.md) · [Kết quả kiểm tra](docs/Kiem-thu.md).

## Tra cứu danh bạ

Chọn **Sinh viên**, **Giảng viên** hoặc **Lớp học phần** trên thanh bên. Tìm một phần mã bằng số hoặc dùng SV 56, GV 3 để tìm đúng mã. Lớp hỗ trợ mã, tên đầy đủ, tên viết tắt và bộ lọc danh mục. Chọn tên lớp hoặc mã người để mở chi tiết. Dùng nút quay lại của trình duyệt để giữ bộ lọc và số trang.

Danh bạ chỉ đọc. Tài khoản có vai trò giảng viên ở bất kỳ lớp nào chỉ xuất hiện bên Giảng viên. Danh sách sinh viên, sĩ số lớp và mô phỏng sinh viên đều áp dụng quy tắc này. Các lượt ghi danh và hoạt động lịch sử được giữ nguyên. Tên đăng nhập được giữ kín. Điểm trung bình trên hồ sơ tính theo trung bình cộng các điểm hoạt động quy đổi thang 10 đã chấm, bỏ qua điểm bị ẩn hoặc bị loại trừ. Đây là số liệu tham khảo và có thể khác điểm tổng kết chính thức. Chạy thử không thay đổi danh bạ.

## Họ tên trong danh bạ

Chỉ quản trị viên đăng nhập mới nhận họ tên từ NguoiDung.HoTen. Tìm theo mã hoặc một phần họ tên có dấu hoặc không dấu. Luôn kiểm tra mã khi có tên trùng. Nhật ký và CSV sự kiện vẫn dùng mã. Không công khai dữ liệu cá nhân khi trình chiếu hoặc chia sẻ bản sao database.

Bản lms_simulation đã nhập tên không cần đọc lại CSV khi mở web. Với bản sao MariaDB mới, chạy `.venv\Scripts\python.exe import_names.py "đường-dẫn-dlu_user.csv"` để kiểm tra trước. Dùng bản 15 cột theo thứ tự xuất của nhóm. Script chỉ ghép mã duy nhất có tên đăng nhập khớp và đủ hai phần tên. Nếu chỉ vế thứ hai có nhiều từ, script đưa vế đó lên đầu. Trường hợp còn lại giữ thứ tự hai cột. Cần kiểm tra riêng trường hợp tên ghép khác quy ước hoặc chứa số.

Để nhập, đặt DB_SETUP_USER và DB_SETUP_PASSWORD tạm thời trong .env cho tài khoản có quyền ALTER, SELECT, UPDATE trên bản mô phỏng. Giữ tài khoản chạy web riêng, bật ADMIN_PASSWORD, dừng mô phỏng và thêm `--apply` vào lệnh trên. Script chỉ bổ sung trường trống, không ghi đè tên đã có. DDL có thể tự commit. Hai biến thiết lập được xóa sau khi nhập thành công. Nếu lệnh bị gián đoạn, xóa hai dòng này trước khi khởi động web.


## Dữ liệu dashboard

Bản lms_simulation đã chuẩn hóa có 10 bảng nghiệp vụ đầy đủ và cột Diem.NguonDiem. Mở trang Chất lượng dữ liệu để xem số ô NULL, lỗi, khóa trùng, lịch và nguồn điểm. Xem [cách lọc điểm cho dashboard](docs/BI.md). Điểm và thành viên nhóm có phần giả lập, chỉ dùng minh họa.

Chạy `.venv\Scripts\python.exe complete_dashboard.py` để kiểm tra. Với bản nền MariaDB mới đã nhập họ tên, chưa chạy phiên nào, thêm DB_SETUP_USER và DB_SETUP_PASSWORD trong .env, dừng web rồi dùng `--apply` một lần. Script chỉ ghi lms_simulation, cần mariadb-dump. Thử trước trong RAM, lưu bản sao trước khi thay đổi và danh sách khóa, cột thay đổi trong runtime/dashboard-*/. Cột NguonDiem được thêm trước giao dịch ghi dữ liệu vì ALTER TABLE tự commit. Hai biến thiết lập được gỡ sau khi hoàn tất. Nếu có lỗi, kiểm tra và gỡ biến trước khi mở web. Không chia sẻ bản sao chứa thông tin cá nhân. Việc chuẩn hóa nền tách biệt với hoàn tác từng phiên web.


## Sơ đồ dữ liệu

Mở **Mô phỏng & dữ liệu → Sơ đồ dữ liệu** hoặc truy cập `/#erd`. Sơ đồ hiển thị 10 bảng, số bản ghi, khóa chính PK, khóa ngoại FK và 15 quan hệ một – nhiều. Dữ liệu cấu trúc được đọc khi mở trang. Chọn một bảng để xem toàn bộ cột, kiểu dữ liệu và đi đến bảng liên quan. ThongTinDuLieu là bảng độc lập. Dùng **Tải SVG** để lưu sơ đồ tổng quan cho báo cáo. Tệp chỉ có thông tin cấu trúc và số lượng bản ghi.

## Tạo dữ liệu lớp học

Máy chủ lấy giờ Việt Nam (UTC+7) khi xử lý từng mục, kể cả khi tạo hàng loạt, tiếp tục sau khi tạm dừng hoặc xác nhận sau bước xem trước. Nhiều mục có thể cùng giây. Các thiết lập cũ về ngày bắt đầu và tốc độ thời gian được bỏ qua. Hạn nộp bài tập vẫn tính từ lúc tạo.

Mở **Mô phỏng & dữ liệu → Tạo dữ liệu mới**. Mặc định chỉ chọn **Sinh viên** với số lượng 30. Tích từng loại hoặc bấm **Chọn tất cả**, rồi nhập số lượng cho từng loại đã chọn. Tổng mỗi lần tạo từ 1 đến 5.000 mục.

- Để tạo riêng sinh viên hoặc giảng viên, giữ **Chưa gắn vào lớp**. Sau khi lưu, tài khoản xuất hiện trong danh bạ với 0 lớp. Có thể thêm sinh viên vào lớp sau ở trang **Ghi danh**.
- Chọn lớp có sẵn để ghi danh sinh viên hoặc phân công giảng viên ngay khi tạo. Nếu tích **Lớp học phần**, hệ thống tạo lớp mới và phân bổ từng loại dữ liệu đã chọn cho các lớp mới.
- Để thêm người có sẵn, tích **Lớp học phần**, mở **Thành viên có sẵn** và chọn giảng viên, sinh viên theo tên hoặc mã. Mỗi người đã chọn được thêm một lần vào từng lớp mới. Khi chỉ dùng người có sẵn, để trống hai ô **Sinh viên** và **Giảng viên** ở phần tạo tài khoản. Có thể kết hợp cả người có sẵn và tài khoản mới. Tổng số mục mới và lượt thêm thành viên tối đa là 5.000.
- Quiz và bài tập cần một lớp có sẵn hoặc lớp mới. Quiz và bài tập có mục điểm thang 10, ngưỡng đạt 5. Bài tập có hạn mặc định 7 ngày. Khi tích Quiz, nhập **Số câu mỗi Quiz** từ 1 đến 1.000, mặc định 10. Mỗi Quiz trong cùng lần tạo nhận cùng số câu. Mô phỏng chỉ lưu số câu, không tạo nội dung câu hỏi.

Bật **Chạy thử** để kiểm tra trước. Tắt **Chạy thử** và xác nhận khi muốn lưu. 
Trong **Mô phỏng sự kiện**, chế độ tự động và hàng loạt bắt đầu theo thứ tự **Ghi danh → Nộp bài → Làm Quiz → Điểm số**. Các vòng sau lặp lại nghiệp vụ theo tỷ lệ đã chọn. Nhập 0 để bỏ qua một nghiệp vụ. Để thực hiện cả bốn bước trên cùng một sinh viên, chọn **Trình diễn 4 bước**.

Lượt nộp bài tự động ưu tiên sinh viên chưa nộp và bài chưa quá hạn. Khoảng 20% lượt nộp trễ hạn và 15% lượt nộp lại, chỉnh ở `LATE_RATE` và `RESUBMIT_RATE` trong `simulators/student_behavior.py`.

Tổng tỷ lệ từ 1% đến 100%. Khi vượt 100%, chỉ ô vừa nhập giảm về mức còn lại. Nếu tổng dưới 100%, hệ thống chia số lượt theo tỷ lệ tương đối. Ví dụ, 40% nộp bài và 20% Quiz tương ứng 2 lượt nộp bài và 1 lượt Quiz trong mỗi 3 lượt. Nút Bắt đầu trên Tổng quan dùng cấu hình đã lưu. Cấu hình cũ có trộn thao tác tạo dữ liệu sẽ dùng tỷ lệ mặc định 10%, 40%, 30%, 20% và giữ các thông số khác.

Hai trang dùng chung một tiến trình. Hãy hoàn thành hoặc dừng phiên hiện tại trước khi chạy phiên khác. Nếu cần dùng lớp vừa tạo để mô phỏng sự kiện, hãy lưu lớp vào lms_simulation trước. Dữ liệu chạy thử chỉ có trong phiên thử đó.

### Số câu và nguồn dữ liệu Quiz

- HoatDong.SoCauHoi lưu số câu được cấu hình cho lượt mới. Hoạt động khác Quiz có giá trị 0 và nguồn KhongApDung.
- LanLamQuiz.SoCauHoi lưu số câu của đề khi bắt đầu mỗi lượt. Khi nộp, giữ nguyên số câu. Khi làm lại, lấy cấu hình hiện tại. Đây là số câu của đề, không phải số câu đã trả lời.
- NguonSoCauHoi ở mỗi bảng ghi CSV cho dữ liệu đối chiếu từ Moodle, GiaLap cho cấu hình ước tính khi thiếu dữ liệu và MoPhong cho bản ghi mới từ trình mô phỏng. Với Quiz chưa có lượt trong CSV, đặt 1 câu cho điểm danh và 10 câu cho bài khác.
- Để tính giây mỗi câu, chỉ dùng lượt hoàn thành có thời gian kết thúc lớn hơn lúc bắt đầu và số câu dương. Bỏ lượt xem thử và Quiz điểm danh khi xét cảnh báo tốc độ.
- Trên máy mới, sau khi chuẩn hóa dữ liệu và trước khi mô phỏng, chạy `.venv\Scripts\python.exe import_quiz_questions.py` để đối chiếu, sau đó thêm `--apply --prompt` để sao lưu và nhập. Dùng `--csv "đường dẫn tệp"` nếu CSV nằm ở vị trí khác. Bản đã nhập không cần chạy lại.

### Quyền dữ liệu MariaDB

Nếu tài khoản web cần đọc, thêm, sửa và xóa trên tất cả các bảng trong lms_simulation, chạy một lần trong PowerShell tại thư mục Web-LMS-Simulator.

```powershell
& '.\.venv\Scripts\python.exe' '.\cap_quyen_mo_phong.py' --project
```

Lệnh kiểm tra quyền hiện tại trước khi yêu cầu tài khoản quản trị. Mật khẩu nhập ẩn và không lưu vào .env. Quyền gắn với tài khoản MariaDB của web, không cấp quyền quản trị máy hay quyền thay đổi cấu trúc bảng. Khi đã đủ quyền thì không cần chạy lại.
