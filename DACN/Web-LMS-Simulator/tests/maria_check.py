"""Kiểm tra InnoDB. Không commit giao dịch kiểm thử."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import random
import config as c
from database import transaction
from services import sessions, engine, quality


def check():
    assert c.MARIA

    class EndTest(Exception):
        pass

    try:
        with transaction(True) as db:
            before = db.counts()
            logs = db.val("SELECT COUNT(*) FROM NhatKyMoPhong")
            sid = sessions.start(db, "DEMO", {})
            events = engine.scenario(db, sid, c.now(), random.Random(42))
            sessions.finish(db, sid)
            assert len(events) == 4
            after = db.counts()
            assert all(after[k] == before[k] + 1 for k in c.KINDS)
            assert quality.scan(db)["gaps"] == 0
            assert db.val("SELECT COUNT(*) FROM NhatKyMoPhong") == logs + 4
            sessions.undo(db, sid)
            assert db.counts() == before
            raise EndTest()
    except EndTest:
        with transaction() as db:
            assert db.counts() == before
            assert db.val("SELECT COUNT(*) FROM NhatKyMoPhong") == logs
            assert not db.val("SELECT COUNT(*) FROM PhienMoPhong WHERE id=?", [sid])
            print("Verified SQL counts, 4 writes, undo and transaction rollback", before)


if __name__ == "__main__":
    check()
