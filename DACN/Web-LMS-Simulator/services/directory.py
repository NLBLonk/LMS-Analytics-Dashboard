"""Danh bạ chỉ đọc. Ưu tiên vai trò giảng viên trên toàn LMS."""

import re
import unicodedata
import config as c

from services.roles import account_source, student_filter
from services.validator import number

ROLES = {"students": student_filter(), "lecturers": "g.LaGiangVien=1"}
COURSE_FIELDS = f"""
    l.MaLopHocPhan AS id, l.TenLopHocPhan AS label, l.TenVietTat AS code, l.TenDanhMuc AS category,
    (SELECT COUNT(*) FROM GhiDanh s WHERE s.MaLopHocPhan=l.MaLopHocPhan AND {student_filter("s")}) AS students,
    (SELECT COUNT(*) FROM GhiDanh t WHERE t.MaLopHocPhan=l.MaLopHocPhan AND t.LaGiangVien=1) AS lecturers,
    (SELECT COUNT(*) FROM HoatDong h WHERE h.MaLopHocPhan=l.MaLopHocPhan AND h.LoaiHoatDong='assign') AS assignments,
    (SELECT COUNT(*) FROM HoatDong h WHERE h.MaLopHocPhan=l.MaLopHocPhan AND h.LoaiHoatDong='quiz') AS quizzes
"""

STUDENT_ACTIVITY = """,
            (SELECT COUNT(*) FROM NopBai b JOIN HoatDong h USING(MaHoatDong)
             WHERE b.MaNguoiDung=g.MaNguoiDung AND h.MaLopHocPhan=g.MaLopHocPhan
             AND b.TrangThai='submitted' AND b.LaSinhVien=1) AS submitted,
            (SELECT COUNT(*) FROM LanLamQuiz q JOIN HoatDong h USING(MaHoatDong)
             WHERE q.MaNguoiDung=g.MaNguoiDung AND h.MaLopHocPhan=g.MaLopHocPhan
             AND q.TrangThai='finished' AND q.LaXemThu=0 AND q.LaSinhVien=1) AS finished"""


def name_field(db):
    # Chỉ phục vụ họ tên khi trang quản trị có xác thực và đã nâng cấp schema.
    return "u.HoTen" if c.PASSWORD and "HoTen" in db.columns("NguoiDung") else "NULL"


def person_name(db, uid):
    if name_field(db) != "NULL":
        return db.val("SELECT HoTen FROM NguoiDung WHERE MaNguoiDung=?", [uid])


def fold(value):
    normalized = unicodedata.normalize("NFD", (value or "").casefold().replace("đ", "d"))
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def person_filter(db, kind, query, params):
    query = " ".join(query[:120].split())
    if not query:
        return ""
    prefix = "SV" if kind == "students" else "GV"
    match = re.fullmatch(prefix + r"\s*([0-9]+)", query, re.I)
    if match:
        params.append(match[1])
        return " AND CAST(u.MaNguoiDung AS CHAR)=?"
    if query.isascii() and query.isdigit():
        params.append("%" + query + "%")
        return " AND CAST(u.MaNguoiDung AS CHAR) LIKE ?"
    if name_field(db) == "NULL" or re.fullmatch(r"(SV|GV)\s*[0-9]+", query, re.I):
        return " AND 1=0"
    term = fold(query)
    if not term:
        return " AND 1=0"
    # Dùng cùng quy tắc bỏ dấu cho cả hai hệ quản trị, kể cả chữ Đ.
    ids = [
        uid
        for uid, name in db.run("SELECT MaNguoiDung,HoTen FROM NguoiDung WHERE HoTen IS NOT NULL")
        if term in fold(name)
    ]
    if not ids:
        return " AND 1=0"
    params.extend(ids)
    return " AND u.MaNguoiDung IN (" + ",".join("?" for _ in ids) + ")"


def listing(db, kind, args):
    page = number(args.get("page", 1), 1, 1000000)
    size = number(args.get("limit", 20), 1, 100)
    query = args.get("q", "").strip()[:120]
    params = []
    if kind == "classes":
        fields = COURSE_FIELDS
        source = "FROM LopHocPhan l WHERE 1=1"
        key = "l.MaLopHocPhan"
        if args.get("category"):
            source += " AND l.MaDanhMuc=?"
            params.append(number(args["category"], 0))
        if query:
            pattern = "%" + query.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
            source += """ AND (CAST(l.MaLopHocPhan AS CHAR) LIKE ? ESCAPE '!'
                OR LOWER(l.TenLopHocPhan) LIKE LOWER(?) ESCAPE '!'
                OR LOWER(l.TenVietTat) LIKE LOWER(?) ESCAPE '!')"""
            params.extend([pattern] * 3)
    else:
        key = "u.MaNguoiDung"
        source = account_source(kind)
        if args.get("course"):
            source += " AND g.MaLopHocPhan=?"
            params.append(number(args["course"]))
        source += person_filter(db, kind, query, params)
        fields = f"""u.MaNguoiDung AS id, MAX({name_field(db)}) AS fullName, MAX(g.NgayGhiDanh) AS joined,
            COUNT(CASE WHEN g.CoGhiDanhHoatDong=1 THEN 1 END) AS activeCount,
            (SELECT COUNT(*) FROM GhiDanh z WHERE z.MaNguoiDung=u.MaNguoiDung
             AND z.{"LaSinhVien" if kind == "students" else "LaGiangVien"}=1) AS totalCourses"""
        if args.get("course"):
            fields += (
                STUDENT_ACTIVITY
                if kind == "students"
                else f""",
                (SELECT COUNT(*) FROM GhiDanh s WHERE s.MaLopHocPhan=g.MaLopHocPhan
                 AND {student_filter("s")}) AS learners"""
            )
        elif kind == "students":
            fields += """, (SELECT COUNT(*) FROM NopBai b WHERE b.MaNguoiDung=u.MaNguoiDung
                     AND b.TrangThai='submitted' AND b.LaSinhVien=1) AS submitted,
                 (SELECT COUNT(*) FROM LanLamQuiz q WHERE q.MaNguoiDung=u.MaNguoiDung
                     AND q.TrangThai='finished' AND q.LaXemThu=0 AND q.LaSinhVien=1) AS finished"""
        else:
            fields += f""", (SELECT COUNT(DISTINCT s.MaNguoiDung) FROM GhiDanh t JOIN GhiDanh s
                ON s.MaLopHocPhan=t.MaLopHocPhan AND {student_filter("s")}
                WHERE t.MaNguoiDung=u.MaNguoiDung AND t.LaGiangVien=1) AS learners"""
    total = db.val(f"SELECT COUNT(DISTINCT {key}) {source}", params)
    group = "" if kind == "classes" else " GROUP BY u.MaNguoiDung"
    if kind != "classes" and args.get("course"):
        group += ", g.MaLopHocPhan"
    rows = db.rows(
        f"SELECT {fields} {source}{group} ORDER BY {key} LIMIT ? OFFSET ?",
        [*params, size, (page - 1) * size],
    )
    result = dict(rows=rows, total=total, page=page, more=page * size < total)
    if kind == "classes":
        result["categories"] = db.rows("""SELECT MaDanhMuc AS id, MAX(TenDanhMuc) AS label
            FROM LopHocPhan WHERE MaDanhMuc IS NOT NULL GROUP BY MaDanhMuc ORDER BY label""")
    return result


def detail(db, kind, uid):
    if kind == "classes":
        return db.one(f"SELECT {COURSE_FIELDS} FROM LopHocPhan l WHERE l.MaLopHocPhan=?", [uid])

    role = ROLES[kind]
    fields = COURSE_FIELDS
    if kind == "students":
        fields += (
            STUDENT_ACTIVITY
            + """,
            (SELECT d.DiemQuyDoi10 FROM Diem d JOIN MucDiem m USING(MaMucDiem)
             WHERE d.MaNguoiDung=g.MaNguoiDung AND m.MaLopHocPhan=g.MaLopHocPhan
             AND d.LaSinhVien=1 AND m.LoaiMucDiem='course' AND m.KieuDiem=1 AND m.CanCapNhatNguon=0
             AND COALESCE(d.BiLoaiTru,0)=0 AND COALESCE(d.AnDiemNguon,0)=0
             AND COALESCE(m.AnDiemNguon,0)=0) AS meanScore"""
        )
    rows = db.rows(
        f"""SELECT {fields}, g.NgayGhiDanh AS joined, g.CoGhiDanhHoatDong AS active
        FROM GhiDanh g JOIN LopHocPhan l USING(MaLopHocPhan)
        WHERE {role} AND g.MaNguoiDung=? ORDER BY g.NgayGhiDanh DESC, g.MaLopHocPhan""",
        [uid],
    )
    if not rows and not db.val(f"SELECT 1 {account_source(kind)} AND u.MaNguoiDung=?", [uid]):
        return None
    return dict(id=uid, fullName=person_name(db, uid), courses=rows)
