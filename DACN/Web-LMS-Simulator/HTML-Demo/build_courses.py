"""Add the course view to the existing offline LMS dashboard."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from database import transaction
from services.roles import student_filter

base = (folder/'tong-quan.html').read_text('utf8')


def snapshot(key):
    return json.loads(re.search(f'<script id="{key}" type="application/json">(.*?)</script>', base)[1])


def fragment(name, token, obj):
    content = (folder/f'{name}.template.html').read_text('utf8')
    payload = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    return content.replace(token, payload)


overview = snapshot('snapshot')
students = snapshot('students-data')
by_class = {c['id']: c for c in overview['classes']}
end = datetime.fromisoformat(overview['last']).replace(tzinfo=timezone(timedelta(hours=7)))
until = int((end + timedelta(days=1)).timestamp())
with transaction() as db:
    if not db.maria or db.val('SELECT DATABASE()') != 'lms_simulation':
        raise ValueError('Cần kết nối lms_simulation')
    submitted = db.run(f"""SELECT h.MaLopHocPhan,COUNT(*),
        SUM(CASE WHEN m.KieuDiem=1 AND (d.MaMucDiem IS NULL OR d.NguonDiem='ChuaCham'
            OR (d.BiLoaiTru=0 AND (d.DiemQuyDoi10 IS NULL OR d.ThoiDiemCapNhatEpoch>=?)))
            THEN 1 ELSE 0 END)
        FROM NopBai b JOIN HoatDong h ON b.MaHoatDong=h.MaHoatDong
        JOIN GhiDanh g ON g.MaNguoiDung=b.MaNguoiDung AND g.MaLopHocPhan=h.MaLopHocPhan
        LEFT JOIN MucDiem m ON m.MaHoatDong=h.MaHoatDong AND m.LoaiHoatDongNguon='assign'
            AND m.LoaiMucDiem='mod'
        LEFT JOIN Diem d ON d.MaMucDiem=m.MaMucDiem AND d.MaNguoiDung=b.MaNguoiDung
        WHERE b.LaBanMoiNhat=1 AND b.LaSinhVien=1 AND b.TrangThai='submitted'
        AND b.ThoiDiemCapNhatEpoch>0 AND b.ThoiDiemCapNhatEpoch<? AND h.LoaiHoatDong='assign'
        AND {student_filter()} GROUP BY h.MaLopHocPhan""", [until,until]).fetchall()

counts = {c:n for c,n,_ in submitted}
pending = {c:int(n) for c,_,n in submitted if n}
sent = dict.fromkeys(by_class,0)
for row in students:
    sent[row[1]] += row[9]
for c,record in by_class.items():
    assert counts.get(c,0) == sent[c] == record['sent'] == sum(v[0] for v in record['weekly'].values()), c

courses = fragment('lop-hoc-phan','%%PENDING%%',pending)
student_page = fragment('sinh-vien','%%STUDENTS%%',students)
nav = fragment('ghi-danh','%%DATA%%',snapshot('enrol-data'))
head,rest = base.split('<!-- students:start -->')
middle,tail = rest.split('<!-- enrollment:start -->')
html = (head.split('<!-- courses:start -->')[0]+'<!-- courses:start -->\n'+courses+
        '\n<!-- courses:end -->\n<!-- students:start -->\n'+student_page+
        '\n<!-- students:end -->'+middle.split('<!-- students:end -->')[1]+
        '<!-- enrollment:start -->\n'+nav+'\n<!-- enrollment:end -->'+tail.split('<!-- enrollment:end -->')[1])
target = Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
print('Classes, submitted, pending assignments:',len(by_class),sum(sent.values()),sum(pending.values()))
