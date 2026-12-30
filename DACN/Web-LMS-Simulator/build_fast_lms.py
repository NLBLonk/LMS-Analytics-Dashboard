"""Build a separate copy of the working DirectQuery report."""
from pathlib import Path
import json,shutil
base=Path(r'D:\DuLieuCaNhan\Documents\ChatGPT\DACN')
src=base/'LMS-DirectQuery'
out=base/'LMS-Nhanh'
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
for f in src.rglob('*'):
    if not f.is_file() or '.pbi' in f.parts:continue
    g=out/f.relative_to(src)
    g.parent.mkdir(parents=True,exist_ok=True)
    if f.suffix=='.pbip':g=out/'LMS-Nhanh.pbip'
    if f.name=='page.json':
        j=json.loads(f.read_bytes())
        props=j['objects']['pageRefresh'][0]['properties']
        props['refreshType']['expr']['Literal']['Value']="'CDM'"
        props['duration']['expr']['Literal']['Value']="'PT5S'"
        write(g,j)
    elif f.name=='model.bim':
        j=json.loads(f.read_bytes())
        j['name']='LMS Nhanh'
        for t in j['model']['tables']:
            pt=t['partitions'][0]
            assert pt['mode']=='directQuery'
            if t['name']=='Tai': continue
            for a in t.get('measures',[]):
                if a['name']=='Tuần SV hoạt động':
                    a['expression']="VAR cutoff=MAX('ThongTin'[Chot]) VAR events=CALCULATETABLE(SUMMARIZE('SuKien','SuKien'[Ngay],'SuKien'[SV]),'SuKien'[Ngay]>cutoff-84 && 'SuKien'[Ngay]<=cutoff) VAR userset=SUMMARIZE('Hoc','Hoc'[SV],\"@start\",MIN('Hoc'[Ngay])) VAR serie=ADDCOLUMNS(GENERATESERIES(0,11),\"@val\",VAR d=cutoff-7*[Value] VAR active=COUNTROWS(DISTINCT(SELECTCOLUMNS(FILTER(events,'SuKien'[Ngay]>d-7 && 'SuKien'[Ngay]<=d),\"s\",'SuKien'[SV]))) RETURN DIVIDE(active,COUNTROWS(FILTER(userset,[@start]<=d)))) RETURN CONCATENATEX(serie,IF(ISBLANK([@val]),\"·\",UNICHAR(9601+INT(7*MIN(1,[@val])))),\"  \",[Value],DESC)"
            expr=pt['source']['expression']
            assert 'v_lmsbi_' in expr[2]
            expr[2]=expr[2].replace('v_lmsbi_','fast_lms_')
            if t['name']=='ThongTin':
                expr[-1]=expr[-1].replace('{"TaiKhoan",Double.Type}', '{"TaiKhoan",Double.Type},{"Revision",Double.Type}')
                t['columns'].append(dict(name='Revision',sourceColumn='Revision',dataType='int64',isHidden=True,summarizeBy='none',lineageTag='62b3dbc3-bd04-4d15-beb3-57c9297aab3b'))
                t.setdefault('measures',[]).append(dict(name='Phiên dữ liệu',expression="MAX('ThongTin'[Revision])",lineageTag='cd6e5501-29fd-47b3-acf2-ce98da329dd3',extendedProperties=[dict(type='json',name='ChangeDetectionMetadata',value={'version':0,'refreshInterval':'PT5S'})]))
        write(g,j)
    else:shutil.copyfile(f,g)
vis=list(out.rglob('visual.json'))
assert len(vis)==228 and all(f.read_bytes()==(src/f.relative_to(out)).read_bytes() for f in vis)
print('Unchanged:',len(vis),'visuals,',len(list(out.rglob('page.json'))),'pages')