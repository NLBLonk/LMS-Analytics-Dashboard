import logging
import random
import threading
import time
from contextlib import contextmanager
from itertools import cycle as repeat_cycle

import config as c
from database import ERRORS, transaction
from services import sessions
from services.roles import require_students
from services.validator import number, options
from simulators import catalog
from simulators.lms import perform

EVENTS = c.KINDS + list(catalog.KINDS)

MUTEX = threading.RLock()
wake = threading.Event()
state = dict(state="idle", mode="AUTO", elapsed=0, total=0, ok=0, skip=0, fail=0, recent=[], dry=True)
worker = None


def active():
    return bool(worker and worker.is_alive())


def control(cmd, p):
    global worker
    with MUTEX:
        if cmd == "start":
            if active():
                raise ValueError("Đang có một phiên chạy.")
            mode = p.get("mode", "AUTO")
            if mode == "BUILD":
                if "weights" in p:
                    raise ValueError("Tạo dữ liệu mới chỉ nhận số lượng theo từng loại.")
                counts, title = catalog.plan(p)
                opts = options({k: p[k] for k in ("seed", "courses", "deadlineDays") if k in p})
                opts.update(counts=counts, courseTitle=title, total=sum(counts.values()))
                if counts["TaoQuiz"]:
                    opts["questionCount"] = number(p.get("questionCount", 10), 1, 1000)
                with transaction() as db:
                    creates = {k for k, n in counts.items() if n}
                    members = catalog.class_members(db, p, counts)
                    opts.update(members)
                    catalog.check(db, creates, opts["courses"], p.get("dry") is not False, any(members.values()))
            elif mode in ("AUTO", "BATCH", "DEMO"):
                if "counts" in p:
                    raise ValueError("Chọn Tạo dữ liệu mới để thêm người, lớp, Quiz hoặc bài tập.")
                opts = options(p)
                if mode == "DEMO":
                    opts["total"] = 4
                elif opts["students"]:
                    with transaction() as db:
                        require_students(db, opts["students"])
            else:
                raise ValueError("Chế độ không hợp lệ.")
            state.clear()
            state.update(
                state="running",
                mode=mode,
                elapsed=0,
                total=opts["total"],
                ok=0,
                skip=0,
                fail=0,
                recent=[],
                created={},
                dry=p.get("dry") is not False,
                options=opts,
            )
            worker = threading.Thread(target=run, args=(opts, mode, state["dry"]), daemon=True)
            worker.start()
        else:
            allowed = {
                "pause": ("running", "paused"),
                "resume": ("paused", "running"),
                "stop": ("running", "stopping"),
            }
            if (
                not active()
                or cmd not in allowed
                or (
                    state["state"] != allowed[cmd][0]
                    and not (cmd == "stop" and state["state"] == "paused")
                )
            ):
                raise ValueError("Không thể điều khiển ở trạng thái này.")
            state["state"] = allowed[cmd][1]
            wake.set()
        return state.copy()


def scenario(db, sid, rng):
    pairs = db.rows("""SELECT DISTINCT h.MaLopHocPhan AS course, h.MaHoatDong AS a, q.MaHoatDong AS q
       FROM HoatDong h JOIN HoatDong q ON q.MaLopHocPhan=h.MaLopHocPhan
       JOIN MucDiem m ON m.MaHoatDong=h.MaHoatDong AND m.MaLopHocPhan=h.MaLopHocPhan
       WHERE h.LoaiHoatDong='assign' AND h.NopTheoNhom=0 AND q.LoaiHoatDong='quiz'
       AND m.LoaiMucDiem='mod' AND m.KieuDiem=1 AND COALESCE(m.AnDiemNguon,0)=0 AND m.DiemToiDa>m.DiemToiThieu
       ORDER BY 1,2,3""")
    if not pairs:
        raise ValueError("Cần lớp có cả bài tập và Quiz.")
    pair = rng.choice(pairs)
    p = {"course": pair["course"]}
    events = []
    for kind in c.KINDS:
        if kind == "NopBai":
            p["activity"] = pair["a"]
        if kind == "LanLamQuiz":
            # The enrolment just happened. Let the demo Quiz span a real second.
            p.update(activity=pair["q"], seconds=1)
            time.sleep(1)
        if kind == "Diem":
            p.update(
                activity=pair["a"],
                item=db.val(
                    "SELECT MaMucDiem FROM MucDiem WHERE MaHoatDong=? AND KieuDiem=1 AND COALESCE(AnDiemNguon,0)=0 AND DiemToiDa>DiemToiThieu LIMIT 1",
                    [pair["a"]],
                ),
            )
        event, _ = perform(db, sid, kind, p, c.now(), rng)
        p["uid"] = event["uid"]
        events.append(event)
    return events


def event_order(weights):
    """Spread each kind over the same number of rounds, starting in LMS order."""
    rounds = max(weights)
    for step in range(rounds):
        for kind, weight in zip(c.KINDS, weights):
            # A wrap starts the next occurrence. Zero weights never qualify.
            if (step * weight) % rounds < weight:
                yield kind


def run(opts, mode, dry):
    shadow = None
    sid = None
    elapsed = 0
    rng = random.Random(opts["seed"])

    @contextmanager
    def cycle():
        if shadow:
            with shadow.conn:
                yield shadow
        else:
            with transaction(True) as db:
                yield db

    try:
        if dry:
            with transaction() as source:
                shadow = source.snapshot()
        with cycle() as db:
            sid = sessions.start(db, mode, opts)
            baseline = db.counts()
        state.update(sid=sid, baseline=baseline)
        tick = time.monotonic()
        due = 0
        done = 0
        created = {}
        new_courses = []
        targets = list(dict.fromkeys(opts["courses"]))
        if mode == "BUILD":
            queue = [(k, i) for k, count in opts["counts"].items() for i in range(count)]
        elif mode in ("AUTO", "BATCH"):
            schedule = repeat_cycle(event_order(opts["weights"]))
        while done < opts["total"]:
            current = time.monotonic()
            if state["state"] == "stopping":
                break
            if state["state"] == "paused":
                wake.wait(0.2)
                wake.clear()
                tick = time.monotonic()
                continue
            elapsed += current - tick
            tick = current
            state["elapsed"] = round(elapsed, 2)
            if opts["duration"] and elapsed >= opts["duration"]:
                break
            if elapsed < due:
                wake.wait(min(0.2, due - elapsed))
                wake.clear()
                continue
            n = min(
                opts["total"] - done,
                50 if mode in ("BATCH", "BUILD") else rng.randint(opts["minimum"], opts["maximum"]),
            )
            events = []
            with cycle() as db:
                if mode == "DEMO":
                    events = scenario(db, sid, rng)
                else:
                    for i in range(n):
                        if mode == "BUILD":
                            kind, index = queue[done + i]
                            pool = new_courses or targets
                            course = None if kind == "TaoLop" or not pool else pool[index % len(pool)]
                            event = catalog.create(db, sid, kind, course, c.now(), rng, opts)
                            if kind == "TaoLop":
                                new_courses.append(event["course"])
                            events.append(event)
                            continue
                        kind = next(schedule)
                        for attempt in range(6):
                            when = c.now()
                            try:
                                event, _ = perform(db, sid, kind, {}, when, rng, opts)
                                break
                            except ValueError as exc:
                                if attempt == 5:
                                    event = sessions.log(db, sid, kind, "skip", str(exc), at=when)
                        events.append(event)
            done += len(events)
            with MUTEX:
                for e in events:
                    state[e["status"]] += 1
                    if e["kind"] in catalog.KINDS and e["status"] == "ok":
                        created[e["kind"]] = created.get(e["kind"], 0) + 1
                state["created"] = created.copy()
                state["newCourses"] = new_courses.copy()
                state["recent"] = (events[::-1] + state["recent"])[:15]
            due = elapsed + (opts["interval"] if mode == "AUTO" else 0)
        end = "stopped" if state["state"] == "stopping" else "finished"
        with cycle() as db:
            sessions.finish(db, sid, end)
            result = db.counts()
        state.update(state=end, result=result, elapsed=round(elapsed + time.monotonic() - tick, 2))
    except Exception as exc:
        logging.error("Simulation %s stopped (%s)", sid, type(exc).__name__)
        message = (
            str(exc)
            if isinstance(exc, ValueError)
            else "Lỗi kết nối hoặc giao dịch. Đã dừng ghi, hãy kiểm tra lại."
        )
        state.update(state="error", error=message, fail=state["fail"] + 1)
        if sid:
            try:
                with cycle() as db:
                    sessions.log(db, sid, mode, "fail", message)
                    sessions.finish(db, sid, "error")
            except ERRORS:
                logging.error("Session interrupted: %s", sid)
    finally:
        if shadow:
            shadow.conn.close()
