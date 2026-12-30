"""Rebuild the offline enrollment tab from lms_simulation and the existing overview."""
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder.parent))
from database import transaction

overview = (folder / 'tong-quan.html').read_text('utf8')
snapshot = json.loads(re.search(r'<script id="snapshot" type="application/json">(.*?)</script>', overview)[1])
lookup = {c['id']: c for c in snapshot['classes']}
cutoff = datetime.fromisoformat(snapshot['last']).replace(tzinfo=timezone(timedelta(hours=7))) + timedelta(days=1)
with transaction() as db:
    if not db.maria or db.val('SELECT DATABASE()') != 'lms_simulation':
        raise ValueError('Cần kết nối lms_simulation')
    rows = db.run("""SELECT MaLopHocPhan,MaNguoiDung,LaSinhVien,LaGiangVien,NgayGhiDanh,
        CoGhiDanhHoatDong,ThoiDiemKetThucEpoch,SoPhuongThucGhiDanh,ThoiDiemBatDauEpoch
        FROM GhiDanh ORDER BY MaLopHocPhan,NgayGhiDanh""").fetchall()
    meta = db.run("SELECT MaLopHocPhan,MaDanhMuc,TenVietTat FROM LopHocPhan").fetchall()

teachers = {r[1] for r in rows if r[3]}
aliases = {u:f'GV {j:02}' for j,u in enumerate(sorted(teachers),1)}
staff = defaultdict(set)
learners = defaultdict(list)
for row in rows:
    c,u,sv,gv = row[:4]
    if gv:
        staff[c].add(aliases[u])
    if sv and u not in teachers:
        learners[c].append(row)

def term_key(c, first):
    hk = lookup[c]['term']
    year = first.year - int(hk != 1 and first.month <= 6)
    return f'{year}-{hk}'

# Infer a term for empty classes only when their category has a clear majority.
categories = defaultdict(Counter)
for c,cat,_ in meta:
    if learners[c]:
        categories[cat][term_key(c,learners[c][0][4])] += 1

def filters(name, short):
    clean = unicodedata.normalize('NFC',name)
    keys = re.findall(r'K(?:H[ÓO]A)?\s*(\d{2})(?!\d)',(clean+' '+short).upper())
    title = re.split(r'\s+[-–]\s+|[\s_\-]+(?:[A-Z]{0,4}K(?:H[ÓO]A)?\s*\d{2}|20\d\d\b)',clean,flags=re.I)[0]
    title = ' '.join(title.strip(' -_.').split()) or clean
    if re.fullmatch(r'UDCNTT|UngDungCNTT',title,re.I):
        title = 'Ứng dụng công nghệ thông tin'
    return sorted(set('K'+k for k in keys)) or ['Chưa rõ'], title

result = []
patterns = defaultdict(list)
seen = set()
for c,cat,short in sorted(meta):
    base = lookup[c]
    entries = learners[c]
    assert len(entries) == base['sv'] and len(staff[c]) == base['gv'], ('Làm mới Tổng quan trước',c)
    first = entries[0][4] if entries else None
    term = term_key(c,first) if first else None
    if not term and categories[cat]:
        key,n = categories[cat].most_common(1)[0]
        if n*2 > sum(categories[cat].values()):
            term = key
    cohorts,subject = filters(base['name'],short or '')
    groups = [Counter(), Counter()]
    daily = Counter()
    for _,u,_,_,d,enabled,end,methods,start in entries:
        assert (c,u) not in seen and d < cutoff.date() and start < cutoff.timestamp()
        seen.add((c,u))
        late = (d-first).days >= 14
        patterns[u].append(-c if late else c)
        daily[d.isoformat()] += 1
        group = groups[late]
        group['n'] += 1
        if end and end < cutoff.timestamp():
            group['expired'] += 1
        elif not enabled:
            group['disabled'] += 1
        group['multi'] += int(methods >= 2)
    result.append(dict(id=c,term=term,cohorts=cohorts,subject=subject,staff=sorted(staff[c]),
                       first=first.isoformat() if first else None,groups=groups,days=daily))
# Aggregate identical class selections. No account IDs or individual grades in the HTML.
counts = Counter(tuple(x) for x in patterns.values())
payload = json.dumps(dict(classes=result,patterns=list(counts.items())),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
fragment = (folder/'ghi-danh.template.html').read_text('utf8').replace('%%DATA%%',payload)
start, stop = '<!-- enrollment:start -->', '<!-- enrollment:end -->'
block = start+'\n'+fragment+'\n'+stop
if start in overview:
    html = overview.split(start)[0]+block+overview.split(stop)[1]
else:
    html = overview.replace('</body>',block+'\n</body>')
target = Path(sys.argv[1]) if len(sys.argv)>1 else folder/'tong-quan.html'
target.write_text(html,'utf8')
print('SV, rows, GV, groups',len(patterns),len(seen),len(teachers),len(counts))
for t in sorted(set(x['term'] for x in result if x['term'])):
    group = [x for x in result if x['term']==t and x['first']]
    print(t, len(group),sum(sum(x['days'].values()) for x in group),min(x['first'] for x in group),max(max(x['days']) for x in group),sum(not x['staff'] for x in group))
