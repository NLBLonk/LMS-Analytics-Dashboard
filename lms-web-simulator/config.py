import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
TZ = ZoneInfo("Asia/Ho_Chi_Minh")
HOST = os.getenv("APP_HOST", "127.0.0.1")


def port(name, default):
    raw = os.getenv(name, str(default)).strip()
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 5 or not 1 <= int(raw) <= 65535:
        raise ValueError(f"{name} phải là số nguyên từ 1 đến 65535.")
    return int(raw)


PORT = port("APP_PORT", 5000)
PASSWORD = os.getenv("ADMIN_PASSWORD", "")
MARIA = os.getenv("USE_MARIADB", "false").lower() == "true"
TARGET = os.getenv("DB_NAME", "lms_simulation")
SOURCE = os.getenv("DB_SOURCE", "lms_cntt_du_lieu_thay_v2")
DB = dict(
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=port("DB_PORT", 3306),
    user=os.getenv("DB_USER", ""),
    password=os.getenv("DB_PASSWORD", ""),
    charset="utf8mb4",
    connect_timeout=4,
    read_timeout=90,
    write_timeout=90,
)
DEMO_PATH = ROOT / "runtime" / "demo.sqlite"
TABLES = [
    "NguoiDung",
    "LopHocPhan",
    "Ngay",
    "HoatDong",
    "GhiDanh",
    "NopBai",
    "LanLamQuiz",
    "MucDiem",
    "Diem",
    "ThongTinDuLieu",
]
KINDS = ["GhiDanh", "NopBai", "LanLamQuiz", "Diem"]


def now():
    return datetime.now(TZ).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%d %H:%M:%S")


def guard():
    if TARGET != "lms_simulation" or SOURCE != "lms_cntt_du_lieu_thay_v2":
        raise ValueError("Chỉ cho phép đích lms_simulation và nguồn LMS đã khai báo.")
    if DB["user"].strip().lower() in ("", "root") or not DB["password"]:
        raise ValueError("Cần tài khoản MariaDB riêng có mật khẩu.")
