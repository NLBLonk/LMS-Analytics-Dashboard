"""Chuẩn hóa một lần bản lms_simulation trước khi chạy phiên đầu tiên."""

import argparse
import csv
import gzip
import os
import random
import shutil
import subprocess
from collections import defaultdict
from datetime import datetime

import pymysql
from dotenv import dotenv_values, unset_key

import config as c
from database import DB, PK, normalize, transaction
from services.quality import scan
from services.roles import student_filter
from simulators.student_behavior import profile, random_score

SEED = 42
NAMES = {
    "resource": "Tài liệu",
    "forum": "Diễn đàn",
    "label": "Nhãn",
    "feedback": "Phản hồi",
    "googlemeet": "Phòng học",
    "url": "Liên kết",
    "folder": "Thư mục",
    "page": "Trang",
    "videotime": "Video",
    "scorm": "Gói SCORM",
    "choice": "Bình chọn",
    "course": "Tổng kết lớp",
    "manual": "Điểm thủ công",
}


def day(epoch):
    return datetime.fromtimestamp(epoch, c.TZ).date().isoformat()


def dimensions(db):
    db.run("""UPDATE NguoiDung SET TenDangNhap=COALESCE(TenDangNhap,'demo_'||MaNguoiDung),
        HoTen=COALESCE(HoTen,'Người dùng mô phỏng '||MaNguoiDung)
        WHERE TenDangNhap IS NULL OR HoTen IS NULL""")
    db.run("""UPDATE GhiDanh SET ThoiDiemBatDauEpoch=COALESCE(ThoiDiemBatDauEpoch,ThoiDiemGhiDanhEpoch),
        ThoiDiemKetThucEpoch=COALESCE(ThoiDiemKetThucEpoch,0)""")
    db.run("""UPDATE HoatDong SET HanNopGocEpoch=COALESCE(HanNopGocEpoch,0),
        DiemToiDaBaiTap=COALESCE(DiemToiDaBaiTap,0),NopTheoNhom=COALESCE(NopTheoNhom,0)""")
    for aid, kind in db.run(
        "SELECT MaHoatDong,LoaiHoatDong FROM HoatDong WHERE TenHoatDong IS NULL"
    ).fetchall():
        db.update("HoatDong", aid, {"TenHoatDong": f"{NAMES.get(kind, kind)} {aid}"})
    # Mục tổng kết và thủ công có hoạt động riêng để giữ quan hệ đúng lớp.
    aid = db.val("SELECT MAX(MaHoatDong) FROM HoatDong")
    for mid, course, title, kind in db.run("""SELECT MaMucDiem,MaLopHocPhan,TenMucDiem,LoaiMucDiem
            FROM MucDiem WHERE MaHoatDong IS NULL ORDER BY MaMucDiem""").fetchall():
        if kind not in ("course", "manual"):
            raise ValueError("Mục hoạt động chưa xác định")
        aid += 1
        title = title or f"{NAMES[kind]} {course}"
        db.run("INSERT INTO HoatDong VALUES(?,?,?,?,?,0,0,0,0)", [aid, course, kind, mid, title])
        db.update("MucDiem", mid, dict(MaHoatDong=aid, TenMucDiem=title, LoaiHoatDongNguon=kind))
    db.run("UPDATE MucDiem SET DiemToiDa=DiemToiThieu+10 WHERE DiemToiDa<=DiemToiThieu")


def submissions(db, rng):
    members = defaultdict(list)
    for course, uid, start, end in db.run(f"""SELECT MaLopHocPhan,MaNguoiDung,ThoiDiemGhiDanhEpoch,
            ThoiDiemKetThucEpoch FROM GhiDanh g WHERE {student_filter()}
            AND CoGhiDanhHoatDong=1 ORDER BY MaLopHocPhan,MaNguoiDung"""):
        members[course].append((uid, start, end))
    # Khớp bản cá nhân với bài nhóm theo hoạt động và giây nộp trước khi chia nhóm mô phỏng.
    groups = defaultdict(set)
    exact = {}
    next_group = db.val("SELECT COALESCE(MAX(MaNhomNguon),0)+1 FROM NopBai")
    for a, ts, group in db.run("""SELECT MaHoatDong,ThoiDiemCapNhatEpoch,MaNhomNguon FROM NopBai
            JOIN HoatDong USING(MaHoatDong) WHERE NopTheoNhom=1 AND MaNhomNguon>0 ORDER BY MaBanNop"""):
        groups[a].add(group)
        exact[a, ts] = group
    for key, a, ts, uid in db.run("""SELECT MaBanNop,MaHoatDong,ThoiDiemCapNhatEpoch,MaNguoiDung
            FROM NopBai JOIN HoatDong USING(MaHoatDong) WHERE NopTheoNhom=1 AND MaNhomNguon IS NULL
            ORDER BY MaBanNop""").fetchall():
        if not groups[a]:
            groups[a].add(next_group)
            next_group += 1
        options = sorted(groups[a])
        group = exact.get((a, ts), options[(uid or key) % len(options)])
        db.update("NopBai", key, {"MaNhomNguon": group})
    db.run("""UPDATE NopBai SET MaNhomNguon=0 WHERE MaHoatDong IN
              (SELECT MaHoatDong FROM HoatDong WHERE NopTheoNhom=0)""")
    db.run("""UPDATE NopBai AS b SET ThoiDiemTaoEpoch=g.ThoiDiemGhiDanhEpoch,
        ThoiDiemCapNhatEpoch=MAX(b.ThoiDiemCapNhatEpoch,g.ThoiDiemGhiDanhEpoch),
        NgayCapNhat=DATE(MAX(b.ThoiDiemCapNhatEpoch,g.ThoiDiemGhiDanhEpoch),'unixepoch','+7 hours')
        FROM HoatDong h JOIN GhiDanh g USING(MaLopHocPhan)
        WHERE b.MaHoatDong=h.MaHoatDong AND b.MaNguoiDung=g.MaNguoiDung
        AND b.ThoiDiemTaoEpoch<g.ThoiDiemGhiDanhEpoch""")
    latest = {
        (a, u): (key, n, ts, status)
        for a, u, key, n, ts, status in db.run(
            """SELECT MaHoatDong,MaNguoiDung,MaBanNop,LanNop,ThoiDiemCapNhatEpoch,TrangThai
           FROM NopBai WHERE MaNguoiDung IS NOT NULL AND LaBanMoiNhat=1"""
        )
    }
    reps = {}
    for (
        key,
        a,
        course,
        group,
        created,
        ts,
        status,
    ) in db.run("""SELECT MaBanNop,b.MaHoatDong,MaLopHocPhan,
            MaNhomNguon,ThoiDiemTaoEpoch,ThoiDiemCapNhatEpoch,TrangThai
            FROM NopBai b JOIN HoatDong h USING(MaHoatDong)
            WHERE MaNguoiDung IS NULL ORDER BY TrangThai='submitted',ThoiDiemCapNhatEpoch,MaBanNop""").fetchall():

        def rank(person):
            u, start, end = person
            prev = latest.get((a, u))
            return (
                bool(prev and prev[3] == "submitted" and status != "submitted"),
                start > created,
                bool(prev),
                reps.get((course, group)) != u,
                prev[1] if prev else 0,
            )

        candidates = [p for p in members[course] if not p[2] or p[2] >= ts]
        rng.shuffle(candidates)
        uid, start, end = min(candidates, key=rank)
        if group:
            reps.setdefault((course, group), uid)
        prev = latest.get((a, uid))
        attempt = 0
        created = max(created, start)
        if prev and prev[3] == "submitted" and status != "submitted":
            # Giữ bài đã nộp là lượt cuối khi khôi phục trạng thái trước đó.
            original = db.by_id("NopBai", prev[0])
            earlier = max(start, original["ThoiDiemTaoEpoch"] - 1)
            db.update("NopBai", prev[0], {"LanNop": prev[1] + 1})
            db.update(
                "NopBai",
                key,
                dict(
                    MaNguoiDung=uid,
                    LaSinhVien=1,
                    LanNop=prev[1],
                    LaBanMoiNhat=0,
                    ThoiDiemTaoEpoch=earlier,
                    ThoiDiemCapNhatEpoch=earlier,
                    NgayCapNhat=day(earlier),
                ),
            )
            latest[a, uid] = prev[0], prev[1] + 1, prev[2], prev[3]
            continue
        if prev:
            db.update("NopBai", prev[0], {"LaBanMoiNhat": 0})
            attempt = prev[1] + 1
            created = max(prev[2] + 1, created)
        ts = max(ts, created)
        if end and ts > end:
            raise ValueError("Lượt nhóm ngoài kỳ học")
        db.update(
            "NopBai",
            key,
            dict(
                MaNguoiDung=uid,
                LaSinhVien=1,
                LanNop=attempt,
                LaBanMoiNhat=1,
                ThoiDiemTaoEpoch=created,
                ThoiDiemCapNhatEpoch=ts,
                NgayCapNhat=day(ts),
            ),
        )
        latest[a, uid] = key, attempt, ts, status


def quizzes(db, rng):
    db.run("""UPDATE LanLamQuiz SET TongDiemTho=0,ThoiDiemKetThucEpoch=0 WHERE TrangThai='inprogress'""")
    # Điểm thô của Moodle có thể khác thang điểm chính thức của mục điểm.
    for key, u, top in db.run("""SELECT q.MaLanLam,q.MaNguoiDung,m.DiemToiDa
        FROM LanLamQuiz q JOIN MucDiem m USING(MaHoatDong) WHERE q.TongDiemTho IS NULL
        ORDER BY q.MaLanLam""").fetchall():
        db.update("LanLamQuiz", key, {"TongDiemTho": random_score(rng, profile(u, SEED), 0, top)})


def grades(db, rng):
    done = {
        (a, u): ts
        for a, u, ts in db.run("""SELECT MaHoatDong,MaNguoiDung,MAX(ThoiDiemCapNhatEpoch)
        FROM NopBai WHERE TrangThai='submitted' GROUP BY 1,2""")
    }
    quiz = {}
    for a, u, ts, raw in db.run("""SELECT MaHoatDong,MaNguoiDung,ThoiDiemKetThucEpoch,TongDiemTho
        FROM LanLamQuiz WHERE TrangThai='finished' AND LaXemThu=0 ORDER BY ThoiDiemKetThucEpoch"""):
        done[a, u] = ts
        quiz[a, u] = raw
    teachers = {u for (u,) in db.run("SELECT DISTINCT MaNguoiDung FROM GhiDanh WHERE LaGiangVien=1")}
    origin = db.val("SELECT MIN(ThoiDiemGhiDanhEpoch) FROM GhiDanh")
    cutoff = int(
        datetime.fromisoformat(db.val("SELECT MAX(Ngay) FROM Ngay") + "T23:59:59")
        .replace(tzinfo=c.TZ)
        .timestamp()
    )
    grouped = defaultdict(list)
    last_grade = defaultdict(int)
    changes = []
    sql = """SELECT d.MaBanGhiDiem,d.MaNguoiDung,m.MaLopHocPhan,m.MaHoatDong,m.LoaiHoatDongNguon,
        m.KieuDiem,m.DiemToiThieu,m.DiemToiDa,d.DiemChinhThuc,d.DiemQuyDoi10,d.ThoiDiemCapNhatEpoch,
        d.BiLoaiTru,d.AnDiemNguon OR m.AnDiemNguon, d.LaSinhVien,g.ThoiDiemGhiDanhEpoch
        FROM Diem d JOIN MucDiem m USING(MaMucDiem)
        LEFT JOIN GhiDanh g ON g.MaLopHocPhan=m.MaLopHocPhan AND g.MaNguoiDung=d.MaNguoiDung
        ORDER BY m.LoaiMucDiem='course',d.MaBanGhiDiem"""
    for key, u, course, a, typ, k, lo, hi, score, ten, ts, excluded, hidden, student, joined in db.run(
        sql
    ):
        end = done.get((a, u), 0)
        start = joined or origin
        source = "LMS"
        scores = grouped[course, u]
        if score is None:
            # Điểm chờ có cờ riêng để tránh đưa số 0 vào AVG hoặc chặn lần chấm sau.
            if (
                k != 1
                or not student
                or not joined
                or u in teachers
                or (typ in ("assign", "quiz") and not end)
                or (typ == "course" and not scores)
            ):
                score, excluded, source = lo, 1, "ChuaCham"
            else:
                source = "GiaLap"
                if typ == "course":
                    score = round(lo + (hi - lo) * sum(scores) / (10 * len(scores)), 5)
                elif typ == "quiz":
                    score = min(hi, max(lo, quiz[a, u]))
                else:
                    score = random_score(rng, profile(u, SEED), lo, hi)
            ten = round(10 * (score - lo) / (hi - lo), 4)
        if not excluded and not hidden and k == 1 and typ != "course":
            scores.append(ten)
        if not ts:
            if end:
                ts = min(cutoff, end + rng.randint(60, 86400))
            elif source == "ChuaCham":
                ts = start
            else:
                ts = min(cutoff, start + rng.randint(1, 84) * 86400)
        ts = max(ts, start, end)
        if typ == "course" and source == "GiaLap":
            ts = max(ts, last_grade[course, u])
        elif not excluded and not hidden:
            last_grade[course, u] = max(last_grade[course, u], ts)
        changes.append((score, ten, excluded, ts, day(ts), source, key))
    db.conn.executemany(
        """UPDATE Diem SET DiemChinhThuc=?,DiemQuyDoi10=?,BiLoaiTru=?,
        ThoiDiemCapNhatEpoch=?,NgayCapNhat=?,NguonDiem=? WHERE MaBanGhiDiem=?""",
        changes,
    )


def validate(db):
    stats = scan(db)
    missing = {r["table"]: r["total"] for r in stats["tables"] if r["total"]}
    print(
        "Missing:",
        missing,
        "Invalid:",
        stats["invalid"],
        "References:",
        stats["errors"],
        "Duplicates:",
        stats["duplicates"],
        "Gaps:",
        stats["gaps"],
    )
    if (
        missing
        or stats["invalid"]
        or stats["errors"]
        or any(stats["duplicates"].values())
        or stats["gaps"]
    ):
        raise ValueError("Chưa đạt kiểm tra toàn vẹn")
    if db.val("""SELECT COUNT(*) FROM NopBai b JOIN HoatDong h USING(MaHoatDong)
            WHERE (h.NopTheoNhom=1 AND b.MaNhomNguon=0) OR (h.NopTheoNhom=0 AND b.MaNhomNguon<>0)"""):
        raise ValueError("Mã nhóm không khớp loại bài")
    if db.val("""SELECT COUNT(*) FROM NopBai b WHERE b.LaBanMoiNhat=1 AND b.TrangThai='new'
            AND EXISTS(SELECT 1 FROM NopBai t WHERE t.MaHoatDong=b.MaHoatDong
            AND t.MaNguoiDung=b.MaNguoiDung AND t.TrangThai='submitted')"""):
        raise ValueError("Sai thứ tự nộp bài")
    print("Grades:", list(db.run("SELECT NguonDiem,COUNT(*) FROM Diem GROUP BY NguonDiem")))


def build(db):
    work = db.snapshot()
    work.run("PRAGMA foreign_keys=ON")
    if "NguonDiem" not in work.columns("Diem"):
        work.run("ALTER TABLE Diem ADD COLUMN NguonDiem TEXT NOT NULL DEFAULT 'LMS'")
    work.fields.clear()
    rng = random.Random(SEED)
    dimensions(work)
    submissions(work, rng)
    quizzes(work, rng)
    grades(work, rng)
    from services.course_grades import rebuild
    rebuild(work)
    work.conn.commit()
    validate(work)
    return work


def backup(folder, setup):
    tool = shutil.which("mariadb-dump") or r"C:\Program Files\MariaDB 12.3\bin\mariadb-dump.exe"
    path = folder / "before.sql.gz"
    cmd = [
        tool,
        "--no-defaults",
        "--single-transaction",
        "--skip-lock-tables",
        "--default-character-set=utf8mb4",
        "--host",
        c.DB["host"],
        "--port",
        str(c.DB["port"]),
        "--user",
        setup["DB_SETUP_USER"],
        "lms_simulation",
    ]
    env = {k: v for k, v in os.environ.items() if not k.startswith("DB_")}
    env["MYSQL_PWD"] = setup["DB_SETUP_PASSWORD"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env) as p:
        with gzip.open(path, "xb") as out:
            shutil.copyfileobj(p.stdout, out)
        if p.wait():
            raise ValueError("Không sao lưu được MariaDB")
    with gzip.open(path, "rb") as inp:
        tables = {
            line.split(b"`")[1].decode().lower() for line in inp if line.startswith(b"CREATE TABLE `")
        }
    if not all(t.lower() in tables for t in c.TABLES):
        raise ValueError("Bản sao lưu thiếu bảng")
    print("Backup verified:", path)


def save(db, work, folder):
    if "NguonDiem" not in db.columns("Diem"):
        # DDL MariaDB tự commit. Chỉ thêm cột nguồn có mặc định trước giao dịch dữ liệu.
        db.run("ALTER TABLE lms_simulation.Diem ADD COLUMN NguonDiem VARCHAR(16) NOT NULL DEFAULT 'LMS'")
        db.fields.pop("Diem", None)
    db.run("START TRANSACTION")
    with (folder / "changes.csv").open("x", encoding="utf-8-sig", newline="") as out:
        audit = csv.writer(out)
        audit.writerow(["Bang", "MaBanGhi", "TruongThayDoi"])
        for table in c.TABLES:
            pk = PK[table]
            fields = db.columns(table)
            if fields != work.columns(table):
                raise ValueError("Cấu trúc bảng đã thay đổi: " + table)
            sql = f"SELECT * FROM {table} ORDER BY {pk}"
            original = {normalize(r[0]): tuple(map(normalize, r)) for r in db.run(sql + " FOR UPDATE")}
            updates = []
            for row in work.run(sql):
                prev = original.pop(row[0], None)
                if prev == row:
                    continue
                if prev is None and table != "HoatDong":
                    raise ValueError("Phát hiện khóa mới ngoài kế hoạch")
                changed = [f for i, f in enumerate(fields) if prev is None or row[i] != prev[i]]
                audit.writerow([table, row[0], "|".join(changed)])
                updates.append(row)
            if original:
                raise ValueError("Không được xóa dòng")
            if not updates:
                continue
            print("Updating", table, len(updates))
            # Chỉ ghi các khóa đã khác, đối chiếu cả dòng trước khi commit.
            cols = ",".join(fields)
            marks = ",".join(["%s"] * len(fields))
            assigns = ",".join(f"{f}=VALUES({f})" for f in fields if f != pk)
            with db.conn.cursor() as cur:
                cur.executemany(
                    f"INSERT INTO lms_simulation.{table} ({cols}) VALUES ({marks}) "
                    f"ON DUPLICATE KEY UPDATE {assigns}",
                    updates,
                )
            if not all(
                tuple(map(normalize, a)) == b for a, b in zip(db.run(sql), work.run(sql), strict=True)
            ):
                raise ValueError("Kết quả ghi khác bản đã kiểm tra: " + table)
    validate(db)
    db.conn.commit()


def main(apply):
    c.guard()
    if not c.MARIA:
        raise ValueError("Chỉ dùng cho MariaDB mô phỏng")
    if not apply:
        with transaction() as db:
            if "NguonDiem" in db.columns("Diem") and not db.val(
                "SELECT COUNT(*) FROM Diem WHERE DiemChinhThuc IS NULL"
            ):
                validate(db)
            else:
                build(db).conn.close()
        return
    env = c.ROOT / ".env"
    setup = dotenv_values(env, encoding="utf-8-sig", interpolate=False)
    if not setup.get("DB_SETUP_USER") or not setup.get("DB_SETUP_PASSWORD"):
        raise ValueError("Thiếu tài khoản thiết lập")
    with pymysql.connect(
        **{**c.DB, "user": setup["DB_SETUP_USER"], "password": setup["DB_SETUP_PASSWORD"]},
        database="lms_simulation",
    ) as conn:
        db = DB(conn)
        if (
            db.val("SELECT DATABASE()") != "lms_simulation"
            or db.val("SELECT GET_LOCK('lms_simulation_writer',5)") != 1
        ):
            raise ValueError("Không giữ được khóa ghi")
        db.run("SET time_zone='+07:00'")
        if db.val("SELECT COUNT(*) FROM PhienMoPhong"):
            raise ValueError("Chỉ áp dụng trước khi có lịch sử mô phỏng")
        if db.val(
            "SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()"
        ) or db.val(
            "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND ENGINE<>'InnoDB'"
        ):
            raise ValueError("Cần InnoDB và không có trigger")
        if "HoTen" not in db.columns("NguoiDung") or not db.val(
            "SELECT COUNT(*) FROM Diem WHERE DiemChinhThuc IS NULL"
        ):
            raise ValueError("Cần bản nền đã nhập họ tên và chưa chuẩn hóa")
        work = build(db)
        folder = c.ROOT / "runtime" / c.now().strftime("dashboard-%Y%m%d-%H%M%S")
        folder.mkdir(exist_ok=False)
        backup(folder, setup)
        save(db, work, folder)
        work.conn.close()
    for key in ("DB_SETUP_PASSWORD", "DB_SETUP_USER"):
        unset_key(env, key)
    print("Completed. Temporary credentials removed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    try:
        main(parser.parse_args().apply)
    except pymysql.Error as exc:
        raise SystemExit(f"MariaDB error {exc.args[0]}")
