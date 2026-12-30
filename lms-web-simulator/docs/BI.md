# Đối chiếu Tableau và Power BI

Chỉ làm việc trên bản sao workbook. Chuyển kết nối của bản sao sang lms_simulation bằng tài khoản chỉ đọc do người quản trị cấp. Không chia sẻ .env. Mở sql/verify_data.sql trong HeidiSQL và chạy cùng khoảng ngày, lớp, hoạt động và trạng thái với từng trang báo cáo. Mặc định số liệu toàn kỳ không áp bộ lọc ngày. Số dòng có ngày sẽ thấp hơn tổng dòng nếu cột ngày có NULL.

| Trang | Khóa hoặc phép đo | Lưu ý |
| --- | --- | --- |
| Tổng quan | Đếm MaNguoiDung phân biệt có LaSinhVien=1, loại mọi mã có LaGiangVien=1 trên toàn bộ GhiDanh trước khi lọc lớp | Đếm số lớp trực tiếp từ LopHocPhan |
| Ghi danh | GhiDanh.MaGhiDanh | Dùng NgayGhiDanh, tránh đếm nhân bản theo hoạt động |
| Bài tập | NopBai.MaBanNop | Phân biệt submitted, draft, new và LaBanMoiNhat |
| Quiz | LanLamQuiz.MaLanLam | Dùng NgayBatDau. Chỉ tính điểm khi TrangThai=finished và LaXemThu=0 |
| Điểm số | Diem.MaBanGhiDiem | Lọc theo NguonDiem, cờ ẩn và cờ loại trừ trước khi tính trung bình |
| Phiên mô phỏng (đề xuất) | PhienMoPhong.id → NhatKyMoPhong.sid | Phân nhóm theo loại và trạng thái |
| Nguồn gốc bản ghi (đề xuất) | BanGhiMoPhong.target và rowkey | Loại phiên đã hoàn tác khi tính ảnh hưởng hiện tại |
| Chất lượng (đề xuất) | Tổng NULL theo cột, số bổ sung và khoảng trống lịch | Không đồng nhất điểm trống với điểm 0 |

Dùng quan hệ một–nhiều từ lớp đến hoạt động, ghi danh và mục điểm. Liên kết hoạt động với bài nộp và Quiz, mục điểm với điểm. NguoiDung liên kết qua MaNguoiDung. Dùng bảng Ngay theo vai trò ngày riêng hoặc kích hoạt đúng quan hệ cho từng phép đo. Tránh nối trực tiếp nhiều bảng sự kiện với nhau.

Phân biệt dữ liệu nền với dữ liệu mới bằng bảng BanGhiMoPhong. Ghép theo tên bảng đích và khóa chính chuyển thành chuỗi. Dòng thêm mới có oldrow là chuỗi null. Với cập nhật nhiều lần, chọn thay đổi cuối của các phiên chưa hoàn tác. mode IMPUTE nhận diện bổ sung. Chạy thử không có thay đổi để công cụ BI đọc.

## Bộ dữ liệu dashboard đã chuẩn hóa

Cột `Diem.NguonDiem` cho biết trạng thái và nguồn của giá trị điểm. Chọn Refresh để nhận cột mới. Số lượng bên dưới là mốc trước khi phát sinh phiên trên web.

| Giá trị | Số dòng | Cách dùng |
| --- | ---: | --- |
| LMS | 36.717 | Điểm đã có trong dữ liệu ban đầu |
| GiaLap | 56.579 | Điểm bổ sung bằng mô phỏng, bao gồm điểm tổng hợp khi có căn cứ |
| MoPhong | 0 | Điểm được chấm qua chức năng trên web |
| ChuaCham | 70.617 | Điểm chờ hoặc không đủ điều kiện. Giá trị lưu bằng 0, BiLoaiTru=1. Bỏ qua khi tính điểm và số lần chấm |

Giữ điểm 0 đã chấm khi tính trung bình. Với điểm hoạt động hiển thị trên hồ sơ, dùng phép tính sau trên bản đã chuẩn hóa.

```sql
SELECT m.MaLopHocPhan, COUNT(*) AS SoDiem, AVG(d.DiemQuyDoi10) AS TrungBinh
FROM Diem d JOIN MucDiem m USING (MaMucDiem)
WHERE d.NguonDiem <> 'ChuaCham' AND d.BiLoaiTru=0
  AND d.AnDiemNguon=0 AND m.AnDiemNguon=0
  AND m.LoaiMucDiem='mod' AND m.KieuDiem=1
  AND d.LaSinhVien=1 AND NOT EXISTS (
    SELECT 1 FROM GhiDanh g WHERE g.MaNguoiDung=d.MaNguoiDung AND g.LaGiangVien=1
  )
GROUP BY m.MaLopHocPhan
```

Đếm lượt hoạt động học tập theo loại. Có thêm 173 dòng HoatDong loại course hoặc manual để liên kết đúng lớp với 166 mục tổng kết và 7 mục thủ công. Bài cá nhân có MaNhomNguon=0. Hạn nộp hoặc thời gian kết thúc ghi danh bằng 0 nghĩa là không đặt hạn. Quiz inprogress có điểm tạm và epoch kết thúc bằng 0. Lọc trạng thái trước khi đổi epoch sang ngày.

Tổng số dòng Diem gồm cả ChuaCham. Biểu đồ điểm theo ngày bỏ qua ChuaCham. Các trường giờ hoặc ngày được điền để giữ quan hệ lịch, không dùng ngày của ChuaCham để suy ra đã có hoạt động chấm điểm. Với bài nhóm, tính theo cặp MaHoatDong và MaNhomNguon nếu cần đếm số nhóm. Mã đại diện nhóm có thể được gán giả lập.

## Làm mới và kiểm tra

1. Ghi số liệu từ SQL và 5 trang trước khi ghi. Đặt bộ lọc để bao gồm thời gian mô phỏng.
2. Trong Tableau Desktop, làm mới nguồn dữ liệu nếu dùng Live. Nếu dùng Extract, làm mới toàn bộ extract để nhận cả UPDATE và hoàn tác.
3. Trong Power BI Desktop, chọn Refresh với Import hoặc làm mới visual với DirectQuery nếu kết nối hỗ trợ. Với bản phát hành, kiểm tra quyền và gateway trên máy có đường kết nối tới MariaDB.
4. Chạy lại SQL và so sánh số trước, sau, sau hoàn tác. Nếu lệch, kiểm tra ngày NULL, quan hệ nhiều–nhiều, phép đếm, múi giờ, bộ lọc và bộ nhớ đệm. Không kết luận tự cập nhật theo thời gian thực nếu chưa đo trực tiếp.
