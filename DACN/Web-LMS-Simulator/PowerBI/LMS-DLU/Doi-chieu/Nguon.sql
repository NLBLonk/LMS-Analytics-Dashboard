USE lms_simulation;
START TRANSACTION READ ONLY;

-- NguoiDung
SELECT x.MaNguoiDung, x.CoTrongTepNguon, CASE WHEN v.gv=1 THEN 'GV' WHEN v.sv=1 THEN 'SV' ELSE 'Khác' END AS VaiTro FROM lms_simulation.NguoiDung x LEFT JOIN (SELECT MaNguoiDung, MAX(LaSinhVien) sv, MAX(LaGiangVien) gv FROM lms_simulation.GhiDanh GROUP BY MaNguoiDung) v ON v.MaNguoiDung=x.MaNguoiDung;

-- LopHocPhan
SELECT x.MaLopHocPhan, x.TenLopHocPhan, x.TenVietTat, x.MaDanhMuc, x.TenDanhMuc FROM lms_simulation.LopHocPhan x ;

-- Ngay
SELECT x.Ngay, x.Nam, x.Quy, x.Thang, x.NamThang, x.ThuTrongTuan FROM lms_simulation.Ngay x ;

-- HoatDong
SELECT x.MaHoatDong, x.MaLopHocPhan, x.LoaiHoatDong, x.TenHoatDong, x.TheoDoiHoanThanh, x.HanNopGocEpoch, x.DiemToiDaBaiTap, x.NopTheoNhom, CASE WHEN x.HanNopGocEpoch>0 THEN TIMESTAMPADD(SECOND, x.HanNopGocEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS HanNopVN FROM lms_simulation.HoatDong x ;

-- GhiDanh
SELECT x.MaGhiDanh, x.MaNguoiDung, x.MaLopHocPhan, x.LaSinhVien, x.LaGiangVien, x.SoPhuongThucGhiDanh, x.CoGhiDanhHoatDong, x.NgayGhiDanh, x.ThoiDiemGhiDanhEpoch, x.ThoiDiemBatDauEpoch, x.ThoiDiemKetThucEpoch, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) THEN 1 ELSE 0 END AS HocVienHopLe FROM lms_simulation.GhiDanh x ;

-- NopBai
SELECT x.MaBanNop, x.MaHoatDong, x.MaNguoiDung, x.MaNhomNguon, x.LaSinhVien, x.TrangThai, x.LanNop, x.LaBanMoiNhat, x.ThoiDiemTaoEpoch, x.ThoiDiemCapNhatEpoch, x.NgayCapNhat, x.NhanXetHanGoc, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) AND EXISTS (SELECT 1 FROM lms_simulation.GhiDanh g WHERE g.MaNguoiDung=x.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan AND g.LaSinhVien=1) THEN 1 ELSE 0 END AS HocVienHopLe, CASE WHEN x.ThoiDiemCapNhatEpoch>0 THEN TIMESTAMPADD(SECOND, x.ThoiDiemCapNhatEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS LucNopVN, CASE WHEN h.HanNopGocEpoch>0 AND x.TrangThai='submitted' THEN h.HanNopGocEpoch-x.ThoiDiemCapNhatEpoch END AS ChenhLechHanGiay, CASE WHEN x.TrangThai='submitted' AND x.LaBanMoiNhat=1 AND z.Cham>=x.ThoiDiemCapNhatEpoch THEN (z.Cham-x.ThoiDiemCapNhatEpoch)/86400.0 END AS ThoiGianChamNgay FROM lms_simulation.NopBai x JOIN lms_simulation.HoatDong h ON h.MaHoatDong=x.MaHoatDong
LEFT JOIN (
 SELECT m.MaHoatDong,d.MaNguoiDung,MAX(d.ThoiDiemCapNhatEpoch) AS Cham
 FROM lms_simulation.Diem d JOIN lms_simulation.MucDiem m ON m.MaMucDiem=d.MaMucDiem
 WHERE m.LoaiMucDiem='mod' AND m.LoaiHoatDongNguon='assign' AND m.KieuDiem=1
 AND d.NguonDiem<>'ChuaCham' AND d.BiLoaiTru=0 AND d.AnDiemNguon=0 AND m.AnDiemNguon=0
 GROUP BY m.MaHoatDong,d.MaNguoiDung
) z ON z.MaHoatDong=x.MaHoatDong AND z.MaNguoiDung=x.MaNguoiDung;

-- LanLamQuiz
SELECT x.MaLanLam, x.MaHoatDong, x.MaNguoiDung, x.LaSinhVien, x.SoLanLam, x.LaXemThu, x.TrangThai, x.TongDiemTho, x.ThoiDiemBatDauEpoch, x.ThoiDiemKetThucEpoch, x.NgayBatDau, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) AND EXISTS (SELECT 1 FROM lms_simulation.GhiDanh g WHERE g.MaNguoiDung=x.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan AND g.LaSinhVien=1) THEN 1 ELSE 0 END AS HocVienHopLe, CASE WHEN x.ThoiDiemBatDauEpoch>0 THEN TIMESTAMPADD(SECOND, x.ThoiDiemBatDauEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS BatDauVN, CASE WHEN x.ThoiDiemKetThucEpoch>0 THEN TIMESTAMPADD(SECOND, x.ThoiDiemKetThucEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS KetThucVN FROM lms_simulation.LanLamQuiz x JOIN lms_simulation.HoatDong h ON h.MaHoatDong=x.MaHoatDong;

-- MucDiem
SELECT x.MaMucDiem, x.MaLopHocPhan, x.MaHoatDong, x.TenMucDiem, x.LoaiMucDiem, x.LoaiHoatDongNguon, x.KieuDiem, x.DiemToiThieu, x.DiemToiDa, x.NguongDatNguon, x.AnDiemNguon, x.CanCapNhatNguon FROM lms_simulation.MucDiem x ;

-- Diem
SELECT x.MaBanGhiDiem, x.MaMucDiem, x.MaNguoiDung, x.LaSinhVien, x.DiemChinhThuc, x.DiemQuyDoi10, x.BiLoaiTru, x.AnDiemNguon, x.ThoiDiemCapNhatEpoch, x.NgayCapNhat, x.NguonDiem, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) AND EXISTS (SELECT 1 FROM lms_simulation.GhiDanh g WHERE g.MaNguoiDung=x.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan AND g.LaSinhVien=1) THEN 1 ELSE 0 END AS HocVienHopLe FROM lms_simulation.Diem x JOIN lms_simulation.MucDiem h ON h.MaMucDiem=x.MaMucDiem;

-- ThongTinDuLieu
SELECT x.MaThongTin, x.ChuDe FROM lms_simulation.ThongTinDuLieu x ;
ROLLBACK;
