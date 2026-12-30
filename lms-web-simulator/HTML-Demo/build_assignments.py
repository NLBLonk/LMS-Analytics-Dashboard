"""Export assignment aggregates into a standalone LMS demo. No personal identifiers."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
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
    tasks = db.run("""SELECT MaHoatDong,MaLopHocPhan,TenHoatDong,HanNopGocEpoch,NopTheoNhom
        FROM HoatDong WHERE LoaiHoatDong='assign' ORDER BY MaHoatDong""").fetchall()
    members = db.run("""SELECT g.MaLopHocPhan,g.MaNguoiDung,g.ThoiDiemGhiDanhEpoch
        FROM GhiDanh g WHERE g.LaSinhVien=1 AND NOT EXISTS
        (SELECT 1 FROM GhiDanh t WHERE t.MaNguoiDung=g.MaNguoiDung AND t.LaGiangVien=1)""").fetchall()
    submissions = db.run("""SELECT b.MaHoatDong,b.MaNguoiDung,b.TrangThai,b.ThoiDiemCapNhatEpoch
        FROM NopBai b JOIN HoatDong h USING(MaHoatDong) WHERE h.LoaiHoatDong='assign'
        AND b.LaBanMoiNhat=1 AND b.LaSinhVien=1 AND b.ThoiDiemCapNhatEpoch<%s""",(until,)).fetchall()

rosters=defaultdict(dict)
for c,u,stamp in members:
    rosters[c][u]=stamp
counts=Counter(c for _,c,*_ in tasks)
for c in overview['classes']:
    assert len(rosters[c['id']])==c['sv'] and counts[c['id']]==c['a'].get('assign',0), 'Cần cập nhật Tổng quan và Ghi danh'
latest={}
for task,u,status,stamp in submissions:
    assert (task,u) not in latest, 'Nhiều bản nộp mới nhất'
    latest[task,u]=(status,stamp)

out=[]
for task,c,name,due,team in tasks:
    need=ontime=opened=0
    late=[0]*4
    any_sent=False
    if due and 0<due<until:
        for u,joined in rosters[c].items():
            status,stamp=latest.get((task,u),(None,0))
            any_sent |= status=='submitted'
            if joined>due:
                continue
            need+=1
            if status in ('new','draft'):
                opened+=1
            elif status=='submitted':
                delay=stamp-due
                if delay<=0:
                    ontime+=1
                else:
                    bucket=0 if delay<3600 else 1 if delay<86400 else 2 if delay<=259200 else 3
                    late[bucket]+=1
    assert ontime+sum(late)+opened<=need
    out.append(dict(id=task,c=c,name=name,due=due,team=team,need=need,on=ontime,
                    late=late,opened=opened,none=bool(need and not any_sent)))
print('tasks, classes, eligible tasks, zero submissions',len(out),len(counts),
      sum(t['need']>0 for t in out),sum(t['none'] for t in out))
print('expected, on time, late, open',sum(t['need'] for t in out),sum(t['on'] for t in out),
      [sum(t['late'][i] for t in out) for i in range(4)],sum(t['opened'] for t in out))

def compact(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
begin='<!-- enrollment:start -->'
end='<!-- enrollment:end -->'
old=base.split(begin)[0].split('<!-- assignments:start -->')[0]
gd=(folder/'ghi-danh.template.html').read_text('utf8').replace('%%DATA%%',compact(enrol))
bt=(folder/'bai-tap.template.html').read_text('utf8').replace('%%TASKS%%',compact(out))
html=old+'<!-- assignments:start -->\n'+bt+'\n<!-- assignments:end -->\n'+begin+'\n'+gd+'\n'+end+base.split(end)[1]
target=Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
