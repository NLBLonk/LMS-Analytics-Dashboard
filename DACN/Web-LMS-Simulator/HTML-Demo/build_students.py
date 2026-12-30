"""Generate the offline student view from lms_simulation, without names or login details."""
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from database import transaction
from services.roles import student_filter
from services.course_grades import is_attendance


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')


def snapshot(name):
    return json.loads(re.search(f'<script id="{name}" type="application/json">(.*?)</script>', base)[1])


base = (folder/'tong-quan.html').read_text('utf8')
overview = snapshot('snapshot')
enrol = snapshot('enrol-data')
zone = timezone(timedelta(hours=7))
end = datetime.fromisoformat(overview['last']).replace(tzinfo=zone)
until = int((end + timedelta(days=1)).timestamp())

with transaction() as db:
    if not db.maria or db.val("SELECT DATABASE()") != "lms_simulation":
        raise ValueError("Cần kết nối lms_simulation")
    members = db.run(f"""SELECT g.MaLopHocPhan,g.MaNguoiDung,g.ThoiDiemGhiDanhEpoch
        FROM GhiDanh g WHERE {student_filter()} ORDER BY g.MaLopHocPhan,g.MaNguoiDung""").fetchall()
    tasks = db.run("""SELECT MaHoatDong,MaLopHocPhan,HanNopGocEpoch
        FROM HoatDong WHERE LoaiHoatDong='assign' ORDER BY HanNopGocEpoch,MaHoatDong""").fetchall()
    sent = db.run("""SELECT b.MaHoatDong,b.MaNguoiDung,b.ThoiDiemCapNhatEpoch
        FROM NopBai b JOIN HoatDong h USING(MaHoatDong) WHERE h.LoaiHoatDong='assign'
        AND b.LaBanMoiNhat=1 AND b.LaSinhVien=1 AND b.TrangThai='submitted'
        AND b.ThoiDiemCapNhatEpoch>0 AND b.ThoiDiemCapNhatEpoch<?""",[until]).fetchall()
    quizzes = db.run("""SELECT MaHoatDong,MaLopHocPhan,TenHoatDong
        FROM HoatDong WHERE LoaiHoatDong='quiz'""").fetchall()
    attempts = db.run("""SELECT MaHoatDong,MaNguoiDung,ThoiDiemBatDauEpoch
        FROM LanLamQuiz WHERE LaXemThu=0 AND LaSinhVien=1
        AND ThoiDiemBatDauEpoch>0 AND ThoiDiemBatDauEpoch<?""",[until]).fetchall()
    totals = db.run("""SELECT m.MaLopHocPhan,d.MaNguoiDung,d.DiemQuyDoi10
        FROM Diem d JOIN MucDiem m USING(MaMucDiem)
        WHERE m.LoaiMucDiem='course' AND d.LaSinhVien=1 AND d.AnDiemNguon=0 AND d.BiLoaiTru=0
        AND d.NguonDiem<>'ChuaCham' AND m.AnDiemNguon=0 AND m.CanCapNhatNguon=0
        AND m.KieuDiem=1 AND m.DiemToiDa>m.DiemToiThieu AND d.DiemQuyDoi10 BETWEEN 0 AND 10""").fetchall()

eligible = {q:c for q,c,name in quizzes if not is_attendance(name)}
assert eligible == {q['id']:q['c'] for q in snapshot('quiz-data')}
starts = defaultdict(list)
for q,u,stamp in attempts:
    if q in eligible:
        starts[eligible[q],u].append(stamp)
grades = {(c,u):float(score) for c,u,score in totals}
latest = {(a,u):stamp for a,u,stamp in sent}
assert len(latest) == len(sent)
work = defaultdict(list)
for a,c,due in tasks:
    work[c].append((a,due))

rows = []
per_class = defaultdict(list)
for c,u,joined in members:
    need = done = late = streak = 0
    history = [0]*13
    attempts = starts[c,u]
    last = max(attempts, default=0)
    submissions = 0
    for a,due in work[c]:
        stamp = latest.get((a,u))
        if stamp:
            submissions += 1
            last = max(last,stamp)
            week = 12 - (until-1-stamp)//604800
            if week >= 0:
                history[week] += 1
        if not due or not joined <= due < until or due <= 0:
            continue
        need += 1
        if stamp:
            done += 1
            late += int(stamp > due)
            streak = 0
        else:
            streak += 1
    date = datetime.fromtimestamp(last,zone).date().isoformat() if last else ''
    row = [u,c,need,done,late,streak,grades.get((c,u)),date,history,submissions,len(attempts)]
    rows.append(row)
    per_class[c].append(row)

assert len({(r[0],r[1]) for r in rows}) == len(rows)
for c in overview['classes']:
    assert len(per_class[c['id']]) == c['sv']
for g in snapshot('grades-data')['rows']:
    scores = [r[6] for r in per_class[g['c']] if r[6] is not None]
    assert (len(scores),sum(s<5 for s in scores)) == (g['total'],g['low']), g['c']
expected = defaultdict(lambda: [0,0,0])
for t in snapshot('assignment-data'):
    e = expected[t['c']]
    e[0] += t['need']
    e[1] += t['on']+sum(t['late'])
    e[2] += sum(t['late'])
for c,group in per_class.items():
    assert [sum(r[i] for r in group) for i in (2,3,4)] == expected[c], c
print('Students, memberships, expected, sent, late',len({r[0] for r in rows}),len(rows),
      *[sum(r[i] for r in rows) for i in (2,3,4)],flush=True)

fragment = (folder/'sinh-vien.template.html').read_text('utf8').replace('%%STUDENTS%%',compact(rows))
nav = (folder/'ghi-danh.template.html').read_text('utf8').replace('%%DATA%%',compact(enrol))
head,rest = base.split('<!-- faculty:start -->')
middle,end_html = rest.split('<!-- enrollment:start -->')
html = (head.split('<!-- students:start -->')[0]+'<!-- students:start -->\n'+fragment+
        '\n<!-- students:end -->\n<!-- faculty:start -->'+middle+'<!-- enrollment:start -->\n'+nav+
        '\n<!-- enrollment:end -->'+end_html.split('<!-- enrollment:end -->')[1])
target = Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
