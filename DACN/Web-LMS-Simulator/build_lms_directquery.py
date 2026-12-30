from setup_directquery import *
import shutil
def write(f,s):
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(json.dumps(s,ensure_ascii=False,indent=2),'utf8')
for f in origin.rglob('*'):
    if not f.is_file() or '.pbi' in f.parts or f.suffix in ('.py','.bim','.bak'):continue
    target=dest/f.relative_to(origin)
    if f.suffix=='.pbip':target=dest/'LMS-DirectQuery.pbip'
    target.parent.mkdir(exist_ok=True,parents=True)
    if f.name=='page.json':
        j=json.loads(f.read_bytes())
        j['objects']['pageRefresh']=[{'properties':{k:{'expr':{'Literal':{'Value':v}}} for k,v in [('show','true'),('refreshType',"'APR'"),('duration',"'PT2M'" if j['displayName'] in ('Bài tập','Quiz') else "'PT30S'")]}}]
        write(target,j)
    else:shutil.copyfile(f,target)
for t in tables:
    pt=t['partitions'][0]
    pt['mode']='directQuery'
    pt['source']['expression']=['let','    Nguon = MariaDB.Contents("127.0.0.1:3306;lms_simulation"),',f'    DuLieu = Nguon{{[Name="{name(t)}"]}}[Data]','in','    DuLieu']
    # Present whole-number fields to the connector as numbers for group
    # operations. The semantic model retains the original int64 metadata.
    whole=[c['sourceColumn'] for c in t['columns'] if c['dataType']=='int64' and c['sourceColumn']!='MaHD' and t['name'] not in ('Bai','ChamTre')]
    if whole:
        casts=','.join('{"'+k+'",Double.Type}' for k in whole)
        pt['source']['expression'][-1]='    Table.TransformColumnTypes(DuLieu, {'+casts+'})'
# Every foreign key in the reporting views has a parent row.
for rel in model['model']['relationships']:
    rel['relyOnReferentialIntegrity']=rel['fromTable'] not in ('Bai','ChamTre','HoatDong')
revised={"13 tuần":"VAR d0=MAX('ThongTin'[Chot]) VAR svx=MAX('Hoc'[SV]) VAR lopx=MAX('Hoc'[ID]) VAR recent=CALCULATETABLE(SUMMARIZE('SuKien','SuKien'[ID],'SuKien'[SV],'SuKien'[Ngay],\"@n\",COUNT('SuKien'[SV])),REMOVEFILTERS('Lop'),'SuKien'[Loai]=\"Bài nộp\",'SuKien'[Ngay]>d0-91) VAR mine=FILTER(recent,'SuKien'[SV]=svx && 'SuKien'[ID]=lopx) RETURN IF([Hiện SV]=1,IF(ISEMPTY(mine),REPT(\"· \",13),CONCATENATEX(GENERATESERIES(0,12),VAR wk=[Value] VAR a=SUMX(FILTER(mine,INT((d0-'SuKien'[Ngay])/7)=wk),[@n]) RETURN IF(a>0,UNICHAR(9600+MIN(8,a)),\"·\"),\" \",[Value],DESC)))","So năm trước":"VAR hk=SELECTEDVALUE('Lop'[MaKy]) VAR cu=IF(LEN(hk)=6,FORMAT(VALUE(LEFT(hk,4))-1,\"0\") & RIGHT(hk,2)) VAR ds=CALCULATETABLE(SUMMARIZE('Hoc','Lop'[MaKy],\"@n\",COUNT('Hoc'[SV])),REMOVEFILTERS('Lop'[Ky])) VAR v=MAXX(FILTER(ds,'Lop'[MaKy]=cu),[@n]) RETURN IF(NOT ISBLANK(cu) && v>0,FORMAT([Ghi danh]-v,\"+#,0;-#,0;0\") & \" so với cùng kỳ năm trước\",\"Chọn một kỳ để so theo năm\")",
    "Đạt 80": "SUMX(SUMMARIZE('Hoc','Hoc'[Phai],'Hoc'[Da],'Hoc'[Tre],\"@n\",COUNTROWS('Hoc')),IF('Hoc'[Phai]>0 && ('Hoc'[Da]-'Hoc'[Tre])*5>='Hoc'[Phai]*4,[@n],0))+0",
    "Đều đặn": "VAR sv=SUMMARIZE('Hoc','Hoc'[SV],\"@p\",SUM('Hoc'[Phai]),\"@d\",SUM('Hoc'[Da]),\"@t\",SUM('Hoc'[Tre])) RETURN COUNTROWS(FILTER(sv,[@p]>0 && ([@d]-[@t])*5>=[@p]*4))",
    "Hay trễ": "VAR sv=SUMMARIZE('Hoc','Hoc'[SV],\"@p\",SUM('Hoc'[Phai]),\"@d\",SUM('Hoc'[Da]),\"@t\",SUM('Hoc'[Tre])) RETURN COUNTROWS(FILTER(sv,[@p]>0 && [@d]*2>=[@p] && ([@d]-[@t])*5<[@p]*4))",
    "Hay bỏ bài": "VAR sv=SUMMARIZE('Hoc','Hoc'[SV],\"@p\",SUM('Hoc'[Phai]),\"@d\",SUM('Hoc'[Da]),\"@t\",SUM('Hoc'[Tre])) RETURN COUNTROWS(FILTER(sv,[@p]>0 && [@d]>0 && [@d]*2<[@p]))",
    "Chưa nộp bài nào": "VAR sv=SUMMARIZE('Hoc','Hoc'[SV],\"@p\",SUM('Hoc'[Phai]),\"@d\",SUM('Hoc'[Da]),\"@t\",SUM('Hoc'[Tre])) RETURN COUNTROWS(FILTER(sv,[@p]>0 && [@d]=0))"
}
for t in tables:
    for measure in t.get('measures',[]):
        expr=revised.get(measure['name'],measure['expression'])
        for key in ["'Lop'[ID]","'Quiz'[QID]"]:
            expr=expr.replace(f'VALUES({key})',f'DISTINCT({key})')
        for tab,field in {'Lop':'ID','HoatDong':'MaHD','SuKien':'SV','Hoc':'SV','Day':'GV','Bai':'MaHD','Diem':'MID0','Quiz':'QID','Luot':'SV'}.items():
            expr=expr.replace(f"COUNTROWS('{tab}')",f"COUNT('{tab}'[{field}])")
        if t['name']=='Hoc' and measure['name'] in ('Phải nộp','Đã nộp','Nộp trễ','Bỏ liên tiếp','Điểm hiện tại'):
            expr="IF(NOT ISINSCOPE('Hoc'[LyDo]) || [Hiện SV]=1, "+expr+")"
        measure['expression']=expr
# Resolve the class name per quiz instead of requesting every possible
# combination of class, quiz and question count from the DirectQuery source.
quiz=next(t for t in tables if t['name']=='Quiz')
quiz['measures'].append({'name':'Tên lớp Quiz','expression':"CALCULATE(SELECTEDVALUE('Lop'[Lop]),CROSSFILTER('Quiz'[ID],'Lop'[ID],BOTH))",'lineageTag':'e5f62344-0b2c-4af8-9645-b861caa9008e'})
model['name']='LMS DirectQuery'
write(dest/'LMS.SemanticModel/model.bim',model)
ss=list(dest.rglob('visual.json'))
assert len(ss)==228 and all(f.read_bytes()==(origin/f.relative_to(dest)).read_bytes() for f in ss)
print('Identical visuals',len(ss),'pages',len(list(dest.rglob('page.json'))),'tables',len(tables))

detail=next(f for f in ss if f.parent.name=='e838a8282fcf511f953e')
visual=json.loads(detail.read_text('utf8').replace('Lop.Lop','Quiz.Tên lớp Quiz'))
col=visual['visual']['query']['queryState']['Values']['projections'][1]
assert col['displayName']=='Lớp'
col['field']={'Measure':{'Expression':{'SourceRef':{'Entity':'Quiz'}},'Property':'Tên lớp Quiz'}}
write(detail,visual)
page=detail.parents[2]/'page.json'
j=json.loads(page.read_bytes())
assert j['displayName']=='Quiz'
j['objects']['pageRefresh'][0]['properties']['duration']['expr']['Literal']['Value']="'PT2M'"
write(page,j)
print('Updated class lookup on quiz table and refresh interval for Quiz')

# Exclude blank rows directly in the measures so Desktop doesn't submit
# thousands of student and assignment keys in a second SQL filter.
for f in ss:
    if f.parent.name not in ('837d2ce31ace5d199ae1','b536839270ee51288c74'):continue
    j=json.loads(f.read_bytes())
    assert j['filterConfig']['filters'][0]['field']['Measure']['Property'] in ('Có hạn','Hiện SV')
    del j['filterConfig']
    write(f,j)
