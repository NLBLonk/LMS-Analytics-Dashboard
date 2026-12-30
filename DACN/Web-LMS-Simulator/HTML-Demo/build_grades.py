"""Build page 05 from read-only simulation data. Export aggregate counts only."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from unicodedata import normalize, combining

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from database import transaction

base = (folder/'tong-quan.html').read_text('utf8')
def snapshot(name):
    return json.loads(re.search(f'<script id="{name}" type="application/json">(.*?)</script>',base)[1])

def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')

enrol = snapshot('enrol-data')
quiz = {q['id']:q for q in snapshot('quiz-data')}
roster = {c['id']: c for c in enrol['classes']}
overview = snapshot('snapshot')
last = overview['last']
zone = timezone(timedelta(hours=7))
until = int((datetime.fromisoformat(last).replace(tzinfo=zone)+timedelta(days=1)).timestamp())

def attendance(name):
    s = normalize('NFD',name.casefold().replace('đ','d'))
    words = re.findall('[a-z0-9]+',''.join(c for c in s if not combining(c)))
    return 'diem danh' in ' '.join(words) or 'diemdanh' in words

with transaction() as db:
    if not db.maria or db.val('SELECT DATABASE()')!='lms_simulation':
        raise ValueError('Cần kết nối lms_simulation')
    items = db.run("""SELECT m.MaMucDiem, m.MaLopHocPhan, m.TenMucDiem, m.LoaiHoatDongNguon,
        m.MaHoatDong, m.KieuDiem, m.DiemToiThieu, m.DiemToiDa, m.NguongDatNguon,
        m.AnDiemNguon, m.CanCapNhatNguon, h.TenHoatDong
        FROM MucDiem m LEFT JOIN HoatDong h ON h.MaHoatDong=m.MaHoatDong
        ORDER BY m.MaMucDiem""").fetchall()
    grades = db.run("""SELECT m.MaMucDiem,d.DiemQuyDoi10,d.DiemChinhThuc,d.NgayCapNhat
        FROM Diem d JOIN MucDiem m USING(MaMucDiem)
        JOIN GhiDanh g ON g.MaLopHocPhan=m.MaLopHocPhan AND g.MaNguoiDung=d.MaNguoiDung AND g.LaSinhVien=1
        WHERE d.LaSinhVien=1 AND d.NguonDiem<>'ChuaCham' AND d.BiLoaiTru=0
          AND d.AnDiemNguon=0 AND d.DiemQuyDoi10 BETWEEN 0 AND 10
          AND m.AnDiemNguon=0 AND m.CanCapNhatNguon=0 AND m.KieuDiem=1 AND m.DiemToiDa>m.DiemToiThieu
          AND NOT EXISTS (SELECT 1 FROM GhiDanh gv WHERE gv.MaNguoiDung=d.MaNguoiDung AND gv.LaGiangVien=1)
          AND (m.LoaiHoatDongNguon<>'quiz' OR EXISTS (
              SELECT 1 FROM LanLamQuiz q WHERE q.MaHoatDong=m.MaHoatDong
              AND q.MaNguoiDung=d.MaNguoiDung AND q.LaXemThu=0 AND q.LaSinhVien=1
              AND q.TrangThai='finished' AND q.ThoiDiemKetThucEpoch>0
              AND q.ThoiDiemKetThucEpoch<%s AND q.ThoiDiemBatDauEpoch<%s))
        """,(until,until)).fetchall()

summary = {c:dict(c=c,total=0,low=0,passed=0,tested=0,thresholds=0,good=0,n=0,
                  assign=[0]*10,quiz=[0]*10) for c in roster}
stats = {}
# Match the overview's whole period, two 30-day windows and twelve weekly windows.
metrics = overview['metrics']
for windows in metrics.values():
    for window in windows:
        window[6:8] = [0,0]
classes = {c['id']:c for c in overview['classes']}
course_items = {i:c for i,c,_,kind,*_ in items if kind=='course'}
end_date = datetime.fromisoformat(last).date()
for i,score,raw,day in grades:
    if i in course_items:
        course = classes[course_items[i]]
        age = (end_date-day).days
        if age<0:
            raise ValueError('Cần cập nhật ngày chốt của Tổng quan trước')
        buckets = [0]
        if age<60:
            buckets.append(1+age//30)
        if age<84:
            buckets.append(14-age//7)
        keys = [str(course['id'])]+[f'{year}/{term}' for year in ('*',course['y'] or 0)
                                    for term in ('*',course['term'])]
        for key in keys:
            for bucket in buckets:
                metrics[key][bucket][6] += int(score>=5)
                metrics[key][bucket][7] += 1
    s = stats.setdefault(i,[])
    s.append((float(score),float(raw)))
problems = []
for i,c,name,kind,activity,mode,lo,hi,threshold,hidden,recalc,activity_name in items:
    if kind=='attendance' or (kind=='quiz' and attendance(activity_name or name)):
        continue
    if kind=='quiz' and activity not in quiz:
        raise ValueError('Cần đồng bộ trang Quiz')
    row = summary[c]
    scores = stats.get(i,[])
    n = len(scores)
    mean = sum(score for score,_ in scores)/n if n else None
    if kind=='course':
        row['total'] += n
        row['low'] += sum(score<5 for score,_ in scores)
    else:
        row['n'] += n
        row['good'] += sum(score>=8 for score,_ in scores)
        if lo<threshold<=hi and n:
            row['thresholds'] += 1
            row['tested'] += n
            row['passed'] += sum(raw>=threshold for _,raw in scores)
        if kind in ('assign','quiz'):
            for score,_ in scores:
                row[kind][min(int(score),9)] += 1
    flags = []
    if recalc: flags.append('stale')
    if mode!=1: flags.append('nonnumeric')
    elif hi<=lo or threshold>hi or threshold<lo: flags.append('scale')
    if mean is not None and mean<4: flags.append('low')
    if n>=2 and len({v for v,_ in scores})==1:
        flags.append('same')
    if hidden: flags.append('hidden')
    if mode==1 and hi>lo and threshold<=lo: flags.append('missing')
    if flags:
        problems.append([i,c,name,kind,lo,hi,round(mean,3) if n else None,n,flags])

rows = list(summary.values())
assert sum(sum(r['quiz']) for r in rows)==sum(q['graded'] for q in quiz.values()), 'Cần làm mới dữ liệu Quiz'
assert all(0<=r['low']<=r['total'] and 0<=r['passed']<=r['tested']<=r['n'] for r in rows)
print({k:sum(r[k] for r in rows) for k in ('total','low','good','n','passed','tested','thresholds')})
print('Problems', len(problems), Counter(k for p in problems for k in p[-1]))
print('Histogram', {k:[sum(r[k][j] for r in rows) for j in range(10)] for k in ('assign','quiz')})
print('Terms', {t:sum(r['total'] for r in rows if roster[r['c']]['term']==t) for t in sorted({v['term'] for v in roster.values() if v['term']})})
assert metrics['*/*'][0][6:8] == [sum(r['total']-r['low'] for r in rows),sum(r['total'] for r in rows)]
base = re.sub('(<script id="snapshot" type="application/json">).*?(</script>)',
              lambda match:match[1]+compact(overview)+match[2],base,count=1)
fragment = (folder/'diem.template.html').read_text('utf8').replace('%%GRADES%%',compact(dict(rows=rows,issues=problems)))
nav = (folder/'ghi-danh.template.html').read_text('utf8').replace('%%DATA%%',compact(enrol))
head,rest = base.split('<!-- quiz:start -->')
middle,end = rest.split('<!-- enrollment:start -->')
html = (head.split('<!-- grades:start -->')[0]+'<!-- grades:start -->\n'+fragment+
        '\n<!-- grades:end -->\n<!-- quiz:start -->'+middle+'<!-- enrollment:start -->\n'+nav+
        '\n<!-- enrollment:end -->'+end.split('<!-- enrollment:end -->')[1])
target = Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
if target.name=='tong-quan.html':
    (folder/'.tong-quan.data.json').write_text(compact(overview),'utf8')
