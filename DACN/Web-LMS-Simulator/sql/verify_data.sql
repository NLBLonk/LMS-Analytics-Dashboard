-- Tài khoản lms_app, chỉ đọc. Mốc kỳ dùng giờ Việt Nam.
USE lms_simulation;
SET time_zone = '+07:00';
SET @tu = '2024-07-26', @den = CURRENT_DATE + INTERVAL 1 DAY, @lop = NULL, @hd = NULL, @trang_thai = NULL;
SELECT (SELECT COUNT(DISTINCT g.MaNguoiDung) FROM GhiDanh g WHERE g.LaSinhVien=1
 AND NOT EXISTS (SELECT 1 FROM GhiDanh gv WHERE gv.MaNguoiDung=g.MaNguoiDung AND gv.LaGiangVien=1)) AS SinhVien,
 (SELECT COUNT(*) FROM LopHocPhan) AS Lop, (SELECT COUNT(*) FROM GhiDanh) AS GhiDanh,
 (SELECT COUNT(*) FROM NopBai) AS NopBai, (SELECT COUNT(*) FROM LanLamQuiz) AS Quiz,
 (SELECT COUNT(*) FROM Diem) AS BanGhiDiem;
SELECT MIN(Ngay),MAX(Ngay),DATEDIFF(MAX(Ngay),MIN(Ngay))+1-COUNT(*) AS NgayThieu FROM Ngay;
SELECT MaLopHocPhan,NgayGhiDanh,COUNT(*) AS Luot FROM GhiDanh
 WHERE NgayGhiDanh BETWEEN @tu AND @den AND (@lop IS NULL OR MaLopHocPhan=@lop)
 GROUP BY MaLopHocPhan,NgayGhiDanh;
SELECT h.MaLopHocPhan,h.MaHoatDong,b.TrangThai,b.NhanXetHanGoc,COUNT(*) AS Luot
 FROM NopBai b JOIN HoatDong h USING(MaHoatDong)
 WHERE b.NgayCapNhat BETWEEN @tu AND @den AND (@lop IS NULL OR h.MaLopHocPhan=@lop)
 AND (@hd IS NULL OR h.MaHoatDong=@hd) AND (@trang_thai IS NULL OR b.TrangThai=@trang_thai)
 GROUP BY h.MaLopHocPhan,h.MaHoatDong,b.TrangThai,b.NhanXetHanGoc;
SELECT h.MaLopHocPhan,h.MaHoatDong,q.TrangThai,COUNT(*) AS Luot,AVG(CASE WHEN q.TrangThai='finished' AND q.LaXemThu=0 THEN q.TongDiemTho END) AS DiemThoTB
 FROM LanLamQuiz q JOIN HoatDong h USING(MaHoatDong)
 WHERE q.NgayBatDau BETWEEN @tu AND @den AND (@lop IS NULL OR h.MaLopHocPhan=@lop)
 AND (@hd IS NULL OR h.MaHoatDong=@hd) AND (@trang_thai IS NULL OR q.TrangThai=@trang_thai)
 GROUP BY h.MaLopHocPhan,h.MaHoatDong,q.TrangThai;
SELECT m.MaLopHocPhan,m.MaHoatDong,COUNT(*) AS BanGhi,COUNT(d.DiemChinhThuc) AS DaCham,
 AVG(d.DiemQuyDoi10) AS Thang10 FROM Diem d JOIN MucDiem m USING(MaMucDiem)
 WHERE d.NgayCapNhat BETWEEN @tu AND @den AND (@lop IS NULL OR m.MaLopHocPhan=@lop)
 AND (@hd IS NULL OR m.MaHoatDong=@hd) AND COALESCE(d.BiLoaiTru,0)=0 AND COALESCE(d.AnDiemNguon,0)=0
 GROUP BY m.MaLopHocPhan,m.MaHoatDong;
-- Ba góc nhìn mở rộng
SELECT p.id,p.mode,p.started,p.ended,p.state,n.kind,n.status,COUNT(*) AS SuKien
 FROM PhienMoPhong p JOIN NhatKyMoPhong n ON p.id=n.sid GROUP BY p.id,p.mode,p.started,p.ended,p.state,n.kind,n.status;
SELECT target,method,COUNT(*) AS LuotThayDoi, SUM(oldrow='null') AS ThemMoi
 FROM BanGhiMoPhong b JOIN PhienMoPhong p ON p.id=b.sid WHERE p.undone IS NULL GROUP BY target,method;
SELECT 'Diem.NgayCapNhat' AS Truong,COUNT(*) AS SoNull FROM Diem WHERE NgayCapNhat IS NULL
 UNION ALL SELECT 'NopBai.MaNguoiDung',COUNT(*) FROM NopBai WHERE MaNguoiDung IS NULL
 UNION ALL SELECT 'MucDiem.MaHoatDong',COUNT(*) FROM MucDiem WHERE MaHoatDong IS NULL;
