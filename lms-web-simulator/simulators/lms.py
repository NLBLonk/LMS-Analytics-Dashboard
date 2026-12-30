from datetime import datetime
import config as c
from services import sessions
from services.course_grades import refresh_student
from services.roles import account_source, require_students, student_filter
from services.dates import extend
from services.validator import number
from simulators.student_behavior import LATE_RATE, RESUBMIT_RATE, profile, random_score


def pick(rng, choices, error):
    if not choices:
        raise ValueError(error)
    return rng.choice(choices)


def cache(db, key, sql, args=()):
    if not hasattr(db, "pool"):
        db.pool = {}
    if key not in db.pool:
        db.pool[key] = db.rows(sql, args)
    return db.pool[key]


def eligible(db, kind, params, opts, rng, epoch):
    specific = params.get("course")
    selected = opts.get("courses", [])
    typ = {"NopBai": "assign", "LanLamQuiz": "quiz"}.get(kind)
    if specific:
        course = number(specific)
        if not db.by_id("LopHocPhan", course):
            raise ValueError("Lớp không tồn tại.")
    else:
        sql = "SELECT DISTINCT MaLopHocPhan FROM HoatDong"
        if typ:
            sql += " WHERE LoaiHoatDong=?" + (" AND NopTheoNhom=0" if typ == "assign" else "")
        if kind == "GhiDanh":
            sql = "SELECT MaLopHocPhan FROM LopHocPhan"
        courses = [r["MaLopHocPhan"] for r in cache(db, kind, sql, [typ] if typ else [])]
        if selected:
            courses = [i for i in courses if i in selected]
        if opts.get("students") and kind != "GhiDanh":
            students = opts["students"]
            markers = ",".join("?" for _ in students)
            enrolled = {
                r["MaLopHocPhan"]
                for r in db.rows(
                    f"""SELECT DISTINCT MaLopHocPhan FROM GhiDanh g
                WHERE MaNguoiDung IN ({markers}) AND {student_filter()} AND CoGhiDanhHoatDong=1""",
                    students,
                )
            }
            courses = [i for i in courses if i in enrolled]
        course = pick(rng, courses, "Không có lớp phù hợp.")
    explicit = params.get("uid")
    if explicit:
        uid = number(explicit)
        require_students(db, [uid])
    else:
        if kind == "GhiDanh":
            students = cache(
                db,
                "all",
                f"SELECT DISTINCT u.MaNguoiDung {account_source()} ORDER BY u.MaNguoiDung",
            )
            used = {
                r["MaNguoiDung"]
                for r in db.rows("SELECT MaNguoiDung FROM GhiDanh WHERE MaLopHocPhan=?", [course])
            }
            ids = [r["MaNguoiDung"] for r in students if r["MaNguoiDung"] not in used]
        else:
            ids = [
                r["MaNguoiDung"]
                for r in db.rows(
                    f"""SELECT MaNguoiDung FROM GhiDanh g WHERE MaLopHocPhan=?
                AND {student_filter()} AND CoGhiDanhHoatDong=1 AND COALESCE(ThoiDiemGhiDanhEpoch,0)<=?
                AND COALESCE(ThoiDiemBatDauEpoch,0)<=? AND (COALESCE(ThoiDiemKetThucEpoch,0)=0 OR ThoiDiemKetThucEpoch>=?) ORDER BY MaNguoiDung""",
                    [course, epoch, epoch, epoch],
                )
            ]
        if opts.get("students"):
            ids = [i for i in ids if i in opts["students"]]
        if not ids:
            raise ValueError("Không có sinh viên phù hợp trong lớp.")
        sample = rng.sample(ids, min(10, len(ids)))
        uid = rng.choices(sample, [profile(i, opts.get("seed", 0))[0] for i in sample])[0]
    reg = db.one("SELECT * FROM GhiDanh WHERE MaLopHocPhan=? AND MaNguoiDung=?", [course, uid])
    if kind == "GhiDanh":
        if reg:
            raise ValueError("Sinh viên đã ghi danh lớp này.")
    elif (
        not reg
        or not reg["LaSinhVien"]
        or not reg["CoGhiDanhHoatDong"]
        or max(reg["ThoiDiemGhiDanhEpoch"] or 0, reg["ThoiDiemBatDauEpoch"] or 0) > epoch
        or 0 < (reg["ThoiDiemKetThucEpoch"] or 0) < epoch
    ):
        raise ValueError("Ghi danh chưa có hiệu lực hoặc đã hết hạn.")
    return course, uid, reg


def activity(db, kind, p, course, uid, rng, group, epoch):
    if kind == "Diem":
        sql = """SELECT m.*,h.LoaiHoatDong FROM MucDiem m JOIN HoatDong h ON h.MaHoatDong=m.MaHoatDong AND h.MaLopHocPhan=m.MaLopHocPhan
               WHERE m.MaLopHocPhan=? AND m.LoaiMucDiem='mod' AND m.KieuDiem=1 AND COALESCE(m.AnDiemNguon,0)=0
               AND m.DiemToiDa>m.DiemToiThieu AND h.LoaiHoatDong IN ('assign','quiz')"""
        args = [course]
        if p.get("item"):
            sql += " AND m.MaMucDiem=?"
            args.append(number(p["item"]))
        else:
            sql += """ AND ((h.LoaiHoatDong='assign' AND EXISTS(SELECT 1 FROM NopBai b WHERE b.MaHoatDong=h.MaHoatDong AND b.MaNguoiDung=? AND b.TrangThai='submitted' AND b.LaBanMoiNhat=1))
                      OR (h.LoaiHoatDong='quiz' AND EXISTS(SELECT 1 FROM LanLamQuiz q WHERE q.MaHoatDong=h.MaHoatDong AND q.MaNguoiDung=? AND q.TrangThai='finished' AND q.LaXemThu=0)))"""
            args.extend([uid, uid])
        item = pick(
            rng,
            db.rows(sql + " ORDER BY m.MaMucDiem", args),
            "Không có mục điểm khả dụng hoặc chưa có bài hoàn thành.",
        )
        if p.get("activity") and number(p["activity"]) != item["MaHoatDong"]:
            raise ValueError("Hoạt động không khớp mục điểm.")
        return item
    typ = "assign" if kind == "NopBai" else "quiz"
    sql = "SELECT * FROM HoatDong WHERE MaLopHocPhan=? AND LoaiHoatDong=?"
    if typ == "assign":
        sql += " AND NopTheoNhom=0"
    rows = db.rows(sql + " ORDER BY MaHoatDong", [course, typ])
    if p.get("activity"):
        rows = [r for r in rows if r["MaHoatDong"] == number(p["activity"])]
    elif typ == "assign":
        late = rng.random() < group[1]
        rows = [
            r for r in rows if bool(r["HanNopGocEpoch"] and epoch > r["HanNopGocEpoch"]) == late
        ] or rows
    return pick(rng, rows, "Không có hoạt động cá nhân phù hợp.")


def plan_submission(db, opts, rng, epoch):
    """Chọn sẵn lớp, bài và sinh viên cho một lượt nộp tự động.

    Phần lớn bài tập nguồn đã quá hạn, nên chọn ngẫu nhiên sẽ ra toàn bài trễ hoặc nộp lại.
    Trả về {} nếu không có bài phù hợp, khi đó dùng cách chọn ngẫu nhiên.
    """
    late = rng.random() < LATE_RATE
    again = rng.random() < RESUBMIT_RATE
    rows = cache(
        db,
        "assign",
        """SELECT MaHoatDong,MaLopHocPhan,COALESCE(HanNopGocEpoch,0) AS due FROM HoatDong
        WHERE LoaiHoatDong='assign' AND NopTheoNhom=0 ORDER BY MaHoatDong""",
    )
    selected = opts.get("courses", [])
    students = opts.get("students", [])
    # Không đủ bài đúng loại thì ưu tiên giữ "nộp lần đầu", rồi mới đến "còn hạn".
    for want_late, want_again in dict.fromkeys([(late, again), (late, False), (False, False), (True, False)]):
        courses = {}
        for r in rows:
            if bool(r["due"] and epoch > r["due"]) == want_late and (
                not selected or r["MaLopHocPhan"] in selected
            ):
                courses.setdefault(r["MaLopHocPhan"], []).append(r["MaHoatDong"])
        for _ in range(min(5, len(courses))):
            course = rng.choice(list(courses))
            aid = rng.choice(courses[course])
            ids = [
                r["MaNguoiDung"]
                for r in db.rows(
                    f"""SELECT g.MaNguoiDung FROM GhiDanh g WHERE g.MaLopHocPhan=? AND {student_filter()}
                    AND g.CoGhiDanhHoatDong=1 AND COALESCE(g.ThoiDiemGhiDanhEpoch,0)<=? AND COALESCE(g.ThoiDiemBatDauEpoch,0)<=?
                    AND (COALESCE(g.ThoiDiemKetThucEpoch,0)=0 OR g.ThoiDiemKetThucEpoch>=?)
                    AND {"" if want_again else "NOT "}EXISTS(SELECT 1 FROM NopBai b WHERE b.MaHoatDong=?
                        AND b.MaNguoiDung=g.MaNguoiDung AND b.TrangThai='submitted') ORDER BY g.MaNguoiDung""",
                    [course, epoch, epoch, epoch, aid],
                )
                if not students or r["MaNguoiDung"] in students
            ]
            if ids:
                sample = rng.sample(ids, min(10, len(ids)))
                groups = [profile(i, opts.get("seed", 0)) for i in sample]
                weights = [g[0] * (g[1] if want_late else 1 - g[1]) for g in groups]
                return dict(course=course, activity=aid, uid=rng.choices(sample, weights)[0])
    return {}


def perform(db, sid, kind, p, at, rng, opts=None, preview=False):
    opts = opts or {}
    epoch = int(at.timestamp())
    if kind == "NopBai" and not p:
        p = plan_submission(db, opts, rng, epoch)
    course, uid, reg = eligible(db, kind, p, opts, rng, epoch)
    group = profile(uid, opts.get("seed", 0))
    a = None
    day = at.date().isoformat()
    if kind != "GhiDanh":
        obj = activity(db, kind, p, course, uid, rng, group, epoch)
        a = obj["MaHoatDong"]
    if kind == "GhiDanh":
        fields = dict(
            MaNguoiDung=uid,
            MaLopHocPhan=course,
            LaSinhVien=1,
            LaGiangVien=0,
            SoPhuongThucGhiDanh=1,
            CoGhiDanhHoatDong=1,
            NgayGhiDanh=day,
            ThoiDiemGhiDanhEpoch=epoch,
            ThoiDiemBatDauEpoch=epoch,
            ThoiDiemKetThucEpoch=0,
        )
        text = "Đã ghi danh sinh viên"
        key = None
    elif kind == "NopBai":
        old = db.one(
            """SELECT * FROM NopBai WHERE MaHoatDong=? AND MaNguoiDung=?
                      ORDER BY LanNop DESC,MaBanNop DESC LIMIT 1""",
            [a, uid],
        )
        action = p.get("action", "submit")
        if action not in ("draft", "submit", "resubmit", "ontime", "late"):
            raise ValueError("Thao tác nộp bài không hợp lệ.")
        if action == "resubmit" and (not old or old["TrangThai"] != "submitted"):
            raise ValueError("Chưa có bài nộp để nộp lại.")
        if old and (old["ThoiDiemCapNhatEpoch"] or 0) >= epoch:
            raise ValueError("Thời điểm phải sau lần nộp gần nhất.")
        due = obj["HanNopGocEpoch"] or 0
        if action in ("ontime", "late") and (not due or (action == "late") != (epoch > due)):
            raise ValueError("Thời gian không phù hợp với hạn nộp.")
        draft = action == "draft"
        note = (
            "ChuaNopHopLe"
            if draft
            else "KhongDatHan"
            if not due
            else "SauHanGoc"
            if epoch > due
            else "TrongHanGoc"
        )
        key = old["MaBanNop"] if old and old["TrangThai"] in ("draft", "new") else None
        attempt = (old["LanNop"] or 0) + (0 if key else 1) if old else 0
        if old and not key and not preview:
            db.change(sid, kind, {"LaBanMoiNhat": 0}, key=old["MaBanNop"])
        fields = dict(
            MaHoatDong=a,
            MaNguoiDung=uid,
            MaNhomNguon=0,
            LaSinhVien=1,
            TrangThai="draft" if draft else "submitted",
            LanNop=attempt,
            LaBanMoiNhat=1,
            ThoiDiemTaoEpoch=(old["ThoiDiemTaoEpoch"] or epoch) if key else epoch,
            ThoiDiemCapNhatEpoch=epoch,
            NgayCapNhat=day,
            NhanXetHanGoc=note,
        )
        text = (
            "Đã lưu bản nháp"
            if draft
            else ("Nộp lại bài" if attempt else "Nộp bài")
            + (" trễ hạn" if note == "SauHanGoc" else " đúng hạn" if due else "")
        )
    elif kind == "LanLamQuiz":
        prev = db.one(
            """SELECT * FROM LanLamQuiz WHERE MaHoatDong=? AND MaNguoiDung=?
                     ORDER BY SoLanLam DESC LIMIT 1""",
            [a, uid],
        )
        open_quiz = prev and prev["TrangThai"] == "inprogress"
        action = p.get("action", "complete")
        if action not in ("start", "finish", "complete", "retry"):
            raise ValueError("Thao tác Quiz không hợp lệ.")
        if action == "finish" and not open_quiz:
            raise ValueError("Cần bắt đầu Quiz trước.")
        if open_quiz and action in ("start", "retry"):
            raise ValueError("Đã có lượt làm chưa hoàn thành.")
        if action == "retry" and not prev:
            raise ValueError("Chưa có lượt trước.")
        key = prev["MaLanLam"] if open_quiz else None
        attempt = (prev["SoLanLam"] or 0) + (0 if key else 1) if prev else 1
        starting = action in ("start", "retry")
        begin = (
            prev["ThoiDiemBatDauEpoch"]
            if key
            else epoch
            if starting
            else epoch - number(p.get("seconds", rng.randint(300, 1800)), 1, 86400)
        )
        if not key and begin < max(
            reg["ThoiDiemGhiDanhEpoch"] or 0,
            reg["ThoiDiemBatDauEpoch"] or 0,
            (prev["ThoiDiemKetThucEpoch"] or 0) if prev else 0,
        ):
            raise ValueError("Lượt Quiz bắt đầu quá sớm.")
        if not starting and epoch <= begin:
            raise ValueError("Kết thúc phải sau thời điểm bắt đầu.")
        maximum = float(
            db.val("SELECT MAX(DiemToiDa) FROM MucDiem WHERE MaHoatDong=? AND KieuDiem=1", [a]) or 10
        )
        score = (
            0
            if starting
            else number(p["score"], 0, maximum, False)
            if p.get("score") not in (None, "")
            else random_score(rng, group, 0, maximum)
        )
        fields = dict(
            MaHoatDong=a,
            MaNguoiDung=uid,
            LaSinhVien=1,
            SoLanLam=attempt,
            SoCauHoi=number((prev if key else obj).get("SoCauHoi"), 1, 65535),
            NguonSoCauHoi=prev["NguonSoCauHoi"] if key else "MoPhong",
            LaXemThu=0,
            TrangThai="inprogress" if starting else "finished",
            TongDiemTho=score,
            ThoiDiemBatDauEpoch=begin,
            ThoiDiemKetThucEpoch=0 if starting else epoch,
            NgayBatDau=datetime.fromtimestamp(begin, c.TZ).date().isoformat(),
            MaLuotSuDungCauHoi=(prev["MaLuotSuDungCauHoi"] if key else 0)
            or db.val("SELECT COALESCE(MAX(MaLuotSuDungCauHoi),0)+1 FROM LanLamQuiz"),
        )
        text = (
            ("Bắt đầu" if starting else "Hoàn thành")
            + f" Quiz lần {attempt} · {fields['SoCauHoi']} câu"
            + ("" if starting else f" · {score:g} điểm")
        )
    else:
        item = obj["MaMucDiem"]
        old = db.one("SELECT * FROM Diem WHERE MaMucDiem=? AND MaNguoiDung=?", [item, uid])
        key = old["MaBanGhiDiem"] if old else None
        if old and (
            (old["BiLoaiTru"] and old.get("NguonDiem") != "ChuaCham")
            or old["AnDiemNguon"]
            or (old["ThoiDiemCapNhatEpoch"] or 0) >= epoch
        ):
            raise ValueError("Điểm bị loại trừ, bị ẩn hoặc có cập nhật mới hơn.")
        if obj["LoaiHoatDong"] == "assign":
            done = db.val(
                "SELECT MAX(ThoiDiemCapNhatEpoch) FROM NopBai WHERE MaHoatDong=? AND MaNguoiDung=? AND TrangThai='submitted' AND LaBanMoiNhat=1",
                [a, uid],
            )
        else:
            done = db.val(
                "SELECT MAX(ThoiDiemKetThucEpoch) FROM LanLamQuiz WHERE MaHoatDong=? AND MaNguoiDung=? AND TrangThai='finished' AND LaXemThu=0",
                [a, uid],
            )
        if not done or done > epoch:
            raise ValueError("Chưa có bài nộp hoặc Quiz đã hoàn thành tại thời điểm này.")
        lo, hi = float(obj["DiemToiThieu"]), float(obj["DiemToiDa"])
        score = (
            number(p["score"], lo, hi, False)
            if p.get("score") not in (None, "")
            else random_score(rng, group, lo, hi)
        )
        ten = round((score - lo) * 10 / (hi - lo), 4)
        fields = dict(
            MaMucDiem=item,
            MaNguoiDung=uid,
            LaSinhVien=1,
            DiemChinhThuc=score,
            DiemQuyDoi10=ten,
            BiLoaiTru=0,
            AnDiemNguon=0,
            ThoiDiemCapNhatEpoch=epoch,
            NgayCapNhat=day,
        )
        if "NguonDiem" in db.columns("Diem"):
            fields["NguonDiem"] = "MoPhong"
        text = f"Cập nhật điểm · {ten:g}/10"
    if any(value is None for value in fields.values()) or set(fields) != set(db.columns(kind)[1:]):
        raise ValueError("Sự kiện thiếu trường dữ liệu. Đã dừng ghi.")
    if preview:
        return dict(uid=uid, course=course, activity=a, kind=kind, ts=c.stamp(at), message=text), fields
    extend(db, at.date(), sid)
    row = db.change(sid, kind, fields, key=key)
    if kind == "Diem":
        refresh_student(db, sid, course, uid)
    event = sessions.log(db, sid, kind, "ok", text, uid, course, a, at)
    return event, row
