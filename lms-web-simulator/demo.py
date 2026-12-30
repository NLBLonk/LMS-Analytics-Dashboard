from datetime import timedelta
from random import Random
import config as c
from database import transaction, script, quiz_columns
from services import sessions
from services.dates import extend
from simulators.catalog import new_name


def add_demo_names(db):
    db.run("ALTER TABLE NguoiDung ADD COLUMN HoTen TEXT")
    rng = Random(2312)
    ids = db.run("SELECT MaNguoiDung FROM NguoiDung ORDER BY MaNguoiDung").fetchall()
    for (uid,) in ids:
        db.update("NguoiDung", uid, {"HoTen": new_name(db, rng, uid)})
    # Giữ khả năng hoàn tác các tài khoản tạo trước khi demo có cột HoTen.
    db.run("""UPDATE BanGhiMoPhong SET newrow=json_set(newrow, '$.HoTen',
              (SELECT HoTen FROM NguoiDung WHERE MaNguoiDung=BanGhiMoPhong.rowkey))
              WHERE target='NguoiDung' AND oldrow='null'
              AND sid IN (SELECT id FROM PhienMoPhong WHERE undone IS NULL)""")
    db.fields.clear()


def initialize():
    if c.MARIA:
        return
    with transaction(True) as db:
        if db.val("SELECT COUNT(*) FROM sqlite_master WHERE name='PhienMoPhong'"):
            if "HoTen" not in db.columns("NguoiDung"):
                add_demo_names(db)
            if "SoCauHoi" not in db.columns("LanLamQuiz"):
                quiz_columns(db.conn)
            return
        db.conn.executescript(
            "BEGIN;" + script("demo") + script("support").replace(" AUTO_INCREMENT", "")
        )
        rng = Random(2312)
        today = c.now().replace(hour=0, minute=0, second=0)
        begin = today - timedelta(days=60)
        extend(db, today.date())
        names = [
            "Cơ sở dữ liệu",
            "Lập trình Python",
            "Mạng máy tính",
            "Phát triển ứng dụng web",
            "Cấu trúc dữ liệu",
            "Khai phá dữ liệu",
            "Trí tuệ nhân tạo",
            "Công nghệ phần mềm",
        ]
        db.run(
            "INSERT INTO ThongTinDuLieu VALUES(1,'DEMO','Dữ liệu tổng hợp, không phải dữ liệu nhà trường')"
        )
        for course in range(1, 25):
            label = names[(course - 1) % 8] + f" · Nhóm {(course - 1) // 8 + 1}"
            db.run(
                "INSERT INTO LopHocPhan VALUES(?,?,?,?,?)", [course, label, f"IT{course:03}", 1, "CNTT"]
            )
            for j in range(1, 7):
                a = course * 10 + j
                typ = "assign" if j < 4 else "quiz"
                title = f"Bài thực hành {j}" if j < 4 else f"Quiz {j - 3}"
                deadline = int((today + timedelta(days=j * 3 - 5)).timestamp()) if j < 4 else 0
                db.run(
                    "INSERT INTO HoatDong VALUES(?,?,?,?,?,?,?,?,?)",
                    [a, course, typ, a, title, 1, deadline, 10, 0],
                )
                db.run(
                    "INSERT INTO MucDiem VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    [a, course, a, title, "mod", typ, 1, 0, 10, 5, 0, 0],
                )
            db.run(
                "INSERT INTO HoatDong VALUES(?,?,?,?,?,?,?,?,?)",
                [course * 10, course, "course", course, "Tổng kết", 0, 0, 0, 0],
            )
            db.run(
                "INSERT INTO MucDiem VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                [course * 10, course, course * 10, "Tổng kết", "course", "course", 1, 0, 10, 5, 0, 0],
            )
        en = 0
        for uid in range(1, 1201):
            db.run("INSERT INTO NguoiDung VALUES(?,?,1)", [uid, f"sv{uid:04}"])
            for course in rng.sample(range(1, 25), rng.randint(3, 6)):
                en += 1
                t = int(begin.timestamp())
                db.run(
                    "INSERT INTO GhiDanh VALUES(?,?,?,1,0,1,1,?,?,?,0)",
                    [en, uid, course, begin.date().isoformat(), t, t],
                )
                for j in (1, 2, 4):
                    a = course * 10 + j
                    ts = begin + timedelta(days=rng.randint(1, 36))
                    epoch = int(ts.timestamp())
                    day = ts.date().isoformat()
                    key = en * 10 + j
                    if j < 4:
                        db.run(
                            "INSERT INTO NopBai VALUES(?,?,?,0,1,'submitted',0,1,?,?,?,'TrongHanGoc')",
                            [key, a, uid, epoch, epoch, day],
                        )
                    else:
                        db.run(
                            "INSERT INTO LanLamQuiz VALUES(?,?,?,1,1,0,'finished',?,?,?,?,?)",
                            [
                                key,
                                a,
                                uid,
                                rng.randint(3, 10),
                                epoch - 600,
                                epoch,
                                (ts - timedelta(minutes=10)).date().isoformat(),
                                key,
                            ],
                        )
                    if j != 2:
                        score = (
                            db.val("SELECT TongDiemTho FROM LanLamQuiz WHERE MaLanLam=?", [key])
                            if j == 4
                            else rng.randint(4, 10)
                        )
                        db.run(
                            "INSERT INTO Diem VALUES(?,?,?,1,?,?,0,0,?,?)",
                            [key, a, uid, score, score, epoch + 100, day],
                        )
        for uid in range(1201, 1209):
            db.run("INSERT INTO NguoiDung VALUES(?,?,1)", [uid, f"gv{uid}"])
            for course in range(uid - 1200, 25, 8):
                en += 1
                t = int(begin.timestamp())
                db.run(
                    "INSERT INTO GhiDanh VALUES(?,?,?,0,1,1,1,?,?,?,0)",
                    [en, uid, course, begin.date().isoformat(), t, t],
                )
        # Phiên minh họa có thay đổi thật trong SQLite, tách biệt với dữ liệu nền.
        add_demo_names(db)
        quiz_columns(db.conn)
        db.fields.clear()
        from simulators.lms import perform

        sid = sessions.start(db, "SAMPLE", {"seed": 2312}, today - timedelta(days=6))
        for offset, n in enumerate([58, 92, 74, 137, 107, 165, 84]):
            for i in range(n):
                at = (
                    today
                    - timedelta(days=6 - offset)
                    + timedelta(
                        seconds=int(i * (86400 if offset < 6 else (c.now() - today).seconds) / n)
                    )
                )
                kind = rng.choices(c.KINDS, [10, 40, 30, 20])[0]
                try:
                    perform(db, sid, kind, {}, at, rng)
                except ValueError as exc:
                    sessions.log(db, sid, kind, "skip", str(exc), at=at)
        sessions.finish(db, sid)
