from pathlib import Path
import json,sys,getpass,re
import pymysql
base=Path(r'D:\DuLieuCaNhan\Documents\ChatGPT\DACN')
origin=base/'LMS-Analytics'
dest=base/'LMS-DirectQuery'
model=json.loads((origin/'LMS.SemanticModel/model.bim').read_bytes())
tables=model['model']['tables']
def name(t):return 'v_lmsbi_'+t['name'].lower()
def source_sql(t):
    line=t['partitions'][0]['source']['expression'][1]
    text=line.split('", "',1)[1].rsplit('", [CommandTimeout',1)[0].replace('#(lf)','\n').replace('""','"')
    assert text.startswith(('SELECT ','WITH ')) and ';' not in text and 'lms_cntt_' not in text
    return text
# Power BI's MariaDB connector can aggregate DECIMAL and VARCHAR, but
# fails to fold grouping on BIGINT and the unbounded TEXT variants.
def sql(t):
    cols=[]
    for col in t['columns']:
        k=col['sourceColumn']
        assert re.fullmatch(r'[a-zA-Z0-9_]+',k)
        old='src.`'+k+'`'
        kind={'int64':'DECIMAL(20,0)','string':'CHAR(255)'}.get(col['dataType'])
        if (t['name'],k)==('Muc','TB'):kind='DECIMAL(20,2)'
        cols.append((f'CAST({old} AS {kind})' if kind else old)+' AS `'+k+'`')
    return 'SELECT '+','.join(cols)+' FROM ('+source_sql(t)+') src'
def check_lengths(c,t):
    fields=['CHAR_LENGTH(src.`'+col['sourceColumn']+'`)' for col in t['columns'] if col['dataType']=='string']
    if fields:
        c.execute('SELECT '+','.join('MAX('+f+')' for f in fields)+' FROM ('+source_sql(t)+') src')
        if any((n or 0)>255 for n in c.fetchone()):raise ValueError('Long text in '+t['name'])
def views():
    for t in tables:
        v=name(t)
        assert re.fullmatch('v_lmsbi_[a-z]+',v)
        yield v,'CREATE SQL SECURITY INVOKER VIEW '+v+' AS '+sql(t)
def verify(conn,check=False):
    with conn.cursor() as c:
        c.execute("SELECT DATABASE()")
        assert c.fetchone()[0]=='lms_simulation'
        c.execute("SET SESSION time_zone = '+07:00'")
        for t in tables:
            if check:check_lengths(c,t)
            query=sql(t) if check else name(t)
            c.execute('SELECT * FROM ('+query+') t LIMIT 0' if check else 'SELECT * FROM '+query+' LIMIT 0')
            assert sorted(k[0].lower() for k in c.description)==sorted(k['name'].lower() for k in t['columns']), t['name']
            if not check:
                c.execute('SELECT COUNT(*) FROM '+query)
                print(query,c.fetchone()[0],flush=True)
if __name__=='__main__':
    if '--apply' in sys.argv:
        if not sys.stdin.isatty():raise RuntimeError("Run in a local terminal")
        user=input('MariaDB user [root]: ').strip() or 'root'
        with pymysql.connect(host='127.0.0.1',port=3306,user=user,password=getpass.getpass('MariaDB password: '),database='lms_simulation',charset='utf8mb4',autocommit=True) as conn:
            verify(conn,True)
            with conn.cursor() as c:
                c.execute('SHOW FULL TABLES')
                existing=dict(c.fetchall())
                for v,q in views():
                    if v in existing:
                        if existing[v]!='VIEW':raise ValueError('Existing table '+v)
                        if '--types' not in sys.argv:
                            print('Keeping',v)
                            continue
                        q=q.replace('CREATE SQL','CREATE OR REPLACE SQL',1)
                    c.execute(q)
                    c.execute('SHOW COLUMNS FROM '+v)
                    # Older MariaDB builds may promote multi-byte strings to TEXT.
                    if any('text' in row[1] for row in c.fetchall()):
                        c.execute('SELECT '+','.join('MAX(CHAR_LENGTH(`'+col['name']+'`))' for t in tables if name(t)==v for col in t['columns'] if col['dataType']=='string')+' FROM '+v)
                        if any((n or 0)>127 for n in c.fetchone()):raise ValueError('Long value in '+v)
                        c.execute(q.replace('CREATE SQL','CREATE OR REPLACE SQL',1).replace('AS CHAR(255)','AS CHAR(127)'))
                    c.execute('SHOW COLUMNS FROM '+v)
                    invalid=[row[:2] for row in c.fetchall() if any(k in row[1] for k in ('bigint','text','datetime'))]
                    if invalid:raise ValueError((v,invalid))
                    print('Verified types',v,flush=True)
            verify(conn)
        print('DirectQuery views ready.')
    else:
        from database import transaction
        with transaction() as d:
            assert d.maria
            verify(d.conn,'--check' in sys.argv)
        print('OK')
