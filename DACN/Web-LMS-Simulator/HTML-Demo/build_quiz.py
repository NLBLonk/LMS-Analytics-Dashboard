"""Export per-quiz metrics from the simulation without publishing student records."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from bisect import bisect_right
import unicodedata
import json
from pathlib import Path
import re
from statistics import mean, median
import sys

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from database import transaction

base = (folder/'tong-quan.html').read_text('utf8')
def snapshot(name):
    return json.loads(re.search(f'<script id="{name}" type="application/json">(.*?)</script>',base)[1])

overview = snapshot('snapshot')
enrol = snapshot('enrol-data')
zone = timezone(timedelta(hours=7))
until = int((datetime.fromisoformat(overview['last']).replace(tzinfo=zone)+timedelta(days=1)).timestamp())
with transaction() as db:
    if not db.maria or db.val('SELECT DATABASE()') != 'lms_simulation':
        raise ValueError('Cần kết nối lms_simulation')
    quizzes = db.run("""SELECT MaHoatDong,MaLopHocPhan,TenHoatDong,SoCauHoi,NguonSoCauHoi
        FROM HoatDong WHERE LoaiHoatDong='quiz' ORDER BY MaHoatDong""").fetchall()
    runs = db.run("""SELECT q.MaLanLam,q.MaHoatDong,q.MaNguoiDung,q.SoLanLam,q.TrangThai,
            q.ThoiDiemBatDauEpoch,q.ThoiDiemKetThucEpoch,d.DiemQuyDoi10,q.SoCauHoi
        FROM LanLamQuiz q JOIN HoatDong h USING(MaHoatDong)
        JOIN GhiDanh g ON g.MaLopHocPhan=h.MaLopHocPhan AND g.MaNguoiDung=q.MaNguoiDung AND g.LaSinhVien=1
        LEFT JOIN MucDiem m ON m.MaHoatDong=h.MaHoatDong AND m.LoaiMucDiem='mod'
            AND m.AnDiemNguon=0 AND m.CanCapNhatNguon=0
        LEFT JOIN Diem d ON m.MaMucDiem=d.MaMucDiem AND d.MaNguoiDung=q.MaNguoiDung
            AND d.NguonDiem<>'ChuaCham' AND d.LaSinhVien=1 AND d.AnDiemNguon=0
            AND d.BiLoaiTru=0 AND d.DiemQuyDoi10 BETWEEN 0 AND 10
        WHERE h.LoaiHoatDong='quiz' AND q.LaXemThu=0 AND q.LaSinhVien=1
            AND q.ThoiDiemBatDauEpoch<%s AND NOT EXISTS
            (SELECT 1 FROM GhiDanh gv WHERE gv.MaNguoiDung=q.MaNguoiDung AND gv.LaGiangVien=1)""",(until,)).fetchall()
assert len({a[0] for a in runs})==len(runs), 'Trùng lượt làm'
counts=Counter(c for _,c,*_ in quizzes)
attempts=defaultdict(list)
sizes=defaultdict(list)
calendar=defaultdict(lambda: defaultdict(lambda: [0,0,0,0]))
last_finish={}
def is_attendance(name):
    normalized=unicodedata.normalize('NFD',name.casefold().replace('đ','d'))
    words=re.findall('[a-z0-9]+',''.join(c for c in normalized if not unicodedata.combining(c)))
    return 'diem danh' in ' '.join(words) or 'diemdanh' in words

# Validate the source against the overview before excluding attendance from this tab.
excluded={q for q,_,name,*_ in quizzes if is_attendance(name)}
for attempt,q,user,seq,status,start,end,score,size in runs:
    if q in excluded:
        continue
    if not size or size < 1:
        raise ValueError(f'Lượt {attempt} thiếu số câu hợp lệ')
    sizes[q].append(size)
    done=status=='finished' and 0<end<until
    month=datetime.fromtimestamp(start,zone).strftime('%Y-%m')
    calendar[q][month][0]+=1
    calendar[q][month][1]+=int(not done)
    if done and end>last_finish.get((q,user),(0,None))[0]:
        last_finish[q,user]=(end,month)
    duration=end-start if done and 0<start<end else None
    attempts[q].append((user,seq,done,duration,score,size))
print('Matched question counts',sum(map(len,sizes.values())), '/',sum(map(len,attempts.values())))

def middle(values):
    return median(values) if values else None

out=[]
quiz_to_class={q:c for q,c,*_ in quizzes}
class_runs=Counter(quiz_to_class[r[1]] for r in runs)
participants=defaultdict(dict)

for q,c,name,configured,source in quizzes:
    if q in excluded:
        continue
    rows=attempts[q]
    done=[row for row in rows if row[2]]
    scores={u:float(score) for u,_,_,_,score,_ in done if score is not None}
    bins=[0]*8
    for user,score in scores.items():
        bins[bisect_right([2,4,5,6,7,8,9],score)]+=1
        bucket=calendar[q][last_finish[q,user][1]]
        bucket[2]+=score
        bucket[3]+=1
    for bucket in calendar[q].values():
        bucket[2]=round(bucket[2],6)
    tries=Counter(row[0] for row in rows)
    histogram=[0]*5
    for count in tries.values():
        histogram[bisect_right([2,3,4,6],count)]+=1
    typical=middle([sec for _,_,_,sec,_,_ in done if sec])
    pace=middle([sec/size for _,_,_,sec,_,size in done if sec and size])
    first={u:sec for u,seq,_,sec,_,_ in done if seq==1 and sec}
    first_mid=middle(list(first.values()))
    first_paces={u:sec/size for u,seq,_,sec,_,size in done if seq==1 and sec and size}
    first_pace=middle(list(first_paces.values()))
    # Only one finished attempt allows a gradebook score to be linked to attempt 1.
    finished=Counter(row[0] for row in done)
    for user in tries:
        participants[q][user]=int(bool(finished[user]))
    matched=[(rate,scores[u]) for u,rate in first_paces.items() if finished[u]==1 and u in scores]
    fast=sum(3*rate<first_pace and score>=8 for rate,score in matched)
    lengths=sorted(set(sizes[q])) or [configured]
    out.append(dict(id=q,c=c,name=name,n=len(rows),pending=len(rows)-len(done),mid=typical,
                    bins=bins,tries=histogram,months=calendar[q],people=len(tries),completed=len(finished),
                    lengths=lengths,source=source,matched=len(sizes[q]),pace=pace,firstPace=first_pace,
                    avg=mean(scores.values()) if scores else None,graded=len(scores),
                    firstMid=first_mid,first=len(first),sample=len(matched),fast=fast))
for c in overview['classes']:
    assert counts[c['id']]==c['a'].get('quiz',0) and class_runs[c['id']]==c['attempts'], 'Cần đồng bộ Tổng quan trước'
# Store only counts by class and available length filter, never identities.
coverage={}
for c in {item['c'] for item in out}:
    rollups=defaultdict(dict)
    for item in out:
        if item['c']!=c:
            continue
        for key in ['*',*(map(str,item['lengths']) if item['lengths'] else ['unknown'])]:
            group=rollups[key]
            for u,done in participants[item['id']].items():
                group[u]=max(group.get(u,0),done)
    coverage[c]={k:[len(v),sum(v.values())] for k,v in rollups.items()}
    assert coverage[c]['*'][0]<=next(row['sv'] for row in overview['classes'] if row['id']==c)
assert sum(sum(t['bins']) for t in out)==sum(t['graded'] for t in out)
assert all(sum(t['tries'])==t['people'] and sum(v[0] for v in t['months'].values())==t['n']
           and sum(v[3] for v in t['months'].values())==t['graded'] for t in out)
print('Excluded attendance quizzes',len(excluded))
print('Quiz, attempts, with questions')
print(len(out),sum(t['n'] for t in out),sum(bool(t['lengths']) for t in out))
def compact(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
gd=(folder/'ghi-danh.template.html').read_text('utf8').replace('%%DATA%%',compact(enrol))
quiz=(folder/'quiz.template.html').read_text('utf8').replace('%%QUIZZES%%',compact(out)).replace('%%COVERAGE%%',compact(coverage))
head,tail=base.split('<!-- assignments:start -->')
html=(head.split('<!-- quiz:start -->')[0]+'<!-- quiz:start -->\n'+quiz+'\n<!-- quiz:end -->\n'+
      '<!-- assignments:start -->'+tail.split('<!-- enrollment:start -->')[0]+
      '<!-- enrollment:start -->\n'+gd+'\n<!-- enrollment:end -->'+tail.split('<!-- enrollment:end -->')[1])
target=Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
