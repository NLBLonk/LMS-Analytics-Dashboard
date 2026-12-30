"""Nhập họ tên thầy cung cấp vào NguoiDung của lms_simulation, tách khỏi tài khoản Flask."""

import argparse
import csv
import itertools
import unicodedata
from pathlib import Path

import pymysql
from dotenv import dotenv_values, unset_key
import config as c
from database import DB, transaction


def full_name(a, b):
    a, b = [" ".join(unicodedata.normalize("NFC", v).split()) for v in (a, b)]
    if (
        not a
        or not b
        or "@" in a + b
        or len(a + b) > 254
        or not all(any(x.isalpha() for x in v) for v in (a, b))
    ):
        return None
    # Hai kiểu xuất Moodle. Khi chỉ một vế có nhiều từ, đó thường là họ và tên đệm.
    if " " not in a and " " in b:
        a, b = b, a
    return a + " " + b


def matched_names(path, users):
    result = {}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        first = f.readline()
        if first.startswith('"1","manual","0"3","email"'):
            first = first.removeprefix('"1","manual","0')  # Giữ dấu nháy mở của ID 3.
        for row in csv.reader(itertools.chain([first], f), strict=True):
            if not row or not row[0].isdigit():
                continue
            uid = int(row[0])
            if uid not in users:
                continue
            if uid in seen:
                result.pop(uid, None)
                continue
            seen.add(uid)
            if (
                len(row) != 15
                or not row[5].strip()
                or (users[uid] or "").strip().casefold() != row[5].strip().casefold()
            ):
                continue
            name = full_name(row[8], row[9])
            if name:
                result[uid] = name
    return result


def import_names(path, apply):
    c.guard()
    if not c.MARIA or not c.PASSWORD:
        raise ValueError("Cần bật MariaDB và đặt ADMIN_PASSWORD trước khi nhập.")
    with transaction() as db:
        users = dict(db.run("SELECT MaNguoiDung,TenDangNhap FROM NguoiDung").fetchall())
        required = {
            r[0]
            for r in db.run(
                "SELECT DISTINCT MaNguoiDung FROM GhiDanh WHERE LaSinhVien=1 OR LaGiangVien=1"
            )
        }
    names = matched_names(path, users)
    print(
        "Matched:",
        len(names),
        "Unmatched:",
        len(users) - len(names),
        "Missing SV/GV:",
        len(required - names.keys()),
    )
    if not apply:
        return
    if not names or required - names.keys():
        raise ValueError("CSV chưa khớp đủ các mã SV/GV. Chưa thay đổi dữ liệu.")
    env = c.ROOT / ".env"
    setup = dotenv_values(env, encoding="utf-8-sig", interpolate=False)
    username = setup.get("DB_SETUP_USER")
    password = setup.get("DB_SETUP_PASSWORD")
    if not username or not password:
        raise ValueError("Thiếu DB_SETUP_USER hoặc DB_SETUP_PASSWORD.")
    with pymysql.connect(**{**c.DB, "user": username, "password": password}, database=c.TARGET) as conn:
        db = DB(conn)
        if (
            db.val("SELECT DATABASE()") != "lms_simulation"
            or db.val("SELECT GET_LOCK('lms_simulation_writer',5)") != 1
        ):
            raise ValueError("Không xác nhận được đích hoặc không lấy được khóa ghi.")
        if db.val("SELECT COUNT(*) FROM PhienMoPhong WHERE state='running'"):
            raise ValueError("Có phiên đang chạy.")
        if db.val(
            "SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() AND LOWER(EVENT_OBJECT_TABLE)='nguoidung'"
        ):
            raise ValueError("Cần kiểm tra trigger NguoiDung.")
        if "HoTen" not in db.columns("NguoiDung"):
            db.run("ALTER TABLE lms_simulation.NguoiDung ADD COLUMN HoTen VARCHAR(255) NULL")
        before = db.run("SELECT MaNguoiDung,TenDangNhap,HoTen FROM NguoiDung FOR UPDATE").fetchall()
        if {uid: login for uid, login, _ in before} != users:
            raise ValueError("Danh sách đã thay đổi. Hủy nhập.")
        updates = [(names[uid], uid) for uid, _, old in before if not old and uid in names]
        if updates:
            with conn.cursor() as cur:
                cur.executemany(
                    "UPDATE lms_simulation.NguoiDung SET HoTen=%s WHERE MaNguoiDung=%s AND (HoTen IS NULL OR HoTen='')",
                    updates,
                )
        saved = dict(db.run("SELECT MaNguoiDung,HoTen FROM NguoiDung").fetchall())
        if len(saved) != len(users) or any(
            saved[uid] != (old or names.get(uid, old)) for uid, _, old in before
        ):
            raise ValueError("Đối chiếu thất bại. Hủy các cập nhật.")
        conn.commit()
        print("Updated:", len(updates))
    for key in ("DB_SETUP_PASSWORD", "DB_SETUP_USER"):
        unset_key(env, key)
    print("Temporary credentials removed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        import_names(args.csv_file, args.apply)
    except pymysql.Error as error:
        raise SystemExit(f"MariaDB error {error.args[0]}")
    except (UnicodeError, csv.Error, OSError):
        raise SystemExit("Không đọc được CSV UTF-8 hoặc tệp cấu hình.")
    except ValueError as error:
        raise SystemExit(str(error))
