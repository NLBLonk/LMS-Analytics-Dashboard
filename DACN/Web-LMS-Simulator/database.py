import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from threading import RLock

import pymysql
import config as c

LOCK = RLock()
PK = dict(
    zip(
        c.TABLES,
        (
            "MaNguoiDung",
            "MaLopHocPhan",
            "Ngay",
            "MaHoatDong",
            "MaGhiDanh",
            "MaBanNop",
            "MaLanLam",
            "MaMucDiem",
            "MaBanGhiDiem",
            "MaThongTin",
        ),
    )
)
ERRORS = (sqlite3.Error, pymysql.Error, OSError)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def normalize(x):
    if isinstance(x, (date, datetime)):
        return x.isoformat()
    if isinstance(x, Decimal):
        return str(x)
    return x


def script(name):
    return (c.ROOT / "sql" / (name + ".sql")).read_text(encoding="utf8")


def quiz_columns(conn):
    """Mirror the two Quiz fields in the SQLite demo and MariaDB dry-run copies."""
    for table, default, source in (("HoatDong", 0, "KhongApDung"), ("LanLamQuiz", 10, "MoPhong")):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN SoCauHoi INTEGER NOT NULL DEFAULT {default}")
        conn.execute(f"ALTER TABLE {table} ADD COLUMN NguonSoCauHoi TEXT NOT NULL DEFAULT '{source}'")
    conn.execute("UPDATE HoatDong SET SoCauHoi=10, NguonSoCauHoi='MoPhong' WHERE LoaiHoatDong='quiz'")


class DB:
    def __init__(self, conn):
        self.conn = conn
        self.maria = not isinstance(conn, sqlite3.Connection)
        self.fields = {}

    def run(self, sql, args=()):
        cur = self.conn.cursor()
        cur.execute(sql.replace("?", "%s") if self.maria else sql, tuple(args))
        return cur

    def rows(self, sql, args=()):
        cur = self.run(sql, args)
        names = [x[0] for x in cur.description]
        return [dict(zip(names, map(normalize, row))) for row in cur.fetchall()]

    def one(self, sql, args=()):
        return next(iter(self.rows(sql, args)), None)

    def val(self, sql, args=()):
        r = self.run(sql, args).fetchone()
        return normalize(r[0]) if r else None

    def columns(self, table):
        if table not in self.fields:
            self.fields[table] = [i[0] for i in self.run(f"SELECT * FROM {table} LIMIT 0").description]
        return self.fields[table]

    def foreign_keys(self):
        if self.maria:
            rows = self.run("""SELECT TABLE_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME,REFERENCED_COLUMN_NAME
                FROM information_schema.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_SCHEMA=DATABASE()""")
        else:
            rows = [
                (table, row[3], row[2], row[4] or PK[row[2]])
                for table in c.TABLES
                for row in self.run(f"PRAGMA foreign_key_list({table})")
            ]
        names = {t.lower(): t for t in c.TABLES}
        return [
            {"child": names[child.lower()], "field": field, "parent": names[parent.lower()], "key": key}
            for child, field, parent, key in rows
            if child.lower() in names and parent.lower() in names
        ]

    def by_id(self, table, key):
        return self.one(f"SELECT * FROM {table} WHERE {PK[table]}=?", [key])

    def insert(self, table, row):
        fields = ",".join(row)
        marks = ",".join("?" for _ in row)
        self.run(f"INSERT INTO {table} ({fields}) VALUES ({marks})", row.values())

    def update(self, table, key, row):
        fields = ",".join(f"{k}=?" for k in row)
        self.run(f"UPDATE {table} SET {fields} WHERE {PK[table]}=?", [*row.values(), key])

    def change(self, sid, table, fields, method="Mô phỏng", key=None):
        pk = PK[table]
        old = None
        if key is not None:
            old = self.by_id(table, key)
            if old is None:
                raise ValueError("Bản ghi đã thay đổi.")
            self.update(table, key, fields)
        else:
            key = fields.get(pk)
            if key is None:
                key = self.val(f"SELECT COALESCE(MAX({pk}),0)+1 FROM {table}")
            self.insert(table, {pk: key, **fields})
        new = self.by_id(table, key)
        self.run(
            "INSERT INTO BanGhiMoPhong(sid,target,rowkey,oldrow,newrow,method,changed) VALUES(?,?,?,?,?,?,?)",
            [sid, table, str(key), dump(old), dump(new), method, c.stamp()],
        )
        return new

    def counts(self, tables=c.TABLES):
        return {t: self.val(f"SELECT COUNT(*) FROM {t}") for t in tables}

    def snapshot(self):
        dest = sqlite3.connect(":memory:", check_same_thread=False)
        if not self.maria:
            self.conn.backup(dest)
        else:
            # Tách hoàn toàn các thao tác chạy thử khỏi MariaDB.
            dest.executescript(script("demo"))
            if "HoTen" in self.columns("NguoiDung"):
                dest.execute("ALTER TABLE NguoiDung ADD COLUMN HoTen TEXT")
            if all("SoCauHoi" in self.columns(table) for table in ("LanLamQuiz", "HoatDong")):
                quiz_columns(dest)
            if "NguonDiem" in self.columns("Diem"):
                dest.execute("ALTER TABLE Diem ADD COLUMN NguonDiem TEXT NOT NULL DEFAULT 'LMS'")
            for table in c.TABLES:
                cols = DB(dest).columns(table)
                cur = self.run(f"SELECT {','.join(cols)} FROM {table}")
                marks = ",".join("?" for _ in cols)
                while batch := cur.fetchmany(3000):
                    dest.executemany(
                        f"INSERT INTO {table} VALUES({marks})", (tuple(map(normalize, r)) for r in batch)
                    )
            dest.executescript(script("support").replace(" AUTO_INCREMENT", ""))
            # Unassigned simulator accounts have their role only in the creation log.
            roles = self.run("""SELECT n.sid, n.uid, n.kind FROM NhatKyMoPhong n
                JOIN PhienMoPhong p ON p.id=n.sid
                WHERE n.kind IN ('TaoSinhVien','TaoGiangVien') AND n.course IS NULL
                AND n.status='ok' AND p.undone IS NULL""").fetchall()
            dest.executemany("INSERT OR IGNORE INTO PhienMoPhong(id) VALUES(?)", ((sid,) for sid, _, _ in roles))
            dest.executemany("INSERT INTO NhatKyMoPhong(sid,uid,kind,status) VALUES(?,?,?,'ok')", roles)
        dest.commit()
        return DB(dest)


def connect():
    if not c.MARIA:
        c.DEMO_PATH.parent.mkdir(exist_ok=True)
        conn = sqlite3.connect(c.DEMO_PATH, timeout=20)
        conn.execute("PRAGMA foreign_keys=ON")
        return DB(conn)
    c.guard()
    conn = pymysql.connect(database=c.TARGET, **c.DB)
    db = DB(conn)
    try:
        if (
            db.val("SELECT DATABASE()") != "lms_simulation"
            or db.val("SELECT CURRENT_USER()").split("@")[0].lower() == "root"
        ):
            raise ValueError("Tài khoản hoặc database không an toàn.")
        db.run("SET time_zone = '+07:00'")
        return db
    except Exception:
        conn.close()
        raise


@contextmanager
def transaction(write=False):
    with LOCK:
        db = connect()
        try:
            if db.maria and write:
                if db.val("SELECT GET_LOCK('lms_simulation_writer',3)") != 1:
                    raise ValueError("Đang có tác vụ ghi khác.")
                names = c.TABLES + ["PhienMoPhong", "NhatKyMoPhong", "BanGhiMoPhong"]
                engines = db.rows(
                    "SELECT TABLE_NAME AS n, ENGINE AS e FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA=DATABASE()"
                )
                safe = {r["n"].lower() for r in engines if r["e"] == "InnoDB"}
                if any(t.lower() not in safe for t in names) or db.val(
                    "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE()"
                ):
                    raise ValueError("Cần đủ bảng InnoDB riêng, không có trigger.")
            if db.maria and not write:
                db.run("START TRANSACTION READ ONLY")
            yield db
            if write:
                db.conn.commit()
        except Exception:
            db.conn.rollback()
            raise
        finally:
            db.conn.close()
