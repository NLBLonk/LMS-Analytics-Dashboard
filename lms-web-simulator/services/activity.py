"""Số lượt ghi danh, nộp bài và làm Quiz trên trang Tổng quan, tính giống dashboard Power BI và Tableau."""
from services.course_grades import is_attendance
from services.roles import student_filter

# Bài nộp: bản mới nhất đã gửi. Quiz: bỏ lượt xem thử, phần điểm danh loại theo tên ở dưới.
RULES = {
    "NopBai": ("MaBanNop", "x.LaBanMoiNhat=1 AND x.TrangThai='submitted' AND h.LoaiHoatDong='assign'"),
    "LanLamQuiz": ("MaLanLam", "x.LaXemThu=0 AND h.LoaiHoatDong='quiz'"),
}
SIMULATED = """ AND x.{pk} IN (SELECT b.rowkey+0 FROM BanGhiMoPhong b JOIN PhienMoPhong p ON p.id=b.sid
    WHERE p.undone IS NULL AND b.oldrow='null' AND b.target='{table}')"""


def activity_counts(db, simulated=False):
    """Chỉ đếm sinh viên đang ghi danh trong lớp. simulated=True: chỉ các dòng do mô phỏng tạo."""
    result = {}
    for table, (pk, rule) in RULES.items():
        rows = db.run(f"""SELECT h.TenHoatDong,COUNT(*) FROM {table} x JOIN HoatDong h USING(MaHoatDong)
            JOIN GhiDanh g ON g.MaLopHocPhan=h.MaLopHocPhan AND g.MaNguoiDung=x.MaNguoiDung
            WHERE x.LaSinhVien=1 AND {rule} AND {student_filter()}
            {SIMULATED.format(pk=pk, table=table) if simulated else ""}
            GROUP BY h.MaHoatDong,h.TenHoatDong""").fetchall()
        result[table] = sum(n for name, n in rows if table != "LanLamQuiz" or not is_attendance(name))
    # Ghi danh: chỉ sinh viên, không tính giảng viên của lớp hay người có dạy lớp khác.
    result["GhiDanh"] = db.val(f"""SELECT COUNT(*) FROM GhiDanh x WHERE {student_filter("x")}
        {SIMULATED.format(pk="MaGhiDanh", table="GhiDanh") if simulated else ""}""")
    return result
