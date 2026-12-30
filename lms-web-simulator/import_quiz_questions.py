"""Bổ sung số câu Quiz trong lms_simulation, không đọc/ghi database nguồn."""
import argparse
from contextlib import closing
from collections import Counter, defaultdict
import csv
from getpass import getpass
from pathlib import Path
import unicodedata

import pymysql
from dotenv import dotenv_values, unset_key

import config as c
from complete_dashboard import backup
from database import DB, transaction

CSV = Path.home() / "Downloads/Data_11-2026/Data_11-2026/dlu_quiz_attempts_cntt.csv"


def layouts(path):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        for row in reader:
            if not row or not row[0].isdigit():
                continue
            if len(row) < 10:
                raise ValueError(f"CSV thiếu cột ở dòng {reader.line_num}.")
            try:
                slots = [int(s) for s in row[5].split(",") if s.strip() and s.strip() != "0"]
                key = tuple(int(row[i]) for i in (0, 1, 2, 3, 4, 9))
            except ValueError:
                raise ValueError(f"Giá trị số không hợp lệ ở dòng {reader.line_num}.") from None
            if not slots or sorted(slots) != list(range(1, len(slots) + 1)) or key in result:
                raise ValueError(f"Layout thiếu, trùng hoặc không hợp lệ ở dòng {reader.line_num}.")
            result[key] = len(slots)
    if not result:
        raise ValueError("CSV không có lượt làm.")
    return result


def fallback(name):
    folded = unicodedata.normalize("NFD", name.lower().replace("đ", "d"))
    letters = "".join(x for x in folded if x.isalpha())
    return 1 if "diemdanh" in letters else 10


def plan(db, counts):
    titles = dict(db.run("SELECT MaHoatDong, TenHoatDong FROM HoatDong WHERE LoaiHoatDong='quiz'").fetchall())
    runs = db.run("""SELECT q.MaLanLam,h.MaDoiTuongNguon,q.MaNguoiDung,q.SoLanLam,
        q.MaLuotSuDungCauHoi,q.ThoiDiemBatDauEpoch,q.MaHoatDong
        FROM LanLamQuiz q JOIN HoatDong h USING(MaHoatDong)""").fetchall()
    if len(runs) != db.val("SELECT COUNT(*) FROM LanLamQuiz"):
        raise ValueError("Lượt làm thiếu hoạt động.")
    sizes = defaultdict(Counter)
    attempts = {}
    for row in runs:
        size = counts.get(tuple(row[:6]))
        if not size or row[6] not in titles:
            raise ValueError(f"Lượt {row[0]} không khớp CSV hoặc Quiz.")
        sizes[row[6]][size] += 1
        attempts[row[0]] = (size, "CSV")
    quizzes = {
        key: (sizes[key].most_common(1)[0][0], "CSV") if key in sizes else (fallback(name), "GiaLap")
        for key, name in titles.items()
    }
    print("Matched:", len(attempts), "Quiz:", len(quizzes), "CSV:", len(sizes),
          "Simulated defaults:", dict(Counter(n for n, src in quizzes.values() if src == "GiaLap")))
    return quizzes, attempts


def verify(db, quizzes, attempts):
    for table, pk, data in [("HoatDong", "MaHoatDong", quizzes), ("LanLamQuiz", "MaLanLam", attempts)]:
        values = {key: (n, src) for key, n, src in db.run(
            f"SELECT {pk},SoCauHoi,NguonSoCauHoi FROM {table}" +
            (" WHERE LoaiHoatDong='quiz'" if table == "HoatDong" else "")
        )}
        if data != values or any(n < 1 for n, _ in values.values()):
            raise ValueError(f"Số câu không khớp ở {table}.")


def fill(db, quizzes, attempts):
    for table, pk, data in [("HoatDong", "MaHoatDong", quizzes), ("LanLamQuiz", "MaLanLam", attempts)]:
        rows = [(n, src, key) for key, (n, src) in data.items()]
        with closing(db.conn.cursor()) as cur:
            mark = "%s" if db.maria else "?"
            cur.executemany(
                f"UPDATE {table} SET SoCauHoi={mark},NguonSoCauHoi={mark} WHERE {pk}={mark}", rows
            )
    verify(db, quizzes, attempts)


def migrate(setup, counts):
    params = {**c.DB, "user": setup["DB_SETUP_USER"], "password": setup["DB_SETUP_PASSWORD"]}
    with pymysql.connect(**params, database="lms_simulation") as conn:
        db = DB(conn)
        if db.val("SELECT DATABASE()") != "lms_simulation" or db.val("SELECT GET_LOCK('lms_simulation_writer',5)") != 1:
            raise ValueError("Không giữ được khóa ghi lms_simulation.")
        if db.val("SELECT COUNT(*) FROM PhienMoPhong WHERE state='running'"):
            raise ValueError("Đang có phiên chạy.")
        if db.val("SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()"):
            raise ValueError("Cần kiểm tra trigger trước khi nhập.")
        if db.val("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND ENGINE<>'InnoDB'"):
            raise ValueError("Cần bảng InnoDB.")
        if db.val("""SELECT COUNT(*) FROM BanGhiMoPhong b JOIN PhienMoPhong p ON p.id=b.sid
            WHERE p.undone IS NULL AND b.target IN ('HoatDong','LanLamQuiz')"""):
            raise ValueError("Cần bảo toàn lịch sử hoàn tác trước khi nâng cấp.")
        before = db.counts()
        data = plan(db, counts)
        folder = c.ROOT / "runtime" / c.now().strftime("quiz-%Y%m%d-%H%M%S")
        folder.mkdir(parents=True)
        backup(folder, setup)
        # MariaDB commits ALTER separately. Re-running after an interruption can resume the fill.
        for table in ("HoatDong", "LanLamQuiz"):
            if "SoCauHoi" in db.columns(table):
                continue
            default, source = (0, "KhongApDung") if table == "HoatDong" else (10, "GiaLap")
            db.run(f"""ALTER TABLE lms_simulation.{table}
                ADD COLUMN SoCauHoi SMALLINT UNSIGNED NOT NULL DEFAULT {default},
                ADD COLUMN NguonSoCauHoi VARCHAR(16) NOT NULL DEFAULT '{source}'""")
        db.fields.clear()
        fill(db, *data)
        if db.counts() != before:
            raise ValueError("Số dòng thay đổi.")
        conn.commit()
        print("Committed and verified.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--prompt", action="store_true")
    parser.add_argument("--csv", type=Path, default=CSV)
    args = parser.parse_args()
    c.guard()
    if not c.MARIA:
        raise ValueError("Cần MariaDB.")
    with transaction() as db:
        if all("NguonSoCauHoi" in db.columns(t) for t in ("HoatDong", "LanLamQuiz")):
            if not db.val("SELECT COUNT(*) FROM HoatDong WHERE LoaiHoatDong='quiz' AND SoCauHoi=0"):
                print("Question counts already installed.")
                return
    counts = layouts(args.csv)
    if not args.apply:
        with transaction() as db:
            data = plan(db, counts)
            shadow = db.snapshot()
        try:
            from database import quiz_columns
            quiz_columns(shadow.conn)
            fill(shadow, *data)
            print("Dry run OK")
        finally:
            shadow.conn.close()
        return
    env = c.ROOT / ".env"
    setup = dotenv_values(env, encoding="utf-8-sig", interpolate=False)
    if args.prompt:
        setup = {"DB_SETUP_USER": input("MariaDB admin [root]: ").strip() or "root",
                 "DB_SETUP_PASSWORD": getpass("MariaDB password: ")}
    if not setup.get("DB_SETUP_USER") or not setup.get("DB_SETUP_PASSWORD"):
        raise ValueError("Thiếu tài khoản thiết lập.")
    try:
        migrate(setup, counts)
    finally:
        if not args.prompt:
            for key in ("DB_SETUP_USER", "DB_SETUP_PASSWORD"):
                unset_key(str(env), key)


if __name__ == "__main__":
    main()
