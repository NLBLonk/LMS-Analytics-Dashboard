"""Live reporting cache. The only write targets are the dedicated fast_lms_* tables."""
import sys, time, json, logging
from pathlib import Path
from collections import Counter
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from database import connect
import config

SOURCES = ('LopHocPhan','NguoiDung','GhiDanh','HoatDong','NopBai','LanLamQuiz','MucDiem','Diem')
DEPS = {
    'lop': (0,2), 'day': (1,2,8), 'hoatdong': (3,5), 'quiz': (3,),
    'sukien': (2,3,4,5), 'diem': (2,3,5,6,7), 'muc': (2,3,5,6,7),
    'luot': (2,3,5,6,7), 'cham': (2,3,4,5,6,7), 'ton': (2,3,4,6,7),
    'bai': (2,3,4,5,7), 'chamtre': (2,3,4,5,7), 'hoc': (1,2,3,4,5,6,7,8)
}
# Bump when the shape of a cached table changes, so the next run rebuilds it once.
CACHE_VERSION = 'unassigned-2'

def with_unassigned(cur, rows, fields):
    """Add lecturers without any class (ID is NULL), using the same rule as the web directory."""
    from services.roles import account_source
    cur.execute('SELECT DISTINCT u.MaNguoiDung,SUBSTRING_INDEX(u.TenDangNhap,\'@\',1) '
                +account_source('lecturers')+' AND g.MaNguoiDung IS NULL')
    rows=[dict(zip(fields,r)) for r in rows]
    rows+=[dict(ID=None,GV=uid,Nhan=None,TaiKhoan=login) for uid,login in cur.fetchall()]
    order={gv:i for i,gv in enumerate(sorted({int(r['GV']) for r in rows}),1)}
    for r in rows:r['Nhan']='GV %02d'%order[int(r['GV'])]
    return [tuple(r[f] for f in fields) for r in rows]

def with_unenrolled(cur, rows, fields):
    """Add students without any class as ID=NULL rows. Reports join on ID, so only the student total uses them."""
    from services.roles import account_source
    cur.execute('SELECT DISTINCT u.MaNguoiDung '+account_source('students')+' AND g.MaNguoiDung IS NULL')
    return list(rows)+[tuple({'SV':uid,'MaSV':'SV %d'%uid}.get(f) for f in fields) for uid, in cur.fetchall()]

def signature(cur):
    cur.execute('CHECKSUM TABLE '+','.join(SOURCES)+' EXTENDED')
    values=[v for _,v in cur.fetchall()]
    if len(values)!=len(SOURCES) or None in values:raise RuntimeError('Cannot read source checksums')
    return values+[CACHE_VERSION]

READERS = 4  # parallel connections that read the source views
POLL = 1     # seconds between two looks at the source tables

class Cache:
    """Keeps reader connections and the last published rows, so one update only writes what changed."""
    def __init__(self):
        self.rows={}
        self.revision=None
        self.readers=[]

    def open(self):
        while len(self.readers)<READERS:self.readers.append(connect().conn)
        for k in self.readers:k.ping(reconnect=True)  # the server drops idle connections

    def load(self, conn):
        """Read the published rows once at startup, so the first update is as quick as the later ones."""
        with conn.cursor() as c:
            c.execute('START TRANSACTION WITH CONSISTENT SNAPSHOT')
            c.execute('SELECT Revision FROM fast_lms_thongtin')
            found=c.fetchone()
            rows={}
            for key in DEPS:
                c.execute('SELECT * FROM v_lmsbi_'+key+' LIMIT 0')
                c.execute('SELECT '+','.join('`'+a[0]+'`' for a in c.description)+' FROM fast_lms_'+key)
                rows[key]=Counter(c.fetchall())
            conn.commit()
        if found:self.rows,self.revision=rows,int(found[0])

    def close(self):
        for k in self.readers:
            try:k.close()
            except Exception:pass
        self.readers=[]

    def snapshot(self):
        """Open one snapshot per reader. The caller then checks that the source did not move meanwhile."""
        for k in self.readers:
            with k.cursor() as c:
                c.execute('SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ')
                c.execute('START TRANSACTION WITH CONSISTENT SNAPSHOT')

    def read(self, keys, accounts_only=False):
        free=Queue()
        for k in self.readers:free.put(k)
        def one(key):
            k=free.get()
            try:
                with k.cursor() as c:
                    # New accounts cannot change enrolled rows, so reuse them instead of the slow view.
                    if key=='hoc' and accounts_only:
                        c.execute('SELECT * FROM v_lmsbi_hoc LIMIT 0')  # same column order as the view
                        c.execute('SELECT '+','.join('`'+a[0]+'`' for a in c.description)+' FROM fast_lms_hoc WHERE ID IS NOT NULL')
                    else:c.execute('SELECT * FROM v_lmsbi_'+key)
                    data=c.fetchall()
                    fields=[a[0] for a in c.description]
                    if key=='day':data=with_unassigned(c,data,fields)
                    if key=='hoc':data=with_unenrolled(c,data,fields)
                    return key,fields,data
            finally:free.put(k)
        # Slowest views first, so no reader is left waiting at the end.
        slow=['hoc','sukien','bai','chamtre','muc','diem','ton']
        keys=sorted(keys,key=lambda k:slow.index(k) if k in slow else 99)
        with ThreadPoolExecutor(READERS) as pool:return list(pool.map(one,keys))

    def end(self):
        for k in self.readers:k.rollback()

def apply(c, key, fields, data, old):
    """Bring one cache table to the given rows. Duplicates count, so identical events are all kept."""
    table='fast_lms_'+key
    cols=','.join('`'+f+'`' for f in fields)
    sql='INSERT INTO '+table+' ('+cols+') VALUES ('+','.join(['%s']*len(fields))+')'
    if old is None:
        c.execute('SELECT '+cols+' FROM '+table)
        old=Counter(c.fetchall())
    new=Counter(data)
    removed,added=old-new,new-old
    if sum(removed.values())<=800:
        where=' AND '.join('`'+f+'` <=> %s' for f in fields)
        for row in removed.elements():
            c.execute('DELETE FROM '+table+' WHERE '+where+' LIMIT 1',row)
            if c.rowcount!=1:raise RuntimeError('Cache row mismatch: '+key)
        rows=list(added.elements())
    else:
        c.execute('DELETE FROM '+table)
        rows=data
    for i in range(0,len(rows),5000):c.executemany(sql,rows[i:i+5000])
    return new

def publish(conn, force=False, cache=None):
    start=time.monotonic()
    own=cache is None
    cache=cache or Cache()
    try:
        with conn.cursor() as c:
            c.execute('SELECT Revision,SourceState FROM fast_lms_thongtin')
            prior=c.fetchone()
            conn.commit()
            current=signature(c)
            conn.commit()
            previous=json.loads(prior[1]) if prior and not force else []
            previous+=[None]*(len(current)-len(previous))
            if current==previous:return False
            # Someone else published since our last run: forget the remembered rows.
            if not prior or cache.revision!=int(prior[0]):cache.rows={}
            changed={i for i,v in enumerate(current) if v!=previous[i]}
            keys=[k for k,deps in DEPS.items() if not changed.isdisjoint(deps)]
            cache.open()
            for _ in range(20):
                cache.snapshot()
                again=signature(c)
                conn.commit()
                if again==current:break  # nothing was committed while the snapshots opened: all readers agree
                cache.end()
                changed|={i for i,v in enumerate(again) if v!=previous[i]}
                keys=[k for k,deps in DEPS.items() if not changed.isdisjoint(deps)]
                current=again
            else:return False  # source is still being written: try again on the next look
            try:
                read=cache.read(keys,changed<={1})
                with cache.readers[0].cursor() as s:
                    s.execute('SELECT Chot,TaiKhoan FROM v_lmsbi_thongtin')
                    cutoff,accounts=s.fetchone()
            finally:cache.end()
            c.execute('START TRANSACTION')
            done={key:apply(c,key,fields,data,cache.rows.get(key)) for key,fields,data in read}
            rev=int(prior[0])+1 if prior else 1
            c.execute('DELETE FROM fast_lms_thongtin')
            c.execute('INSERT INTO fast_lms_thongtin VALUES (%s,%s,%s,%s)',(cutoff,accounts,rev,json.dumps(current)))
            conn.commit()
            cache.rows.update(done)
            cache.revision=rev
            logging.info('Revision %d committed in %.2fs',rev,time.monotonic()-start)
            return True
    except Exception:
        cache.rows={}
        cache.close()
        try:conn.rollback()
        except Exception:pass
        raise
    finally:
        if own:cache.close()

def installed(conn):
    with conn.cursor() as c:
        c.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=DATABASE() AND table_comment='LMS DQ cache v1' AND engine='InnoDB'")
        return {'fast_lms_'+k for k in [*DEPS,'thongtin']} <= {r[0] for r in c.fetchall()}

def full_speed():
    """Windows slows down programs whose window is in the background; that made updates 2-3 times slower."""
    if sys.platform!='win32':return False
    import ctypes
    kernel=ctypes.WinDLL('kernel32')
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.SetProcessInformation.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_ulong]
    state=(ctypes.c_ulong*3)(1,1,0)  # version 1, control execution speed, throttling off
    return bool(kernel.SetProcessInformation(kernel.GetCurrentProcess(),4,state,ctypes.sizeof(state)))

def watch(once=False,force=False):
    if not config.MARIA:raise RuntimeError('Requires lms_simulation')
    with closing(connect().conn) as conn,conn.cursor() as c:
        c.execute("SELECT GET_LOCK('lms_simulation_fast_lms_v1',0)")
        if c.fetchone()[0]!=1:
            if once:
                for _ in range(60):
                    c.execute("SELECT Revision FROM fast_lms_thongtin")
                    ready=c.fetchone()
                    conn.commit()
                    if ready:return
                    time.sleep(1)
                raise RuntimeError('Cache is still initializing')
            return
        c.execute('SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        if not installed(conn):raise RuntimeError('Run setup_fast_lms.py --apply first')
        conn.commit()
        cache=Cache()
        if not once:
            full_speed()
            cache.load(conn)
            cache.open()
        while True:
            updated=publish(conn,force,cache)
            force=False
            if once:
                cache.close()
                return
            time.sleep(0.25 if updated else POLL)

def start_with_web():
    """Sync in a separate thread so reporting never blocks simulation requests."""
    import threading
    if not config.MARIA:return
    def run():
        while True:
            try:
                watch()
                time.sleep(6)
            except RuntimeError as err:
                logging.info('Fast reporting disabled: %s',err)
                return
            except Exception as err:
                logging.warning('Reporting reconnect in 5s: %s',type(err).__name__)
                time.sleep(5)
    threading.Thread(target=run,name='LMS-bi',daemon=True).start()

if __name__=='__main__':
    if '--installed' in sys.argv:
        if not config.MARIA:raise SystemExit(1)
        with closing(connect().conn) as conn:
            raise SystemExit(0 if installed(conn) else 10)
    if '--watch' in sys.argv:
        from logging.handlers import RotatingFileHandler
        log=Path(__file__).with_name('runtime')/'fast-lms.log'
        log.parent.mkdir(exist_ok=True)
        logging.basicConfig(handlers=[RotatingFileHandler(log,maxBytes=300000,backupCount=1,encoding='utf8')],level=logging.INFO,format='%(asctime)s %(message)s')
        while True:
            try:
                watch()
                break
            except Exception as err:
                logging.error('Retry in 5s: %s %s',type(err).__name__,str(err)[:90])
                time.sleep(5)
    else:
        logging.basicConfig(level=logging.INFO)
        watch(True,'--full' in sys.argv)
        print('OK')
