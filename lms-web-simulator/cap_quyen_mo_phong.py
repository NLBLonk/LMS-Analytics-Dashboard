"""One-time, interactive grant for catalog simulation. Never store the admin password."""

from argparse import ArgumentParser
from getpass import getpass

import pymysql

import config as c
from database import transaction
from simulators import catalog


def grant():
    parser = ArgumentParser()
    parser.add_argument("--project", action="store_true", help="Quyen du lieu tren lms_simulation.*")
    project = parser.parse_args().project
    required = {"SELECT", "INSERT", "UPDATE", "DELETE"}
    c.guard()
    with transaction() as app:
        if not app.maria:
            raise ValueError("Can bat MariaDB.")
        user, host = app.val("SELECT CURRENT_USER()").rsplit("@", 1)
        if user != c.DB["user"] or user.lower() == "root":
            raise ValueError("Tai khoan web khong khop.")
        if required <= catalog.project_rights(app):
            print("Da co du quyen du lieu cho lms_simulation.")
            return
    if project:
        print("SELECT, INSERT, UPDATE, DELETE tren lms_simulation.* cho", user, "@", host)
    else:
        print("Chi cap INSERT va DELETE tren 4 bang trong lms_simulation cho", user, "@", host)
    username = input("Tai khoan quan tri MariaDB (Enter de dung root): ").strip() or "root"
    password = getpass("Mat khau MariaDB (an khi go): ")
    if not password:
        raise ValueError("Chua nhap mat khau.")
    conn = pymysql.connect(
        **{**c.DB, "user": username, "password": password}, database="lms_simulation"
    )
    with conn, conn.cursor() as cur:
        if project:
            cur.execute(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON lms_simulation.* TO %s@%s", (user, host)
            )
        else:
            for table in ("NguoiDung", "LopHocPhan", "HoatDong", "MucDiem"):
                cur.execute(f"GRANT INSERT, DELETE ON lms_simulation.{table} TO %s@%s", (user, host))
    with transaction() as app:
        catalog.check(app, set(catalog.KINDS), [], False)
        if project and not required <= catalog.project_rights(app):
            raise ValueError("Chua du quyen du lieu cho lms_simulation.")
    print("Da cap quyen thanh cong.")


if __name__ == "__main__":
    try:
        grant()
    except pymysql.MySQLError as exc:
        print("Loi MariaDB", exc.args[0], "- kiem tra tai khoan va quyen GRANT.")
        raise SystemExit(1)
