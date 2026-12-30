"""Dry run by default. With --apply, back up the two simulation tables before committing."""
import gzip
from pathlib import Path
import os
import subprocess
import sys
import shutil

import config as c
from database import transaction
from services.course_grades import rebuild, totals
from services.quality import invalid_rows


def backup():
    folder = c.ROOT / "runtime" / c.now().strftime("grades-%Y%m%d-%H%M%S")
    folder.mkdir()
    file = folder / "before.sql.gz"
    tool = shutil.which("mariadb-dump") or r"C:\Program Files\MariaDB 12.3\bin\mariadb-dump.exe"
    command = [tool, "--no-defaults", "--single-transaction", "--skip-lock-tables",
               "--skip-triggers", "--no-tablespaces", "--default-character-set=utf8mb4",
               "--host", c.DB["host"], "--port", str(c.DB["port"]), "--user", c.DB["user"],
               "lms_simulation", "MucDiem", "Diem"]
    raw = subprocess.check_output(command, env=dict(os.environ, MYSQL_PWD=c.DB["password"]))
    if raw.count(b"INSERT INTO") < 2:
        raise ValueError("Bản sao thiếu dữ liệu.")
    with gzip.open(file, "wb") as out:
        out.write(raw)
    if gzip.open(file, "rb").read() != raw:
        raise ValueError("Bản sao không khớp.")
    print(file, len(raw))


def verify(db):
    if any(invalid_rows(db).values()) or next(totals(db), None) is not None:
        raise ValueError("Điểm tổng hoặc dữ liệu chưa nhất quán.")
    if db.val("""SELECT COUNT(*) FROM MucDiem WHERE KieuDiem=1 AND
        (NguongDatNguon IS NULL OR NguongDatNguon<=DiemToiThieu OR NguongDatNguon>DiemToiDa)"""):
        raise ValueError("Ngưỡng không hợp lệ.")
    sql = """SELECT m.MaLopHocPhan,count(*),sum(d.DiemQuyDoi10<5),max(d.DiemQuyDoi10)
        FROM Diem d JOIN MucDiem m USING(MaMucDiem)
        JOIN GhiDanh g ON d.MaNguoiDung=g.MaNguoiDung AND g.MaLopHocPhan=m.MaLopHocPhan
        WHERE m.LoaiMucDiem='course' AND d.LaSinhVien=1 AND g.LaSinhVien=1 AND d.BiLoaiTru=0
        AND d.AnDiemNguon=0 AND m.AnDiemNguon=0 AND d.NguonDiem<>'ChuaCham'
        AND NOT EXISTS (SELECT 1 FROM GhiDanh gv WHERE gv.MaNguoiDung=d.MaNguoiDung AND gv.LaGiangVien=1)
        GROUP BY m.MaLopHocPhan"""
    rows = db.run(sql).fetchall()
    print("Classes / totals / low / all low",len(rows),sum(t[1] for t in rows),sum(t[2] for t in rows),
          sum(t[1]==t[2] for t in rows))
    print("13769", [t for t in rows if t[0]==13769])


if __name__ == "__main__":
    apply = sys.argv[1:] == ["--apply"]
    with transaction(write=apply) as live:
        if not live.maria or live.val("SELECT DATABASE()") != "lms_simulation":
            raise ValueError("Chỉ áp dụng cho lms_simulation.")
        if apply:
            backup()
        db = live if apply else live.snapshot()
        print("Apply" if apply else "Trial",rebuild(db))
        verify(db)
