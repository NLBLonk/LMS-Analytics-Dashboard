"""Đọc metadata, số lượng và quy ước nghiệp vụ. Không xuất thông tin cá nhân."""

import pymysql
import config as c


def inspect():
    c.guard()
    with pymysql.connect(database=c.SOURCE, **c.DB) as db, db.cursor() as cur:
        cur.execute("START TRANSACTION READ ONLY")
        for sql in (c.ROOT / "sql/inspect_schema.sql").read_text(encoding="utf8").split(";"):
            if sql.strip():
                cur.execute(sql)
                print(sql.strip(), *cur.fetchall(), sep="\n")
        db.rollback()


if __name__ == "__main__":
    try:
        inspect()
    except pymysql.Error as exc:
        print("MariaDB:", exc.args[0])
        raise SystemExit(1)
