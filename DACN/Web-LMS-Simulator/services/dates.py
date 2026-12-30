from datetime import date, timedelta

START = date(2024, 7, 26)


def day_values(d):
    return (d.isoformat(), d.year, (d.month - 1) // 3 + 1, d.month, d.strftime("%Y-%m"), d.isoweekday())


def extend(db, until, sid=None):
    last = db.val("SELECT MAX(Ngay) FROM Ngay")
    day = date.fromisoformat(last) + timedelta(days=1) if last else START
    while day <= until:
        values = day_values(day)
        if sid:
            db.change(sid, "Ngay", dict(zip(db.columns("Ngay"), values)), "Mở rộng lịch")
        else:
            db.run("INSERT INTO Ngay VALUES(?,?,?,?,?,?)", values)
        day += timedelta(days=1)
