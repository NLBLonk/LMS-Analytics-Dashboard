# Sổ tay phân tích LMS

Mỗi tọa độ dùng đơn vị px từ góc trái trên. Trục Category hoặc Rows, giá trị Y hoặc Values, nhóm Series hoặc Columns. Biểu đồ lọc chéo theo thiết lập mặc định. Màu xanh đậm biểu thị nhóm chính, màu nhạt cho nhóm so sánh. Cột tổng hợp trong bảng có thể sắp lại bằng cách nhấp tiêu đề.

## 1. Tổng quan hệ thống
Quản trị LMS  ·  Theo dõi hoạt động, kết quả học tập và những lớp cần hỗ trợ.

Tỷ lệ đạt dùng ngưỡng mô phỏng. Chỉ số sức khỏe bỏ thành phần thiếu mẫu số.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Thẻ | 1555, 23 · 340 × 44 | Values = Chọn kỳ |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 249 × 59 | Values = Số · Điểm sức khỏe |
| Thẻ | 277, 299 · 253 × 22 | Values = Đổi · Điểm sức khỏe |
| Thẻ | 552, 236 · 249 × 59 | Values = Số · Tỷ lệ lớp sống |
| Thẻ | 550, 299 · 253 × 22 | Values = Đổi · Tỷ lệ lớp sống |
| Thẻ | 824, 236 · 249 × 59 | Values = Số · Tỷ lệ SV hoạt động |
| Thẻ | 822, 295 · 253 × 22 | Values = Đổi · Tỷ lệ SV hoạt động |
| Thẻ | 826, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ SV hoạt động |
| Thẻ | 1097, 236 · 249 × 59 | Values = Số · Tỷ lệ đúng hạn |
| Thẻ | 1095, 295 · 253 × 22 | Values = Đổi · Tỷ lệ đúng hạn |
| Thẻ | 1099, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ đúng hạn |
| Thẻ | 1370, 236 · 249 × 59 | Values = Số · Tỷ lệ hoàn thành Quiz |
| Thẻ | 1368, 295 · 253 × 22 | Values = Đổi · Tỷ lệ hoàn thành Quiz |
| Thẻ | 1372, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ hoàn thành Quiz |
| Thẻ | 1642, 236 · 249 × 59 | Values = Số · Tỷ lệ đạt |
| Thẻ | 1640, 295 · 253 × 22 | Values = Đổi · Tỷ lệ đạt |
| Thẻ | 1644, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ đạt |
| Tháng nào người học giảm hoạt động? · lineChart | 286, 425 · 916 × 208 | Category = Ngay.ThangSo · Y = Năm hiện tại, Năm trước |
| Thẻ | 284, 639 · 920 × 32 | Values = Nhận xét 1 1 |
| Bao nhiêu sinh viên đi tiếp ở mỗi bước? · funnel | 1242, 425 · 642 × 208 | Category = CacBuoc.Ten · Y = Số qua bước |
| Thẻ | 1240, 639 · 646 × 32 | Values = Nhận xét 1 2 |
| Học kỳ nào cần cải thiện việc nộp bài? · clusteredBarChart | 286, 762 · 779 × 208 | Category = LopHocPhan.Ky · Y = Tỷ lệ lớp sống, Tỷ lệ đúng hạn |
| Thẻ | 284, 976 · 783 × 32 | Values = Nhận xét 1 3 |
| Lớp nào cần xử lý trước? · tableEx | 1105, 762 · 779 × 208 | Values = LopHocPhan.Lop, Việc ưu tiên, Tuổi tồn, Ưu tiên |
| Thẻ | 1103, 976 · 783 × 32 | Values = Nhận xét 1 4 |

- **Tháng nào người học giảm hoạt động?** So với cùng tháng năm trước · chỉ tính người nộp bài hoặc làm Quiz. SV có hoạt động · đối chiếu lịch học trước khi liên hệ. 
- **Bao nhiêu sinh viên đi tiếp ở mỗi bước?** So với bước trước · hai bước cuối dùng hồ sơ gần nhất. SV bắt đầu · kiểm tra nhóm thiếu bài đã đến hạn. 
- **Học kỳ nào cần cải thiện việc nộp bài?** So sánh tỷ lệ lớp sống trong 30 ngày và bài gửi đúng hạn. lớp có hoạt động trong 30 ngày · rà lại lớp vắng. 
- **Lớp nào cần xử lý trước?** Top 10 · mức độ × sĩ số lớp. Nhấp phải tên lớp để mở hồ sơ. bài quá 14 ngày · khoa kiểm tra sổ điểm. Nhấp phải vào lớp để xem hồ sơ.

### Ba phép đối chiếu

1. Đếm SV phân biệt sau khi loại GV toàn hệ thống.
2. So 30 ngày kết thúc tại ngày tham chiếu với 30 ngày trước đó.
3. Cộng các trọng số có mẫu số trước khi chia.

## 2. Ứng dụng LMS và thiết kế lớp
Lãnh đạo khoa  ·  Chọn lớp mẫu và xác định nội dung cần tập huấn.

Lớp vỏ rỗng có sinh viên nhưng chưa ghi nhận sự kiện trong kỳ đang chọn.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1458, 35 · 201 × 34 | Values = NhomLop.Ten |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = P_HoatDong.GiaTri |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 385 × 59 | Values = Số · Tỷ lệ lớp sống |
| Thẻ | 277, 299 · 389 × 22 | Values = Đổi · Tỷ lệ lớp sống |
| Thẻ | 688, 236 · 385 × 59 | Values = Số · Tỷ lệ lớp trống |
| Thẻ | 686, 299 · 389 × 22 | Values = Đổi · Tỷ lệ lớp trống |
| Thẻ | 1097, 236 · 385 × 59 | Values = Số · Hoạt động mỗi lớp |
| Thẻ | 1095, 299 · 389 × 22 | Values = Đổi · Hoạt động mỗi lớp |
| Thẻ | 1506, 236 · 385 × 59 | Values = Số · Chuẩn thiết kế |
| Thẻ | 1504, 299 · 389 × 22 | Values = Đổi · Chuẩn thiết kế |
| Lớp có nhiều hoạt động được dùng thế nào? · scatterChart | 286, 425 · 916 × 208 | Category = LopHocPhan.Lop · X = Hoạt động LMS · Y = Lượt mỗi SV · Size = SV trong lớp · Series = LopHocPhan.Ky · Tooltips = Giảng viên lớp, Tuân thủ |
| Thẻ | 284, 639 · 920 × 32 | Values = Nhận xét 2 1 |
| Học kỳ nào ít đa dạng hoạt động? · hundredPercentStackedBarChart | 1242, 425 · 642 × 208 | Category = LopHocPhan.Ky · Y = Hoạt động LMS · Series = HoatDong.NhomHD |
| Thẻ | 1240, 639 · 646 × 32 | Values = Nhận xét 2 2 |
| Lớp nào chưa đạt bốn tiêu chí? · tableEx | 286, 762 · 1052 × 208 | Values = LopHocPhan.Lop, Có hạn, Theo dõi, Sổ tổng, Chuẩn đạt, Đủ mục, Tuân thủ |
| Thẻ | 284, 976 · 1056 × 32 | Values = Nhận xét 2 3 |
| Tiêu chí nào yếu nhất? · clusteredBarChart | 1378, 762 · 506 × 208 | Category = TieuChi.Ten · Y = Đạt tiêu chí, Tỷ lệ xanh |
| Thẻ | 1376, 976 · 510 × 32 | Values = Nhận xét 2 4 |

- **Lớp có nhiều hoạt động được dùng thế nào?** Trục ngang là số hoạt động. Cỡ điểm theo sĩ số. Màu theo học kỳ. lớp đủ hoạt động nhưng dưới một lượt mỗi SV. Nhấp phải vào lớp để xem hồ sơ.
- **Học kỳ nào ít đa dạng hoạt động?** So sánh cơ cấu bài tập, Quiz và các học liệu khác. hoạt động · tập huấn thêm hình thức ít được dùng. 
- **Lớp nào chưa đạt bốn tiêu chí?** So với chuẩn 4/5 · bộ lọc nhóm lớp áp dụng cho bảng và bong bóng. số lớp đạt chuẩn · ưu tiên rà các dấu ×. Nhấp phải vào lớp để xem hồ sơ.
- **Tiêu chí nào yếu nhất?** So với mục tiêu thiết kế đã chọn. % là mức mục tiêu tập huấn. 

### Ba phép đối chiếu

1. Kiểm tra mẫu số lớp có ghi danh SV.
2. Đếm HoatDong sau loại course và manual.
3. Cộng năm cờ, đối chiếu số lớp có tổng từ 4.

## 3. Ghi danh và người dùng
Phòng đào tạo  ·  Phân bổ giảng viên và kiểm tra các trường hợp vào lớp muộn.

Tài khoản chưa ghi danh được tính trên toàn hệ thống. Mốc mở lớp là lần ghi danh đầu, không phải lịch chính thức.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = P_Dong.GiaTri |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 249 × 59 | Values = Số · Sinh viên ghi danh |
| Thẻ | 277, 295 · 253 × 22 | Values = Đổi · Sinh viên ghi danh |
| Thẻ | 281, 317 · 245 × 19 | Values = Nhịp · Sinh viên ghi danh |
| Thẻ | 552, 236 · 249 × 59 | Values = Số · Giảng viên |
| Thẻ | 550, 295 · 253 × 22 | Values = Đổi · Giảng viên |
| Thẻ | 554, 317 · 245 × 19 | Values = Nhịp · Giảng viên |
| Thẻ | 824, 236 · 249 × 59 | Values = Số · Lượt ghi danh sinh viên |
| Thẻ | 822, 295 · 253 × 22 | Values = Đổi · Lượt ghi danh sinh viên |
| Thẻ | 826, 317 · 245 × 19 | Values = Nhịp · Lượt ghi danh sinh viên |
| Thẻ | 1097, 236 · 249 × 59 | Values = Số · SV mỗi GV |
| Thẻ | 1095, 295 · 253 × 22 | Values = Đổi · SV mỗi GV |
| Thẻ | 1099, 317 · 245 × 19 | Values = Nhịp · SV mỗi GV |
| Thẻ | 1370, 236 · 249 × 59 | Values = Số · Chưa ghi danh |
| Thẻ | 1368, 299 · 253 × 22 | Values = Đổi · Chưa ghi danh |
| Thẻ | 1642, 236 · 249 × 59 | Values = Số · Ghi danh muộn |
| Thẻ | 1640, 295 · 253 × 22 | Values = Đổi · Ghi danh muộn |
| Thẻ | 1644, 317 · 245 × 19 | Values = Nhịp · Ghi danh muộn |
| Tháng nào ghi danh tăng mạnh? · lineChart | 286, 425 · 916 × 208 | Category = Ngay.ThangSo · Y = So sánh đăng ký, Ghi danh năm trước |
| Thẻ | 284, 639 · 920 × 32 | Values = Nhận xét 3 1 |
| Học kỳ nào có nhiều cách ghi danh? · hundredPercentStackedBarChart | 1242, 425 · 642 × 208 | Category = LopHocPhan.Ky · Y = Lượt ghi danh sinh viên · Series = GhiDanh.NhomGD |
| Thẻ | 1240, 639 · 646 × 32 | Values = Nhận xét 3 2 |
| Sĩ số phân bố thế nào? · clusteredColumnChart | 286, 762 · 506 × 208 | Category = LopHocPhan.NhomSiSo · Y = Lớp học phần |
| Thẻ | 284, 976 · 510 × 32 | Values = Nhận xét 3 3 |
| Lớp nào thiếu hỗ trợ? · clusteredBarChart | 832, 762 · 506 × 208 | Category = LopHocPhan.Lop · Y = SV mỗi GV |
| Thẻ | 830, 976 · 510 × 32 | Values = Nhận xét 3 4 |
| Lớp nào hoạt động sau hạn? · tableEx | 1378, 762 · 506 × 208 | Values = LopHocPhan.Lop, Sau hết hạn |
| Thẻ | 1376, 976 · 510 × 32 | Values = Nhận xét 3 5 |

- **Tháng nào ghi danh tăng mạnh?** So với cùng tháng năm trước. Mốc muộn tính từ lượt SV đầu tiên của lớp. ghi danh sau 14 ngày · rà quy trình mở lớp. 
- **Học kỳ nào có nhiều cách ghi danh?** Nguồn chỉ lưu số phương thức, chưa phân biệt ghi danh thủ công. lượt · kiểm tra các lớp dùng nhiều phương thức. 
- **Sĩ số phân bố thế nào?** So sánh theo sĩ số toàn khóa của từng lớp. lớp đông · cân nhắc tách nhóm. 
- **Lớp nào thiếu hỗ trợ?** Top 15 lớp có nhiều sinh viên mỗi giảng viên. SV/GV trong phạm vi. Nhấp phải vào lớp để xem hồ sơ.
- **Lớp nào hoạt động sau hạn?** So với mốc kết thúc ghi danh có trong nguồn. lượt sau hạn · rà quyền truy cập. Nhấp phải vào lớp để xem hồ sơ.

### Ba phép đối chiếu

1. Ghi danh theo từng năm phải cộng ra toàn kỳ.
2. Đếm GV phân biệt thay vì số lớp giảng dạy.
3. Kiểm tra ngày vào muộn so với 14 ngày đầu.

## 4. Nhịp hoạt động và tải hệ thống
Kỹ thuật  ·  So sánh nhịp học theo giờ Việt Nam và phát hiện các hạn nộp chồng nhau.

Mật độ sự kiện học tập không đo CPU hay số lượt đăng nhập. Quiz đồng thời được lấy mẫu mỗi 15 phút.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1458, 35 · 201 × 34 | Values = SuKien.Loai |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = P_DoHan.GiaTri |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 303 × 59 | Values = Số · Bình quân ngày |
| Thẻ | 277, 295 · 307 × 22 | Values = Đổi · Bình quân ngày |
| Thẻ | 281, 317 · 299 × 19 | Values = Nhịp · Bình quân ngày |
| Thẻ | 606, 236 · 303 × 59 | Values = Số · Giờ đỉnh |
| Thẻ | 604, 299 · 307 × 22 | Values = Đổi · Giờ đỉnh |
| Thẻ | 933, 236 · 303 × 59 | Values = Số · Đỉnh ngày |
| Thẻ | 931, 299 · 307 × 22 | Values = Đổi · Đỉnh ngày |
| Thẻ | 1261, 236 · 303 × 59 | Values = Số · Giờ cuối |
| Thẻ | 1259, 295 · 307 × 22 | Values = Đổi · Giờ cuối |
| Thẻ | 1263, 317 · 299 × 19 | Values = Nhịp · Giờ cuối |
| Thẻ | 1588, 236 · 303 × 59 | Values = Số · Đỉnh đồng thời |
| Thẻ | 1586, 299 · 307 × 22 | Values = Đổi · Đỉnh đồng thời |
| Khung giờ nào ít hoạt động nhất? · pivotTable | 286, 425 · 1052 × 208 | Values = Bình quân ngày · Rows = Ngay.Thu · Columns = SuKien.Gio |
| Thẻ | 284, 639 · 1056 × 32 | Values = Nhận xét 4 1 |
| Sinh viên nộp sát hạn không? · clusteredBarChart | 1378, 425 · 506 × 208 | Category = NopBai.KhoangHan · Y = Bài có hạn gửi |
| Thẻ | 1376, 639 · 510 × 32 | Values = Nhận xét 4 2 |
| Nhịp sử dụng thay đổi ra sao? · lineChart | 286, 762 · 916 × 208 | Category = Ngay.ThangSo · Y = Số sự kiện · Series = Ngay.NamSuKien |
| Thẻ | 284, 976 · 920 × 32 | Values = Nhận xét 4 3 |
| Ngày nào dồn nhiều hạn nộp? · pivotTable | 1242, 762 · 642 × 208 | Values = Bài đến hạn · Rows = Ngay.Tuan · Columns = Ngay.Thu |
| Thẻ | 1240, 976 · 646 × 32 | Values = Nhận xét 4 4 |

- **Khung giờ nào ít hoạt động nhất?** Mỗi ô là số lượt trung bình mỗi ngày · so sánh theo thứ và giờ UTC+7. là giờ đông nhất · tránh bảo trì vào giờ này. 
- **Sinh viên nộp sát hạn không?** So sánh các khoảng trước và sau hạn gốc. nộp trong giờ cuối · cân nhắc giãn hạn. 
- **Nhịp sử dụng thay đổi ra sao?** So với cùng tháng giữa các năm · bộ lọc sự kiện áp dụng cho nhịp sử dụng. lượt học · cần thêm log máy chủ để đánh giá tải. 
- **Ngày nào dồn nhiều hạn nộp?** Số bài tập có hạn và có người học đủ điều kiện, theo tuần ISO. ngày vượt ngưỡng · phối hợp đổi lịch. 

### Ba phép đối chiếu

1. Đếm lượt bài đã gửi và Quiz hợp lệ.
2. Tổng các ô giờ theo thứ có trọng số số ngày phải bằng tổng lượt.
3. Lấy cực đại số người tại từng mốc 15 phút.

## 5. Bài tập, hạn nộp và chấm bài
Khoa và giảng viên  ·  Xác định lớp cần phản hồi sớm và điều chỉnh hình thức giao bài.

Thời gian chấm chỉ là ước tính. Điểm có thể được cập nhật nhiều lần. Lọc tuổi tồn chỉ tác động chỉ số chờ.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1458, 35 · 201 × 34 | Values = HoatDong.HinhThuc |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = KhoangTon.Ten |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 303 × 59 | Values = Số · Tỷ lệ đúng hạn |
| Thẻ | 277, 295 · 307 × 22 | Values = Đổi · Tỷ lệ đúng hạn |
| Thẻ | 281, 317 · 299 × 19 | Values = Nhịp · Tỷ lệ đúng hạn |
| Thẻ | 606, 236 · 303 × 59 | Values = Số · Tỷ lệ nộp lại |
| Thẻ | 604, 295 · 307 × 22 | Values = Đổi · Tỷ lệ nộp lại |
| Thẻ | 608, 317 · 299 × 19 | Values = Nhịp · Tỷ lệ nộp lại |
| Thẻ | 933, 236 · 303 × 59 | Values = Số · Chờ chấm |
| Thẻ | 931, 295 · 307 × 22 | Values = Đổi · Chờ chấm |
| Thẻ | 935, 317 · 299 × 19 | Values = Nhịp · Chờ chấm |
| Thẻ | 1261, 236 · 303 × 59 | Values = Số · Trung vị ngày chấm |
| Thẻ | 1259, 295 · 307 × 22 | Values = Đổi · Trung vị ngày chấm |
| Thẻ | 1263, 317 · 299 × 19 | Values = Nhịp · Trung vị ngày chấm |
| Thẻ | 1588, 236 · 303 × 59 | Values = Số · Lớp chấm kịp |
| Thẻ | 1586, 299 · 307 × 22 | Values = Đổi · Lớp chấm kịp |
| Học kỳ nào bỏ nộp nhiều nhất? · hundredPercentStackedBarChart | 286, 425 · 779 × 208 | Category = LopHocPhan.Ky · Y = Lượt kỳ vọng · Series = KyVong.TinhTrang |
| Thẻ | 284, 639 · 783 × 32 | Values = Nhận xét 5 1 |
| Bài thường được chấm sau bao lâu? · clusteredColumnChart | 1105, 425 · 779 × 208 | Category = NopBai.NhomCham · Y = Lượt có thời gian |
| Thẻ | 1103, 639 · 783 × 32 | Values = Nhận xét 5 2 |
| Bài nào đang chờ điểm lâu nhất? · tableEx | 286, 762 · 916 × 208 | Values = LopHocPhan.Lop, HoatDong.TenMuc, Giảng viên lớp, Chờ chấm, Tuổi tồn, Mức tồn |
| Thẻ | 284, 976 · 920 × 32 | Values = Nhận xét 5 3 |
| Nộp nhóm và cá nhân khác nhau thế nào? · clusteredColumnChart | 1242, 762 · 642 × 208 | Category = HoatDong.HinhThuc · Y = Tỷ lệ trễ, Tỷ lệ nộp lại |
| Thẻ | 1240, 976 · 646 × 32 | Values = Nhận xét 5 4 |

- **Học kỳ nào bỏ nộp nhiều nhất?** Mẫu số gồm cặp SV và bài đến hạn sau ghi danh, theo ngày hạn. lượt cần nộp · kiểm tra lớp có nhiều bài thiếu. 
- **Bài thường được chấm sau bao lâu?** Số ngày từ khi gửi đến cập nhật điểm · bỏ khoảng âm và thiếu mốc. được chấm trong thời hạn đã chọn. 
- **Bài nào đang chờ điểm lâu nhất?** Mốc cảnh báo 7 và 14 ngày · tên giảng viên theo quyền truy cập. bài tồn trên 14 ngày · kiểm tra điểm bị ẩn. Nhấp phải vào lớp để xem hồ sơ.
- **Nộp nhóm và cá nhân khác nhau thế nào?** So sánh tỷ lệ trễ và tỷ lệ có số lần nộp lớn hơn 0. nộp trễ · kiểm tra hạn gốc trước khi nhắc lớp. 

### Ba phép đối chiếu

1. Đối chiếu bản cuối đã gửi với trạng thái submitted.
2. Mẫu đúng hạn chỉ lấy bài có hạn dương.
3. Tổng các nhóm ngày chấm phải khớp số khoảng hợp lệ.

## 6. Trắc nghiệm trực tuyến
Quản trị và giảng viên  ·  Phát hiện Quiz bỏ dở, độ phân hóa điểm và thời điểm cần trực kỹ thuật.

Chỉ đo đồng thời với lượt hoàn tất trong 24 giờ. Chưa có thang tối đa theo lần làm để quy đổi điểm thô thành %.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1236, 35 · 201 × 34 | Values = HoatDong.TenMuc |
| Bộ lọc | 1458, 35 · 201 × 34 | Values = LanLamQuiz.NhomPhut |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = DongThoi.Ngay |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 303 × 59 | Values = Số · Số lượt Quiz |
| Thẻ | 277, 295 · 307 × 22 | Values = Đổi · Số lượt Quiz |
| Thẻ | 281, 317 · 299 × 19 | Values = Nhịp · Số lượt Quiz |
| Thẻ | 606, 236 · 303 × 59 | Values = Số · Tỷ lệ hoàn thành Quiz |
| Thẻ | 604, 295 · 307 × 22 | Values = Đổi · Tỷ lệ hoàn thành Quiz |
| Thẻ | 608, 317 · 299 × 19 | Values = Nhịp · Tỷ lệ hoàn thành Quiz |
| Thẻ | 933, 236 · 303 × 59 | Values = Số · Phút làm |
| Thẻ | 931, 295 · 307 × 22 | Values = Đổi · Phút làm |
| Thẻ | 935, 317 · 299 × 19 | Values = Nhịp · Phút làm |
| Thẻ | 1261, 236 · 303 × 59 | Values = Số · Điểm thô Quiz |
| Thẻ | 1259, 295 · 307 × 22 | Values = Đổi · Điểm thô Quiz |
| Thẻ | 1263, 317 · 299 × 19 | Values = Nhịp · Điểm thô Quiz |
| Thẻ | 1588, 236 · 303 × 59 | Values = Số · Đỉnh đồng thời |
| Thẻ | 1586, 299 · 307 × 22 | Values = Đổi · Đỉnh đồng thời |
| Quiz nào có nhiều lượt chưa xong? · clusteredBarChart | 286, 425 · 779 × 208 | Category = HoatDong.TenMuc · Y = Chưa xong, Lượt Quiz kết thúc · Tooltips = Tỷ lệ dở |
| Thẻ | 284, 639 · 783 × 32 | Values = Nhận xét 6 1 |
| Sinh viên mất bao lâu để hoàn thành? · clusteredColumnChart | 1105, 425 · 779 × 208 | Category = LanLamQuiz.NhomPhut · Y = Lượt Quiz kết thúc |
| Thẻ | 1103, 639 · 783 × 32 | Values = Nhận xét 6 2 |
| Điểm có phân hóa không? · tableEx | 286, 762 · 506 × 208 | Values = HoatDong.TenMuc, Q25, Q50, Q75, Số lượt Quiz |
| Thẻ | 284, 976 · 510 × 32 | Values = Nhận xét 6 3 |
| Giờ nào đông người thi nhất? · lineChart | 832, 762 · 506 × 208 | Category = DongThoi.Moc · Y = Đang thi, Sức chứa |
| Thẻ | 830, 976 · 510 × 32 | Values = Nhận xét 6 4 |
| Làm lại có thay đổi điểm? · clusteredColumnChart | 1378, 762 · 506 × 208 | Category = LanLamQuiz.Lan · Y = Điểm thô Quiz |
| Thẻ | 1376, 976 · 510 × 32 | Values = Nhận xét 6 5 |

- **Quiz nào có nhiều lượt chưa xong?** Top 15 theo tỷ lệ chưa xong · bỏ lượt xem thử. Quiz trên 25% chưa xong · kiểm tra cài đặt. 
- **Sinh viên mất bao lâu để hoàn thành?** Thời lượng tuyệt đối theo phút vì nguồn chưa có giới hạn thời gian. phút trung vị · rà nhóm quá ngắn hoặc quá dài. 
- **Điểm có phân hóa không?** Tứ phân vị điểm thô · 10 Quiz nhiều lượt. điểm thô · so sánh trong từng đề. 
- **Giờ nào đông người thi nhất?** Mẫu 15 phút · mặc định ngày có đỉnh cao nhất. · so với công suất giả định. 
- **Làm lại có thay đổi điểm?** So điểm thô theo lần làm trên cùng Quiz. lượt đã kết thúc. 

### Ba phép đối chiếu

1. Loại xem thử và người không phải SV.
2. Kiểm tra số lượt xong cộng số chưa xong.
3. So trung vị số phút trên các lượt đã hoàn tất.

## 7. Điểm số và kết quả học tập
Lãnh đạo khoa  ·  Đối chiếu sổ tổng, phân bố kết quả và các lớp có tỷ lệ đạt bất thường.

Điểm giả lập có thể ảnh hưởng phân bố. Bộ lọc nguồn điểm áp dụng cho sổ điểm, không thay đổi lịch sử nguy cơ.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1458, 35 · 201 × 34 | Values = LopHocPhan.Mon |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = Diem.NguonDiem |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 303 × 59 | Values = Số · Điểm tổng trung bình |
| Thẻ | 277, 295 · 307 × 22 | Values = Đổi · Điểm tổng trung bình |
| Thẻ | 281, 317 · 299 × 19 | Values = Nhịp · Điểm tổng trung bình |
| Thẻ | 606, 236 · 303 × 59 | Values = Số · Tỷ lệ đạt |
| Thẻ | 604, 295 · 307 × 22 | Values = Đổi · Tỷ lệ đạt |
| Thẻ | 608, 317 · 299 × 19 | Values = Nhịp · Tỷ lệ đạt |
| Thẻ | 933, 236 · 303 × 59 | Values = Số · Lớp có điểm |
| Thẻ | 931, 299 · 307 × 22 | Values = Đổi · Lớp có điểm |
| Thẻ | 1261, 236 · 303 × 59 | Values = Số · Tỷ lệ điểm khuất |
| Thẻ | 1259, 295 · 307 × 22 | Values = Đổi · Tỷ lệ điểm khuất |
| Thẻ | 1263, 317 · 299 × 19 | Values = Nhịp · Tỷ lệ điểm khuất |
| Thẻ | 1588, 236 · 303 × 59 | Values = Số · Lớp cực trị |
| Thẻ | 1586, 299 · 307 × 22 | Values = Đổi · Lớp cực trị |
| Điểm tập trung ở khoảng nào? · clusteredColumnChart | 286, 425 · 779 × 208 | Category = Diem.PhoDiem · Y = Điểm tổng có giá trị, Điểm năm trước |
| Thẻ | 284, 639 · 783 × 32 | Values = Nhận xét 7 1 |
| Lớp nào có tỷ lệ đạt bất thường? · tableEx | 1105, 425 · 779 × 208 | Values = LopHocPhan.Lop, SV trong lớp, Điểm tổng có giá trị, Tỷ lệ đạt |
| Thẻ | 1103, 639 · 783 × 32 | Values = Nhận xét 7 2 |
| Các lớp có chấm đồng đều? · tableEx | 286, 762 · 506 × 208 | Values = LopHocPhan.Lop, Điểm P25, Điểm P50, Điểm P75 |
| Thẻ | 284, 976 · 510 × 32 | Values = Nhận xét 7 3 |
| Sổ điểm nào cần rà soát? · tableEx | 832, 762 · 506 × 208 | Values = LopHocPhan.Lop, Điểm bị ẩn, Điểm bị loại, Điểm trống, Cần cập nhật |
| Thẻ | 830, 976 · 510 × 32 | Values = Nhận xét 7 4 |
| Tín hiệu nào đi cùng điểm tổng? · clusteredBarChart | 1378, 762 · 506 × 208 | Category = TinHieu.Ten · Y = Tương quan |
| Thẻ | 1376, 976 · 510 × 32 | Values = Nhận xét 7 5 |

- **Điểm tập trung ở khoảng nào?** So với năm trước của năm cuối đang chọn · điểm quy đổi thang 10. điểm là ngưỡng đạt mô phỏng chung. 
- **Lớp nào có tỷ lệ đạt bất thường?** Từ 10 điểm tổng hợp lệ · kiểm tra lớp dưới 40% hoặc trên 95%. lớp cực trị · đối chiếu cách chấm. Nhấp phải vào lớp để xem hồ sơ.
- **Các lớp có chấm đồng đều?** So sánh tứ phân vị trong cùng nhóm môn. điểm trung bình trên thang 10. Nhấp phải vào lớp để xem hồ sơ.
- **Sổ điểm nào cần rà soát?** So sánh các lớp · thiếu cờ khóa trong nguồn. mục điểm cần cập nhật. Nhấp phải vào lớp để xem hồ sơ.
- **Tín hiệu nào đi cùng điểm tổng?** Theo cặp SV và lớp ở kỳ gần nhất · Pearson. SV · tương quan chưa chỉ ra nguyên nhân. 

### Ba phép đối chiếu

1. Kiểm tra thang 10 và trạng thái điểm.
2. Loại điểm bị ẩn hoặc loại trừ.
3. Thay ngưỡng đạt rồi đối chiếu tử số tại một lớp.

## 8. Sinh viên cần hỗ trợ
Cố vấn học tập  ·  Cảnh báo dựa trên hoạt động trong LMS, không phải kết luận về năng lực người học.

Mười ba mốc tuần được dựng lại theo ngày cuối toàn nguồn. Điểm có thể đã được sửa. Phải kiểm tra RLS trước khi chia sẻ.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Bộ lọc | 1458, 35 · 201 × 34 | Values = MucCanhBao.Ten |
| Bộ lọc | 1680, 35 · 201 × 34 | Values = P_Nghi.GiaTri |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 303 × 59 | Values = Số · Nguy cơ cao |
| Thẻ | 277, 299 · 307 × 22 | Values = Đổi · Nguy cơ cao |
| Thẻ | 606, 236 · 303 × 59 | Values = Số · Theo dõi thêm |
| Thẻ | 604, 299 · 307 × 22 | Values = Đổi · Theo dõi thêm |
| Thẻ | 933, 236 · 303 × 59 | Values = Số · Tỷ lệ nguy cơ |
| Thẻ | 931, 299 · 307 × 22 | Values = Đổi · Tỷ lệ nguy cơ |
| Thẻ | 1261, 236 · 303 × 59 | Values = Số · Mới vào nhóm đỏ |
| Thẻ | 1259, 299 · 307 × 22 | Values = Đổi · Mới vào nhóm đỏ |
| Thẻ | 1588, 236 · 303 × 59 | Values = Số · Đứt hoạt động |
| Thẻ | 1586, 299 · 307 × 22 | Values = Đổi · Đứt hoạt động |
| Ai cần được liên hệ trước? · tableEx | 286, 425 · 1052 × 208 | Values = HoSo.SinhVien, LopHocPhan.Lop, Điểm cảnh báo, Vắng ngày, Thiếu bài, Quiz dở dang, Điểm tạm |
| Thẻ | 284, 639 · 1056 × 32 | Values = Nhận xét 8 1 |
| Lớp nào cần thêm cố vấn? · hundredPercentStackedBarChart | 1378, 425 · 506 × 208 | Category = LopHocPhan.Lop · Y = Nguy cơ cao, Theo dõi thêm, Ổn định |
| Thẻ | 1376, 639 · 510 × 32 | Values = Nhận xét 8 2 |
| Tỷ lệ đứt hoạt động tăng vào tuần nào? · lineChart | 286, 762 · 779 × 208 | Category = TheoDoi.Moc · Y = Tỷ lệ ngắt, Cỡ mẫu tuần |
| Thẻ | 284, 976 · 783 × 32 | Values = Nhận xét 8 3 |
| Bao nhiêu sinh viên đổi nhóm nguy cơ? · clusteredColumnChart | 1105, 762 · 779 × 208 | Category = TheoDoi.Moc · Y = Thoát nhóm đỏ, Vào nhóm đỏ âm |
| Thẻ | 1103, 976 · 783 × 32 | Values = Nhận xét 8 4 |

- **Ai cần được liên hệ trước?** Theo từng lớp · nhấp phải tên sinh viên để mở hồ sơ. Lọc mức nguy cơ áp dụng cho danh sách. SV nguy cơ cao · đối chiếu lịch kết thúc lớp trước khi gọi. Nhấp phải vào lớp để xem hồ sơ. Nhấp phải tên sinh viên để mở hồ sơ người học.
- **Lớp nào cần thêm cố vấn?** Top 15 theo số sinh viên nguy cơ cao. SV thuộc nhóm nguy cơ cao. Nhấp phải vào lớp để xem hồ sơ.
- **Tỷ lệ đứt hoạt động tăng vào tuần nào?** So với tuần trước · ngắt khi không hoạt động ở tất cả lớp được chọn. SV đã ngắt · loại các lớp đã kết thúc trước khi nhắc. 
- **Bao nhiêu sinh viên đổi nhóm nguy cơ?** So với 7 ngày trước · cột âm là mới vào nhóm, cột dương là thoát. SV mới vào nhóm · chưa có nhật ký can thiệp. 

### Ba phép đối chiếu

1. Không cộng sinh viên trùng nhiều lớp.
2. Chọn một lớp và so bốn phần đóng góp với tổng.
3. So hai tập mã SV cách nhau bảy ngày.

## 9. Chất lượng dữ liệu và cấu hình
Kỹ thuật và quản trị  ·  Kiểm tra nguồn nhập trước khi dùng chỉ số cho quyết định học vụ.

Độ tin cậy là chỉ báo từ sáu phép kiểm, không chứng nhận toàn bộ dữ liệu. Mốc nạp là giờ Power BI lấy số liệu.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Thẻ | 1555, 23 · 340 × 44 | Values = Chọn kỳ |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 385 × 59 | Values = Số · Tin cậy mẫu |
| Thẻ | 277, 299 · 389 × 22 | Values = Đổi · Tin cậy mẫu |
| Thẻ | 688, 236 · 385 × 59 | Values = Số · Số ngoại lệ |
| Thẻ | 686, 299 · 389 × 22 | Values = Đổi · Số ngoại lệ |
| Thẻ | 1097, 236 · 385 × 59 | Values = Số · Chuẩn thiết kế |
| Thẻ | 1095, 299 · 389 × 22 | Values = Đổi · Chuẩn thiết kế |
| Thẻ | 1506, 236 · 385 × 59 | Values = Số · Trễ dữ liệu |
| Thẻ | 1504, 299 · 389 × 22 | Values = Đổi · Trễ dữ liệu |
| Cấu hình nào chưa đạt mục tiêu? · clusteredBarChart | 286, 425 · 779 × 208 | Category = TieuChuan.Ten · Y = Tỷ lệ cấu hình, Tỷ lệ xanh |
| Thẻ | 284, 639 · 783 × 32 | Values = Nhận xét 9 1 |
| Nguồn nào có mốc dữ liệu gần nhất? · tableEx | 1105, 425 · 779 × 208 | Values = KiemKe.Bang, KiemKe.SoDong, KiemKe.GanNhat, KiemKe.LucNap |
| Thẻ | 1103, 639 · 783 × 32 | Values = Nhận xét 9 2 |
| Loại ngoại lệ nào cần sửa trước? · tableEx | 286, 762 · 916 × 208 | Values = NgoaiLe.VanDe, Số ngoại lệ |
| Thẻ | 284, 976 · 920 × 32 | Values = Nhận xét 9 3 |
| Những nhóm nào cần loại khi tính KPI? · clusteredBarChart | 1242, 762 · 642 × 208 | Category = LoaiTru.Ten · Y = Số bị loại |
| Thẻ | 1240, 976 · 646 × 32 | Values = Nhận xét 9 4 |

- **Cấu hình nào chưa đạt mục tiêu?** So với mục tiêu cấu hình · kiểm tra liên kết trên mẫu khóa đã chọn. số lớp đạt ít nhất 4/5 tiêu chí. 
- **Nguồn nào có mốc dữ liệu gần nhất?** Thống kê toàn nguồn · ô ngày trống do bảng không có cột ngày sự kiện. ngày từ hoạt động cuối đến lần nạp báo cáo. 
- **Loại ngoại lệ nào cần sửa trước?** Sáu phép kiểm toàn nguồn · so với mục tiêu không có lỗi. lượt vi phạm · kiểm tra nguồn và khóa nối. 
- **Những nhóm nào cần loại khi tính KPI?** So sánh số lượt xem thử và số tài khoản theo từng quy tắc riêng. GV được ưu tiên vai trò · không cộng các nhóm. 

### Ba phép đối chiếu

1. Đếm dòng của mười bảng.
2. So sáu loại ngoại lệ với Nguon.sql.
3. Đối chiếu giờ nạp UTC+7 với ngày sự kiện cuối.

## 10. Hồ sơ lớp học phần
Đối chiếu lớp với các lớp cùng học kỳ. Chọn một lớp trong danh sách hoặc đi từ bảng phân tích.

Khi in chọn một lớp. Số liệu theo thời gian của từng nghiệp vụ.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Thẻ | 1120, 22 · 575 × 47 | Values = Giảng viên lớp |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 249 × 59 | Values = Số · Hoạt động LMS |
| Thẻ | 277, 299 · 253 × 22 | Values = Đổi · Hoạt động LMS |
| Thẻ | 552, 236 · 249 × 59 | Values = Số · Tỷ lệ đúng hạn |
| Thẻ | 550, 295 · 253 × 22 | Values = Đổi · Tỷ lệ đúng hạn |
| Thẻ | 554, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ đúng hạn |
| Thẻ | 824, 236 · 249 × 59 | Values = Số · Chờ chấm |
| Thẻ | 822, 295 · 253 × 22 | Values = Đổi · Chờ chấm |
| Thẻ | 826, 317 · 245 × 19 | Values = Nhịp · Chờ chấm |
| Thẻ | 1097, 236 · 249 × 59 | Values = Số · Tỷ lệ hoàn thành Quiz |
| Thẻ | 1095, 295 · 253 × 22 | Values = Đổi · Tỷ lệ hoàn thành Quiz |
| Thẻ | 1099, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ hoàn thành Quiz |
| Thẻ | 1370, 236 · 249 × 59 | Values = Số · Tỷ lệ đạt |
| Thẻ | 1368, 295 · 253 × 22 | Values = Đổi · Tỷ lệ đạt |
| Thẻ | 1372, 317 · 245 × 19 | Values = Nhịp · Tỷ lệ đạt |
| Thẻ | 1642, 236 · 249 × 59 | Values = Số · Tuân thủ |
| Thẻ | 1640, 299 · 253 × 22 | Values = Đổi · Tuân thủ |
| Lớp tương tác thế nào qua từng tuần? · lineChart | 286, 425 · 916 × 208 | Category = Ngay.Tuan · Y = Số sự kiện, Mức chung lớp |
| Thẻ | 284, 639 · 920 × 32 | Values = Nhận xét 10 1 |
| Tiêu chí thiết kế nào còn thiếu? · clusteredBarChart | 1242, 425 · 642 × 208 | Category = TieuChi.Ten · Y = Đạt tiêu chí |
| Thẻ | 1240, 639 · 646 × 32 | Values = Nhận xét 10 2 |
| Hoạt động nào cần xử lý? · tableEx | 286, 762 · 916 × 208 | Values = HoatDong.TenMuc, Chờ chấm, Tuổi tồn, Chưa xong, Tỷ lệ dở |
| Thẻ | 284, 976 · 920 × 32 | Values = Nhận xét 10 3 |
| Phổ điểm khác học kỳ như thế nào? · clusteredColumnChart | 1242, 762 · 642 × 208 | Category = Diem.PhoDiem · Y = Điểm tổng có giá trị, Phổ chung |
| Thẻ | 1240, 976 · 646 × 32 | Values = Nhận xét 10 4 |

- **Lớp tương tác thế nào qua từng tuần?** So với bình quân lớp trong cùng học kỳ. sinh viên đã ghi danh. 
- **Tiêu chí thiết kế nào còn thiếu?** Một lớp đạt tiêu chí ở mức 100%. trên 5 tiêu chí. 
- **Hoạt động nào cần xử lý?** So sánh bài thiếu điểm và Quiz chưa kết thúc. bài chờ trên 14 ngày. 
- **Phổ điểm khác học kỳ như thế nào?** So với số điểm trung bình mỗi lớp trong học kỳ. điểm trung bình. 

### Ba phép đối chiếu

1. Đối chiếu tên và mã lớp.
2. Đếm sĩ số theo vai trò.
3. So thứ tự năm cờ với trang thiết kế lớp.

## 11. Hồ sơ người học
Dành cho cố vấn có quyền xem. Chọn một sinh viên để kiểm tra từng lớp và diễn biến hoạt động.

Chỉ dùng để trao đổi với người học. Không dùng cảnh báo làm kết luận về năng lực cá nhân.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Thẻ | 1120, 22 · 575 × 47 | Values = SV đang xem |
| Bộ lọc | 280, 143 · 573 × 41 | Values = HoSo.SinhVien |
| Bộ lọc | 877, 143 · 858 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 303 × 59 | Values = Số · Điểm nguy cơ |
| Thẻ | 277, 299 · 307 × 22 | Values = Đổi · Điểm nguy cơ |
| Thẻ | 606, 236 · 303 × 59 | Values = Số · Vắng ngày |
| Thẻ | 604, 299 · 307 × 22 | Values = Đổi · Vắng ngày |
| Thẻ | 933, 236 · 303 × 59 | Values = Số · Thiếu bài |
| Thẻ | 931, 299 · 307 × 22 | Values = Đổi · Thiếu bài |
| Thẻ | 1261, 236 · 303 × 59 | Values = Số · Quiz dở dang |
| Thẻ | 1259, 299 · 307 × 22 | Values = Đổi · Quiz dở dang |
| Thẻ | 1588, 236 · 303 × 59 | Values = Số · Điểm tạm |
| Thẻ | 1586, 299 · 307 × 22 | Values = Đổi · Điểm tạm |
| Hoạt động và cập nhật điểm diễn ra khi nào? · lineChart | 286, 425 · 916 × 208 | Category = Ngay.Ngay · Y = Sự kiện cá nhân, Cập nhật cá nhân |
| Thẻ | 284, 639 · 920 × 32 | Values = Nhận xét 11 1 |
| Yếu tố nào đóng góp nhiều nhất? · clusteredBarChart | 1242, 425 · 642 × 208 | Category = YeuTo.Ten · Y = Đóng góp |
| Thẻ | 1240, 639 · 646 × 32 | Values = Nhận xét 11 2 |
| Lớp nào cần ưu tiên hỗ trợ? · tableEx | 286, 762 · 916 × 208 | Values = LopHocPhan.Lop, Điểm nguy cơ, Điểm tạm, Thiếu bài, Vắng ngày, Quiz dở dang |
| Thẻ | 284, 976 · 920 × 32 | Values = Nhận xét 11 3 |
| Nguy cơ thay đổi ra sao? · lineChart | 1242, 762 · 642 × 208 | Category = TheoDoi.Moc · Y = Điểm nguy cơ, Chọn Bao |
| Thẻ | 1240, 976 · 646 × 32 | Values = Nhận xét 11 4 |

- **Hoạt động và cập nhật điểm diễn ra khi nào?** Chỉ tính nộp bài và Quiz là hoạt động. Điểm cập nhật được tách riêng. ngày vắng dài nhất trong các lớp. 
- **Yếu tố nào đóng góp nhiều nhất?** Theo lớp có nguy cơ lớn nhất · thang 100. điểm · xem lại từng yếu tố trước khi tư vấn. 
- **Lớp nào cần ưu tiên hỗ trợ?** So sánh theo từng lớp của người học. bài đã đến hạn chưa nộp. Nhấp phải vào lớp để xem hồ sơ.
- **Nguy cơ thay đổi ra sao?** Mười ba tuần gần nhất · so với ngưỡng nguy cơ cao. điểm là mức cảnh báo cao. 

### Ba phép đối chiếu

1. Chỉ chọn một người.
2. Đếm sự kiện sau loại xem thử.
3. Đối chiếu lớp rủi ro nhất và tổng đóng góp.

## 12. Tham số phân tích
Chọn một giá trị ở mỗi ô. Khi bỏ chọn, báo cáo dùng giá trị mặc định ghi trong ngoặc.

Trọng số được chuẩn hóa về 100. Đặt ngưỡng theo dõi thấp hơn ngưỡng nguy cơ cao.

| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Thẻ | 1555, 23 · 340 × 44 | Values = Chọn kỳ |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 385 × 59 | Values = Số · Điểm sức khỏe |
| Thẻ | 277, 299 · 389 × 22 | Values = Đổi · Điểm sức khỏe |
| Thẻ | 688, 236 · 385 × 59 | Values = Số · Chuẩn thiết kế |
| Thẻ | 686, 299 · 389 × 22 | Values = Đổi · Chuẩn thiết kế |
| Thẻ | 1097, 236 · 385 × 59 | Values = Số · Tỷ lệ đạt |
| Thẻ | 1095, 295 · 389 × 22 | Values = Đổi · Tỷ lệ đạt |
| Thẻ | 1099, 317 · 381 × 19 | Values = Nhịp · Tỷ lệ đạt |
| Thẻ | 1506, 236 · 385 × 59 | Values = Số · Nguy cơ cao |
| Thẻ | 1504, 299 · 389 × 22 | Values = Đổi · Nguy cơ cao |
| Bộ lọc | 280, 418 · 301 × 48 | Values = P_Lop.GiaTri |
| Bộ lọc | 606, 418 · 301 × 48 | Values = P_Han.GiaTri |
| Bộ lọc | 932, 418 · 301 × 48 | Values = P_Cham.GiaTri |
| Bộ lọc | 1258, 418 · 301 × 48 | Values = P_Chuan.GiaTri |
| Bộ lọc | 1584, 418 · 301 × 48 | Values = P_Quiz.GiaTri |
| Bộ lọc | 280, 555 · 301 × 48 | Values = P_Vang.GiaTri |
| Bộ lọc | 606, 555 · 301 × 48 | Values = P_Thieu.GiaTri |
| Bộ lọc | 932, 555 · 301 × 48 | Values = P_Diem.GiaTri |
| Bộ lọc | 1258, 555 · 301 × 48 | Values = P_Do.GiaTri |
| Bộ lọc | 1584, 555 · 301 × 48 | Values = P_Nghi.GiaTri |
| Bộ lọc | 280, 692 · 301 × 48 | Values = P_HoatDong.GiaTri |
| Bộ lọc | 606, 692 · 301 × 48 | Values = P_Dat.GiaTri |
| Bộ lọc | 932, 692 · 301 × 48 | Values = P_Dong.GiaTri |
| Bộ lọc | 1258, 692 · 301 × 48 | Values = P_Tai.GiaTri |
| Bộ lọc | 1584, 692 · 301 × 48 | Values = P_DoHan.GiaTri |
| Bộ lọc | 280, 829 · 301 × 48 | Values = P_ChamNgay.GiaTri |
| Bộ lọc | 606, 829 · 301 × 48 | Values = P_Bao.GiaTri |
| Bộ lọc | 932, 829 · 301 × 48 | Values = P_VangBao.GiaTri |
| Bộ lọc | 1258, 829 · 301 × 48 | Values = P_LopSong.GiaTri |
| Bộ lọc | 1584, 829 · 301 × 48 | Values = P_TichCuc.GiaTri |
| Bộ lọc | 280, 966 · 301 × 48 | Values = P_Dung.GiaTri |
| Bộ lọc | 606, 966 · 301 × 48 | Values = P_Xong.GiaTri |
| Bộ lọc | 932, 966 · 301 × 48 | Values = P_Dau.GiaTri |
| Bộ lọc | 1258, 966 · 301 × 48 | Values = P_Cuoi.GiaTri |
| Bộ lọc | 1584, 966 · 301 × 48 | Values = P_Tot.GiaTri |


## 13. Trang mẫu phân tích
Nhân bản trang này để thêm một góc nhìn có cùng bố cục và bộ lọc.



| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 13, 984 · 147 × 43 | Values = Nhãn ngày dữ liệu |
| Thẻ | 1555, 23 · 340 × 44 | Values = Chọn kỳ |
| Bộ lọc | 280, 143 · 166 × 41 | Values = Ngay.NamSuKien |
| Bộ lọc | 470, 143 · 175 × 41 | Values = LopHocPhan.Ky |
| Bộ lọc | 669, 143 · 153 × 41 | Values = LopHocPhan.MaDanhMuc |
| Bộ lọc | 846, 143 · 166 × 41 | Values = LopHocPhan.KhoaHoc |
| Bộ lọc | 1036, 143 · 198 × 41 | Values = LopHocPhan.LoaiLop |
| Bộ lọc | 1258, 143 · 484 × 41 | Values = LopHocPhan.Lop |
| Thẻ | 279, 236 · 249 × 59 | Values = Số · Lớp học phần |
| Thẻ | 277, 299 · 253 × 22 | Values = Đổi · Lớp học phần |
| Thẻ | 552, 236 · 249 × 59 | Values = Số · Sinh viên ghi danh |
| Thẻ | 550, 295 · 253 × 22 | Values = Đổi · Sinh viên ghi danh |
| Thẻ | 554, 317 · 245 × 19 | Values = Nhịp · Sinh viên ghi danh |
| Thẻ | 824, 236 · 249 × 59 | Values = Số · Giảng viên |
| Thẻ | 822, 295 · 253 × 22 | Values = Đổi · Giảng viên |
| Thẻ | 826, 317 · 245 × 19 | Values = Nhịp · Giảng viên |
| Thẻ | 1097, 236 · 249 × 59 | Values = Số · Hoạt động LMS |
| Thẻ | 1095, 299 · 253 × 22 | Values = Đổi · Hoạt động LMS |
| Thẻ | 1370, 236 · 249 × 59 | Values = Số · Bản nộp đã gửi |
| Thẻ | 1368, 295 · 253 × 22 | Values = Đổi · Bản nộp đã gửi |
| Thẻ | 1372, 317 · 245 × 19 | Values = Nhịp · Bản nộp đã gửi |
| Thẻ | 1642, 236 · 249 × 59 | Values = Số · Lượt Quiz kết thúc |
| Thẻ | 1640, 295 · 253 × 22 | Values = Đổi · Lượt Quiz kết thúc |
| Thẻ | 1644, 317 · 245 × 19 | Values = Nhịp · Lượt Quiz kết thúc |
| Ghi danh thay đổi thế nào? · clusteredColumnChart | 286, 425 · 779 × 208 | Category = Ngay.NamSuKien · Y = Lượt ghi danh sinh viên |
| Thẻ | 284, 639 · 783 × 32 | Values = Nhận xét 13 1 |
| Học kỳ nào có nhiều lớp? · clusteredBarChart | 1105, 425 · 779 × 208 | Category = LopHocPhan.Ky · Y = Lớp học phần |
| Thẻ | 1103, 639 · 783 × 32 | Values = Nhận xét 13 2 |
| Học liệu nào được sử dụng nhiều? · clusteredBarChart | 286, 762 · 779 × 208 | Category = HoatDong.LoaiHoatDong · Y = Hoạt động LMS |
| Thẻ | 284, 976 · 783 × 32 | Values = Nhận xét 13 3 |
| Bài nộp và Quiz thay đổi ra sao? · lineChart | 1105, 762 · 779 × 208 | Category = Ngay.NamThang · Y = Bản nộp đã gửi, Lượt Quiz kết thúc |
| Thẻ | 1103, 976 · 783 × 32 | Values = Nhận xét 13 4 |

- **Ghi danh thay đổi thế nào?** So sánh số cặp sinh viên và lớp. lượt sinh viên ghi danh. 
- **Học kỳ nào có nhiều lớp?** So sánh quy mô lớp. lớp trong phạm vi. 
- **Học liệu nào được sử dụng nhiều?** Số mục được cấu hình theo loại. mục được thiết kế. 
- **Bài nộp và Quiz thay đổi ra sao?** So sánh hai loại sự kiện theo tháng. lượt học tập. 

## 14. Giải thích chỉ số
Chấm bài dựa vào thời điểm cập nhật điểm gần nhất.



| Thành phần | Vị trí và kích thước | Trường dữ liệu |
|---|---|---|
| Thẻ | 19, 185 · 233 × 59 | Values = Số · Bản nộp đã gửi |
| Thẻ | 17, 244 · 237 × 22 | Values = Đổi · Bản nộp đã gửi |
| Thẻ | 21, 266 · 229 × 19 | Values = Nhịp · Bản nộp đã gửi |
| Thẻ | 273, 185 · 233 × 59 | Values = Số · Chờ chấm |
| Thẻ | 271, 244 · 237 × 22 | Values = Đổi · Chờ chấm |
| Thẻ | 275, 266 · 229 × 19 | Values = Nhịp · Chờ chấm |
| Thẻ | 527, 185 · 233 × 59 | Values = Số · Chấm kịp |
| Thẻ | 525, 244 · 237 × 22 | Values = Đổi · Chấm kịp |
| Thẻ | 529, 266 · 229 × 19 | Values = Nhịp · Chấm kịp |

