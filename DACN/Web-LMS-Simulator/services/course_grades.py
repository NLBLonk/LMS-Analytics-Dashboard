"""Student course totals for the simulation. Never change component scores."""
from collections import defaultdict
from functools import lru_cache
from statistics import mean
import re
import unicodedata

from services.roles import student_filter


@lru_cache(maxsize=512)
def is_attendance(name):
    text = unicodedata.normalize("NFD", (name or "").casefold().replace("đ", "d"))
    words = re.findall("[a-z0-9]+", "".join(ch for ch in text if not unicodedata.combining(ch)))
    return "diem danh" in " ".join(words) or "diemdanh" in words


def totals(db, course=None, uid=None):
    """Use the same calculation for the initial rebuild and an individual grade event."""
    source = "NguonDiem" in db.columns("Diem")
    part = " AND m.MaLopHocPhan=? AND d.MaNguoiDung=?" if course is not None else ""
    args = [course, uid] if part else []
    scores = defaultdict(list)
    latest = {}
    query = f"""SELECT m.MaLopHocPhan,d.MaNguoiDung,m.LoaiHoatDongNguon,h.TenHoatDong,
               d.DiemQuyDoi10,d.ThoiDiemCapNhatEpoch,d.NgayCapNhat
        FROM MucDiem m JOIN Diem d USING(MaMucDiem)
        JOIN HoatDong h ON h.MaHoatDong=m.MaHoatDong
        JOIN GhiDanh g ON g.MaNguoiDung=d.MaNguoiDung AND g.MaLopHocPhan=m.MaLopHocPhan
        WHERE {student_filter()} AND d.LaSinhVien=1 AND d.BiLoaiTru=0 AND d.AnDiemNguon=0
          AND m.AnDiemNguon=0 AND m.CanCapNhatNguon=0 AND m.KieuDiem=1
          AND m.DiemToiDa>m.DiemToiThieu AND d.DiemQuyDoi10 BETWEEN 0 AND 10
          AND m.LoaiMucDiem<>'course' AND m.LoaiHoatDongNguon<>'attendance'
          {"AND d.NguonDiem<>'ChuaCham'" if source else ""}
          {part}
          AND (m.LoaiHoatDongNguon<>'quiz' OR EXISTS (
             SELECT 1 FROM LanLamQuiz q WHERE q.MaHoatDong=m.MaHoatDong
             AND q.MaNguoiDung=d.MaNguoiDung AND q.LaSinhVien=1 AND q.LaXemThu=0
             AND q.TrangThai='finished' AND q.ThoiDiemKetThucEpoch>0))"""
    for c, u, kind, name, grade, epoch, day in db.run(query, args).fetchall():
        if kind == "quiz" and is_attendance(name):
            continue
        scores[c, u].append(grade)
        if (c, u) not in latest or epoch > latest[c, u][0]:
            latest[c, u] = (epoch, day)

    items = db.run("""SELECT MaLopHocPhan, MaMucDiem, DiemToiThieu, DiemToiDa FROM MucDiem
        WHERE LoaiMucDiem='course' AND KieuDiem=1 AND DiemToiDa>DiemToiThieu AND AnDiemNguon=0"""
        + (" AND MaLopHocPhan=?" if part else ""), args[:1]).fetchall()
    targets = {c: (item, lo, hi) for c, item, lo, hi in items}
    if len(targets) != len(items) or any(c not in targets for c, _ in scores):
        raise ValueError("Thiếu hoặc trùng mục điểm tổng của lớp.")
    old = {}
    for r in db.rows(f"""SELECT d.*,m.MaLopHocPhan FROM Diem d JOIN MucDiem m USING(MaMucDiem)
        JOIN GhiDanh g ON g.MaNguoiDung=d.MaNguoiDung AND g.MaLopHocPhan=m.MaLopHocPhan
        WHERE {student_filter()} AND d.LaSinhVien=1 AND m.LoaiMucDiem='course' {part}""", args):
        old[r.pop("MaLopHocPhan"), r["MaNguoiDung"]] = r

    for c, u in sorted(old.keys() | scores.keys()):
        if c not in targets:
            continue
        prior = old.get((c, u))
        if prior and (prior["AnDiemNguon"] or
                      (prior["BiLoaiTru"] and prior.get("NguonDiem") != "ChuaCham")):
            continue
        item, lo, hi = targets[c]
        values = scores.get((c, u))
        ten = round(mean(values), 6) if values else 0
        ts, day = latest.get((c, u), (0, None))
        if prior and (prior["ThoiDiemCapNhatEpoch"] or 0) >= ts:
            ts, day = prior["ThoiDiemCapNhatEpoch"], prior["NgayCapNhat"]
        fields = dict(MaMucDiem=item, MaNguoiDung=u, LaSinhVien=1,
                      DiemChinhThuc=round(lo + (hi-lo)*ten/10, 6), DiemQuyDoi10=ten,
                      BiLoaiTru=int(not values), AnDiemNguon=0,
                      ThoiDiemCapNhatEpoch=ts, NgayCapNhat=str(day))
        if source:
            fields["NguonDiem"] = ("MoPhong" if part or (prior and prior["NguonDiem"]=="MoPhong")
                                   else "GiaLap") if values else "ChuaCham"
        if not prior or any(prior[k] != v for k, v in fields.items()):
            yield (prior["MaBanGhiDiem"] if prior else None), fields


def refresh_student(db, sid, course, uid):
    for key, fields in totals(db, course, uid):
        db.change(sid, "Diem", fields, method="Tính lại điểm tổng", key=key)


def rebuild(db):
    if db.maria and db.val("SELECT DATABASE()") != "lms_simulation":
        raise ValueError("Chỉ cập nhật lms_simulation.")
    thresholds = db.run("""UPDATE MucDiem SET NguongDatNguon=(DiemToiThieu+DiemToiDa)/2
        WHERE KieuDiem=1 AND DiemToiDa>DiemToiThieu
        AND (NguongDatNguon IS NULL OR NguongDatNguon<=DiemToiThieu)""").rowcount
    updated = added = 0
    next_id = db.val("SELECT COALESCE(MAX(MaBanGhiDiem),0)+1 FROM Diem")
    for key, fields in totals(db):
        if key is None:
            db.insert("Diem", dict(MaBanGhiDiem=next_id, **fields))
            next_id += 1
            added += 1
        else:
            db.update("Diem", key, fields)
            updated += 1
    db.run("""UPDATE MucDiem SET CanCapNhatNguon=0
        WHERE LoaiMucDiem='course' AND KieuDiem=1 AND DiemToiDa>DiemToiThieu
        AND AnDiemNguon=0 AND CanCapNhatNguon<>0""")
    return dict(thresholds=thresholds, updated=updated, added=added)
