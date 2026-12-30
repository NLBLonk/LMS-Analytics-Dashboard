"""Quy tắc chọn sinh viên dùng chung cho danh bạ và mô phỏng."""


def student_filter(alias="g"):
    # Kiểm tra theo tài khoản trên toàn LMS, kể cả khi dạy và học ở hai lớp khác nhau.
    return f"""{alias}.LaSinhVien=1 AND NOT EXISTS (
        SELECT 1 FROM GhiDanh gv WHERE gv.MaNguoiDung={alias}.MaNguoiDung AND gv.LaGiangVien=1
    )"""


def account_source(kind="students"):
    # Once a person joins a class, the normal enrollment rules take precedence.
    role = student_filter() if kind == "students" else "g.LaGiangVien=1"
    created = "TaoSinhVien" if kind == "students" else "TaoGiangVien"
    return f"""FROM NguoiDung u LEFT JOIN GhiDanh g USING(MaNguoiDung)
        WHERE (({role}) OR (g.MaNguoiDung IS NULL AND u.MaNguoiDung IN (
            SELECT n.uid FROM NhatKyMoPhong n JOIN PhienMoPhong p ON n.sid=p.id
            WHERE n.kind='{created}' AND n.status='ok' AND n.course IS NULL AND p.undone IS NULL
        )))"""


def require_accounts(db, ids, role):
    for start in range(0, len(ids), 500):
        batch = ids[start:start + 500]
        marks = ",".join("?" for _ in batch)
        count = db.val(
            f"SELECT COUNT(DISTINCT u.MaNguoiDung) {account_source(role)} AND u.MaNguoiDung IN ({marks})",
            batch,
        )
        if count != len(set(batch)):
            if role == "lecturers":
                raise ValueError("Chỉ chọn mã giảng viên có trong danh bạ giảng viên.")
            raise ValueError("Chỉ chọn mã sinh viên có trong danh sách. Tài khoản giảng viên được loại khỏi mô phỏng sinh viên.")


def require_students(db, ids):
    require_accounts(db, ids, "students")
