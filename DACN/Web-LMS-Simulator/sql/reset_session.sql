-- Xem trước, không xóa thủ công. Thực thi qua Quản lý phiên để kiểm tra phụ thuộc và xác nhận.
USE lms_simulation;
SET @sid = (SELECT sid FROM BanGhiMoPhong b JOIN PhienMoPhong p ON b.sid=p.id WHERE p.undone IS NULL ORDER BY b.id DESC LIMIT 1);
SELECT @sid AS PhienGanNhat, target, COUNT(*) AS LuotGhi,
 SUM(oldrow='null') AS CanXoa, SUM(oldrow<>'null') AS CanKhoiPhuc
 FROM BanGhiMoPhong WHERE sid=@sid GROUP BY target;
SELECT id,target,rowkey,oldrow,newrow,method,changed FROM BanGhiMoPhong WHERE sid=@sid ORDER BY id DESC LIMIT 100;
