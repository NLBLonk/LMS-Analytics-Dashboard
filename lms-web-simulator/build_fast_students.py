"""Keep the student support table group-by on a single DirectQuery entity."""
from pathlib import Path
import json, shutil
base=Path(r'D:\DuLieuCaNhan\Documents\ChatGPT\DACN')
src=base/'LMS-Nhanh'
out=base/'LMS-Nhanh-SV'
def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
for p in src.rglob('*'):
    if not p.is_file() or '.pbi' in p.parts:continue
    dest=out/p.relative_to(src)
    dest.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.pbip':dest=out/'LMS-Nhanh-SV.pbip'
    if p.name=='model.bim':
        model=json.loads(p.read_bytes())
        t=next(t for t in model['model']['tables'] if t['name']=='Hoc')
        expr=t['partitions'][0]['source']['expression']
        expr[2]=expr[2].replace('DuLieu =','HocGoc =')+','
        expr[3:3]=[
          '    TenLop = Table.SelectColumns(Nguon{[Name="fast_lms_lop"]}[Data], {"ID","Lop"}),',
          '    Ghep = Table.NestedJoin(HocGoc, {"ID"}, TenLop, {"ID"}, "L", JoinKind.Inner),',
          '    DuLieu = Table.ExpandTableColumn(Ghep, "L", {"Lop"}, {"LopSV"})']
        t['columns'].append(dict(name='LopSV',sourceColumn='LopSV',dataType='string',summarizeBy='none',lineageTag='625dc249-d55a-4c4c-905e-5ec929715d05'))
        write(dest,model)
    elif p.name=='visual.json' and p.parent.name=='837d2ce31ace5d199ae1':
        visual=json.loads(p.read_bytes())
        col=visual['visual']['query']['queryState']['Values']['projections'][1]
        assert col['queryRef']=='Lop.Lop' and col['displayName']=='Lớp'
        col['queryRef']='Hoc.LopSV'
        col['field']={'Column':{'Expression':{'SourceRef':{'Entity':'Hoc'}},'Property':'LopSV'}}
        write(dest,visual)
    else:shutil.copyfile(p,dest)
print('created',out)