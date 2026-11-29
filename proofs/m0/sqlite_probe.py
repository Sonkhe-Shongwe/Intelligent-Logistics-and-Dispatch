"""Disposable M0 SQLite domain proof, standard library only; not EF Core."""
import sqlite3, tempfile, pathlib, json, time, platform, threading

def run():
    results = []
    with tempfile.TemporaryDirectory(prefix='lapioche-m0-') as directory:
        path = pathlib.Path(directory) / 'proof.db'
        def connect():
            c = sqlite3.connect(path, timeout=3, isolation_level=None)
            c.execute('PRAGMA foreign_keys=ON')
            return c
        c = connect()
        journal = c.execute('PRAGMA journal_mode=DELETE').fetchone()[0]
        c.executescript('''CREATE TABLE stock(scope TEXT,id TEXT,qty INTEGER CHECK(qty>=0),PRIMARY KEY(scope,id));
        CREATE TABLE receipt(scope TEXT,cmd TEXT,payload TEXT,PRIMARY KEY(scope,cmd));
        CREATE TABLE commitment(scope TEXT,resource TEXT,start INTEGER,end INTEGER,CHECK(start<end),PRIMARY KEY(scope,resource,start));
        CREATE TABLE allocation(scope TEXT,stock_id TEXT,qty INTEGER,FOREIGN KEY(scope,stock_id) REFERENCES stock(scope,id));
        INSERT INTO stock VALUES('a','sku',100);''')
        def check(name, fn):
            start=time.perf_counter()
            try:
                detail=fn(); status='PASS'
            except Exception as e:
                detail=repr(e); status='FAIL'
            results.append(dict(case=name,status=status,detail=detail,ms=round((time.perf_counter()-start)*1000,2)))
        def reserve(db,cmd,qty):
            db.execute('BEGIN IMMEDIATE')
            try:
                existing=db.execute('SELECT payload FROM receipt WHERE scope=? AND cmd=?',('a',cmd)).fetchone()
                if existing:
                    db.rollback(); return 'duplicate' if existing[0]==str(qty) else 'conflict'
                if db.execute('UPDATE stock SET qty=qty-? WHERE scope=? AND id=? AND qty>=?',(qty,'a','sku',qty)).rowcount!=1:
                    db.rollback(); return 'shortage'
                db.execute('INSERT INTO receipt VALUES(?,?,?)',('a',cmd,str(qty)))
                db.commit(); return 'committed'
            except Exception:
                db.rollback(); raise
        def race():
            barrier=threading.Barrier(2); out=[]; errors=[]
            def worker(cmd):
                db=connect()
                try: barrier.wait(timeout=3); out.append(reserve(db,cmd,70))
                except Exception as e: errors.append(repr(e))
                finally: db.close()
            ts=[threading.Thread(target=worker,args=(x,)) for x in ('r1','r2')]
            for t in ts:t.start()
            for t in ts:t.join()
            assert not errors and sorted(out)==['committed','shortage'],(out,errors)
            assert c.execute('SELECT qty FROM stock').fetchone()==(30,)
            return {'outcomes':sorted(out),'remaining':30}
        def duplicate():
            cmd=c.execute('SELECT cmd FROM receipt').fetchone()[0]
            assert reserve(c,cmd,70)=='duplicate' and reserve(c,cmd,69)=='conflict'
            assert c.execute('SELECT qty FROM stock').fetchone()==(30,)
            return 'Same key/payload no second effect; altered payload rejected'
        def rollback():
            c.execute('BEGIN IMMEDIATE');c.execute('UPDATE stock SET qty=0');c.rollback()
            assert c.execute('SELECT qty FROM stock').fetchone()==(30,)
            return 'Quantity unchanged after rollback'
        def foreign_key():
            try: c.execute("INSERT INTO allocation VALUES('b','sku',1)")
            except sqlite3.IntegrityError: return 'Cross-workspace FK rejected'
            raise AssertionError('FK accepted')
        def overlap():
            def add(start,end):
                c.execute('BEGIN IMMEDIATE')
                try:
                    if c.execute('SELECT 1 FROM commitment WHERE scope=? AND resource=? AND start<? AND end>?',('a','truck',end,start)).fetchone():
                        c.rollback();return False
                    c.execute('INSERT INTO commitment VALUES(?,?,?,?)',('a','truck',start,end));c.commit();return True
                except Exception: c.rollback();raise
            assert add(8,14) and not add(13,15) and add(14,16)
            return 'Overlap rejected; touching interval accepted (sequential)'
        def backup():
            b=sqlite3.connect(pathlib.Path(directory)/'backup.db'); c.backup(b)
            assert b.execute('PRAGMA integrity_check').fetchone()==('ok',)
            assert not b.execute('PRAGMA foreign_key_check').fetchall()
            assert b.execute('SELECT qty FROM stock').fetchone()==(30,)
            assert b.execute('SELECT COUNT(*) FROM commitment').fetchone()==(2,)
            b.close();return 'Isolated backup integrity and selected facts checked'
        for name,fn in [('stock_race',race),('idempotency',duplicate),('rollback',rollback),('scope_fk',foreign_key),('interval_guard',overlap),('backup',backup)]:check(name,fn)
        c.close()
    return {'environment':{'platform':platform.platform(),'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'journal':journal},'scope':'disposable Linux stdlib SQLite, rollback journal only; not target Windows/EF Core/WAL/production','results':results}
if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=='__main__':
    result=run();print(json.dumps(result,indent=2));raise SystemExit(any(x['status']!='PASS' for x in result['results']))
