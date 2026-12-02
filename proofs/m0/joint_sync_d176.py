"""D-176 genuine action handoff. Retains D-175 page and event schema."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import joint_browser_d175 as previous
import joint_run as original

checked_events=previous.checked_events
prefix=previous.prefix


def host_source():
    # Same bounded POST and event schema; only action 10 ACK waits for actual dispatch.
    source=previous.replace_once(original.HOST, '''    lock(gate) {
        if(seq>=204) return Results.StatusCode(409);''','''    bool handoff = false;
    lock(gate) {
        if(seq>=204) return Results.StatusCode(409);
        var d = doc.RootElement;
        handoff = seq==21 && d.ValueKind==System.Text.Json.JsonValueKind.Object && d.TryGetProperty("kind",out var kind) && kind.ValueKind==System.Text.Json.JsonValueKind.String && kind.GetString()=="begin" && d.TryGetProperty("index",out var idx) && idx.ValueKind==System.Text.Json.JsonValueKind.Number && idx.TryGetInt32(out var i) && i==10;''')
    return previous.replace_once(source,'''    return Results.Ok();
});
app.Run();''','''    if(handoff) {
        var timer = System.Diagnostics.Stopwatch.StartNew();
        var release = Path.Combine(root,"action10.release");
        while(!File.Exists(release)) {
            if(timer.ElapsedMilliseconds>=2000) return Results.StatusCode(409);
            await Task.Delay(5,c.RequestAborted);
        }
        if(timer.ElapsedMilliseconds>=2000) return Results.StatusCode(409);
    }
    return Results.Ok();
});
app.Run();''')


def worker_source(source):
    # The original solver and fixture are pinned before staging. Only timing/one-shot
    # handoff instrumentation is added in the disposable copy, not algorithm changes.
    source=previous.replace_once(source,'   var clock=Stopwatch.StartNew();long alloc=GC.GetTotalAllocatedBytes(true);','''   var signal=Path.Combine("..","host","action10.release");
   using(var marker=new FileStream(signal+".tmp",FileMode.CreateNew,FileAccess.Write,FileShare.None)){marker.WriteByte(49);}
   File.Move(signal+".tmp",signal);
   long computeStart=DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
   var clock=Stopwatch.StartNew();long alloc=GC.GetTotalAllocatedBytes(true);''')
    source=previous.replace_once(source,'clock.Stop();Need(clock.Elapsed.TotalSeconds<=10,"BASELINE_WORKER_TARGET");','clock.Stop();long computeEnd=DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();Need(clock.Elapsed.TotalSeconds<=10,"BASELINE_WORKER_TARGET");')
    return previous.replace_once(source,'prep_ms=prep,pairs,negatives,elapsed_ms=clock.Elapsed.TotalMilliseconds','prep_ms=prep,pairs,negatives,compute_start_ms=computeStart,compute_end_ms=computeEnd,elapsed_ms=clock.Elapsed.TotalMilliseconds')


def stage(root,asset_dir):
    host,solver=previous.stage(root,asset_dir)
    p=host/'Program.cs'
    if p.read_text(encoding='utf-8')!=original.HOST:raise ValueError('HOST_SOURCE_ANCHOR')
    p.write_text(host_source(),encoding='utf-8')
    p=solver/'Baseline.cs';raw=p.read_bytes()
    import hashlib
    import joint_components as components
    if hashlib.sha256(raw).hexdigest()!=components.SOLVER_PINS['Baseline.cs']:raise ValueError('SOLVER_SOURCE_PIN')
    p.write_text(worker_source(raw.decode('utf-8')),encoding='utf-8')
    return host,solver


def compute_interval(measured,process_start,process_end):
    a,b=measured.get('compute_start_ms'),measured.get('compute_end_ms');elapsed=measured.get('elapsed_ms')
    if type(a) is not int or type(b) is not int or not previous.number(elapsed) or not process_start-1<=a<b<=process_end+1 or abs((b-a)-elapsed)>50:raise ValueError('SOLVER_CLOCK')
    # Integer UTC millisecond timestamps: use conservative interior for overlap.
    if a+1>=b:raise ValueError('SOLVER_CLOCK')
    return [a+1,b]


class Regression(unittest.TestCase):
    def test_host(self):
        h=host_source();self.assertIn('seq==21',h);self.assertIn('i==10',h);self.assertIn('ElapsedMilliseconds>=2000',h);self.assertIn('Task.Delay(5,c.RequestAborted)',h)
        for gate in ('MaxRequestBodySize = 4096','seq>=204','c.Request.Headers.Origin','connect-src \'self\'','127.0.0.1'):self.assertIn(gate,h)
        self.assertEqual(h.count('File.AppendAllText'),1)
    def test_worker(self):
        source='   var clock=Stopwatch.StartNew();long alloc=GC.GetTotalAllocatedBytes(true);\nclock.Stop();Need(clock.Elapsed.TotalSeconds<=10,"BASELINE_WORKER_TARGET");\nprep_ms=prep,pairs,negatives,elapsed_ms=clock.Elapsed.TotalMilliseconds'
        w=worker_source(source);self.assertIn('File.Move(signal+".tmp",signal)',w);self.assertIn('compute_start_ms=computeStart',w);self.assertNotIn('Sleep',w)
        with self.assertRaisesRegex(ValueError,'BROWSER_SOURCE_ANCHOR'):worker_source('bad')
    def test_stage(self):
        import hashlib
        import joint_components as components
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'Program.cs').write_text(original.HOST,encoding='utf-8');source='   var clock=Stopwatch.StartNew();long alloc=GC.GetTotalAllocatedBytes(true);\nclock.Stop();Need(clock.Elapsed.TotalSeconds<=10,"BASELINE_WORKER_TARGET");\nprep_ms=prep,pairs,negatives,elapsed_ms=clock.Elapsed.TotalMilliseconds';(p/'Baseline.cs').write_bytes(source.encode())
            with patch.object(previous,'stage',return_value=(p,p)),patch.dict(components.SOLVER_PINS,{'Baseline.cs':hashlib.sha256(source.encode()).hexdigest()}):
                self.assertEqual(stage(p,None),(p,p));self.assertEqual((p/'Program.cs').read_text(encoding='utf-8'),host_source());self.assertEqual((p/'Baseline.cs').read_text(encoding='utf-8'),worker_source(source))
    def test_compute_interval(self):
        self.assertEqual(compute_interval({'compute_start_ms':101,'compute_end_ms':180,'elapsed_ms':79},100.1,181),[102,180])
        for a,b,e in ((99,180,81),(101,101,0),(101,182,81),(101,180,1)):
            with self.assertRaisesRegex(ValueError,'SOLVER_CLOCK'):compute_interval({'compute_start_ms':a,'compute_end_ms':b,'elapsed_ms':e},100.1,180)


if __name__=='__main__':unittest.main(verbosity=2)
