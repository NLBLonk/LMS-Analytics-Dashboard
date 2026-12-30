"""Create only the reporting tables in lms_simulation. Run once as the database owner."""
import sys, re, getpass
import pymysql
from setup_directquery import tables,name
from database import transaction

keys = {
 'lop':['ID'], 'day':['ID,GV','GV'], 'thongtin':[], 'hoatdong':['MaHD','ID,MaHD'],
 'sukien':['ID,SV','Ngay,ID'], 'bai':['MaHD'], 'chamtre':['MaHD'],
 'hoc':['ID,SV','SV,ID'], 'diem':['ID,MID0'], 'muc':['ID,MID0'],
 'quiz':['QID','ID,QID'], 'luot':['QID,SV'], 'cham':['ID'], 'ton':['ID']
}
def plan(c):
    c.execute("SELECT DATABASE()")
    if c.fetchone()[0]!='lms_simulation': raise RuntimeError('Wrong DB')
    for t in tables:
        src=name(t)
        k=t['name'].lower()
        if k=='tai':continue
        target='fast_lms_'+k
        c.execute('SHOW FULL COLUMNS FROM '+src)
        cols=[]
        for col,typ,coll,*_ in c.fetchall():
            if not re.fullmatch('[a-zA-Z0-9_]+',col) or not re.fullmatch(r'(?:varchar\(\d+\)|decimal\(\d+,\d+\)|double|date)',typ):raise ValueError((col,typ))
            cols.append(f'`{col}` {typ}'+(' CHARACTER SET '+coll.split('_')[0]+' COLLATE '+coll if coll else '')+' NULL')
        if k=='thongtin':cols+=['Revision DECIMAL(20,0) NOT NULL','SourceState VARCHAR(1024) NOT NULL']
        cols+=['KEY ix'+str(i)+' ('+f+')' for i,f in enumerate(keys[k])]
        yield target,'CREATE TABLE IF NOT EXISTS '+target+' ('+', '.join(cols)+") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='LMS DQ cache v1'"
def check(c):
    c.execute("SELECT TABLE_NAME,TABLE_COMMENT FROM information_schema.tables WHERE TABLE_SCHEMA=DATABASE()")
    existing=dict(c.fetchall())
    todo=list(plan(c))
    assert len(todo)==14
    for t,_ in todo:
        if t in existing and existing[t]!='LMS DQ cache v1': raise RuntimeError('Unexpected table '+t)
    return todo
if __name__=='__main__':
    with transaction() as d, d.conn.cursor() as c:
        todo=check(c)
        print('Checked',len(todo),'views.')
    if '--apply' in sys.argv:
        with pymysql.connect(host='127.0.0.1',port=3306,user=input('MariaDB user [root]: ').strip() or 'root',password=getpass.getpass('MariaDB password: '),database='lms_simulation',charset='utf8mb4',autocommit=True) as conn, conn.cursor() as c:
            for t,q in check(c):
                c.execute(q)
                c.execute('SELECT * FROM '+t+' LIMIT 0')
        print('Fast tables ready.')
