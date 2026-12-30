"""Khởi tạo MỘT lần với tài khoản quản trị. Không chạy trong ứng dụng web."""

import re
import secrets
import sys
import pymysql
from dotenv import set_key
import config as c
from database import DB, script
from services.roles import student_filter


def prepare():
    if c.TARGET != "lms_simulation" or c.SOURCE != "lms_cntt_du_lieu_thay_v2":
        raise ValueError("Tên database không hợp lệ.")
    with pymysql.connect(**c.DB) as conn:
        db = DB(conn)
        host = db.val("SELECT substring_index(user(),'@',-1)")
        if not re.fullmatch(r"[a-zA-Z0-9.:_-]+", host):
            raise ValueError("Không xác định được máy khách.")
        if db.val("SELECT COUNT(*) FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME=?", [c.TARGET]):
            raise ValueError("Đích đã tồn tại. Không ghi đè.")
        for sql in (script("setup_simulation") + script("support")).split(";"):
            if sql.strip():
                db.run(sql)
        counts = db.counts()
        for t, count in counts.items():
            if count != db.val(f"SELECT COUNT(*) FROM lms_cntt_du_lieu_thay_v2.{t}"):
                raise ValueError("Số lượng không khớp. Chưa bật sử dụng.")
        print("Verified", counts, sum(counts.values()))
        user = "lms_app_" + secrets.token_hex(4)
        password = secrets.token_urlsafe(32)
        db.run("CREATE USER ?@? IDENTIFIED BY ?", [user, host, password])
        db.run("GRANT SELECT ON lms_simulation.* TO ?@?", [user, host])
        for t in [*c.KINDS, "NguoiDung", "LopHocPhan", "HoatDong", "MucDiem", "Ngay", "PhienMoPhong", "NhatKyMoPhong", "BanGhiMoPhong"]:
            rights = {
                "NhatKyMoPhong": "INSERT",
                "BanGhiMoPhong": "INSERT",
                "PhienMoPhong": "INSERT,UPDATE",
                "NguoiDung": "INSERT,DELETE",
                "LopHocPhan": "INSERT,DELETE",
                "HoatDong": "INSERT,DELETE",
                "MucDiem": "INSERT,UPDATE,DELETE",
                "Ngay": "INSERT,DELETE",
            }.get(t, "INSERT,UPDATE,DELETE")
            db.run(f"GRANT {rights} ON lms_simulation.{t} TO ?@?", [user, host])
        conn.commit()
        with pymysql.connect(**{**c.DB, "user": user, "password": password}, database=c.TARGET) as app:
            check = DB(app)
            if check.counts() != counts:
                raise ValueError("Lỗi kiểm tra tài khoản.")
            print(
                "Student",
                check.val(f"SELECT COUNT(DISTINCT g.MaNguoiDung) FROM GhiDanh g WHERE {student_filter()}"),
            )
            for sql in [
                "SELECT CoGhiDanhHoatDong,LaSinhVien,COUNT(*),SUM(ThoiDiemKetThucEpoch>0) FROM GhiDanh GROUP BY 1,2",
                "SELECT COUNT(*) FROM Diem WHERE NgayCapNhat IS NULL AND DiemChinhThuc IS NOT NULL",
                "SELECT NopTheoNhom,MaNhomNguon IS NULL,COUNT(*) FROM NopBai JOIN HoatDong USING(MaHoatDong) WHERE MaNguoiDung IS NULL GROUP BY 1,2",
                "SELECT COUNT(*) FROM (SELECT MaHoatDong,MaNguoiDung,LanNop FROM NopBai WHERE MaNguoiDung IS NOT NULL GROUP BY 1,2,3 HAVING COUNT(*)>1) AS d",
                "SELECT MIN(MaNguoiDung),MAX(MaNguoiDung) FROM NguoiDung",
            ]:
                print(check.run(sql).fetchall())
        for key, value in [
            ("DB_PASSWORD", password),
            ("DB_USER", user),
            ("DRY_RUN", "true"),
            ("USE_MARIADB", "true"),
        ]:
            set_key(c.ROOT / ".env", key, value)
        print("Application account ready.")


if __name__ == "__main__":
    if sys.argv[1:] != ["--create"]:
        raise SystemExit("python prepare.py --create")
    try:
        prepare()
    except pymysql.Error as e:
        raise SystemExit("MariaDB error " + str(e.args[0]))
