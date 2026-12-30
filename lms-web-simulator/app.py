import csv
import hmac
import io
import json
import logging
import random
import secrets
from collections import OrderedDict
from datetime import date, timedelta
from functools import lru_cache
from logging.handlers import RotatingFileHandler
from threading import RLock

from flask import Flask, Response, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException

import config as c
from database import transaction, ERRORS, dump
from demo import initialize
from services import directory, engine, sessions, quality
from services.activity import activity_counts
from services.roles import account_source
from services.validator import number, options, DEFAULTS
from simulators.lms import perform

app = Flask(__name__)
app.config.update(
    SECRET_KEY=secrets.token_bytes(32),
    MAX_CONTENT_LENGTH=65536,
    SESSION_COOKIE_SAMESITE="Strict",
    TRUSTED_HOSTS=list({"127.0.0.1", "localhost", c.HOST}) if c.HOST != "0.0.0.0" else None,
)
local = c.HOST in ("127.0.0.1", "localhost", "::1")
if not local and not c.PASSWORD:
    raise RuntimeError("Cần đặt ADMIN_PASSWORD khi chia sẻ qua mạng.")
seen = OrderedDict()
guard = RLock()
settings_file = c.ROOT / "settings.json"
ENDPOINTS = {
    "enrollments": "GhiDanh",
    "submissions": "NopBai",
    "quiz/start": "LanLamQuiz",
    "quiz/finish": "LanLamQuiz",
    "grades": "Diem",
}


def ok(data):
    return jsonify(ok=True, data=data)


def fail(msg, code=400):
    return jsonify(ok=False, error=msg), code


@app.before_request
def verify():
    if request.path.startswith("/static/"):
        return
    if c.PASSWORD:
        auth = request.authorization
        if (
            not auth
            or auth.username != "admin"
            or not hmac.compare_digest((auth.password or "").encode(), c.PASSWORD.encode())
        ):
            return Response(
                "Yêu cầu đăng nhập", 401, {"WWW-Authenticate": 'Basic realm="LMS", charset="UTF-8"'}
            )
    if request.method == "POST":
        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            return fail("Yêu cầu khác nguồn.", 403)
        if (
            not request.is_json
            or not session.get("csrf")
            or request.headers.get("X-CSRF-Token") != session["csrf"]
        ):
            return fail("Phiên trình duyệt đã hết hạn. Hãy tải lại trang.", 403)
        if not isinstance(request.json, dict):
            return fail("Dữ liệu không hợp lệ.")
        key = request.headers.get("Idempotency-Key", "")
        if len(key) < 12 or len(key) > 100:
            return fail("Thiếu mã yêu cầu.")
        if request.json.get("dry") is False and request.json.get("confirm") is not True:
            return fail("Chưa xác nhận thay đổi dữ liệu.", 403)
        with guard:
            if key in seen:
                return fail("Yêu cầu đã được tiếp nhận.", 409)
            seen[key] = True
            if len(seen) > 5000:
                seen.popitem(last=False)


@app.after_request
def headers(response):
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'",
        }
    )
    return response


@app.errorhandler(Exception)
def error(exc):
    if isinstance(exc, HTTPException):
        return fail("Yêu cầu không được hỗ trợ.", exc.code)
    if isinstance(exc, ValueError) and not isinstance(exc, (UnicodeError, json.JSONDecodeError)):
        return fail(str(exc))
    logging.error("%s: %s", request.path, type(exc).__name__)
    if isinstance(exc, ERRORS):
        return fail("Không thực hiện được giao dịch. Kiểm tra kết nối và cấu trúc dữ liệu.", 503)
    return fail("Có lỗi khi xử lý yêu cầu.", 500)


@app.get("/")
def index():
    session.setdefault("csrf", secrets.token_hex(24))
    return render_template("index.html", csrf=session["csrf"])


def defaults():
    if not settings_file.exists():
        return DEFAULTS
    try:
        saved = json.loads(settings_file.read_text(encoding="utf8"))
    except (UnicodeError, json.JSONDecodeError):
        saved = None
    if not isinstance(saved, dict):
        logging.warning("Cấu hình không đọc được. Dùng giá trị mặc định.")
        return DEFAULTS
    weights = saved.get("weights")
    # Older mixed presets cannot be used to start an event run from the dashboard.
    if isinstance(weights, list) and len(weights) == len(engine.EVENTS) and any(weights[len(c.KINDS):]):
        saved.pop("weights")
    try:
        return options(saved)
    except ValueError:
        logging.warning("Cấu hình không hợp lệ. Dùng giá trị mặc định.")
        return DEFAULTS


@app.get("/api/health")
def health():
    with transaction() as db:
        return ok(
            dict(
                online=db.val("SELECT 1") == 1,
                maria=db.maria,
                database=c.TARGET if db.maria else "SQLite DEMO",
                port=c.DB["port"] if db.maria else None,
                zone="Asia/Ho_Chi_Minh",
                version="1.0.0",
                now=c.stamp(),
            )
        )


@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        v = DEFAULTS if request.json.get("reset") else options(request.json)
        with guard:
            tmp = settings_file.with_suffix(".tmp")
            tmp.write_text(dump(v), encoding="utf8")
            tmp.replace(settings_file)
        return ok(v)
    with transaction() as db:
        details = {}
        if request.args.get("inspect"):
            for table in c.TABLES:
                details[table] = (
                    db.rows(f"DESCRIBE {table}") if db.maria else db.rows(f"PRAGMA table_info({table})")
                )
        return ok(
            dict(
                defaults=defaults(),
                counts=db.counts(),
                schema=details,
                relations=db.foreign_keys() if details else [],
                first=db.val("SELECT MIN(Ngay) FROM Ngay"),
                last=db.val("SELECT MAX(Ngay) FROM Ngay"),
            )
        )


@lru_cache(maxsize=8)
def history(source, last, version, period):
    if not last:
        return dict(labels=[], series=[[] for _ in c.KINDS])
    with transaction() as db:
        end = date.fromisoformat(last)
        step = 7 if period == 84 else 1
        begin = end - timedelta(days=period - 1)
        series = [[0] * (period // step) for _ in c.KINDS]
        for i, (t, col) in enumerate(
            zip(c.KINDS, ["NgayGhiDanh", "NgayCapNhat", "NgayBatDau", "NgayCapNhat"])
        ):
            condition = ""
            if t == "Diem" and "NguonDiem" in db.columns(t):
                condition = " AND NguonDiem<>'ChuaCham'"
            for r in db.rows(
                f"SELECT {col} AS d,COUNT(*) AS n FROM {t} WHERE {col}>=?{condition} GROUP BY {col}",
                [begin.isoformat()],
            ):
                idx = (date.fromisoformat(r["d"]) - begin).days // step
                if 0 <= idx < len(series[i]):
                    series[i][idx] += r["n"]
        return dict(
            labels=[(begin + timedelta(days=i)).strftime("%d/%m") for i in range(0, period, step)],
            series=series,
        )


@app.get("/api/dashboard")
def dashboard():
    period = number(request.args.get("period", 84), 1, 100)
    if period not in (7, 14, 30, 84):
        raise ValueError("Khoảng thời gian không hợp lệ.")
    with transaction() as db:
        table_counts = db.counts(c.KINDS + ["LopHocPhan", "NguoiDung", "HoatDong", "MucDiem"])
        counts = table_counts.copy()
        counts["NguoiDung"] = db.val(
            f"SELECT COUNT(DISTINCT u.MaNguoiDung) {account_source()}"
        )
        counts.update(activity_counts(db))
        last = db.val("SELECT MAX(Ngay) FROM Ngay")
        latest = db.rows("SELECT * FROM NhatKyMoPhong ORDER BY id DESC LIMIT 15")
        marks = ",".join("?" for _ in engine.EVENTS)
        events = db.rows(
            f"SELECT kind,status,COUNT(*) AS n FROM NhatKyMoPhong WHERE kind IN ({marks}) GROUP BY kind,status",
            engine.EVENTS,
        )
        start = db.val("SELECT baseline FROM PhienMoPhong ORDER BY started,id LIMIT 1")
        version = db.val("SELECT MAX(id) FROM NhatKyMoPhong")
        delta = db.rows("""SELECT b.target,COUNT(*) AS n FROM BanGhiMoPhong b JOIN PhienMoPhong p ON p.id=b.sid
                       WHERE p.undone IS NULL AND b.oldrow='null' GROUP BY b.target""")
        simulated = activity_counts(db, True)
        delta = [{**r, "n": simulated.get(r["target"], r["n"])} for r in delta]
        series = db.rows(
            f"""SELECT SUBSTR(ts,1,16) AS minute,kind,status,COUNT(*) AS n FROM NhatKyMoPhong
            WHERE kind IN ({marks}) GROUP BY SUBSTR(ts,1,16),kind,status ORDER BY minute DESC LIMIT 120""",
            engine.EVENTS,
        )
    return ok(
        dict(
            counts=counts,
            tableCounts=table_counts,
            base=json.loads(start) if start else table_counts,
            events=events,
            recent=latest,
            engine=engine.state.copy(),
            last=last,
            delta=delta,
            series=series,
            now=c.stamp(),
            history=history(str(c.DEMO_PATH) if not c.MARIA else "db", last, version, period),
        )
    )


@app.get("/api/directory/<kind>")
@app.get("/api/directory/<kind>/<int:uid>")
def directory_page(kind, uid=None):
    if kind not in (*directory.ROLES, "classes"):
        return fail("Danh sách không tồn tại.", 404)
    with transaction() as db:
        if uid is None:
            return ok(directory.listing(db, kind, request.args))
        item = directory.detail(db, kind, number(uid))
        return ok(item) if item else fail("Không có dữ liệu cho mã và vai trò này.", 404)


@app.get("/api/<name>")
def lookups(name):
    course = request.args.get("course")
    values = []
    if name == "courses":
        sql = "SELECT MaLopHocPhan AS id,TenLopHocPhan AS label FROM LopHocPhan WHERE 1=1"
    elif name == "users":
        with transaction() as db:
            sql = f"SELECT DISTINCT u.MaNguoiDung AS id, {directory.name_field(db)} AS fullName {account_source()}"
            if course:
                sql += " AND g.CoGhiDanhHoatDong=1 AND g.MaLopHocPhan=?"
                values.append(number(course))
            sql += directory.person_filter(db, "students", request.args.get("q", ""), values)
            return ok(paginate(db, sql + " ORDER BY id", values, 200))
    elif name in ("activities", "grade-items"):
        if name == "activities":
            sql = """SELECT MaHoatDong AS id,TenHoatDong AS label,HanNopGocEpoch AS due,
                SoCauHoi AS questions,NguonSoCauHoi AS questionSource FROM HoatDong
                WHERE MaLopHocPhan=? AND LoaiHoatDong=? AND COALESCE(NopTheoNhom,0)=0"""
            values = [number(course), request.args.get("type", "assign")]
        else:
            sql = """SELECT MaMucDiem AS id,TenMucDiem AS label,MaHoatDong AS activity,DiemToiThieu AS lo,DiemToiDa AS hi
                   FROM MucDiem WHERE MaLopHocPhan=? AND LoaiMucDiem='mod' AND KieuDiem=1
                   AND COALESCE(AnDiemNguon,0)=0 AND DiemToiDa>DiemToiThieu AND LoaiHoatDongNguon IN ('assign','quiz')"""
            values = [number(course)]
    else:
        return fail("Không tìm thấy.", 404)
    with transaction() as db:
        return ok(paginate(db, sql + " ORDER BY id", values, 200))


def paginate(db, sql, args, size=20):
    limit = number(request.args.get("limit", size), 1, 500)
    page = number(request.args.get("page", 1), 1, 1000000)
    rows = db.rows(sql + " LIMIT ? OFFSET ?", [*args, limit + 1, (page - 1) * limit])
    return dict(rows=rows[:limit], more=len(rows) > limit, page=page)


def writable():
    if request.json.get("dry") is not False or request.json.get("confirm") is not True:
        raise ValueError("Tắt chạy thử và xác nhận trước khi ghi.")
    if engine.active():
        raise ValueError("Hãy dừng mô phỏng trước.")


@app.post("/api/<path:name>")
def manual(name):
    if name not in ENDPOINTS:
        return fail("Không tìm thấy.", 404)
    p = request.json.copy()
    kind = ENDPOINTS[name]
    dry = p.get("dry") is not False
    if not dry:
        writable()
    if not p.get("random"):
        for k in ["course", "uid"] + (
            [] if kind == "GhiDanh" else ["item"] if kind == "Diem" else ["activity"]
        ):
            number(p.get(k))
    if name == "quiz/start":
        p["action"] = "retry" if p.get("action") == "retry" else "start"
    if name == "quiz/finish" and p.get("random"):
        p["action"] = "complete"
    if name == "quiz/finish" and not p.get("random"):
        p["action"] = "finish"
    rng = random.Random(number(p.get("seed", 42), 0, 2**32 - 1))
    if p.get("action") is not None and not isinstance(p["action"], str):
        raise ValueError("Thao tác không hợp lệ.")
    with transaction(not dry) as db:
        sid = (
            None
            if dry
            else sessions.start(
                db,
                "MANUAL",
                {
                    k: p[k]
                    for k in ("course", "uid", "item", "activity", "action", "seed", "score")
                    if k in p
                },
            )
        )
        tries = 30 if p.get("random") is True else 1
        for i in range(tries):
            try:
                event, row = perform(db, sid, kind, p, c.now(), rng, preview=dry)
                break
            except ValueError:
                if i + 1 == tries:
                    raise
        if not dry:
            sessions.finish(db, sid)
        return ok(dict(dry=dry, event=event, row=row, fullName=directory.person_name(db, event["uid"])))


@app.post("/api/simulation/<cmd>")
def control(cmd):
    return ok(engine.control(cmd, request.json))


@app.get("/api/simulation/status")
def status():
    return ok(engine.state.copy())


@app.get("/api/data-quality")
def scan():
    with transaction() as db:
        return ok(quality.scan(db))


@app.post("/api/data-quality/<action>")
def quality_action(action):
    if action not in ("preview", "impute"):
        raise ValueError("Thao tác không hợp lệ.")
    apply = action == "impute"
    if apply:
        writable()
    with transaction(apply) as db:
        return ok(quality.impute(db, number(request.json.get("seed", 42), 0, 2**32 - 1), apply))


def csv_cell(value):
    """Keep text literal when spreadsheet readers trim leading whitespace."""
    if isinstance(value, str) and (
        value.startswith(("\t", "\r", "\n"))
        or value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
    ):
        return "'" + value
    return value


@app.get("/api/logs")
def logs():
    sql = "SELECT * FROM NhatKyMoPhong WHERE 1=1"
    args = []
    for key in ("sid", "kind", "status", "id"):
        if request.args.get(key):
            sql += f" AND {key}=?"
            args.append(request.args[key])
    dates = {}
    for key in ("from", "to"):
        raw = request.args.get(key)
        if raw:
            try:
                dates[key] = date.fromisoformat(raw)
            except ValueError:
                return fail("Ngày không hợp lệ. Dùng YYYY-MM-DD.")
            if dates[key].isoformat() != raw:
                return fail("Ngày không hợp lệ. Dùng YYYY-MM-DD.")
    if len(dates) == 2 and dates["from"] > dates["to"]:
        return fail("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
    for key, op in [("from", ">="), ("to", "<=")]:
        if request.args.get(key):
            sql += " AND ts" + op + "?"
            args.append(request.args[key] + (" 23:59:59" if key == "to" else " 00:00:00"))
    if request.args.get("q"):
        pattern = "%" + request.args["q"][:100] + "%"
        sql += " AND (message LIKE ? OR CAST(uid AS CHAR) LIKE ? OR sid LIKE ? OR CAST(course AS CHAR) LIKE ?)"
        args.extend([pattern] * 4)
    sort = request.args.get("sort", "id")
    if sort not in ("id", "ts", "kind", "status", "uid"):
        raise ValueError("Cột sắp xếp không hợp lệ.")
    direction = " ASC" if request.args.get("asc") == "1" else " DESC"
    sql += " ORDER BY " + sort + direction
    if sort != "id":
        sql += ", id" + direction
    with transaction() as db:
        if request.args.get("csv"):
            out = io.StringIO()
            w = csv.writer(out)
            w.writerow(
                [
                    "Mã",
                    "Phiên",
                    "Thời gian",
                    "Loại",
                    "Sinh viên",
                    "Lớp",
                    "Hoạt động",
                    "Bảng",
                    "Trạng thái",
                    "Thông báo",
                ]
            )
            for row in db.run(sql, args):
                w.writerow([csv_cell(value) for value in row])
            return Response(
                "\ufeff" + out.getvalue(),
                mimetype="text/csv",
                headers={"Content-Disposition": "attachment; filename=lms.csv"},
            )
        return ok(paginate(db, sql, args))


@app.get("/api/sessions")
def session_list():
    with transaction() as db:
        return ok(
            paginate(
                db,
                """SELECT p.id,p.mode,p.started,p.ended,p.state,
            (SELECT COUNT(*) FROM NhatKyMoPhong n WHERE n.sid=p.id) AS events,
            (SELECT COUNT(*) FROM BanGhiMoPhong b WHERE b.sid=p.id) AS changes
            FROM PhienMoPhong p ORDER BY started DESC,id DESC""",
                [],
            )
        )


@app.get("/api/sessions/<sid>")
def session_detail(sid):
    with transaction() as db:
        row = sessions.summary(db, sid)
        rows = paginate(db, "SELECT * FROM BanGhiMoPhong WHERE sid=? ORDER BY id DESC", [sid])
        row["changes"] = rows
        return ok(row)


@app.post("/api/sessions/<sid>/rollback")
def rollback(sid):
    writable()
    if request.json.get("sid") != sid:
        raise ValueError("Mã phiên không khớp.")
    with transaction(True) as db:
        return ok(sessions.undo(db, sid))


if __name__ == "__main__":
    (c.ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            RotatingFileHandler(
                c.ROOT / "logs/app.log", maxBytes=1000000, backupCount=2, encoding="utf8"
            )
        ],
        format="%(asctime)s %(levelname)s %(message)s",
    )
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    initialize()
    from fast_lms import start_with_web
    start_with_web()
    import os

    if os.getenv("LMS_OPEN_BROWSER") == "1" and local:
        import webbrowser
        from threading import Timer

        Timer(1, webbrowser.open, args=[f"http://{c.HOST}:{c.PORT}/"]).start()
    print(f"Web LMS Simulator http://{c.HOST}:{c.PORT}", flush=True)
    app.run(host=c.HOST, port=c.PORT, debug=False, use_reloader=False)
