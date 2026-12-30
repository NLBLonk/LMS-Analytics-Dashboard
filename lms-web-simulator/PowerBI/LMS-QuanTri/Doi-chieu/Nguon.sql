USE lms_simulation;
START TRANSACTION READ ONLY;

-- NguoiDung
SELECT x.MaNguoiDung, x.CoTrongTepNguon, CASE WHEN v.gv=1 THEN 'GV' WHEN v.sv=1 THEN 'SV' ELSE 'Khác' END AS VaiTro FROM lms_simulation.NguoiDung x LEFT JOIN (SELECT MaNguoiDung, MAX(LaSinhVien) sv, MAX(LaGiangVien) gv FROM lms_simulation.GhiDanh GROUP BY MaNguoiDung) v ON v.MaNguoiDung=x.MaNguoiDung;

-- LopHocPhan
SELECT b.*, CONCAT(b.MaLopHocPhan,' · ',b.TenLopHocPhan) Lop,
 CONCAT('Học kỳ ',RIGHT(TRIM(b.TenDanhMuc),1)) Ky,
 COALESCE(NULLIF(REGEXP_SUBSTR(UPPER(b.TenLopHocPhan),'K[0-9]{2}'),''),'Chưa rõ') KhoaHoc,
 CASE WHEN UPPER(b.TenLopHocPhan) REGEXP 'CTK[0-9]' THEN 'Có mã CTK' WHEN UPPER(b.TenLopHocPhan) REGEXP 'K[0-9]{2}' THEN 'Có mã khóa khác' ELSE 'Chưa rõ mã' END LoaiLop,
 TRIM(SUBSTRING_INDEX(b.TenLopHocPhan,' - ',1)) Mon,
 CASE WHEN a.SiSo<30 THEN '01 · Dưới 30' WHEN a.SiSo<60 THEN '02 · 30–59' WHEN a.SiSo<90 THEN '03 · 60–89' WHEN a.SiSo>=90 THEN '04 · Từ 90' ELSE 'Chưa ghi danh' END NhomSiSo,
 IFNULL(a.SiSo,0) SiSo,IFNULL(a.SoGV,0) SoGV,YEAR(a.Dau) NamMo,a.Dau TuanDau FROM (SELECT x.MaLopHocPhan, x.TenLopHocPhan, x.TenVietTat, x.MaDanhMuc, x.TenDanhMuc FROM lms_simulation.LopHocPhan x ) b LEFT JOIN (SELECT MaLopHocPhan,SUM(HocVienHopLe) SiSo,SUM(LaGiangVien) SoGV,MIN(IF(HocVienHopLe=1,NgayGhiDanh,NULL)) Dau FROM (SELECT x.MaGhiDanh, x.MaNguoiDung, x.MaLopHocPhan, x.LaSinhVien, x.LaGiangVien, x.SoPhuongThucGhiDanh, x.CoGhiDanhHoatDong, x.NgayGhiDanh, x.ThoiDiemGhiDanhEpoch, x.ThoiDiemBatDauEpoch, x.ThoiDiemKetThucEpoch, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) THEN 1 ELSE 0 END AS HocVienHopLe FROM lms_simulation.GhiDanh x ) g GROUP BY 1) a ON a.MaLopHocPhan=b.MaLopHocPhan;

-- Ngay
SELECT b.*, DATE_FORMAT(b.Ngay,'%x-W%v') Tuan, IF(WEEKDAY(b.Ngay)=6,'7 · CN',CONCAT(WEEKDAY(b.Ngay)+1,' · T',WEEKDAY(b.Ngay)+2)) Thu,DATE_FORMAT(b.Ngay,'%m') ThangSo,CAST(b.Nam AS CHAR) NamSuKien FROM (SELECT x.Ngay, x.Nam, x.Quy, x.Thang, x.NamThang, x.ThuTrongTuan FROM lms_simulation.Ngay x ) b ;

-- HoatDong
SELECT b.*, IF(b.NopTheoNhom=1,'Nhóm','Cá nhân') HinhThuc, CASE b.LoaiHoatDong WHEN 'assign' THEN 'Bài tập' WHEN 'quiz' THEN 'Quiz' ELSE 'Khác' END NhomHD, CONCAT(b.MaHoatDong,' · ',b.TenHoatDong) TenMuc FROM (SELECT x.MaHoatDong, x.MaLopHocPhan, x.LoaiHoatDong, x.TenHoatDong, x.TheoDoiHoanThanh, x.HanNopGocEpoch, x.DiemToiDaBaiTap, x.NopTheoNhom, CASE WHEN x.HanNopGocEpoch>0 THEN TIMESTAMPADD(SECOND, x.HanNopGocEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS HanNopVN FROM lms_simulation.HoatDong x ) b ;

-- GhiDanh
SELECT b.*, IF(b.SoPhuongThucGhiDanh>1,'Nhiều cách','Tối đa một cách') NhomGD,IF(DATEDIFF(b.NgayGhiDanh,a.Dau)>13,'Sau 14 ngày','14 ngày đầu') TuanVao FROM (SELECT x.MaGhiDanh, x.MaNguoiDung, x.MaLopHocPhan, x.LaSinhVien, x.LaGiangVien, x.SoPhuongThucGhiDanh, x.CoGhiDanhHoatDong, x.NgayGhiDanh, x.ThoiDiemGhiDanhEpoch, x.ThoiDiemBatDauEpoch, x.ThoiDiemKetThucEpoch, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) THEN 1 ELSE 0 END AS HocVienHopLe FROM lms_simulation.GhiDanh x ) b LEFT JOIN (SELECT MaLopHocPhan, MIN(NgayGhiDanh) Dau FROM lms_simulation.GhiDanh WHERE LaSinhVien=1 GROUP BY 1) a ON a.MaLopHocPhan=b.MaLopHocPhan;

-- NopBai
SELECT b.*, CASE WHEN b.ChenhLechHanGiay IS NULL THEN 'Không có hạn' WHEN b.ChenhLechHanGiay<0 THEN '05 · Trễ' WHEN b.ChenhLechHanGiay<=3600 THEN '04 · 0–1 giờ' WHEN b.ChenhLechHanGiay<=21600 THEN '03 · 1–6 giờ' WHEN b.ChenhLechHanGiay<=86400 THEN '02 · 6–24 giờ' ELSE '01 · Trên 24 giờ' END KhoangHan,
CASE WHEN b.ThoiGianChamNgay IS NULL THEN '07 · Thiếu mốc' WHEN b.ThoiGianChamNgay<=1 THEN '01 · ≤1' WHEN b.ThoiGianChamNgay<=3 THEN '02 · 1–3' WHEN b.ThoiGianChamNgay<=7 THEN '03 · 3–7' WHEN b.ThoiGianChamNgay<=14 THEN '04 · 7–14' WHEN b.ThoiGianChamNgay<=30 THEN '05 · 14–30' ELSE '06 · >30' END NhomCham FROM (SELECT x.MaBanNop, x.MaHoatDong, x.MaNguoiDung, x.MaNhomNguon, x.LaSinhVien, x.TrangThai, x.LanNop, x.LaBanMoiNhat, x.ThoiDiemTaoEpoch, x.ThoiDiemCapNhatEpoch, x.NgayCapNhat, x.NhanXetHanGoc, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) AND EXISTS (SELECT 1 FROM lms_simulation.GhiDanh g WHERE g.MaNguoiDung=x.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan AND g.LaSinhVien=1) THEN 1 ELSE 0 END AS HocVienHopLe, CASE WHEN x.ThoiDiemCapNhatEpoch>0 THEN TIMESTAMPADD(SECOND, x.ThoiDiemCapNhatEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS LucNopVN, CASE WHEN h.HanNopGocEpoch>0 AND x.TrangThai='submitted' THEN h.HanNopGocEpoch-x.ThoiDiemCapNhatEpoch END AS ChenhLechHanGiay, CASE WHEN x.TrangThai='submitted' AND x.LaBanMoiNhat=1 AND z.Cham>=x.ThoiDiemCapNhatEpoch THEN (z.Cham-x.ThoiDiemCapNhatEpoch)/86400.0 END AS ThoiGianChamNgay,IF(z.Cham IS NULL,1,0) ChoCham FROM lms_simulation.NopBai x JOIN lms_simulation.HoatDong h ON h.MaHoatDong=x.MaHoatDong
LEFT JOIN (
 SELECT m.MaHoatDong,d.MaNguoiDung,MAX(d.ThoiDiemCapNhatEpoch) AS Cham
 FROM lms_simulation.Diem d JOIN lms_simulation.MucDiem m ON m.MaMucDiem=d.MaMucDiem
 WHERE m.LoaiMucDiem='mod' AND m.LoaiHoatDongNguon='assign' AND m.KieuDiem=1
 AND d.NguonDiem<>'ChuaCham' AND d.BiLoaiTru=0 AND d.AnDiemNguon=0 AND m.AnDiemNguon=0
 GROUP BY m.MaHoatDong,d.MaNguoiDung
) z ON z.MaHoatDong=x.MaHoatDong AND z.MaNguoiDung=x.MaNguoiDung) b ;

-- LanLamQuiz
SELECT b.*, IF(b.TrangThai='finished' AND b.KetThucVN>=b.BatDauVN,TIMESTAMPDIFF(SECOND,b.BatDauVN,b.KetThucVN)/60.0,NULL) Phut,CASE WHEN b.TrangThai<>'finished' OR b.KetThucVN IS NULL OR b.KetThucVN<b.BatDauVN THEN 'Chưa rõ' WHEN TIMESTAMPDIFF(SECOND,b.BatDauVN,b.KetThucVN)<300 THEN '01 · <5' WHEN TIMESTAMPDIFF(SECOND,b.BatDauVN,b.KetThucVN)<900 THEN '02 · 5–15' WHEN TIMESTAMPDIFF(SECOND,b.BatDauVN,b.KetThucVN)<1800 THEN '03 · 15–30' WHEN TIMESTAMPDIFF(SECOND,b.BatDauVN,b.KetThucVN)<3600 THEN '04 · 30–60' ELSE '05 · ≥60' END NhomPhut, IF(b.SoLanLam>=3,'Lần 3+',CONCAT('Lần ',b.SoLanLam)) Lan, IF(b.TrangThai='finished','Hoàn thành','Chưa xong') KetQua FROM (SELECT x.MaLanLam, x.MaHoatDong, x.MaNguoiDung, x.LaSinhVien, x.SoLanLam, x.LaXemThu, x.TrangThai, x.TongDiemTho, x.ThoiDiemBatDauEpoch, x.ThoiDiemKetThucEpoch, x.NgayBatDau, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) AND EXISTS (SELECT 1 FROM lms_simulation.GhiDanh g WHERE g.MaNguoiDung=x.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan AND g.LaSinhVien=1) THEN 1 ELSE 0 END AS HocVienHopLe, CASE WHEN x.ThoiDiemBatDauEpoch>0 THEN TIMESTAMPADD(SECOND, x.ThoiDiemBatDauEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS BatDauVN, CASE WHEN x.ThoiDiemKetThucEpoch>0 THEN TIMESTAMPADD(SECOND, x.ThoiDiemKetThucEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END AS KetThucVN FROM lms_simulation.LanLamQuiz x JOIN lms_simulation.HoatDong h ON h.MaHoatDong=x.MaHoatDong) b ;

-- MucDiem
SELECT x.MaMucDiem, x.MaLopHocPhan, x.MaHoatDong, x.TenMucDiem, x.LoaiMucDiem, x.LoaiHoatDongNguon, x.KieuDiem, x.DiemToiThieu, x.DiemToiDa, x.NguongDatNguon, x.AnDiemNguon, x.CanCapNhatNguon FROM lms_simulation.MucDiem x ;

-- Diem
SELECT b.*, CASE WHEN b.NguonDiem='ChuaCham' THEN 'Chưa chấm' WHEN b.DiemQuyDoi10>=9 THEN '9–10' ELSE CONCAT(FLOOR(b.DiemQuyDoi10),'–',FLOOR(b.DiemQuyDoi10)+1) END PhoDiem FROM (SELECT x.MaBanGhiDiem, x.MaMucDiem, x.MaNguoiDung, x.LaSinhVien, x.DiemChinhThuc, x.DiemQuyDoi10, x.BiLoaiTru, x.AnDiemNguon, x.ThoiDiemCapNhatEpoch, x.NgayCapNhat, x.NguonDiem, CASE WHEN x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1) AND EXISTS (SELECT 1 FROM lms_simulation.GhiDanh g WHERE g.MaNguoiDung=x.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan AND g.LaSinhVien=1) THEN 1 ELSE 0 END AS HocVienHopLe FROM lms_simulation.Diem x JOIN lms_simulation.MucDiem h ON h.MaMucDiem=x.MaMucDiem) b ;

-- ThongTinDuLieu
SELECT x.MaThongTin, x.ChuDe FROM lms_simulation.ThongTinDuLieu x ;

-- SuKien
SELECT e.*, HOUR(CASE WHEN e.Luc>0 THEN TIMESTAMPADD(SECOND, e.Luc, CAST('1970-01-01 07:00:00' AS DATETIME)) END) Gio, IF(s.ThoiDiemKetThucEpoch>0 AND e.Luc>s.ThoiDiemKetThucEpoch,1,0) SauHan FROM (SELECT a.MaLopHocPhan,n.MaNguoiDung,n.MaHoatDong,n.NgayCapNhat Ngay,n.ThoiDiemCapNhatEpoch Luc,'Nộp bài' Loai,IF(a.HanNopGocEpoch<=0,'Chưa có hạn',IF(a.HanNopGocEpoch>=n.ThoiDiemCapNhatEpoch,'Đúng hạn','Trễ')) Nhan
FROM lms_simulation.NopBai n JOIN lms_simulation.HoatDong a ON a.MaHoatDong=n.MaHoatDong WHERE n.LaSinhVien=1 AND n.LaBanMoiNhat=1 AND n.TrangThai='submitted'
UNION ALL
SELECT a.MaLopHocPhan,q.MaNguoiDung,q.MaHoatDong,q.NgayBatDau,q.ThoiDiemBatDauEpoch,'Quiz',IF(q.TrangThai='finished','Xong','Dở')
FROM lms_simulation.LanLamQuiz q JOIN lms_simulation.HoatDong a ON a.MaHoatDong=q.MaHoatDong WHERE q.LaSinhVien=1 AND q.LaXemThu=0) e JOIN (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)) s USING (MaNguoiDung,MaLopHocPhan);

-- KyVong
SELECT s.MaNguoiDung,s.MaLopHocPhan,a.MaHoatDong,DATE(CASE WHEN a.HanNopGocEpoch>0 THEN TIMESTAMPADD(SECOND, a.HanNopGocEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END) Han,a.HanNopGocEpoch HanGiay, n.Nop,IF(a.NopTheoNhom=1,'Nhóm','Cá nhân') HinhThuc,CASE WHEN n.Nop IS NULL THEN 'Chưa nộp' WHEN n.Nop<=a.HanNopGocEpoch THEN 'Đúng hạn' ELSE 'Trễ' END TinhTrang
FROM (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)) s JOIN lms_simulation.HoatDong a ON a.MaLopHocPhan=s.MaLopHocPhan AND a.LoaiHoatDong='assign' AND a.HanNopGocEpoch>0 AND a.HanNopGocEpoch>=s.ThoiDiemGhiDanhEpoch
LEFT JOIN (SELECT MaNguoiDung,MaHoatDong,MAX(ThoiDiemCapNhatEpoch) Nop FROM lms_simulation.NopBai WHERE LaBanMoiNhat=1 AND LaSinhVien=1 AND TrangThai='submitted' GROUP BY 1,2) n ON n.MaHoatDong=a.MaHoatDong AND n.MaNguoiDung=s.MaNguoiDung;

-- DongThoi
WITH RECURSIVE slots AS (
SELECT q.MaHoatDong,q.MaNguoiDung,CAST(CEIL(q.ThoiDiemBatDauEpoch/900)*900 AS SIGNED) tick,q.ThoiDiemKetThucEpoch endat
FROM lms_simulation.LanLamQuiz q JOIN lms_simulation.HoatDong h USING(MaHoatDong) JOIN (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)) s ON s.MaLopHocPhan=h.MaLopHocPhan AND s.MaNguoiDung=q.MaNguoiDung
WHERE q.LaSinhVien=1 AND q.LaXemThu=0 AND q.TrangThai='finished' AND q.ThoiDiemKetThucEpoch>q.ThoiDiemBatDauEpoch AND q.ThoiDiemKetThucEpoch-q.ThoiDiemBatDauEpoch<=86400
UNION ALL SELECT MaHoatDong,MaNguoiDung,tick+900,endat FROM slots WHERE tick+900<endat)
SELECT MaHoatDong,MaNguoiDung,DATE(CASE WHEN tick>0 THEN TIMESTAMPADD(SECOND, tick, CAST('1970-01-01 07:00:00' AS DATETIME)) END) Ngay, DATE_FORMAT(CASE WHEN tick>0 THEN TIMESTAMPADD(SECOND, tick, CAST('1970-01-01 07:00:00' AS DATETIME)) END,'%H:%i') Moc,CASE WHEN tick>0 THEN TIMESTAMPADD(SECOND, tick, CAST('1970-01-01 07:00:00' AS DATETIME)) END Luc FROM slots WHERE tick<endat;

-- GiangDay
SELECT g.MaLopHocPhan, GROUP_CONCAT(DISTINCT n.HoTen ORDER BY n.HoTen SEPARATOR ', ') TenGV FROM lms_simulation.GhiDanh g JOIN lms_simulation.NguoiDung n USING(MaNguoiDung) WHERE g.LaGiangVien=1 GROUP BY g.MaLopHocPhan;

-- HoSo
SELECT DISTINCT n.MaNguoiDung, CONCAT(n.HoTen,' · ',n.MaNguoiDung) SinhVien FROM lms_simulation.NguoiDung n JOIN (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)) s USING(MaNguoiDung);

-- TheoDoi
WITH ds AS (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)), sk AS (SELECT e.*, HOUR(CASE WHEN e.Luc>0 THEN TIMESTAMPADD(SECOND, e.Luc, CAST('1970-01-01 07:00:00' AS DATETIME)) END) Gio, IF(s.ThoiDiemKetThucEpoch>0 AND e.Luc>s.ThoiDiemKetThucEpoch,1,0) SauHan FROM (SELECT a.MaLopHocPhan,n.MaNguoiDung,n.MaHoatDong,n.NgayCapNhat Ngay,n.ThoiDiemCapNhatEpoch Luc,'Nộp bài' Loai,IF(a.HanNopGocEpoch<=0,'Chưa có hạn',IF(a.HanNopGocEpoch>=n.ThoiDiemCapNhatEpoch,'Đúng hạn','Trễ')) Nhan
FROM lms_simulation.NopBai n JOIN lms_simulation.HoatDong a ON a.MaHoatDong=n.MaHoatDong WHERE n.LaSinhVien=1 AND n.LaBanMoiNhat=1 AND n.TrangThai='submitted'
UNION ALL
SELECT a.MaLopHocPhan,q.MaNguoiDung,q.MaHoatDong,q.NgayBatDau,q.ThoiDiemBatDauEpoch,'Quiz',IF(q.TrangThai='finished','Xong','Dở')
FROM lms_simulation.LanLamQuiz q JOIN lms_simulation.HoatDong a ON a.MaHoatDong=q.MaHoatDong WHERE q.LaSinhVien=1 AND q.LaXemThu=0) e JOIN (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)) s USING (MaNguoiDung,MaLopHocPhan)), ky AS (SELECT s.MaNguoiDung,s.MaLopHocPhan,a.MaHoatDong,DATE(CASE WHEN a.HanNopGocEpoch>0 THEN TIMESTAMPADD(SECOND, a.HanNopGocEpoch, CAST('1970-01-01 07:00:00' AS DATETIME)) END) Han,a.HanNopGocEpoch HanGiay, n.Nop,IF(a.NopTheoNhom=1,'Nhóm','Cá nhân') HinhThuc,CASE WHEN n.Nop IS NULL THEN 'Chưa nộp' WHEN n.Nop<=a.HanNopGocEpoch THEN 'Đúng hạn' ELSE 'Trễ' END TinhTrang
FROM (SELECT x.MaNguoiDung,x.MaLopHocPhan,x.NgayGhiDanh,x.ThoiDiemGhiDanhEpoch,x.ThoiDiemKetThucEpoch FROM lms_simulation.GhiDanh x WHERE x.LaSinhVien=1 AND NOT EXISTS (SELECT 1 FROM lms_simulation.GhiDanh gv WHERE gv.MaNguoiDung=x.MaNguoiDung AND gv.LaGiangVien=1)) s JOIN lms_simulation.HoatDong a ON a.MaLopHocPhan=s.MaLopHocPhan AND a.LoaiHoatDong='assign' AND a.HanNopGocEpoch>0 AND a.HanNopGocEpoch>=s.ThoiDiemGhiDanhEpoch
LEFT JOIN (SELECT MaNguoiDung,MaHoatDong,MAX(ThoiDiemCapNhatEpoch) Nop FROM lms_simulation.NopBai WHERE LaBanMoiNhat=1 AND LaSinhVien=1 AND TrangThai='submitted' GROUP BY 1,2) n ON n.MaHoatDong=a.MaHoatDong AND n.MaNguoiDung=s.MaNguoiDung),
moc AS (SELECT DATE_SUB(a.Cuoi,INTERVAL b.lui WEEK) Ngay,b.lui FROM (SELECT MAX(Ngay) Cuoi FROM sk) a STRAIGHT_JOIN (SELECT 0 lui UNION ALL SELECT 1 lui UNION ALL SELECT 2 lui UNION ALL SELECT 3 lui UNION ALL SELECT 4 lui UNION ALL SELECT 5 lui UNION ALL SELECT 6 lui UNION ALL SELECT 7 lui UNION ALL SELECT 8 lui UNION ALL SELECT 9 lui UNION ALL SELECT 10 lui UNION ALL SELECT 11 lui UNION ALL SELECT 12 lui) b LIMIT 13),
ls AS (SELECT MaLopHocPhan,MaNguoiDung,m.lui,MAX(sk.Ngay) GanNhat,SUM(Nhan='Dở') SoDo,SUM(Nhan='Xong') SoXong FROM sk JOIN moc m ON sk.Ngay<=m.Ngay GROUP BY 1,2,3),
bt AS (SELECT MaLopHocPhan,MaNguoiDung,m.lui,COUNT(*) PhaiNop,SUM(IF(k.Nop<(DATEDIFF(m.Ngay,'1970-01-01')+1)*86400-25200,1,0)) DaNop,SUM(IF(k.Nop<=k.HanGiay,1,0)) DungHan FROM ky k JOIN moc m ON k.Han<=m.Ngay GROUP BY 1,2,3),
dt AS (SELECT v.MaLopHocPhan,d.MaNguoiDung,m.lui,AVG(IF(v.LoaiMucDiem='course',d.DiemQuyDoi10,NULL)) DiemTam, AVG(IF(v.LoaiHoatDongNguon='quiz',d.DiemQuyDoi10,NULL)) DiemQuiz
FROM lms_simulation.Diem d JOIN lms_simulation.MucDiem v USING(MaMucDiem) JOIN moc m ON d.NgayCapNhat<=m.Ngay WHERE d.NguonDiem<>'ChuaCham' AND d.BiLoaiTru=0 AND d.AnDiemNguon=0 AND v.AnDiemNguon=0 AND (v.LoaiMucDiem='course' OR v.LoaiHoatDongNguon='quiz') GROUP BY 1,2,3)
SELECT s.MaLopHocPhan,s.MaNguoiDung,m.Ngay Moc,m.lui TuanLui,GREATEST(0,DATEDIFF(m.Ngay,COALESCE(l.GanNhat,s.NgayGhiDanh))) Nghi,IFNULL(b.PhaiNop,0) PhaiNop,IFNULL(b.DaNop,0) DaNop,IFNULL(b.DungHan,0) DungHan,IFNULL(l.SoDo,0) SoDo,IFNULL(l.SoXong,0) SoXong,d.DiemTam,d.DiemQuiz
FROM ds s JOIN moc m ON s.NgayGhiDanh<=m.Ngay
LEFT JOIN ls l ON s.MaLopHocPhan=l.MaLopHocPhan AND s.MaNguoiDung=l.MaNguoiDung AND m.lui=l.lui
LEFT JOIN bt b ON s.MaLopHocPhan=b.MaLopHocPhan AND s.MaNguoiDung=b.MaNguoiDung AND m.lui=b.lui
LEFT JOIN dt d ON s.MaLopHocPhan=d.MaLopHocPhan AND s.MaNguoiDung=d.MaNguoiDung AND m.lui=d.lui;

-- KiemKe
SELECT 'NguoiDung' Bang, COUNT(*) SoDong, CAST(NULL AS DATE) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.NguoiDung UNION ALL SELECT 'LopHocPhan' Bang, COUNT(*) SoDong, CAST(NULL AS DATE) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.LopHocPhan UNION ALL SELECT 'Ngay' Bang, COUNT(*) SoDong, MAX(Ngay) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.Ngay UNION ALL SELECT 'HoatDong' Bang, COUNT(*) SoDong, CAST(NULL AS DATE) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.HoatDong UNION ALL SELECT 'GhiDanh' Bang, COUNT(*) SoDong, MAX(NgayGhiDanh) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.GhiDanh UNION ALL SELECT 'NopBai' Bang, COUNT(*) SoDong, MAX(NgayCapNhat) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.NopBai UNION ALL SELECT 'LanLamQuiz' Bang, COUNT(*) SoDong, MAX(NgayBatDau) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.LanLamQuiz UNION ALL SELECT 'MucDiem' Bang, COUNT(*) SoDong, CAST(NULL AS DATE) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.MucDiem UNION ALL SELECT 'Diem' Bang, COUNT(*) SoDong, MAX(NgayCapNhat) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.Diem UNION ALL SELECT 'ThongTinDuLieu' Bang, COUNT(*) SoDong, CAST(NULL AS DATE) GanNhat,UTC_TIMESTAMP()+INTERVAL 7 HOUR LucNap FROM lms_simulation.ThongTinDuLieu;

-- NgoaiLe
SELECT 'Điểm thiếu ghi danh' VanDe,COUNT(*) SoLoi FROM lms_simulation.Diem d JOIN lms_simulation.MucDiem m ON m.MaMucDiem=d.MaMucDiem LEFT JOIN lms_simulation.GhiDanh g ON g.MaNguoiDung=d.MaNguoiDung AND g.MaLopHocPhan=m.MaLopHocPhan WHERE g.MaGhiDanh IS NULL UNION ALL SELECT 'Thiếu trong tệp nguồn' VanDe,COUNT(*) SoLoi FROM lms_simulation.NguoiDung WHERE CoTrongTepNguon=0 UNION ALL SELECT 'Thiếu lớp' VanDe,COUNT(*) SoLoi FROM lms_simulation.HoatDong a LEFT JOIN lms_simulation.LopHocPhan l ON a.MaLopHocPhan=l.MaLopHocPhan WHERE l.MaLopHocPhan IS NULL UNION ALL SELECT 'Thiếu mục điểm' VanDe,COUNT(*) SoLoi FROM lms_simulation.Diem d LEFT JOIN lms_simulation.MucDiem m ON m.MaMucDiem=d.MaMucDiem WHERE m.MaMucDiem IS NULL UNION ALL SELECT 'Thiếu hoạt động' VanDe,COUNT(*) SoLoi FROM lms_simulation.NopBai n LEFT JOIN lms_simulation.HoatDong a ON a.MaHoatDong=n.MaHoatDong WHERE a.MaHoatDong IS NULL UNION ALL SELECT 'Ghi danh trùng cặp',COUNT(*) FROM (SELECT 1 FROM lms_simulation.GhiDanh GROUP BY MaLopHocPhan,MaNguoiDung HAVING COUNT(*)>1) z;
ROLLBACK;
