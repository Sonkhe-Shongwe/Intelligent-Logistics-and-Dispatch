// D214 connected only these two fixed routes; D227 updates the compile admission binding.
// No ordinary runtime or physical activation is authorised by compilation.
// Runtime requires separate approval and an independently pinned local descriptor.
using System.Diagnostics;
using System.Globalization;
using System.Text.Json;

internal static class LocalRecoveryEntry
{
    const string Operation="LAP-P019-LOCAL-PHYSICAL-01";
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static string Failure(Exception e)=>e is OperationCanceledException?"SESSION_TIMEOUT":
        e is InvalidOperationException&&System.Text.RegularExpressions.Regex.IsMatch(e.Message,"^[A-Z][A-Z0-9_]{2,80}$")?e.Message:"LOCAL_ACTIVATION_HELD";

    internal static bool IsFixedRoute(string[] args)=>args.Length>0&&
        (args[0]=="--local-proof"||args[0]=="--local-proof-child");

    internal static async Task<int> Dispatch(string[] args)
    {
        if(args.Length==3&&args[0]=="--local-proof"&&args[1]==Operation)
            return await Parent(args[2]);
        if(args.Length==5&&args[0]=="--local-proof-child"&&args[2]==Operation&&
            (args[1]=="original"||args[1]=="restored")&&int.TryParse(args[4],NumberStyles.None,CultureInfo.InvariantCulture,out var pid)&&pid>0)
            return await Child(args[1],args[3],pid);
        return 2;
    }

    static async Task<int> Parent(string hash)
    {
        LocalRecoveryAdmission.Prepared? p=null;
        bool reserved=false;
        var clock=new Stopwatch();
        try{
            p=LocalRecoveryAdmission.Load(Operation,hash,true);
            LocalRecoveryAdmission.Reserve(p);reserved=true;
            // Connected TLS admission is preparation, prior to the 15-minute
            // physical proof clock. Failure consumes the physical reservation.
            LocalRecoveryAdmission.CheckConnectedCertificate(p.Input.CertificateHash);
            clock.Start();
            var result=await LocalRecoveryForeground.Run(p.Input);
            clock.Stop();
            if(clock.ElapsedMilliseconds>900000)
                result=new("HELD","SESSION_TIMEOUT",result.Evidence);
            LocalRecoveryAdmission.Finish(p,result,clock.ElapsedMilliseconds);
            return result.Status=="REVIEW_REQUIRED"?0:2;
        }catch(Exception e){
            if(reserved&&p is not null){
                // Never overwrite an existing terminal result, even on a write failure.
                try{LocalRecoveryAdmission.Finish(p,new("HELD",Failure(e),Array.Empty<object>()),clock.ElapsedMilliseconds);}
                catch{/* Reservation without terminal receipt is UNKNOWN, not retry authority. */}
            }
            Console.WriteLine("LAP_LOCAL_HELD "+Failure(e));
            return 2;
        }
    }

    static async Task<int> Child(string lane,string hash,int pid)
    {
        try{
            var p=LocalRecoveryAdmission.Load(Operation,hash,false);
            using var parent=Process.GetProcessById(pid);
            Need(pid!=Environment.ProcessId&&!parent.HasExited,"PARENT_PROCESS");
            LocalRecoveryProcess.Admit(LocalRecoveryProcess.Observe(parent),p.Input.Sid,p.Input.Session);
            Need(string.Equals(parent.MainModule?.FileName,Environment.ProcessPath,StringComparison.OrdinalIgnoreCase),"PARENT_APPHOST");
            var reservation=Path.Combine(p.Input.Root,"physical-started.json");
            using var json=JsonDocument.Parse(File.ReadAllBytes(reservation));
            var e=json.RootElement;
            var age=DateTimeOffset.UtcNow-e.GetProperty("started_utc").GetDateTimeOffset();
            Need(e.GetProperty("operation").GetString()==Operation&&e.GetProperty("descriptor_hash").GetString()==hash&&
                e.GetProperty("parent_pid").GetInt32()==pid&&e.GetProperty("state").GetString()=="RESERVED_NO_REPLAY"&&
                age>=TimeSpan.Zero&&age<=TimeSpan.FromMinutes(20)&&!File.Exists(Path.Combine(p.Input.Root,"physical-result.json")),"PARENT_RESERVATION");
            // The child also waits on the fixed START handshake after its own token check.
            return await LocalRecoveryForeground.DispatchChild(p.Input,lane);
        }catch(Exception e){
            Console.WriteLine(JsonSerializer.Serialize(new{stage="HELD",code=Failure(e)}));
            return 2;
        }
    }
}
