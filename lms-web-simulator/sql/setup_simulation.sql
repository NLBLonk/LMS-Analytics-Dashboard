-- Chỉ chạy trên đích mới bằng prepare.py. Dừng ngay nếu đích đã tồn tại.
CREATE DATABASE lms_simulation CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lms_simulation;
CREATE TABLE lms_simulation.NguoiDung LIKE lms_cntt_du_lieu_thay_v2.NguoiDung;
CREATE TABLE lms_simulation.LopHocPhan LIKE lms_cntt_du_lieu_thay_v2.LopHocPhan;
CREATE TABLE lms_simulation.Ngay LIKE lms_cntt_du_lieu_thay_v2.Ngay;
CREATE TABLE lms_simulation.HoatDong LIKE lms_cntt_du_lieu_thay_v2.HoatDong;
CREATE TABLE lms_simulation.GhiDanh LIKE lms_cntt_du_lieu_thay_v2.GhiDanh;
CREATE TABLE lms_simulation.NopBai LIKE lms_cntt_du_lieu_thay_v2.NopBai;
CREATE TABLE lms_simulation.LanLamQuiz LIKE lms_cntt_du_lieu_thay_v2.LanLamQuiz;
CREATE TABLE lms_simulation.MucDiem LIKE lms_cntt_du_lieu_thay_v2.MucDiem;
CREATE TABLE lms_simulation.Diem LIKE lms_cntt_du_lieu_thay_v2.Diem;
CREATE TABLE lms_simulation.ThongTinDuLieu LIKE lms_cntt_du_lieu_thay_v2.ThongTinDuLieu;
ALTER TABLE lms_simulation.HoatDong ADD FOREIGN KEY (MaLopHocPhan) REFERENCES lms_simulation.LopHocPhan(MaLopHocPhan);
ALTER TABLE lms_simulation.GhiDanh ADD FOREIGN KEY (MaNguoiDung) REFERENCES lms_simulation.NguoiDung(MaNguoiDung),
  ADD FOREIGN KEY (MaLopHocPhan) REFERENCES lms_simulation.LopHocPhan(MaLopHocPhan),
  ADD FOREIGN KEY (NgayGhiDanh) REFERENCES lms_simulation.Ngay(Ngay);
ALTER TABLE lms_simulation.NopBai ADD FOREIGN KEY (MaHoatDong) REFERENCES lms_simulation.HoatDong(MaHoatDong),
  ADD FOREIGN KEY (MaNguoiDung) REFERENCES lms_simulation.NguoiDung(MaNguoiDung),
  ADD FOREIGN KEY (NgayCapNhat) REFERENCES lms_simulation.Ngay(Ngay);
ALTER TABLE lms_simulation.LanLamQuiz ADD FOREIGN KEY (MaHoatDong) REFERENCES lms_simulation.HoatDong(MaHoatDong),
  ADD FOREIGN KEY (MaNguoiDung) REFERENCES lms_simulation.NguoiDung(MaNguoiDung),
  ADD FOREIGN KEY (NgayBatDau) REFERENCES lms_simulation.Ngay(Ngay);
ALTER TABLE lms_simulation.MucDiem ADD FOREIGN KEY (MaLopHocPhan) REFERENCES lms_simulation.LopHocPhan(MaLopHocPhan),
  ADD FOREIGN KEY (MaHoatDong) REFERENCES lms_simulation.HoatDong(MaHoatDong);
ALTER TABLE lms_simulation.Diem ADD FOREIGN KEY (MaMucDiem) REFERENCES lms_simulation.MucDiem(MaMucDiem),
  ADD FOREIGN KEY (MaNguoiDung) REFERENCES lms_simulation.NguoiDung(MaNguoiDung),
  ADD FOREIGN KEY (NgayCapNhat) REFERENCES lms_simulation.Ngay(Ngay);
ALTER TABLE lms_simulation.NopBai ADD INDEX ix_submission (MaHoatDong,MaNguoiDung,LanNop);
ALTER TABLE lms_simulation.MucDiem ADD INDEX ix_item (MaHoatDong,MaLopHocPhan);
START TRANSACTION;
INSERT INTO lms_simulation.NguoiDung SELECT * FROM lms_cntt_du_lieu_thay_v2.NguoiDung;
INSERT INTO lms_simulation.LopHocPhan SELECT * FROM lms_cntt_du_lieu_thay_v2.LopHocPhan;
INSERT INTO lms_simulation.Ngay SELECT * FROM lms_cntt_du_lieu_thay_v2.Ngay;
INSERT INTO lms_simulation.HoatDong SELECT * FROM lms_cntt_du_lieu_thay_v2.HoatDong;
INSERT INTO lms_simulation.GhiDanh SELECT * FROM lms_cntt_du_lieu_thay_v2.GhiDanh;
INSERT INTO lms_simulation.NopBai SELECT * FROM lms_cntt_du_lieu_thay_v2.NopBai;
INSERT INTO lms_simulation.LanLamQuiz SELECT * FROM lms_cntt_du_lieu_thay_v2.LanLamQuiz;
INSERT INTO lms_simulation.MucDiem SELECT * FROM lms_cntt_du_lieu_thay_v2.MucDiem;
INSERT INTO lms_simulation.Diem SELECT * FROM lms_cntt_du_lieu_thay_v2.Diem;
INSERT INTO lms_simulation.ThongTinDuLieu SELECT * FROM lms_cntt_du_lieu_thay_v2.ThongTinDuLieu;
COMMIT;
