"""D-176 read-only system counter sampler and unchanged-window diagnostics."""
import ctypes as C
import json
import math
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import Mock

import joint_guard as guard

PATHS={
    'available_bytes':r'\Memory\Available Bytes',
    'commit_bytes':r'\Memory\Committed Bytes',
    'page_reads':r'\Memory\Page Reads/sec',
    'cpu_pct':r'\Processor(_Total)\% Processor Time',
    'disk_bytes':r'\PhysicalDisk(_Total)\Disk Bytes/sec',
    'disk_read_seconds':r'\PhysicalDisk(_Total)\Avg. Disk sec/Read',
    'gpu_max_instance_pct':r'\GPU Engine(*)\Utilization Percentage',
}
U=C.c_uint32; H=C.c_void_p; P=C.POINTER; S=C.c_size_t
FMT=0x200|0x8000  # DOUBLE | NOCAP100; original range gate rejects out-of-range values
MORE=0x800007d2


class FileTime(C.Structure):
    _fields_=[('low',U),('high',U)]


class Value(C.Structure):
    _fields_=[('status',U),('value',C.c_double)]


class Item(C.Structure):
    _fields_=[('name',H),('value',Value)]


class Entry(C.Structure):
    _fields_=[('size',U),('usage',U),('pid',U),('heap',S),('module',U),('threads',U),('parent',U),('priority',C.c_int32),('flags',U),('name',C.c_uint16*260)]


class Memory(C.Structure):
    _fields_=[('size',U),('faults',U)]+[(name,S) for name in ('peak_ws','ws','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]


def need(ok,code):
    if not ok:raise ValueError(code)


def local_stamp_ms(raw,convert,now_ms):
    need(type(raw) is int and 0<raw<2**63,'PDH_CLOCK')
    local=FileTime(raw&0xffffffff,raw>>32);utc=FileTime()
    need(convert(C.byref(local),C.byref(utc)),'PDH_CLOCK')
    ticks=(utc.high<<32)|utc.low
    need(0<ticks<2**63,'PDH_CLOCK')
    ms=ticks//10000-11644473600000
    need(abs(ms-now_ms)<=1750,'PDH_CLOCK')
    return ms


def bind(dll,name,args,result=U):
    f=getattr(dll,name);f.argtypes=args;f.restype=result;return f


def ok(status):need(status==0,'PDH_CALL')


def number(v):
    need(v.status in (0,1) and math.isfinite(v.value) and v.value>=0,'PDH_VALUE')
    return v.value


class WindowsCounters:
    def __init__(self):
        need(sys.platform=='win32' and C.sizeof(H)==8,'PDH_WINDOWS_X64')
        self.pdh=C.WinDLL('pdh.dll',winmode=0x800,use_last_error=True)
        self.kernel=C.WinDLL('kernel32.dll',winmode=0x800,use_last_error=True)
        self.psapi=C.WinDLL('psapi.dll',winmode=0x800,use_last_error=True)
        self.close=bind(self.pdh,'PdhCloseQuery',[H]);self.query=H();self.handles={}
        self.collect=bind(self.pdh,'PdhCollectQueryDataWithTime',[H,P(C.c_int64)])
        self.local_to_utc=bind(self.kernel,'LocalFileTimeToFileTime',[P(FileTime),P(FileTime)],C.c_int)
        self.format=bind(self.pdh,'PdhGetFormattedCounterValue',[H,U,P(U),P(Value)])
        self.array=bind(self.pdh,'PdhGetFormattedCounterArrayW',[H,U,P(U),P(U),H])
        self.close_handle=bind(self.kernel,'CloseHandle',[H],C.c_int)
        self.snapshot=bind(self.kernel,'CreateToolhelp32Snapshot',[U,U],H)
        self.first=bind(self.kernel,'Process32FirstW',[H,P(Entry)],C.c_int)
        self.next=bind(self.kernel,'Process32NextW',[H,P(Entry)],C.c_int)
        self.open_process=bind(self.kernel,'OpenProcess',[U,C.c_int,U],H)
        self.exit_code=bind(self.kernel,'GetExitCodeProcess',[H,P(U)],C.c_int)
        self.memory=bind(self.psapi,'GetProcessMemoryInfo',[H,P(Memory),U],C.c_int)
        ok(bind(self.pdh,'PdhOpenQueryW',[C.c_wchar_p,S,P(H)])(None,0,C.byref(self.query)))
        try:
            add=bind(self.pdh,'PdhAddCounterW',[H,C.c_wchar_p,S,P(H)])
            for key,path in PATHS.items():
                h=H();ok(add(self.query,path,0,C.byref(h)));self.handles[key]=h
        except BaseException:
            self.close(self.query);raise

    def __enter__(self):return self
    def __exit__(self,*exc):ok(self.close(self.query))

    def tick(self):
        t=C.c_int64();ok(self.collect(self.query,C.byref(t)))
        return local_stamp_ms(t.value,self.local_to_utc,time.time_ns()//1000000)

    def gpu(self,h):
        size=U();count=U();status=self.array(h,FMT,C.byref(size),C.byref(count),None)
        need(status==MORE and 0<size.value<=4*1024**2,'GPU_ARRAY_SIZE')
        cap=size.value;buf=C.create_string_buffer(cap)
        ok(self.array(h,FMT,C.byref(size),C.byref(count),buf))
        need(0<count.value<=4096 and count.value*C.sizeof(Item)<=cap and size.value<=cap,'GPU_ARRAY_COUNT')
        items=C.cast(buf,P(Item));return max(number(items[i].value) for i in range(count.value))

    def private(self,pid,required):
        h=self.open_process(0x1000,False,pid)  # QUERY_LIMITED_INFORMATION only
        if not h:
            if not required and C.get_last_error()==87:return 0  # process has exited
            raise ValueError('PROCESS_QUERY')
        try:
            m=Memory();m.size=C.sizeof(m)
            if not self.memory(h,C.byref(m),m.size):
                code=U()
                if not required and self.exit_code(h,C.byref(code)) and code.value!=259:return 0
                raise ValueError('PROCESS_MEMORY')
            return int(m.private)
        finally:need(self.close_handle(h),'PROCESS_CLOSE')

    def browser(self):
        h=self.snapshot(2,0);need(h not in (None,H(-1).value),'PROCESS_SNAPSHOT')
        total=0;count=0
        try:
            e=Entry();e.size=C.sizeof(e);need(self.first(h,C.byref(e)),'PROCESS_ENUM')
            while True:
                count+=1;need(count<=4096,'PROCESS_ENUM_CAP')
                name=bytes(e.name).decode('utf-16-le').split('\0',1)[0].lower()
                if name in ('chrome.exe','msedge.exe','firefox.exe'):total+=self.private(e.pid,False)
                if not self.next(h,C.byref(e)):
                    need(C.get_last_error()==18,'PROCESS_ENUM');break
            return total
        finally:need(self.close_handle(h),'PROCESS_CLOSE')

    def row(self,stamp,app,worker_file):
        row={'unix_ms':stamp}
        for key,h in self.handles.items():
            if key=='gpu_max_instance_pct':row[key]=self.gpu(h)
            else:
                v=Value();ok(self.format(h,FMT,None,C.byref(v)));row[key]=number(v)
        row['app_private_bytes']=self.private(app,True) if app else 0
        row['browser_private_bytes']=self.browser()
        try:pid=int(worker_file.read_text(encoding='ascii'))
        except FileNotFoundError:pid=0
        need(0<=pid<=0xffffffff,'WORKER_PID')
        row['solver_private_bytes']=self.private(pid,False) if pid else 0
        need(guard.valid_row(row),'METRICS_RANGE');return row


def collect(reader,n,app,worker_file,emit,clock=time.monotonic,sleep=time.sleep):
    """Exactly n real rows; warm-up once, no catch-up/oversampling or synthetic rows."""
    need(n in (8,17,32,63),'SAMPLER_COUNT')
    previous=clock();reader.tick()  # raw warm-up, deliberately not a measurement row
    for _ in range(n):
        due=previous+1.0
        while clock()<due:sleep(max(0,due-clock()))
        previous=clock();stamp=reader.tick();row=reader.row(stamp,app,worker_file)
        need(guard.valid_row(row),'METRICS_RANGE');emit(row)


def coverage(rows,start,end):
    times=[r['unix_ms'] for r in rows];before=[t for t in times if t<=start];after=[t for t in times if t>=end]
    return {'start_ms':start,'end_ms':end,'preceding_ms':before[-1] if before else None,'following_ms':after[0] if after else None,'selected_count':sum(before[-1]<=t<=after[0] for t in times) if before and after else 0,'cadence_min_ms':min((b-a for a,b in zip(times,times[1:])),default=None),'cadence_max_ms':max((b-a for a,b in zip(times,times[1:])),default=None)}


def qualification(rows):
    times=[r['unix_ms'] for r in rows];need(len(times)==8 and all(guard.valid_row(r) for r in rows),'SAMPLER_QUALIFICATION')
    # Measured pilot only; no guarantee for later 60s window. No loosened window gate.
    need(all(500<=b-a<=1750 for a,b in zip(times,times[1:])) and times[-1]-times[0]<=7140 and times[-1]-times[0]>=6750,'SAMPLER_QUALIFICATION')
    need(all(r['browser_private_bytes']>0 for r in rows),'SAMPLER_BROWSER')
    return {'samples':8,'span_ms':times[-1]-times[0],'cadence_min_ms':min(b-a for a,b in zip(times,times[1:])),'cadence_max_ms':max(b-a for a,b in zip(times,times[1:]))}


def intersects(intervals,worker,adapter):
    low=max(worker[0],adapter[0]);high=min(worker[1],adapter[1]);return low<high and any(a<high and low<b for a,b in intervals)


def fixture_row(t):return dict.fromkeys(guard.FIELDS,1)|{'unix_ms':t}


class Regression(unittest.TestCase):
    def test_abi(self):
        if C.sizeof(H)==8:self.assertEqual((C.sizeof(Value),C.sizeof(Item),C.sizeof(Entry),C.sizeof(Memory)),(16,24,568,80))
    def test_clock_offsets(self):
        now=1796240623043;utc=(now+11644473600000)*10000
        self.assertEqual(C.sizeof(FileTime),8)
        for offset in (7200000,-18000000,0,19800000):
            def convert(src,dst):
                a=C.cast(src,P(FileTime)).contents;b=C.cast(dst,P(FileTime)).contents
                ticks=((a.high<<32)|a.low)-offset*10000
                b.low=ticks&0xffffffff;b.high=ticks>>32;return 1
            self.assertEqual(local_stamp_ms(utc+offset*10000,convert,now),now)
    def test_clock_conversion_failure(self):
        with self.assertRaisesRegex(ValueError,'^PDH_CLOCK$'):local_stamp_ms(133000000000000000,Mock(return_value=0),0)
        with self.assertRaisesRegex(ValueError,'^PDH_CLOCK$'):local_stamp_ms(0,Mock(),0)
        with self.assertRaisesRegex(ValueError,'^PDH_CLOCK$'):local_stamp_ms(133000000000000000,Mock(return_value=1),0)
    def test_clock_tolerance(self):
        now=1796240623043;utc=(now+11644473600000)*10000
        def identity(src,dst):
            C.memmove(dst,src,C.sizeof(FileTime));return 1
        for delta in (-1750,1750):self.assertEqual(local_stamp_ms(utc+delta*10000,identity,now),now+delta)
        for delta in (-1751,1751,7200000):
            with self.assertRaisesRegex(ValueError,'^PDH_CLOCK$'):local_stamp_ms(utc+delta*10000,identity,now)
    def test_status(self):
        self.assertEqual(number(Value(1,23)),23)
        for v in (Value(2,0),Value(0,float('nan')),Value(0,-1)):
            with self.assertRaisesRegex(ValueError,'PDH_VALUE'):number(v)
    def test_schedule(self):
        t=[0.0];calls=[];rows=[]
        def tick():calls.append(t[0]);t[0]+=.025;return round(calls[-1]*1000)
        def row(stamp,*args):t[0]+=.065;return fixture_row(stamp)
        reader=Mock(tick=tick,row=row);collect(reader,63,0,None,rows.append,lambda:t[0],lambda x:t.__setitem__(0,t[0]+x))
        self.assertEqual(len(rows),63);self.assertTrue(all(b-a>=.999999 for a,b in zip(calls,calls[1:])));self.assertEqual(len(guard.joint_window(rows,1100,61100)),62)
    def test_recorded_d175_timing(self):
        # Actual relative sample timestamps from D-175; other row fields are
        # synthetic unit-test inputs only, never physical evidence.
        times=[0, 1203, 2277, 3330, 4388, 5438, 6501, 7594, 8657, 9708, 10766, 11812, 12874, 13939, 15016, 16079, 17142, 18188, 19239, 20296, 21350, 22406, 23446, 24502, 25579, 26662, 27719, 28781, 29844, 30918, 31969, 33036, 34105, 35171, 36236, 37298, 38360, 39406, 40455, 41516, 42579, 43640, 44710, 45762, 46813, 47889, 48943, 49998, 51047, 52109, 53156, 54220, 55283, 56337, 57389, 58444, 59494, 60566, 61627, 62689, 63766, 64828, 65876]
        rows=[fixture_row(t) for t in times]
        counts={}
        for start in range(-1528,223):
            with self.assertRaisesRegex(ValueError,'WINDOW_COVERAGE'):guard.joint_window(rows,start,start+60000)
            n=coverage(rows,start,start+60000)['selected_count'];counts[n]=counts.get(n,0)+1
        self.assertEqual(counts,{0:1528,58:223})
        # Nearest browser actions bracket, but do not intersect, the common interval.
        self.assertFalse(intersects([(5972.5999,5978.8),(6522.9,6530.8)],(5998.3374,6248.459),(5998.3374,7036.2195)))
    def test_slow(self):
        rows=[fixture_row(i*1063) for i in range(63)]
        with self.assertRaisesRegex(ValueError,'WINDOW_COVERAGE'):guard.joint_window(rows,100,60100)
        self.assertLess(coverage(rows,100,60100)['selected_count'],60)
    def test_qualification(self):
        self.assertEqual(qualification([fixture_row(i*1001) for i in range(8)])['span_ms'],7007)
        with self.assertRaisesRegex(ValueError,'SAMPLER_QUALIFICATION'):qualification([fixture_row(i*1063) for i in range(8)])
    def test_overlap(self):
        self.assertFalse(intersects([(0,6),(550,560)],(25,275),(25,1060)))
        self.assertTrue(intersects([(40,46),(550,560)],(25,275),(20,1060)))
        self.assertFalse(intersects([(40,46)],(25,40),(20,1060)))
    def test_window_preserved(self):
        rows=[fixture_row(i*1000) for i in range(63)];self.assertEqual(coverage(rows,200,60200)['selected_count'],62)
        with self.assertRaisesRegex(ValueError,'WINDOW_CADENCE'):guard.joint_window(rows[:3]+rows[4:],200,60200)


def main():
    if len(sys.argv)==1:unittest.main(verbosity=2)
    # Only controller-owned temporary process: no network, no persistent cache changes.
    if len(sys.argv)!=5 or sys.argv[1]!='--sample':return 2
    try:
        n=int(sys.argv[2]);app=int(sys.argv[3]);path=Path(sys.argv[4]);need(path==Path.cwd()/'worker.pid','SAMPLER_PATH')
        need(0<=app<=0xffffffff,'APP_PID')
        with WindowsCounters() as reader:collect(reader,n,app,path,lambda r:print(json.dumps(r,allow_nan=False),flush=True))
        return 0
    except (Exception,KeyboardInterrupt) as e:
        code=str(e);print(code if isinstance(e,ValueError) and code.isascii() and code.replace('_','').isupper() else 'SAMPLER_HELD',file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
