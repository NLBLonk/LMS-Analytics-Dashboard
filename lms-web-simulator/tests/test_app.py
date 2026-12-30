import base64
import time
import uuid
from datetime import date, timedelta

import pytest
import config as c
import app as web
from database import transaction
from demo import initialize
from services import engine
from services.dates import extend


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(c, "MARIA", False)
        mp.setattr(c, "DEMO_PATH", tmp_path_factory.mktemp("local") / "demo.sqlite")
        mp.setattr(web, "settings_file", c.DEMO_PATH.parent / "settings.json")
        initialize()
        yield


@pytest.fixture
def client(dataset):
    with web.app.test_client() as client:
        auth = base64.b64encode(("admin:" + c.PASSWORD).encode()).decode()
        client.environ_base["HTTP_AUTHORIZATION"] = "Basic " + auth
        assert client.get("/").status_code == 200
        with client.session_transaction() as session:
            client.environ_base["HTTP_X_CSRF_TOKEN"] = session["csrf"]
        yield client
        if engine.active():
            engine.control("stop", {})
            engine.worker.join(10)


def post(client, path, p, code=200, key=None):
    result = client.post("/api/" + path, json=p, headers={"Idempotency-Key": key or uuid.uuid4().hex})
    assert result.status_code == code, (path, result.status_code, result.json)
    return result.json.get("data")


def write(client, path, code=200, **p):
    return post(client, path, dict(p, dry=False, confirm=True), code)


def test_config_and_api(client):
    for url in [
        "health",
        "dashboard",
        "users",
        "courses",
        "activities?course=1",
        "grade-items?course=1",
        "logs",
        "sessions",
        "simulation/status",
        "settings",
        "data-quality",
    ]:
        r = client.get("/api/" + url)
        assert r.status_code == 200 and r.json["ok"], url
    assert not client.get("/api/health").json["data"]["maria"]
    assert client.get("/api/users?limit=2").json["data"]["more"]
    assert client.get("/api/logs?csv=1").data.startswith(b"\xef\xbb\xbf")
    assert post(client, "settings", {"interval": 3})["interval"] == 3
    assert post(client, "settings", {"reset": True})["interval"] == 10
    for weights in ([0, 0, 0, 0], [14, 40, 30, 20], [-1, 40, 30, 20], [10, 30]):
        post(client, "simulation/start", {"weights": weights}, 400)
        post(client, "settings", {"weights": weights}, 400)
    post(client, "simulation/start", {"total": 5001}, 400)
    post(client, "simulation/start", {"minimum": 10, "maximum": 3}, 400)


def test_ordered_weights(client, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "settings_file", tmp_path / "settings.json")
    for weights in ([10, 40, 30, 20], [11, 37, 0, 1], [0, 0, 1, 0], [1, 1, 1, 1]):
        plan = list(engine.event_order(weights))
        enabled = [kind for kind, w in zip(c.KINDS, weights) if w]
        assert plan[:len(enabled)] == enabled
        assert [plan.count(kind) for kind in c.KINDS] == weights
    weights = [0, 40, 20, 0]
    post(client, "settings", {"weights": weights})
    assert client.get("/api/settings").json["data"]["defaults"]["weights"] == weights
    for mode in ("AUTO", "BATCH"):
        post(client, "simulation/start", dict(mode=mode, total=6, minimum=3, maximum=3,
                                              interval=1, weights=weights, dry=True))
        engine.worker.join(10)
        assert engine.state["state"] == "finished"
        assert [e["kind"] for e in reversed(engine.state["recent"])] == ["NopBai", "LanLamQuiz", "NopBai"] * 2


def test_legacy_clock_settings_are_ignored(client, monkeypatch, tmp_path):
    settings = tmp_path / "settings.json"
    monkeypatch.setattr(web, "settings_file", settings)
    settings.write_text('{"time":"2035-04-10T08:30","speed":42,"interval":3}')
    saved = web.defaults()
    assert "time" not in saved and "speed" not in saved and saved["interval"] == 3
    saved = post(client, "settings", {"time": "2035-04-10T08:30", "speed": 42})
    assert "time" not in saved and "speed" not in saved


@pytest.mark.parametrize("mode", ["BUILD", "AUTO", "BATCH", "DEMO"])
def test_server_clock_for_each_event(client, mode):
    payload = {"mode": mode, "dry": True, "time": "2035-04-10T08:30", "speed": 3600}
    if mode == "BUILD":
        payload["counts"] = {"TaoLop": 1, "TaoSinhVien": 1, "TaoQuiz": 1, "TaoBaiTap": 1}
    else:
        payload.update(total=4, minimum=2, maximum=2, interval=1)
    start = c.stamp()
    post(client, "simulation/start", payload)
    engine.worker.join(10)
    end = c.stamp()
    assert engine.state["state"] == "finished", engine.state.get("error")
    stamps = [e["ts"] for e in reversed(engine.state["recent"])]
    assert len(stamps) == 4 and stamps == sorted(stamps)
    assert start <= stamps[0] <= stamps[-1] <= end
    if mode in ("AUTO", "DEMO"):
        assert stamps[0] < stamps[-1]


def test_confirmation_before_reserving_key(client):
    key = uuid.uuid4().hex
    post(client, "data-quality/preview", {"dry": False}, 403, key)
    post(client, "data-quality/preview", {"dry": False, "confirm": True}, 200, key)
    post(client, "data-quality/preview", {"dry": False, "confirm": True}, 409, key)


def test_protection(client, monkeypatch):
    post(client, "enrollments", {"dry": False}, 403)
    key = uuid.uuid4().hex
    post(client, "data-quality/preview", {}, key=key)
    post(client, "data-quality/preview", {}, 409, key=key)
    client.environ_base.pop("HTTP_X_CSRF_TOKEN")
    post(client, "settings", {}, 403)
    monkeypatch.setattr(c, "TARGET", c.SOURCE)
    with pytest.raises(ValueError):
        c.guard()
    monkeypatch.setattr(c, "TARGET", "lms_simulation")
    monkeypatch.setitem(c.DB, "user", "root")
    with pytest.raises(ValueError):
        c.guard()


def test_date_and_transaction(dataset):
    with transaction() as db:
        before = db.counts()
    with pytest.raises(RuntimeError):
        with transaction(True) as db:
            target = date(c.now().year + 4, 4, 1)
            extend(db, target)
            n = db.val("SELECT COUNT(*) FROM Ngay")
            extend(db, target)
            assert db.val("SELECT COUNT(*) FROM Ngay") == n
            assert db.by_id("Ngay", target.isoformat())["Quy"] == 2
            assert db.by_id("Ngay", "2028-02-29")["ThuTrongTuan"] == 2
            raise RuntimeError()
    with transaction() as db:
        assert before == db.counts()


def test_chain_and_undo(client, monkeypatch):
    with transaction() as db:
        uid = db.val(
            "SELECT MaNguoiDung FROM NguoiDung WHERE MaNguoiDung NOT IN (SELECT MaNguoiDung FROM GhiDanh WHERE MaLopHocPhan=1) LIMIT 1"
        )
        baseline = db.counts()
    t = c.now()
    now = t
    monkeypatch.setattr(c, "now", lambda: now)

    def params(minutes, **kwargs):
        nonlocal now
        now = t + timedelta(minutes=minutes)
        return dict(uid=uid, course=1, **kwargs)

    assert post(client, "enrollments", params(0))["dry"]
    ids = []

    def record(url, p):
        r = write(client, url, **p)
        ids.append(r["event"]["sid"])
        assert all(v is not None for v in r["row"].values()), url
        return r["row"]

    reg = record("enrollments", params(0, time="2035-04-10T08:30"))
    assert reg["ThoiDiemGhiDanhEpoch"] == int(t.timestamp())
    write(client, "enrollments", 400, **params(0))
    write(client, "submissions", 400, **params(1, activity=21))
    record("submissions", params(2, activity=11, action="draft"))
    first = record("submissions", params(3, activity=11))
    assert first["ThoiDiemCapNhatEpoch"] == int(now.timestamp())
    assert first["LanNop"] == 0
    second = record("submissions", params(4, activity=11, action="resubmit"))
    assert second["LanNop"] == 1
    opened = record("quiz/start", params(5, activity=14))
    assert opened["SoCauHoi"] == 10 and opened["NguonSoCauHoi"] == "MoPhong"
    assert opened["TongDiemTho"] == opened["ThoiDiemKetThucEpoch"] == 0
    write(client, "quiz/start", 400, **params(5, activity=14))
    with transaction(True) as db:
        db.run("UPDATE HoatDong SET SoCauHoi=25 WHERE MaHoatDong=14")
    finished = record("quiz/finish", params(20, activity=14, score=8))
    assert finished["ThoiDiemKetThucEpoch"] == int(now.timestamp())
    assert finished["SoCauHoi"] == opened["SoCauHoi"]
    assert finished["MaLuotSuDungCauHoi"] == opened["MaLuotSuDungCauHoi"]
    retry = record("quiz/start", params(30, activity=14, action="retry"))
    assert retry["SoCauHoi"] == 25
    with transaction(True) as db:
        db.run("UPDATE HoatDong SET SoCauHoi=10 WHERE MaHoatDong=14")
    assert retry["SoLanLam"] == 2 and retry["MaLuotSuDungCauHoi"] > finished["MaLuotSuDungCauHoi"]
    write(client, "grades", 400, **params(31, item=11, score=15))
    assert record("grades", params(32, item=11, score=8))["DiemQuyDoi10"] == 8
    updated = record("grades", params(33, item=11, score=7))
    assert updated["ThoiDiemCapNhatEpoch"] == int(now.timestamp())
    write(client, f"sessions/{ids[0]}/rollback", 400, sid=ids[0])
    for sid in reversed(ids):
        assert write(client, f"sessions/{sid}/rollback", sid=sid)["state"] == "undone"
    with transaction() as db:
        assert baseline == db.counts()
        assert db.val("SELECT COUNT(*) FROM GhiDanh WHERE MaNguoiDung=? AND MaLopHocPhan=1", [uid]) == 0


def test_quality(client):
    initial = client.get("/api/data-quality").json["data"]
    assert not initial["invalid"] and not any(t["total"] for t in initial["tables"])
    with transaction(True) as db:
        assert db.val("SELECT COUNT(*) FROM Diem WHERE NgayCapNhat IS NULL") == 0
        key = db.val("SELECT MIN(MaBanGhiDiem) FROM Diem")
        db.run("UPDATE Diem SET NgayCapNhat=NULL WHERE MaBanGhiDiem=?", [key])
    preview = post(client, "data-quality/preview", {"seed": 42})
    assert preview["count"] > 0
    assert preview["proposals"] == post(client, "data-quality/preview", {"seed": 42})["proposals"]
    r = write(client, "data-quality/impute", seed=42)
    assert r["processed"] == preview["count"]
    assert r["after"]["gaps"] == 0
    assert post(client, "data-quality/preview", {})["count"] == 0
    write(client, "sessions/" + r["sid"] + "/rollback", sid=r["sid"])
    with transaction(True) as db:
        assert db.by_id("Diem", key)["NgayCapNhat"] is None
        db.run(
            "UPDATE Diem SET NgayCapNhat=? WHERE MaBanGhiDiem=?",
            [preview["proposals"][0][2]["NgayCapNhat"], key],
        )


def test_controls(client):
    with transaction() as db:
        b = db.counts()
    post(client, "simulation/start", {"mode": "AUTO", "total": 100, "interval": 1})
    post(client, "simulation/start", {}, 400)
    post(client, "simulation/pause", {})
    time.sleep(0.3)
    assert engine.state["state"] == "paused"
    post(client, "simulation/resume", {})
    post(client, "simulation/stop", {})
    engine.worker.join(5)
    assert engine.state["state"] == "stopped"
    for mode, total in [("DEMO", 4), ("BATCH", 100)]:
        post(client, "simulation/start", {"mode": mode, "total": total})
        engine.worker.join(15)
        assert engine.state["state"] == "finished"
        assert engine.state["ok"] + engine.state["skip"] == total
        assert engine.state["ok"] >= total * 0.8
    with transaction() as db:
        assert b == db.counts()
    write(client, "simulation/start", mode="DEMO")
    engine.worker.join(5)
    assert engine.state["ok"] == 4
    sid = engine.state["sid"]
    write(client, "sessions/" + sid + "/rollback", sid=sid)


def test_student_filter(client):
    with transaction() as db:
        uid = db.val("SELECT MIN(MaNguoiDung) FROM GhiDanh WHERE LaSinhVien=1")
    post(
        client,
        "simulation/start",
        {
            "mode": "BATCH",
            "total": 6,
            "weights": [0, 100, 0, 0],
            "students": [uid],
        },
    )
    engine.worker.join(10)
    assert engine.state["ok"] == 6
    assert all(r["uid"] == uid for r in engine.state["recent"])


def test_first_submissions_lead(client):
    post(client, "simulation/start", {"mode": "BATCH", "total": 200, "weights": [0, 100, 0, 0], "dry": False, "confirm": True})
    engine.worker.join(30)
    assert engine.state["state"] == "finished", engine.state.get("error")
    sid = engine.state["sid"]
    with transaction() as db:
        texts = [m for (m,) in db.run("SELECT message FROM NhatKyMoPhong WHERE sid=? AND status='ok'", [sid])]
    write(client, f"sessions/{sid}/rollback", sid=sid)
    late_again = sum(m == "Nộp lại bài trễ hạn" for m in texts)
    first = sum(m.startswith("Nộp bài") and "trễ" not in m for m in texts)
    assert len(texts) >= 190
    assert first > len(texts) / 2 and late_again < len(texts) / 10, (first, late_again, len(texts))


def test_connection_loss(client, monkeypatch):
    def offline():
        raise OSError("offline")

    monkeypatch.setattr("database.connect", offline)
    assert client.get("/api/health").status_code == 503
    post(client, "simulation/start", {"mode": "BATCH", "total": 1})
    engine.worker.join(5)
    assert engine.state["state"] == "error" and engine.state["ok"] == 0


def test_directory(client):
    def read(path):
        result = client.get("/api/directory/" + path)
        assert result.status_code == 200, result.json
        return result.json["data"]

    students = read("students?limit=2")
    assert students["total"] == 1200 and len(students["rows"]) == 2 and students["more"]
    assert read("students?limit=2&page=2")["rows"][0]["id"] == 3
    assert read("students?q=sv%2056")["rows"][0]["id"] == 56
    assert read("students?q=GV56")["total"] == 0
    assert read("classes?q=IT001")["total"] == 1
    assert read("classes?q=%25")["total"] == 0
    assert read("classes?category=1")["total"] == 24
    assert client.get("/api/directory/students?limit=0").status_code == 400
    assert client.get("/api/directory/unknown").status_code == 404
    assert client.get("/api/directory/lecturers/56").status_code == 404
    with transaction() as db:
        old = db.counts()
    person = read("students/56")
    assert "TenDangNhap" not in str(person) and "password" not in str(person)
    for row in person["courses"]:
        code = row["id"]
        assert read(f"classes/{code}")["students"] == read(f"students?course={code}")["total"]
        filtered = read(f"students?q=SV56&course={code}")
        assert filtered["total"] == 1
        for key in ("submitted", "finished"):
            assert filtered["rows"][0][key] == row[key]
        assert row["submitted"] >= 2 and row["finished"] >= 1
    assert read("lecturers?q=gv1201")["total"] == 1
    instructor = read("lecturers/1201")
    assert len(instructor["courses"]) == 3
    lecturer = read("lecturers?course=1")["rows"][0]
    assert lecturer["id"] == 1201
    assert lecturer["learners"] == read("classes/1")["students"]
    with transaction() as db:
        assert db.counts() == old


def test_dual_role(client):
    with transaction(True) as db:
        course = db.val("SELECT MIN(MaLopHocPhan) FROM GhiDanh WHERE MaNguoiDung=1")
        db.run("UPDATE GhiDanh SET LaGiangVien=1 WHERE MaNguoiDung=1 AND MaLopHocPhan=?", [course])
    try:

        def read(path):
            return client.get("/api/" + path).json["data"]

        assert read("dashboard")["counts"]["NguoiDung"] == 1199
        assert read("directory/students")["total"] == 1199
        assert read("directory/students?q=SV1")["total"] == 0
        assert not read("users?q=SV1")["rows"]
        assert client.get("/api/directory/students/1").status_code == 404
        taught = read("directory/lecturers/1")["courses"]
        assert [r["id"] for r in taught] == [course]
        with transaction() as db:
            other = db.val("SELECT MAX(MaLopHocPhan) FROM GhiDanh WHERE MaNguoiDung=1")
            assert other != course
            before = db.counts()
        for cid in (course, other):
            assert not read(f"users?q=SV1&course={cid}")["rows"]
            assert not read(f"directory/students?q=SV1&course={cid}")["rows"]
            size = read(f"directory/students?course={cid}")["total"]
            assert read(f"directory/classes/{cid}")["students"] == size
            assert all(r["learners"] == size for r in read(f"directory/lecturers?course={cid}")["rows"])
        assert read("directory/lecturers?q=GV1")["rows"][0]["learners"] == taught[0]["students"]
        payload = {"uid": 1, "course": other, "activity": 1, "item": 1, "dry": True}
        for path in web.ENDPOINTS:
            result = client.post(
                "/api/" + path, json=payload, headers={"Idempotency-Key": uuid.uuid4().hex}
            )
            assert result.status_code == 400 and "giảng viên" in result.json["error"]
        for mode in ("AUTO", "BATCH"):
            post(client, "simulation/start", {"mode": mode, "students": [1, 2], "dry": True}, 400)
        assert not engine.active()
        with transaction() as db:
            assert db.counts() == before
            assert (
                db.val("SELECT LaSinhVien FROM GhiDanh WHERE MaNguoiDung=1 AND MaLopHocPhan=?", [course])
                == 1
            )
    finally:
        with transaction(True) as db:
            db.run("UPDATE GhiDanh SET LaGiangVien=0 WHERE MaNguoiDung=1 AND MaLopHocPhan=?", [course])


def test_names(client, monkeypatch):
    with transaction(True) as db:
        db.run("UPDATE NguoiDung SET HoTen=? WHERE MaNguoiDung IN (56,1201)", ["Đặng Thị Mẫu"])
    if not c.PASSWORD:
        monkeypatch.setattr(c, "PASSWORD", "local-test")
        client.environ_base["HTTP_AUTHORIZATION"] = (
            "Basic " + base64.b64encode(b"admin:local-test").decode()
        )
    assert web.app.test_client().get("/api/users").status_code == 401
    for route, uid in [("directory/students", 56), ("directory/lecturers", 1201), ("users", 56)]:
        for term in ["dang thi mau", "ĐẶNG  THỊ MẪU", "Thị Mẫu"]:
            result = client.get("/api/" + route, query_string={"q": term}).json["data"]
            assert [(r["id"], r["fullName"]) for r in result["rows"]] == [(uid, "Đặng Thị Mẫu")]
            assert "TenDangNhap" not in str(result)
    assert client.get("/api/directory/students/56").json["data"]["fullName"] == "Đặng Thị Mẫu"
    monkeypatch.setattr(c, "PASSWORD", "")
    assert client.get("/api/directory/students/56").json["data"]["fullName"] is None
    assert client.get("/api/users?q=dang").json["data"]["rows"] == []


def test_pending_grade(dataset):
    from random import Random
    from services import quality, sessions
    from simulators.lms import perform

    with transaction() as source:
        db = source.snapshot()
    try:
        db.run("ALTER TABLE Diem ADD COLUMN NguonDiem TEXT NOT NULL DEFAULT 'LMS'")
        row = db.one("""SELECT d.MaBanGhiDiem AS id, d.MaNguoiDung AS uid, m.MaMucDiem AS item,
                     m.MaLopHocPhan AS course FROM Diem d JOIN MucDiem m USING(MaMucDiem)
                     WHERE m.LoaiHoatDongNguon='assign' LIMIT 1""")
        db.update(
            "Diem",
            row["id"],
            {"NguonDiem": "ChuaCham", "DiemChinhThuc": 0, "DiemQuyDoi10": 0, "BiLoaiTru": 1},
        )
        total_sql = """SELECT d.* FROM Diem d JOIN MucDiem m USING(MaMucDiem)
            WHERE m.MaLopHocPhan=? AND d.MaNguoiDung=? AND m.LoaiMucDiem='course'"""
        pair = [row["course"], row["uid"]]
        before = db.one(total_sql, pair)
        row["score"] = 8
        sid = sessions.start(db, "MANUAL", {})
        _, grade = perform(db, sid, "Diem", row, c.now() + timedelta(days=1), Random(42))
        assert grade["NguonDiem"] == "MoPhong" and grade["BiLoaiTru"] == 0
        assert grade["DiemQuyDoi10"] == 8
        after = db.one(total_sql, pair)
        assert after["NguonDiem"] == "MoPhong"
        assert after["DiemQuyDoi10"] == pytest.approx(db.val(
            """SELECT AVG(d.DiemQuyDoi10) FROM Diem d JOIN MucDiem m USING(MaMucDiem)
            WHERE m.MaLopHocPhan=? AND d.MaNguoiDung=? AND m.LoaiMucDiem='mod'
            AND d.BiLoaiTru=0 AND m.AnDiemNguon=0 AND d.AnDiemNguon=0""", pair))
        sessions.finish(db, sid)
        sessions.undo(db, sid)
        assert db.one(total_sql, pair) == before
        assert db.by_id("Diem", row["id"])["NguonDiem"] == "ChuaCham"
        assert not quality.invalid_rows(db)
        db.update("Diem", row["id"], {"DiemQuyDoi10": 11})
        assert quality.invalid_rows(db)["Diem.thangDiem"] == 1
    finally:
        db.conn.close()


def test_weekly_history_sums_all_days(client):
    web.history.cache_clear()
    result = client.get("/api/dashboard?period=84").json["data"]
    end = date.fromisoformat(result["last"])
    start = end - timedelta(days=83)
    with transaction() as db:
        for i, (table, field) in enumerate(
            zip(c.KINDS, ["NgayGhiDanh", "NgayCapNhat", "NgayBatDau", "NgayCapNhat"])
        ):
            expected = db.val(
                f"SELECT COUNT(*) FROM {table} WHERE {field} BETWEEN ? AND ?",
                [start.isoformat(), end.isoformat()],
            )
            assert sum(result["history"]["series"][i]) == expected, table


def test_diagram_metadata(client):
    data = client.get("/api/settings?inspect=1").json["data"]
    assert set(data["schema"]) == set(c.TABLES)
    columns = {k: {r["name"] for r in fields} for k, fields in data["schema"].items()}
    links = data["relations"]
    assert len(links) == 15
    for link in links:
        assert link["field"] in columns[link["child"]]
        assert link["key"] in columns[link["parent"]]
    assert {"child": "Diem", "field": "NgayCapNhat", "parent": "Ngay", "key": "Ngay"} in links
    assert all("ThongTinDuLieu" not in (row["parent"], row["child"]) for row in links)


def test_build_and_use_new_class(client, monkeypatch):
    counts = dict(TaoLop=2, TaoGiangVien=2, TaoSinhVien=48, TaoQuiz=2, TaoBaiTap=4)
    params = dict(mode="BUILD", counts=counts, courseTitle="Cơ sở dữ liệu", deadlineDays=10, questionCount=37)
    with transaction() as db:
        before = db.counts()
    for dry in [True, False]:
        post(client, "simulation/start", dict(**params, dry=dry, confirm=not dry))
        engine.worker.join(15)
        result = engine.state
        assert result["state"] == "finished", result.get("error")
        assert result["created"] == counts and result["ok"] == 58
        if dry:
            with transaction() as db:
                assert db.counts() == before
    sid = result["sid"]
    with transaction() as db:
        assert db.val("SELECT COUNT(*) FROM NguoiDung") == before["NguoiDung"]+50
        courses = [r[0] for r in db.run("SELECT course FROM NhatKyMoPhong WHERE kind='TaoLop' AND sid=?", [sid])]
        assert len(courses) == 2
        for cid in courses:
            roles = db.run("SELECT SUM(LaSinhVien),SUM(LaGiangVien) FROM GhiDanh WHERE MaLopHocPhan=?", [cid]).fetchone()
            assert roles == (24, 1)
            assert db.val("SELECT COUNT(*) FROM MucDiem WHERE MaLopHocPhan=?", [cid]) == 4
            assert db.val("SELECT COUNT(*) FROM HoatDong WHERE MaLopHocPhan=? AND HanNopGocEpoch>0", [cid]) == 2
        assert not db.val("SELECT COUNT(*) FROM GhiDanh WHERE MaLopHocPhan=? AND LaSinhVien=LaGiangVien", [cid])
        uid = db.val("SELECT MaNguoiDung FROM GhiDanh WHERE MaLopHocPhan=? AND LaSinhVien=1 LIMIT 1", [cid])
        gv = db.val("SELECT MaNguoiDung FROM GhiDanh WHERE MaLopHocPhan=? AND LaGiangVien=1 LIMIT 1", [cid])
        aid = db.val("SELECT MaHoatDong FROM HoatDong WHERE MaLopHocPhan=? AND LoaiHoatDong='assign'", [cid])
        item = db.val("SELECT MaMucDiem FROM MucDiem WHERE MaHoatDong=?", [aid])
        qid = db.val("SELECT MaHoatDong FROM HoatDong WHERE MaLopHocPhan=? AND LoaiHoatDong='quiz'", [cid])
        assert db.by_id("HoatDong", qid)["SoCauHoi"] == 37
    assert client.get(f"/api/directory/students?q=SV{gv}").json["data"]["total"] == 0
    write(client, "submissions", 400, uid=gv, course=cid, activity=aid)
    now = c.now()
    monkeypatch.setattr(c, "now", lambda: now)
    extra = []
    for api, fields in [
        ("submissions", dict(activity=aid)),
        ("quiz/start", dict(activity=qid)),
        ("quiz/finish", dict(activity=qid,score=8)),
        ("grades", dict(item=item,score=9)),
    ]:
        now += timedelta(minutes=5)
        r = write(client, api, uid=uid, course=cid, **fields)
        if api.startswith("quiz/"):
            assert r["row"]["SoCauHoi"] == 37
        extra.append(r["event"]["sid"])
    for key in [*reversed(extra),sid]:
        write(client, f"sessions/{key}/rollback",sid=key)
    with transaction() as db:
        assert db.counts() == before


def test_catalog_modes_and_validation(client):
    for p in [dict(counts={}),dict(counts={"TaoLop":5001}),dict(counts={"TaoQuiz":1}),
              dict(counts={"TaoLop":1},courses=[1]),dict(counts={"TaoQuiz":2},courses=[999999]),
              dict(counts={"TaoQuiz":1},courses=[1],deadlineDays=0)]:
        post(client,"simulation/start",dict(mode="BUILD",**p),400)
    for mode in ("AUTO", "BATCH", "DEMO"):
        post(client, "simulation/start", dict(mode=mode, weights=[0,0,0,0,0,0,0,100,0]), 400)
        post(client, "simulation/start", dict(mode=mode, counts={"TaoQuiz": 2}), 400)
    post(client, "simulation/start", dict(mode="BUILD", courses=[1], counts={"TaoQuiz": 2}))
    engine.worker.join(10)
    assert engine.state["created"] == {"TaoQuiz": 2}
    assert all(e["course"] == 1 for e in engine.state["recent"])
    assert engine.state["result"]["MucDiem"] == engine.state["baseline"]["MucDiem"] + 2


def test_separate_event_settings(client, tmp_path, monkeypatch):
    settings = tmp_path / "settings.json"
    monkeypatch.setattr(web, "settings_file", settings)
    settings.write_text('{"seed":77,"weights":[25,25,25,25,0,0,0,0,0]}')
    assert web.defaults()["weights"] == [25, 25, 25, 25]
    settings.write_text('{"seed":77,"weights":[10,20,30,20,0,0,0,20,0]}')
    assert web.defaults()["weights"] == [10, 40, 30, 20]
    assert web.defaults()["seed"] == 77
    post(client, "settings", dict(weights=[10,20,30,20,0,0,0,20,0]), 400)


@pytest.mark.parametrize("kind,route,prefix", [("TaoSinhVien", "students", "SV"), ("TaoGiangVien", "lecturers", "GV")])
def test_create_only_people(client, kind, route, prefix):
    with transaction() as db:
        before = db.counts()
    write(client, "simulation/start", mode="BUILD", counts={kind: 2})
    engine.worker.join(10)
    state = engine.state.copy()
    assert state["state"] == "finished" and state["created"] == {kind: 2}
    assert all(r["course"] is None for r in state["recent"])
    uid = state["recent"][0]["uid"]
    with transaction() as db:
        assert db.counts() == {**before, "NguoiDung": before["NguoiDung"] + 2}
    def read(path):
        return client.get("/api/" + path).json["data"]
    assert read(f"directory/{route}?q={prefix}{uid}")["rows"][0]["totalCourses"] == 0
    assert read(f"directory/{route}/{uid}")["courses"] == []
    assert not read(f"directory/{route}?q={prefix}{uid}&course=1")["rows"]
    if route == "students":
        assert read(f"users?q=SV{uid}")["rows"][0]["id"] == uid
        assert not read(f"users?q=SV{uid}&course=1")["rows"]
        reg = write(client, "enrollments", course=1, uid=uid)
        assert len(read(f"directory/students/{uid}")["courses"]) == 1
        assert read(f"directory/students?q=SV{uid}")["total"] == 1
        write(client, f"sessions/{reg['event']['sid']}/rollback", sid=reg["event"]["sid"])
    else:
        assert not read(f"users?q=SV{uid}")["rows"]
        write(client, "enrollments", 400, course=1, uid=uid)
    write(client, f"sessions/{state['sid']}/rollback", sid=state["sid"])
    assert not read(f"directory/{route}?q={prefix}{uid}")["rows"]
    with transaction() as db:
        assert db.counts() == before


def test_unique_names_across_batches_and_roles(client):
    from services.directory import fold

    sessions = []
    with transaction() as db:
        last_id = db.val("SELECT MAX(MaNguoiDung) FROM NguoiDung")
        existing = {
            fold(" ".join(name.split()))
            for (name,) in db.run("SELECT HoTen FROM NguoiDung WHERE HoTen IS NOT NULL")
        }
    try:
        for _ in range(2):
            write(client, "simulation/start", mode="BUILD", seed=42, counts={"TaoSinhVien": 125, "TaoGiangVien": 15})
            engine.worker.join(15)
            assert engine.state["state"] == "finished", engine.state.get("error")
            sessions.append(engine.state["sid"])
        with transaction() as db:
            names = [
                name for (name,) in db.run("SELECT HoTen FROM NguoiDung WHERE MaNguoiDung>?", [last_id])
            ]
        keys = {fold(name) for name in names}
        assert len(keys) == len(names) == 280
        assert not keys.intersection(existing)
        assert all(name and len(name.split()) in (3, 4) for name in names)
    finally:
        for sid in reversed(sessions):
            write(client, f"sessions/{sid}/rollback", sid=sid)


def test_build_class_with_existing_members(client):
    payload = dict(mode="BUILD", counts={"TaoLop": 2}, existingStudents=[1, 2, 56], existingLecturers=[1201])
    with transaction() as db:
        before = db.counts()
    for dry in (True, False):
        post(client, "simulation/start", dict(**payload, dry=dry, confirm=not dry))
        engine.worker.join(15)
        result = engine.state
        assert result["state"] == "finished", result.get("error")
        assert result["created"] == {"TaoLop": 2}
        assert result["result"]["GhiDanh"] == before["GhiDanh"] + 8
        assert result["result"]["NguoiDung"] == before["NguoiDung"]
        if dry:
            with transaction() as db:
                assert db.counts() == before
    sid = result["sid"]
    for cid in result["newCourses"]:
        for role, ids in [("lecturers", [1201]), ("students", [1, 2, 56])]:
            rows = client.get(f"/api/directory/{role}?course={cid}").json["data"]["rows"]
            assert [r["id"] for r in rows] == ids
    write(client, f"sessions/{sid}/rollback", sid=sid)
    with transaction() as db:
        assert db.counts() == before


def test_existing_member_validation(client):
    payload = dict(mode="BUILD", counts={"TaoLop": 1})
    for bad in [
        dict(existingStudents=[1201]), dict(existingLecturers=[1]),
        dict(existingStudents=[1, 1]), dict(existingStudents=[1], existingLecturers=[1]),
        dict(existingStudents=[999999]), dict(existingLecturers="1201"),
        dict(existingStudents=[1], counts={"TaoSinhVien": 5}),
        dict(existingStudents=[1, 2], counts={"TaoLop": 2000}),
    ]:
        post(client, "simulation/start", {**payload, **bad}, 400)
    assert not engine.active()


def test_quiz_size_range(client):
    for bad in [0, -1, 1.5, True, 1001]:
        post(client, "simulation/start", dict(mode="BUILD", courses=[1], counts={"TaoQuiz": 1}, questionCount=bad), 400)


def test_layout_questions(tmp_path):
    from import_quiz_questions import layouts, fallback
    path = tmp_path / "quiz.csv"
    path.write_text('1,2,3,4,5,"2,0,1,3,0",x,x,x,6\n')
    assert layouts(path) == {(1, 2, 3, 4, 5, 6): 3}
    path.write_text('1,2,3,4,5,"1,1,0",x,x,x,6\n')
    with pytest.raises(ValueError):
        layouts(path)
    assert fallback("Điểm danh") == 1 and fallback("Quiz 1") == 10
