"""D-172 one-use journal and physical sample gates; no network or execution entry point."""
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import unittest

FIELDS = ('unix_ms','available_bytes','commit_bytes','page_reads','cpu_pct','disk_bytes','disk_read_seconds','gpu_max_instance_pct','app_private_bytes','browser_private_bytes','solver_private_bytes')


def valid_row(row):
    return type(row) is dict and set(row)==set(FIELDS) and all(type(row[k]) in (int,float) and math.isfinite(row[k]) and row[k]>=0 for k in FIELDS) and row['cpu_pct']<=100 and row['gpu_max_instance_pct']<=100


def partial_metrics(path):
    """Retain only bounded numeric evidence, including valid prefix on malformed output."""
    if not path.is_file(): return {'rows':[], 'invalid':0, 'status':'MISSING'}
    if path.stat().st_size>262144: return {'rows':[], 'invalid':0, 'status':'CAP'}
    rows=[]; invalid=0
    for line in path.read_bytes().splitlines():
        if not line.strip(): continue
        try:
            row=json.loads(line.decode('utf-8-sig'))
            if not valid_row(row): raise ValueError()
            rows.append(row)
        except (ValueError,UnicodeError,TypeError,OverflowError): invalid+=1
    return {'rows':rows, 'invalid':invalid, 'status':'PARTIAL' if invalid else 'READ'}


def joint_window(rows,start_ms,end_ms):
    if end_ms-start_ms!=60000 or not all(valid_row(r) for r in rows): raise ValueError('WINDOW_METRICS')
    times=[r['unix_ms'] for r in rows]
    if any(not 500<=b-a<=1750 for a,b in zip(times,times[1:])): raise ValueError('WINDOW_CADENCE')
    before=[i for i,t in enumerate(times) if t<=start_ms]
    after=[i for i,t in enumerate(times) if t>=end_ms]
    if not before or not after: raise ValueError('WINDOW_COVERAGE')
    a,b=before[-1],after[0]
    selected=rows[a:b+1]
    if start_ms-times[a]>1750 or times[b]-end_ms>1750 or len(selected)<60: raise ValueError('WINDOW_COVERAGE')
    if any(r['app_private_bytes']<=0 or r['browser_private_bytes']<=0 for r in selected): raise ValueError('WINDOW_PROCESS_COVERAGE')
    return selected


def regular_directory(path):
    st=path.lstat()
    if not stat.S_ISDIR(st.st_mode) or path.is_symlink() or getattr(st,'st_file_attributes',0)&0x400: raise ValueError('JOURNAL_PATH')


def begin_journal(root,operation_id,initial):
    if operation_id!='D172-P014-JOINT-01': raise ValueError('OPERATION_ID')
    root.mkdir(exist_ok=True);regular_directory(root)
    directory=root/operation_id
    # Atomic exclusive creation. Any existing directory, even empty, consumes the local arm.
    directory.mkdir(exist_ok=False)
    regular_directory(directory)
    save_receipt(directory,initial)
    return directory


def save_receipt(directory,record):
    regular_directory(directory)
    raw=(json.dumps(record,sort_keys=True,allow_nan=False,indent=2)+'\n').encode('utf-8')
    if len(raw)>1048576: raise ValueError('RECEIPT_CAP')
    fd,name=tempfile.mkstemp(prefix='receipt-',suffix='.tmp',dir=directory)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(name,directory/'receipt.json')
    finally:
        if os.path.exists(name): os.unlink(name)


def text_blob(raw):
    data=raw.replace(b'\r\n',b'\n')
    return hashlib.sha1(('blob %d\0'%len(data)).encode()+data).hexdigest()


class Regression(unittest.TestCase):
    def rows(self):
        return [dict(zip(FIELDS,(i*1000,2**31,2**32,0,10,100,.001,8,100,200,0))) for i in range(63)]
    def test_window(self): self.assertEqual(len(joint_window(self.rows(),500,60500)),62)
    def test_short(self):
        with self.assertRaisesRegex(ValueError,'WINDOW_COVERAGE'): joint_window(self.rows()[:60],500,60500)
    def test_gap(self):
        with self.assertRaisesRegex(ValueError,'WINDOW_CADENCE'): joint_window(self.rows()[:20]+self.rows()[21:],500,60500)
    def test_browser_missing(self):
        rows=self.rows();rows[5]['browser_private_bytes']=0
        with self.assertRaisesRegex(ValueError,'WINDOW_PROCESS_COVERAGE'): joint_window(rows,500,60500)
    def test_partial(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'metrics';path.write_text(json.dumps(self.rows()[0])+'\n{"bad":')
            self.assertEqual(partial_metrics(path),{'rows':[self.rows()[0]],'invalid':1,'status':'PARTIAL'})
    def test_no_extra_data(self):
        with tempfile.TemporaryDirectory() as d:
            row=self.rows()[0];row['private']='not allowed';path=Path(d)/'metrics';path.write_text(json.dumps(row))
            self.assertEqual(partial_metrics(path)['rows'],[])
    def test_journal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'joint';p=begin_journal(root,'D172-P014-JOINT-01',{'state':'ISSUED'})
            save_receipt(p,{'state':'HELD'});self.assertEqual(json.loads((p/'receipt.json').read_text()),{'state':'HELD'})
            with self.assertRaises(FileExistsError):begin_journal(root,'D172-P014-JOINT-01',{})
    def test_invalid_id(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'OPERATION_ID'):begin_journal(Path(d),'../bad',{})
    def test_blob(self): self.assertEqual(text_blob(b'abc\r\n'),text_blob(b'abc\n'))


if __name__=='__main__': unittest.main(verbosity=2)
