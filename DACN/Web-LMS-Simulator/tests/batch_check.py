"""Chạy 5.000 sự kiện trong bộ nhớ, đọc nền bằng tài khoản ứng dụng."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services import engine, quality, sessions
from unittest.mock import patch
from database import transaction
import time

if __name__ == "__main__":
    with transaction() as db:
        counts = db.counts()
        logs = db.val("SELECT COUNT(*) FROM NhatKyMoPhong")
    start = time.monotonic()
    real_finish = sessions.finish
    checks = []

    def verify(db, *args):
        assert db.val(
            """SELECT COUNT(*) FROM NhatKyMoPhong n JOIN GhiDanh g ON g.MaNguoiDung=n.uid
               WHERE n.sid=? AND g.LaGiangVien=1""",
            [args[0]],
        ) == 0
        print("No lecturer selected as student")
        report = quality.scan(db)
        assert not any(r["total"] for r in report["tables"])
        assert not report["invalid"]
        checks.append(report)
        real_finish(db, *args)

    with patch.object(sessions, "finish", verify):
        engine.control("start", dict(mode="BATCH", dry=True, total=5000, seed=42))
        engine.worker.join(300)
    assert (
        checks
        and not checks[0]["errors"]
        and not checks[0]["gaps"]
        and not any(checks[0]["duplicates"].values())
    )
    print("Integrity verified")
    result = engine.state
    print(
        {key: result.get(key) for key in ["state", "ok", "fail", "skip", "result", "error"]},
        round(time.monotonic() - start, 2),
    )
    assert (
        result["state"] == "finished" and result["ok"] + result["skip"] == 5000 and result["fail"] == 0
    )
    with transaction() as db:
        assert counts == db.counts() and logs == db.val("SELECT COUNT(*) FROM NhatKyMoPhong")
        print("No database changes")
