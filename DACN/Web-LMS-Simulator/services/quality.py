import random
from datetime import date, datetime, timedelta
import config as c
from services import sessions
from services.roles import student_filter
from services.dates import START, day_values, extend

RELATIONS = {
    "HoatDong": ["MaLopHocPhan"],
    "GhiDanh": ["MaNguoiDung", "MaLopHocPhan", "NgayGhiDanh"],
    "NopBai": ["MaHoatDong", "MaNguoiDung", "NgayCapNhat"],
    "LanLamQuiz": ["MaHoatDong", "MaNguoiDung", "NgayBatDau"],
    "MucDiem": ["MaLopHocPhan", "MaHoatDong"],
    "Diem": ["MaMucDiem", "MaNguoiDung", "NgayCapNhat"],
}


def invalid_rows(db):
    checks = {
        "GhiDanh.thoiGian": """SELECT COUNT(*) FROM GhiDanh WHERE ThoiDiemGhiDanhEpoch<=0 OR
            (ThoiDiemKetThucEpoch>0 AND ThoiDiemKetThucEpoch<ThoiDiemGhiDanhEpoch)""",
        "NopBai.thoiGian": """SELECT COUNT(*) FROM NopBai WHERE ThoiDiemTaoEpoch<=0
            OR ThoiDiemTaoEpoch>ThoiDiemCapNhatEpoch OR LanNop<0""",
        "NopBai.banMoiNhat": """SELECT COUNT(*) FROM (SELECT MaHoatDong,MaNguoiDung
            FROM NopBai WHERE MaNguoiDung IS NOT NULL GROUP BY MaHoatDong,MaNguoiDung
            HAVING SUM(LaBanMoiNhat)<>1 OR MAX(LanNop)<>MAX(CASE WHEN LaBanMoiNhat=1 THEN LanNop END)) x""",
        "LanLamQuiz.luot": """SELECT COUNT(*) FROM LanLamQuiz WHERE SoLanLam<1 OR MaLuotSuDungCauHoi<=0
            OR TongDiemTho<0 OR ThoiDiemBatDauEpoch<=0 OR TrangThai NOT IN ('finished','inprogress')
            OR (TrangThai='finished' AND ThoiDiemKetThucEpoch<=ThoiDiemBatDauEpoch)
            OR (TrangThai='inprogress' AND (ThoiDiemKetThucEpoch<>0 OR TongDiemTho<>0))""",
        "LanLamQuiz.maTrung": """SELECT COUNT(*)-COUNT(DISTINCT MaLuotSuDungCauHoi) FROM LanLamQuiz""",
        "MucDiem.hoatDong": """SELECT COUNT(*) FROM MucDiem m JOIN HoatDong h USING(MaHoatDong)
            WHERE m.MaLopHocPhan<>h.MaLopHocPhan OR m.LoaiHoatDongNguon<>h.LoaiHoatDong
            OR m.DiemToiDa<=m.DiemToiThieu""",
        "Diem.thangDiem": """SELECT COUNT(*) FROM Diem d JOIN MucDiem m USING(MaMucDiem)
            WHERE d.DiemChinhThuc NOT BETWEEN m.DiemToiThieu AND m.DiemToiDa
            OR d.DiemQuyDoi10 NOT BETWEEN 0 AND 10
            OR ABS(d.DiemQuyDoi10-10*(d.DiemChinhThuc-m.DiemToiThieu)/NULLIF(m.DiemToiDa-m.DiemToiThieu,0))>0.001""",
    }
    if "SoCauHoi" in db.columns("LanLamQuiz"):
        checks["LanLamQuiz.soCauHoi"] = """SELECT COUNT(*) FROM LanLamQuiz
            WHERE SoCauHoi<1 OR NguonSoCauHoi NOT IN ('CSV','GiaLap','MoPhong')"""
        checks["HoatDong.soCauHoi"] = """SELECT COUNT(*) FROM HoatDong
            WHERE (LoaiHoatDong='quiz' AND (SoCauHoi<1 OR NguonSoCauHoi NOT IN ('CSV','GiaLap','MoPhong')))
            OR (LoaiHoatDong<>'quiz' AND SoCauHoi<>0)"""
    if "NguonDiem" in db.columns("Diem"):
        checks["Diem.trangThai"] = """SELECT COUNT(*) FROM Diem WHERE
            NguonDiem NOT IN ('LMS','GiaLap','ChuaCham','MoPhong')
            OR (NguonDiem='ChuaCham' AND (BiLoaiTru<>1 OR DiemQuyDoi10<>0))"""
    for table, day, epoch in [
        ("GhiDanh", "NgayGhiDanh", "ThoiDiemGhiDanhEpoch"),
        ("NopBai", "NgayCapNhat", "ThoiDiemCapNhatEpoch"),
        ("LanLamQuiz", "NgayBatDau", "ThoiDiemBatDauEpoch"),
        ("Diem", "NgayCapNhat", "ThoiDiemCapNhatEpoch"),
    ]:
        stamp = f"DATE(FROM_UNIXTIME({epoch}))" if db.maria else f"DATE({epoch},'unixepoch','+7 hours')"
        checks[table + ".ngay"] = f"SELECT COUNT(*) FROM {table} WHERE {epoch}<=0 OR {day}<>{stamp}"
    return {k: n for k, sql in checks.items() if (n := db.val(sql))}


def scan(db):
    stats = []
    for t in c.TABLES:
        cols = db.columns(t)
        sums = ",".join(f"SUM(CASE WHEN {k} IS NULL THEN 1 ELSE 0 END) AS {k}" for k in cols)
        info = db.one(f"SELECT COUNT(*) AS n,{sums} FROM {t}")
        n = info.pop("n")
        missing = {k: int(v) for k, v in info.items() if v and int(v)}
        total = sum(missing.values())
        stats.append(
            dict(
                table=t,
                n=n,
                missing=missing,
                total=total,
                rate=round(100 * total / max(n * len(cols), 1), 2),
            )
        )
    errors = {}
    for t, fields in RELATIONS.items():
        for field in fields:
            parent, key = ("Ngay", "Ngay") if field.startswith("Ngay") else (field[2:], field)
            n = db.val(
                f"SELECT COUNT(*) FROM {t} a LEFT JOIN {parent} b ON a.{field}=b.{key} WHERE a.{field} IS NOT NULL AND b.{key} IS NULL"
            )
            if n:
                errors[t + "." + field] = n
    duplicates = {}
    for t, keys in zip(
        c.KINDS,
        [
            "MaNguoiDung,MaLopHocPhan",
            "MaHoatDong,MaNguoiDung,LanNop",
            "MaHoatDong,MaNguoiDung,SoLanLam",
            "MaMucDiem,MaNguoiDung",
        ],
    ):
        duplicates[t] = db.val(
            f"SELECT COUNT(*) FROM (SELECT 1 FROM {t} WHERE MaNguoiDung IS NOT NULL GROUP BY {keys} HAVING COUNT(*)>1) d"
        )
    last = db.val("SELECT MAX(Ngay) FROM Ngay")
    gaps = (
        (date.fromisoformat(last) - START).days + 1 - db.val("SELECT COUNT(*) FROM Ngay") if last else 0
    )
    sources = {}
    if "NguonDiem" in db.columns("Diem"):
        sources = dict(db.run("SELECT NguonDiem,COUNT(*) FROM Diem GROUP BY NguonDiem").fetchall())
    return dict(
        tables=stats,
        errors=errors,
        duplicates=duplicates,
        invalid=invalid_rows(db),
        gaps=gaps,
        last=last,
        gradeSources=sources,
    )


def plan(db, seed):
    rng = random.Random(seed)
    changes = []
    days = {r[0] for r in db.run("SELECT Ngay FROM Ngay").fetchall()}
    days = set(map(str, days))
    last = max(days, default=None)
    day = START
    while last and day.isoformat() <= last:
        if day.isoformat() not in days:
            changes.append(
                ("Ngay", None, dict(zip(db.columns("Ngay"), day_values(day))), "Lấp khoảng trống lịch")
            )
        day += timedelta(days=1)
    for r in db.rows("""SELECT d.MaBanGhiDiem AS id,d.ThoiDiemCapNhatEpoch AS ts,g.ThoiDiemGhiDanhEpoch AS reg,
            m.MaHoatDong AS a,d.MaNguoiDung AS u,m.LoaiHoatDongNguon AS typ
            FROM Diem d JOIN MucDiem m USING(MaMucDiem) JOIN GhiDanh g ON g.MaLopHocPhan=m.MaLopHocPhan
            AND g.MaNguoiDung=d.MaNguoiDung WHERE d.NgayCapNhat IS NULL AND d.DiemChinhThuc IS NOT NULL ORDER BY d.MaBanGhiDiem"""):
        done = 0
        if r["typ"] == "assign":
            done = db.val(
                "SELECT MAX(ThoiDiemCapNhatEpoch) FROM NopBai WHERE MaHoatDong=? AND MaNguoiDung=? AND TrangThai='submitted'",
                [r["a"], r["u"]],
            )
        elif r["typ"] == "quiz":
            done = db.val(
                "SELECT MAX(ThoiDiemKetThucEpoch) FROM LanLamQuiz WHERE MaHoatDong=? AND MaNguoiDung=? AND TrangThai='finished'",
                [r["a"], r["u"]],
            )
        floor = max(done or 0, r["reg"] or 0)
        ts = r["ts"] or 0
        if ts and ts < floor or not ts and not done:
            continue
        stamp = ts or floor + rng.randint(60, 3600)
        if not 0 < stamp <= c.now().timestamp() + 3660 * 86400:
            continue
        d = datetime.fromtimestamp(stamp, c.TZ).date()
        if d >= START:
            fields = {"NgayCapNhat": d.isoformat()}
            if not ts:
                fields["ThoiDiemCapNhatEpoch"] = stamp
            changes.append(("Diem", r["id"], fields, "Epoch UTC+7" if ts else "Sau khi hoàn thành"))
    reserved = set()
    for r in db.rows("""SELECT b.MaBanNop AS id,b.MaHoatDong AS a,h.MaLopHocPhan AS course,b.ThoiDiemCapNhatEpoch AS ts
        FROM NopBai b JOIN HoatDong h USING(MaHoatDong) WHERE b.MaNguoiDung IS NULL AND h.NopTheoNhom=0
        AND COALESCE(b.MaNhomNguon,0)=0 AND b.TrangThai='submitted' AND b.LaBanMoiNhat=1 ORDER BY b.MaBanNop"""):
        possible = db.rows(
            f"""SELECT g.MaNguoiDung AS uid FROM GhiDanh g WHERE g.MaLopHocPhan=? AND {student_filter()} AND g.CoGhiDanhHoatDong=1
            AND g.ThoiDiemGhiDanhEpoch<=? AND COALESCE(g.ThoiDiemBatDauEpoch,0)<=?
            AND (COALESCE(g.ThoiDiemKetThucEpoch,0)=0 OR g.ThoiDiemKetThucEpoch>=?)
            AND NOT EXISTS(SELECT 1 FROM NopBai n WHERE n.MaNguoiDung=g.MaNguoiDung AND n.MaHoatDong=?) ORDER BY g.MaNguoiDung""",
            [r["course"], r["ts"], r["ts"], r["ts"], r["a"]],
        )
        ids = [i["uid"] for i in possible if (r["a"], i["uid"]) not in reserved]
        if ids:
            uid = rng.choice(ids)
            reserved.add((r["a"], uid))
            changes.append(
                ("NopBai", r["id"], dict(MaNguoiDung=uid, LaSinhVien=1), "Giả lập sinh viên cùng lớp")
            )
    for r in (
        db.rows("""SELECT m.MaMucDiem AS id,MIN(h.MaHoatDong) AS a FROM MucDiem m JOIN HoatDong h
            ON h.MaLopHocPhan=m.MaLopHocPhan AND h.LoaiHoatDong=m.LoaiHoatDongNguon AND h.TenHoatDong=m.TenMucDiem
            WHERE m.MaHoatDong IS NULL AND m.LoaiMucDiem='mod' GROUP BY m.MaMucDiem HAVING COUNT(*)=1""")
    ):
        changes.append(("MucDiem", r["id"], dict(MaHoatDong=r["a"]), "Khớp duy nhất tên, lớp và loại"))
    return changes


def impute(db, seed, apply):
    before = scan(db)
    changes = plan(db, seed)
    held = {
        "Điểm chưa chấm": db.val(
            "SELECT COUNT(*) FROM Diem WHERE DiemChinhThuc IS NULL AND NgayCapNhat IS NULL"
        ),
        "Bài nhóm thiếu người dùng": db.val(
            "SELECT COUNT(*) FROM NopBai JOIN HoatDong USING(MaHoatDong) WHERE MaNguoiDung IS NULL AND NopTheoNhom=1"
        ),
        "Bài cá nhân chưa nộp": db.val(
            "SELECT COUNT(*) FROM NopBai JOIN HoatDong USING(MaHoatDong) WHERE MaNguoiDung IS NULL AND NopTheoNhom=0 AND TrangThai='new'"
        ),
        "Mục tổng hợp hoặc thủ công": db.val(
            "SELECT COUNT(*) FROM MucDiem WHERE MaHoatDong IS NULL AND LoaiMucDiem IN ('course','manual')"
        ),
    }
    result = dict(
        before=before, proposals=changes[:50], count=len(changes), processed=0, held=held, seed=seed
    )
    if apply and changes:
        sid = sessions.start(db, "IMPUTE", {"seed": seed})
        for table, key, fields, method in changes:
            if table == "Diem":
                extend(db, date.fromisoformat(fields["NgayCapNhat"]), sid)
            db.change(sid, table, fields, method, key)
            sessions.log(
                db, sid, "BoSung", "ok", f"{method} · {key or fields.get('Ngay')}", target=table
            )
        sessions.finish(db, sid)
        result.update(after=scan(db), processed=len(changes), sid=sid)
    return result
