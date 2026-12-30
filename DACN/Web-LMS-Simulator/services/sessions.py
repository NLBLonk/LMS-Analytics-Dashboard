import json
import uuid
import config as c
from database import PK, dump


def start(db, mode, options, at=None):
    sid = uuid.uuid4().hex[:16]
    db.insert(
        "PhienMoPhong",
        dict(
            id=sid,
            mode=mode,
            started=c.stamp(at),
            state="running",
            options=dump(options),
            baseline=dump(db.counts()),
        ),
    )
    return sid


def finish(db, sid, state="finished", at=None):
    db.run(
        "UPDATE PhienMoPhong SET state=?,ended=?,result=? WHERE id=?",
        [state, c.stamp(at), dump(db.counts()), sid],
    )


def log(db, sid, kind, status, text, uid=None, course=None, activity=None, at=None, target=None):
    row = dict(
        sid=sid,
        ts=c.stamp(at),
        kind=kind,
        uid=uid,
        course=course,
        activity=activity,
        target=target or kind,
        status=status,
        message=text,
    )
    row["id"] = db.run(
        "INSERT INTO NhatKyMoPhong(sid,ts,kind,uid,course,activity,target,status,message) VALUES(?,?,?,?,?,?,?,?,?)",
        row.values(),
    ).lastrowid
    return row


def summary(db, sid):
    row = db.one("SELECT * FROM PhienMoPhong WHERE id=?", [sid])
    if not row:
        raise ValueError("Không tìm thấy phiên.")
    for key in ("options", "baseline", "result"):
        row[key] = json.loads(row[key] or "{}")
    row["effects"] = db.rows(
        """SELECT target, COUNT(*) AS total,
        SUM(CASE WHEN oldrow='null' THEN 1 ELSE 0 END) AS added
        FROM BanGhiMoPhong WHERE sid=? GROUP BY target""",
        [sid],
    )
    row["blocked"] = blocker(db, row)
    return row


def blocker(db, session):
    if session["undone"] or session["state"] == "running" or session["mode"] == "SAMPLE":
        return "Phiên mẫu, đang chạy hoặc đã hoàn tác."
    last = db.val("""SELECT b.sid FROM BanGhiMoPhong b JOIN PhienMoPhong p ON p.id=b.sid
                   WHERE p.undone IS NULL ORDER BY b.id DESC LIMIT 1""")
    if last != session["id"]:
        return "Chỉ hoàn tác phiên có thay đổi gần nhất. Hãy xử lý các phiên sau trước."
    return ""


def undo(db, sid):
    reason = summary(db, sid)["blocked"]
    if reason:
        raise ValueError(reason)
    for row in db.rows("SELECT * FROM BanGhiMoPhong WHERE sid=? ORDER BY id DESC", [sid]):
        table = row["target"]
        key = row["rowkey"]
        after = json.loads(row["newrow"])
        before = json.loads(row["oldrow"])
        if table not in PK or db.by_id(table, key) != after:
            raise ValueError("Bản ghi đã bị thay đổi bên ngoài phiên. Đã hủy toàn bộ.")
        if before is None:
            db.run(f"DELETE FROM {table} WHERE {PK[table]}=?", [key])
        else:
            if set(before) != set(db.columns(table)):
                raise ValueError("Cấu trúc bảng đã thay đổi.")
            db.update(table, key, before)
    db.run("UPDATE PhienMoPhong SET undone=?,state='undone' WHERE id=?", [c.stamp(), sid])
    log(db, sid, "HoanTac", "ok", "Đã hoàn tác toàn bộ phiên.", target="PhienMoPhong")
    return summary(db, sid)
