"""Export teaching assignments and grading summaries. No student identifiers in HTML."""
import json
import re
import sys
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime, timezone, timedelta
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
classes = {c['id']: c for c in enrol['classes']}
zone = timezone(timedelta(hours=7))
end = datetime.fromisoformat(overview['last']).replace(tzinfo=zone)
until = int((end + timedelta(days=1)).timestamp())

with transaction() as db:
    if not db.maria or db.val("SELECT DATABASE()") != "lms_simulation":
        raise ValueError("Cần kết nối lms_simulation")
    staff = db.run("""SELECT g.MaNguoiDung,u.TenDangNhap,g.MaLopHocPhan
        FROM GhiDanh g JOIN NguoiDung u USING(MaNguoiDung)
        WHERE g.LaGiangVien=1 ORDER BY g.MaNguoiDung,g.MaLopHocPhan""").fetchall()
    members = db.run(f"""SELECT g.MaLopHocPhan,g.MaNguoiDung FROM GhiDanh g
        WHERE {student_filter()}""").fetchall()
    quizzes = db.run("""SELECT MaHoatDong,MaLopHocPhan,TenHoatDong
        FROM HoatDong WHERE LoaiHoatDong='quiz'""").fetchall()
    # A gradebook entry belongs to a student and a quiz, not to each retry.
    finished = db.run(f"""SELECT h.MaLopHocPhan,q.MaHoatDong,q.MaNguoiDung,MAX(q.ThoiDiemKetThucEpoch),
        m.KieuDiem,d.NguonDiem,d.ThoiDiemCapNhatEpoch,d.BiLoaiTru,m.CanCapNhatNguon,d.DiemQuyDoi10
        FROM LanLamQuiz q JOIN HoatDong h ON h.MaHoatDong=q.MaHoatDong
        JOIN GhiDanh g ON g.MaNguoiDung=q.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan
        LEFT JOIN MucDiem m ON m.MaHoatDong=h.MaHoatDong AND m.LoaiHoatDongNguon='quiz' AND m.LoaiMucDiem='mod'
        LEFT JOIN Diem d ON d.MaMucDiem=m.MaMucDiem AND d.MaNguoiDung=q.MaNguoiDung
        WHERE q.TrangThai='finished' AND q.LaXemThu=0 AND q.LaSinhVien=1 AND h.LoaiHoatDong='quiz'
        AND q.ThoiDiemKetThucEpoch>0 AND q.ThoiDiemKetThucEpoch<? AND {student_filter()}
        GROUP BY h.MaLopHocPhan,q.MaHoatDong,q.MaNguoiDung,m.KieuDiem,d.NguonDiem,d.ThoiDiemCapNhatEpoch,d.BiLoaiTru,m.CanCapNhatNguon,d.DiemQuyDoi10""",
        [until]).fetchall()
    counts = db.run("""SELECT MaLopHocPhan,COUNT(*),SUM(LoaiHoatDong='assign'),SUM(LoaiHoatDong='quiz')
        FROM HoatDong WHERE LoaiHoatDong NOT IN ('manual','course') GROUP BY MaLopHocPhan""").fetchall()

teachers = {}
taught = defaultdict(set)
rosters = defaultdict(set)
for c, u in members:
    rosters[c].add(u)
for uid, login, c in staff:
    if uid not in teachers:
        teachers[uid] = dict(id=uid, login=login.split('@')[0], alias=f'GV {len(teachers)+1:02}')
    taught[uid].add(c)
for uid, t in teachers.items():
    students = defaultdict(set)
    for c in taught[uid]:
        students['*'].update(rosters[c])
        students[classes[c]['term']].update(rosters[c])
        assert t['alias'] in classes[c]['staff']
    t['sizes'] = {k:len(v) for k,v in students.items()}
assert sum(len(c['staff']) for c in classes.values()) == len(staff)
activity = {c:(n,int(a),int(q)) for c,n,a,q in counts}
for cls in overview['classes']:
    a = cls['a']
    assert len(rosters[cls['id']]) == cls['sv']
    assert activity.get(cls['id'],(0,0,0)) == (sum(a.values()),a.get('assign',0),a.get('quiz',0)), 'Cần cập nhật Tổng quan'

totals = {c:dict(wait=[0]*4, speed=[0]*6, quiz=0, completed=0, synthetic=0, minute=0)
          for c in classes}
eligible = {q:c for q,c,name in quizzes if not is_attendance(name)}
assert eligible == {q['id']:q['c'] for q in snapshot('quiz-data')}, 'Cần cập nhật trang Quiz'
for c in eligible.values():
    totals[c]['quiz'] += 1

assert len({(q,u) for c,q,u,*_ in finished}) == len(finished), 'Trùng mục điểm Quiz'
for c,q,u,submitted,mode,src,stamp,excluded,stale,score in finished:
    if q not in eligible or mode != 1 or (excluded and src != 'ChuaCham'):
        continue
    row = totals[c]
    row['completed'] += 1
    if src in (None,'ChuaCham') or score is None or (stamp and stamp >= until):
        days = (end.date()-datetime.fromtimestamp(submitted,zone).date()).days
        row['wait'][bisect_left([3,7,14],days)] += 1
    elif src == 'GiaLap':
        row['synthetic'] += 1
    elif src in ('LMS','MoPhong') and stamp and stamp>=submitted and not stale:
        elapsed = stamp-submitted
        row['speed'][bisect_left([86400*i for i in (1,3,7,14,30)],elapsed)] += 1
        row['minute'] += int(elapsed<=60)

payload = dict(teachers=list(teachers.values()), classes=totals)
fragment = (folder/'giang-vien.template.html').read_text('utf8').replace('%%FACULTY%%',compact(payload))
nav = (folder/'ghi-danh.template.html').read_text('utf8').replace('%%DATA%%',compact(enrol))
head,rest = base.split('<!-- grades:start -->')
middle,end_html = rest.split('<!-- enrollment:start -->')
html = (head.split('<!-- faculty:start -->')[0]+'<!-- faculty:start -->\n'+fragment+
        '\n<!-- faculty:end -->\n<!-- grades:start -->'+middle+'<!-- enrollment:start -->\n'+nav+
        '\n<!-- enrollment:end -->'+end_html.split('<!-- enrollment:end -->')[1])
target = Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
assigned = [totals[c] for c in classes if classes[c]['staff']]
print('Teachers, classes, assignments',len(teachers),len(assigned),len(staff))
for key in ('wait','speed'):
    print(key,list(map(sum,zip(*(r[key] for r in assigned)))))
print('Eligible quizzes',len(eligible))
print({k:sum(r[k] for r in assigned) for k in ('quiz','completed','synthetic','minute')})
