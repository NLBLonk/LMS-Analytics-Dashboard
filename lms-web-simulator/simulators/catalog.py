"""Tạo dữ liệu lớp học cho mô phỏng. Tất cả bản ghi cùng dùng cơ chế hoàn tác của phiên."""

from datetime import timedelta
from random import Random

from services import sessions
from services.dates import extend
from services.directory import fold
from services.roles import require_accounts
from services.validator import number

KINDS = ("TaoLop", "TaoGiangVien", "TaoSinhVien", "TaoQuiz", "TaoBaiTap")
SUBJECTS = (
    "Cơ sở dữ liệu",
    "Lập trình Python",
    "Cấu trúc dữ liệu",
    "Hệ điều hành",
    "Mạng máy tính",
    "Phát triển ứng dụng web",
    "Phân tích dữ liệu",
    "Kiểm thử phần mềm",
)
FAMILY = (
    "Nguyễn Trần Lê Phạm Hoàng Huỳnh Phan Vũ Võ Đặng Bùi Đỗ Hồ Ngô Dương Lý "
    "Đinh Đoàn Mai Trịnh Đào Cao Lâm Hà Lưu Phùng Tạ Đàm Trương Tô Tăng "
    "Lương Quách La Châu Lại Vương Lục Thái Đường"
).split()
# Ghép theo nhóm để tên đệm và tên chính đi cùng nhau tự nhiên hơn.
NAME_PARTS = (
    (
        "Minh Quốc Đức Hoàng Nhật Hải Gia Duy Anh Quang Thanh Thành Tuấn Hữu Trung Đình Xuân Bảo Khánh Văn".split(),
        ("An Anh Bình Bảo Công Cường Duy Dũng Danh Đạt Đức Đông Đăng Hải Hiếu Hoàng Huy Hùng "
         "Hưng Khang Khải Khoa Kiên Khôi Long Lâm Minh Nam Nghĩa Nhân Phong Phú Phúc Quân Sơn "
         "Thành Thắng Thịnh Thiện Toàn Trung Tuấn Việt Vinh Vũ").split(),
    ),
    (
        "Ngọc Bảo Khánh Minh Thu Hoài Thùy Quỳnh Như Thanh Phương Hồng Diệu Thảo Gia Kim Hà Yến Ánh Mỹ".split(),
        ("An Anh Ánh Chi Châu Dung Diệp Giang Hà Hân Hạnh Hiền Hoa Hương Huyền Khanh Khuê Lan "
         "Linh Ly Mai My Nhi Ngân Ngọc Như Nga Oanh Phương Quỳnh Thảo Thanh Thư Thủy Tiên "
         "Trang Trâm Trúc Tú Uyên Vy Yến").split(),
    ),
)


def new_name(db, rng, uid):
    # Mỗi giao dịch tạo tối đa 50 người. Đọc danh bạ một lần dưới khóa ghi.
    if not hasattr(db, "used_names"):
        db.used_names = {
            fold(" ".join(name.split()))
            for (name,) in db.run("SELECT HoTen FROM NguoiDung WHERE HoTen IS NOT NULL")
        }
    # Khi dùng lại cùng hạt giống, tài khoản mới bắt đầu từ một dãy khác.
    choices = Random(f"{rng.getrandbits(64)}:{uid}")
    for _ in range(200):
        middles, given = choices.choice(NAME_PARTS)
        parts = [choices.choice(FAMILY)]
        if choices.random() < 0.25:
            parts.append(choices.choice(FAMILY))
        parts.extend((choices.choice(middles), choices.choice(given)))
        if len(set(map(fold, parts))) != len(parts):
            continue
        name = " ".join(parts)
        key = fold(name)
        if key not in db.used_names:
            db.used_names.add(key)
            return name
    raise ValueError("Chưa tìm được họ tên mới. Hãy thử hạt giống khác.")


def plan(data):
    counts = data.get("counts")
    if not isinstance(counts, dict) or set(counts) - set(KINDS):
        raise ValueError("Kiểm tra số lượng cần tạo.")
    sizes = {k: number(counts.get(k, 0), 0, 5000) for k in KINDS}
    if not 1 <= sum(sizes.values()) <= 5000:
        raise ValueError("Tổng số cần tạo phải từ 1 đến 5.000.")
    if sizes["TaoLop"] and data.get("courses"):
        raise ValueError("Chỉ chọn lớp có sẵn hoặc tạo lớp mới.")
    if (sizes["TaoQuiz"] or sizes["TaoBaiTap"]) and not (sizes["TaoLop"] or data.get("courses")):
        raise ValueError("Chọn lớp có sẵn hoặc tạo lớp mới trong phiên.")
    title = data.get("courseTitle", "")
    if not isinstance(title, str) or len(title) > 120:
        raise ValueError("Tên lớp tối đa 120 ký tự.")
    return sizes, " ".join(title.split())


def class_members(db, data, counts):
    members = {}
    seen = set()
    for key, role in (("existingLecturers", "lecturers"), ("existingStudents", "students")):
        values = data.get(key, [])
        if not isinstance(values, list) or len(values) > 5000:
            raise ValueError("Danh sách thành viên không hợp lệ.")
        if values and not counts["TaoLop"]:
            raise ValueError("Chỉ thêm thành viên có sẵn khi tạo lớp mới.")
        ids = [number(uid) for uid in values]
        if len(set(ids)) != len(ids) or seen.intersection(ids):
            raise ValueError("Mỗi tài khoản chỉ được chọn một lần trong lớp.")
        seen.update(ids)
        if sum(counts.values()) + counts["TaoLop"] * len(seen) > 5000:
            raise ValueError("Tổng số mục mới và lượt thêm thành viên không được vượt 5.000.")
        require_accounts(db, ids, role)
        members[key] = ids
    return members


def project_rights(db):
    return {
        row[0]
        for row in db.run("""SELECT PRIVILEGE_TYPE FROM information_schema.SCHEMA_PRIVILEGES
        WHERE TABLE_SCHEMA=DATABASE() AND REPLACE(GRANTEE,CHAR(39),'')=CURRENT_USER()""")
    }


def check(db, kinds, courses, dry, has_members=False):
    if courses:
        marks = ",".join("?" for _ in courses)
        if db.val(f"SELECT COUNT(*) FROM LopHocPhan WHERE MaLopHocPhan IN ({marks})", courses) != len(
            set(courses)
        ):
            raise ValueError("Mã lớp không tồn tại.")
    if dry or not db.maria:
        return
    needed = set()
    if has_members or (("TaoLop" in kinds or courses) and kinds & {"TaoSinhVien", "TaoGiangVien"}):
        needed.add("ghidanh")
    if kinds & {"TaoSinhVien", "TaoGiangVien"}:
        needed.add("nguoidung")
    if kinds & {"TaoLop", "TaoQuiz", "TaoBaiTap"}:
        needed.update(("hoatdong", "mucdiem"))
    if "TaoLop" in kinds:
        needed.add("lophocphan")
    rights = db.run("""SELECT LOWER(TABLE_NAME),PRIVILEGE_TYPE FROM information_schema.TABLE_PRIVILEGES
        WHERE TABLE_SCHEMA=DATABASE() AND REPLACE(GRANTEE,CHAR(39),'')=CURRENT_USER()""").fetchall()
    common = project_rights(db)
    if any(
        action not in common and (table, action) not in rights
        for table in needed
        for action in ("INSERT", "DELETE")
    ):
        raise ValueError(
            "Chưa có quyền tạo và hoàn tác dữ liệu mới trong lms_simulation. Hãy bật Chạy thử hoặc cấp quyền theo hướng dẫn."
        )


def add_activity(db, sid, course, typ, title, deadline=0, questions=0):
    total = typ == "course"
    quiz_fields = {}
    if typ == "quiz":
        if "SoCauHoi" not in db.columns("HoatDong"):
            raise ValueError("Cần bổ sung cột SoCauHoi trước khi tạo Quiz.")
        quiz_fields = dict(SoCauHoi=number(questions, 1, 1000), NguonSoCauHoi="MoPhong")
    source_id = db.val("SELECT COALESCE(MAX(MaDoiTuongNguon),0)+1 FROM HoatDong")
    activity = db.change(
        sid,
        "HoatDong",
        dict(
            MaLopHocPhan=course,
            LoaiHoatDong=typ,
            MaDoiTuongNguon=source_id,
            TenHoatDong=title,
            TheoDoiHoanThanh=int(not total),
            HanNopGocEpoch=deadline,
            DiemToiDaBaiTap=10 if typ == "assign" else 0,
            NopTheoNhom=0,
            **quiz_fields,
        ),
    )["MaHoatDong"]
    db.change(
        sid,
        "MucDiem",
        dict(
            MaLopHocPhan=course,
            MaHoatDong=activity,
            TenMucDiem=title,
            LoaiMucDiem="course" if total else "mod",
            LoaiHoatDongNguon=typ,
            KieuDiem=1,
            DiemToiThieu=0,
            DiemToiDa=10,
            NguongDatNguon=5,
            AnDiemNguon=0,
            CanCapNhatNguon=0,
        ),
    )
    return activity


def enroll(db, sid, uid, course, teacher, at):
    extend(db, at.date(), sid)
    epoch = int(at.timestamp())
    db.change(
        sid,
        "GhiDanh",
        dict(
            MaNguoiDung=uid,
            MaLopHocPhan=course,
            LaSinhVien=int(not teacher),
            LaGiangVien=int(teacher),
            SoPhuongThucGhiDanh=1,
            CoGhiDanhHoatDong=1,
            NgayGhiDanh=at.date().isoformat(),
            ThoiDiemGhiDanhEpoch=epoch,
            ThoiDiemBatDauEpoch=epoch,
            ThoiDiemKetThucEpoch=0,
        ),
    )


def create(db, sid, kind, course, at, rng, opts):
    uid = activity = None
    if kind == "TaoLop":
        course = db.val("SELECT COALESCE(MAX(MaLopHocPhan),0)+1 FROM LopHocPhan")
        subject = opts.get("courseTitle") or rng.choice(SUBJECTS)
        name = f"{subject} · MP{course}"
        term = 1 if at.month >= 8 else 2 if at.month <= 5 else 3
        category = f"Học kỳ {term}"
        category_id = db.val("SELECT MAX(MaDanhMuc) FROM LopHocPhan WHERE TenDanhMuc=?", [category])
        if category_id is None:
            category_id = db.val("SELECT COALESCE(MAX(MaDanhMuc),0)+1 FROM LopHocPhan")
        target = "LopHocPhan"
        db.change(
            sid,
            target,
            dict(
                MaLopHocPhan=course,
                TenLopHocPhan=name,
                TenVietTat=f"MP{course}",
                TenDanhMuc=category,
                MaDanhMuc=category_id,
            ),
        )
        add_activity(db, sid, course, "course", f"Tổng kết lớp {course}")
        lecturers = opts["existingLecturers"]
        students = opts["existingStudents"]
        for teacher, ids in ((True, lecturers), (False, students)):
            for member in ids:
                enroll(db, sid, member, course, teacher, at)
        text = f"Tạo lớp {name}"
        if lecturers or students:
            text += f" · Đã thêm {len(lecturers)} giảng viên và {len(students)} sinh viên có sẵn"
    elif kind in ("TaoSinhVien", "TaoGiangVien"):
        teacher = kind == "TaoGiangVien"
        prefix = "gv" if teacher else "sv"
        target = "NguoiDung"
        uid = db.val("SELECT COALESCE(MAX(MaNguoiDung),0)+1 FROM NguoiDung")
        fields = dict(MaNguoiDung=uid, TenDangNhap=f"mp_{prefix}_{uid}_{sid[:6]}", CoTrongTepNguon=0)
        if "HoTen" in db.columns(target):
            fields["HoTen"] = new_name(db, rng, uid)
        db.change(sid, target, fields)
        if course is None:
            text = "Đã tạo giảng viên chưa phân lớp" if teacher else "Đã tạo sinh viên chưa ghi danh"
        else:
            enroll(db, sid, uid, course, teacher, at)
            text = "Đã phân công giảng viên" if teacher else "Đã ghi danh sinh viên mới"
    else:
        target = "HoatDong"
        quiz = kind == "TaoQuiz"
        typ = "quiz" if quiz else "assign"
        label = "Quiz ôn tập" if quiz else "Bài tập thực hành"
        index = db.val(
            "SELECT COUNT(*)+1 FROM HoatDong WHERE MaLopHocPhan=? AND LoaiHoatDong=?", [course, typ]
        )
        title = f"{label} {index} · MP{course}"
        due = 0 if quiz else int((at + timedelta(days=opts["deadlineDays"])).timestamp())
        activity = add_activity(db, sid, course, typ, title, due, opts.get("questionCount", 0))
        text = f"{title} · Mã {activity} · Thang 10"
        if quiz:
            text += f" · {opts['questionCount']} câu"
    # Các sự kiện kế tiếp trong cùng lô phải thấy cả lớp và thành viên vừa tạo.
    if hasattr(db, "pool"):
        db.pool.clear()
    return sessions.log(db, sid, kind, "ok", text, uid, course, activity, at, target)
