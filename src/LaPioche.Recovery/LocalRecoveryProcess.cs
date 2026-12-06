// D211 source preparation only. No reachable application entry point.
// Reuse the D208 owned-process protocol and independent fixture oracle.
// Program.SourceOnly remains unchanged; separate activation is mandatory.
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text.Json;
using Microsoft.Win32.SafeHandles;

internal static class LocalRecoveryProcess
{
    internal sealed record Token(string Sid,int Session,int Integrity,bool Elevated);
    const string ChildSwitch="--local-proof-child";
    const string AppHost="RecoveryProof.exe";
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static string Hash(string path){using var f=File.OpenRead(path);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}

    [DllImport("advapi32.dll",SetLastError=true)]
    [return:MarshalAs(UnmanagedType.Bool)]
    static extern bool OpenProcessToken(IntPtr process,uint access,out SafeAccessTokenHandle token);
    [DllImport("advapi32.dll",SetLastError=true)]
    [return:MarshalAs(UnmanagedType.Bool)]
    static extern bool GetTokenInformation(SafeAccessTokenHandle token,int kind,IntPtr buffer,int length,out int returned);

    // D236: fixed-size native queries; no null-buffer sizing probe.
    // TokenInformationClass values are from the Windows SDK TOKEN_INFORMATION_CLASS.
    const int TokenSessionId=12,TokenElevation=20,TokenIntegrityLevel=25;
    static int Query(SafeAccessTokenHandle token,int kind,IntPtr buffer,int capacity)
    {
        bool ok=GetTokenInformation(token,kind,buffer,capacity,out int actual);
        int error=Marshal.GetLastPInvokeError();
        if(!ok||actual<=0||actual>capacity)
            throw new InvalidOperationException($"TOKEN_QUERY_{kind}_ERROR_{(ok?0:error)}_SIZE_{actual}_CAP_{capacity}");
        return actual;
    }
    static int Dword(SafeAccessTokenHandle token,int kind)
    {
        var p=Marshal.AllocHGlobal(sizeof(int));
        try{
            int actual=Query(token,kind,p,sizeof(int));
            Need(actual==sizeof(int),$"TOKEN_QUERY_{kind}_SIZE_{actual}");
            return Marshal.ReadInt32(p);
        }finally{Marshal.FreeHGlobal(p);}
    }
    static int Integrity(SafeAccessTokenHandle token)
    {
        // x64 SID_AND_ATTRIBUTES is 16 bytes; a SID is at most 68 bytes.
        // Allocate a bounded aligned buffer and validate the embedded pointer before reading.
        const int header=16,capacity=256;
        var p=Marshal.AllocHGlobal(capacity);
        try{
            int actual=Query(token,TokenIntegrityLevel,p,capacity);
            Need(actual>=header+8,$"TOKEN_QUERY_25_SIZE_{actual}");
            var sid=Marshal.ReadIntPtr(p);
            long address=sid.ToInt64(),baseAddress=p.ToInt64();
            Need(address>=baseAddress+header&&address<=baseAddress+actual-8,"TOKEN_INTEGRITY_POINTER");
            int count=Marshal.ReadByte(sid,1);
            Need(Marshal.ReadByte(sid)==1&&count==1,"TOKEN_INTEGRITY_SID_SHAPE");
            int bytes=8+4*count;
            Need(address<=baseAddress+actual-bytes,"TOKEN_INTEGRITY_SID_BOUNDS");
            var copy=new byte[bytes];Marshal.Copy(sid,copy,0,bytes);
            var label=new SecurityIdentifier(copy,0).Value;
            Need(label.StartsWith("S-1-16-",StringComparison.Ordinal),"TOKEN_INTEGRITY_LABEL");
            return int.Parse(label.AsSpan(7),System.Globalization.CultureInfo.InvariantCulture);
        }finally{Marshal.FreeHGlobal(p);}
    }
    // Native observation is independent of privilege admission so the hosted CI
    // runner can test the real Windows queries even when its token is elevated.
    static (Token Value,bool IsAdministrator) ReadToken(Process process)
    {
        Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess,"WINDOWS_X64");
        bool opened=OpenProcessToken(process.Handle,0x0008,out var token);
        int error=Marshal.GetLastPInvokeError();
        using(token){
            Need(opened&&!token.IsInvalid,$"TOKEN_OPEN_ERROR_{error}");
            using var identity=new WindowsIdentity(token.DangerousGetHandle());
            var sid=identity.User?.Value??throw new InvalidOperationException("TOKEN_USER");
            int il=Integrity(token);
            int session=Dword(token,TokenSessionId);
            int elevated=Dword(token,TokenElevation);
            Need(session==process.SessionId&&elevated is 0 or 1,"TOKEN_SESSION");
            // TOKEN_QUERY only: WindowsPrincipal.IsInRole on this primary token
            // can require TOKEN_DUPLICATE internally. Use the framework's enabled
            // group enumeration instead (disabled and deny-only groups excluded).
            var groups=identity.Groups??throw new InvalidOperationException("TOKEN_GROUPS");
            const string administrators="S-1-5-32-544";
            bool admin=sid==administrators||groups.Any(group=>group.Value==administrators);
            return (new Token(sid,session,il,elevated!=0),admin);
        }
    }
    internal static Token Observe(Process process)
    {
        var observed=ReadToken(process);
        Need(!observed.IsAdministrator,"ADMIN_TOKEN");
        return observed.Value;
    }
    // Called only from the existing guarded synthetic CI entry, never from the preview.
    internal static void VerifyTokenQueries()
    {
        using var self=Process.GetCurrentProcess();
        using var identity=WindowsIdentity.GetCurrent();
        var observed=ReadToken(self);
        var t=observed.Value;
        Need(t.Sid==identity.User?.Value&&t.Session==self.SessionId&&t.Integrity>=0,"D236_NATIVE_IDENTITY");
        Need(observed.IsAdministrator==new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator),"D236_NATIVE_ADMIN");
        Console.WriteLine("D236_TOKEN_PASS T01_NATIVE_INTEGRITY_SESSION_ELEVATION");
        if(observed.IsAdministrator){
            bool denied=false;
            try{_=Observe(self);}catch(InvalidOperationException e) when(e.Message=="ADMIN_TOKEN"){denied=true;}
            Need(denied,"D236_ADMIN_NOT_DENIED");
        }else Need(Observe(self)==t,"D236_NATIVE_OBSERVE");
        Console.WriteLine("D236_TOKEN_PASS T02_NATIVE_ADMIN_POLICY");
        const string sid="S-1-5-21-1-2-3-1001";
        var medium=new Token(sid,1,0x2000,false);
        Admit(medium,sid,1);
        foreach(var denied in new[]{medium with{Integrity=0x1000},medium with{Integrity=0x3000},medium with{Elevated=true},medium with{Session=0},medium with{Session=2},medium with{Sid="S-1-5-21-1-2-3-1002"}}){
            bool rejected=false;
            try{Admit(denied,sid,1);}catch(InvalidOperationException e) when(e.Message=="MEDIUM_IDENTITY"){rejected=true;}
            Need(rejected,"D236_POLICY_NEGATIVE");
        }
        Console.WriteLine("D236_TOKEN_PASS T03_MEDIUM_POLICY_POSITIVE_NEGATIVES");
    }
    internal static void Admit(Token actual,string expectedSid,int expectedSession)
    {
        // Same bounded medium interval used in the historical D194 token check.
        Need(actual.Sid==expectedSid&&actual.Session==expectedSession&&actual.Session>0
            &&actual.Integrity>=0x2000&&actual.Integrity<0x3000&&!actual.Elevated,"MEDIUM_IDENTITY");
    }
    static string FixedHost(string expectedHash)
    {
        var path=Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,AppHost));
        Need(expectedHash.Length==64&&expectedHash.All(Uri.IsHexDigit),"APPHOST_PIN");
        Need(string.Equals(path,Environment.ProcessPath,StringComparison.OrdinalIgnoreCase),"DIRECT_APPHOST");
        for(string? cursor=path;cursor is not null;cursor=Path.GetDirectoryName(cursor)){
            Need((File.GetAttributes(cursor)&FileAttributes.ReparsePoint)==0,"APPHOST_REPARSE");
        }
        Need(Hash(path)==expectedHash,"APPHOST_HASH");
        return path;
    }
    static void CheckRuntime()
    {
        Need(System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription==".NET 10.0.15","RUNTIME_IDENTITY");
    }
    static void CheckLane(string lane)=>Need(lane is "original" or "restored","LOCAL_LANE");

    // Called by a future separately admitted fixed child entry, before any host/data action.
    // The pipe carries only a fixed admission word, never a password, token or certificate.
    internal static async Task AwaitAdmission(string lane,string expectedSid,int expectedSession)
    {
        CheckLane(lane);CheckRuntime();
        using var self=Process.GetCurrentProcess();
        Admit(Observe(self),expectedSid,expectedSession);
        Need(Console.IsInputRedirected&&Console.IsOutputRedirected,"LOCAL_PIPE");
        Console.WriteLine(JsonSerializer.Serialize(new{stage="TOKEN_READY",pid=Environment.ProcessId}));
        using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(10));
        Need(await Console.In.ReadLineAsync(timeout.Token)=="START","LOCAL_ADMISSION");
    }

    // The caller must first admit the complete publish inventory, private activation
    // identity, current process safety, certificate and private lane roots.
    // No caller or command-line dispatcher is installed by this preparation.
    internal sealed class OwnedChild : IAsyncDisposable
    {
        internal Process Child {get;}
        readonly Task<string> errors;
        internal bool ForcedCleanup {get;private set;}
        internal bool ExitConfirmed {get;private set;}
        OwnedChild(Process child){Child=child;errors=child.StandardError.ReadToEndAsync();}
        internal static async Task<OwnedChild> Start(string lane,string expectedSid,int expectedSession,string expectedAppHostHash,string operation,string descriptorHash,CancellationToken budget=default)
        {
            budget.ThrowIfCancellationRequested();CheckLane(lane);CheckRuntime();
            using var self=Process.GetCurrentProcess();
            Admit(Observe(self),expectedSid,expectedSession);
            var exe=FixedHost(expectedAppHostHash);
            var info=new ProcessStartInfo(exe){
                UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,
                RedirectStandardOutput=true,RedirectStandardError=true,WorkingDirectory=AppContext.BaseDirectory
            };
            info.ArgumentList.Add(ChildSwitch);info.ArgumentList.Add(lane);
            info.ArgumentList.Add(operation);info.ArgumentList.Add(descriptorHash);
            info.ArgumentList.Add(Environment.ProcessId.ToString(System.Globalization.CultureInfo.InvariantCulture));
            var child=Process.Start(info)??throw new InvalidOperationException("LOCAL_CHILD_START");
            var owned=new OwnedChild(child);
            try{
                Admit(Observe(child),expectedSid,expectedSession);
                var ready=await owned.Read("TOKEN_READY",10,budget);
                Need(ready.GetProperty("pid").GetInt32()==child.Id&&child.Id!=Environment.ProcessId,"LOCAL_CHILD_PID");
                Admit(Observe(child),expectedSid,expectedSession);
                await child.StandardInput.WriteLineAsync("START".AsMemory(),budget);
                await child.StandardInput.FlushAsync(budget);
                return owned;
            }catch{await owned.DisposeAsync();throw;}
        }
        internal async Task<JsonElement> Read(string stage,int seconds=30,CancellationToken budget=default)
        {
            using var timeout=CancellationTokenSource.CreateLinkedTokenSource(budget);
            timeout.CancelAfter(TimeSpan.FromSeconds(seconds));
            var line=await Child.StandardOutput.ReadLineAsync(timeout.Token);
            Need(line is not null&&line.Length<=65536,"LOCAL_CHILD_OUTPUT");
            using var json=JsonDocument.Parse(line!);
            var result=json.RootElement.Clone();
            Need(result.GetProperty("stage").GetString()==stage,"LOCAL_CHILD_STAGE");
            return result;
        }
        internal async Task<JsonElement> Command(string command,CancellationToken budget=default)
        {
            string stage=command switch{
                "SNAPSHOT"=>"SNAPSHOT","BACKUP"=>"BACKUP","STOP"=>"STOPPING",
                _=>throw new InvalidOperationException("LOCAL_CONTROL")
            };
            await Child.StandardInput.WriteLineAsync(command.AsMemory(),budget);
            await Child.StandardInput.FlushAsync(budget);
            return await Read(stage,30,budget);
        }
        internal async Task<State> Ready(bool fresh,State expected,int seconds=30,CancellationToken budget=default)
        {
            Need(seconds>=1&&seconds<=(fresh?120:30),"LOCAL_READY_TIMEOUT");
            var ready=await Read("READY",seconds,budget);
            var state=CiSynthetic.LocalProofReadState(ready);
            Need(ready.GetProperty("pid").GetInt32()==Child.Id&&Child.Id!=Environment.ProcessId
                &&ready.GetProperty("fresh").GetBoolean()==fresh&&state==expected,"LOCAL_READY");
            return state;
        }
        internal async Task<State> Stop(CancellationToken budget=default)
        {
            var state=CiSynthetic.LocalProofReadState(await Command("STOP",budget));
            var stopped=await Read("STOPPED",15,budget);
            Need(stopped.GetProperty("pid").GetInt32()==Child.Id,"LOCAL_STOP_PID");
            using var timeout=CancellationTokenSource.CreateLinkedTokenSource(budget);
            timeout.CancelAfter(TimeSpan.FromSeconds(15));
            await Child.WaitForExitAsync(timeout.Token);
            ExitConfirmed=Child.HasExited;
            Need(ExitConfirmed&&Child.ExitCode==0&&string.IsNullOrWhiteSpace(await errors.WaitAsync(timeout.Token)),"LOCAL_CHILD_EXIT");
            return state;
        }
        public async ValueTask DisposeAsync()
        {
            try{
                if(!Child.HasExited){
                    // Emergency owned-child cleanup is not a graceful acceptance result.
                    ForcedCleanup=true;
                    Child.Kill(true);
                    using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(10));
                    await Child.WaitForExitAsync(timeout.Token);
                }
                ExitConfirmed=Child.HasExited;
                Need(ExitConfirmed,"LOCAL_CHILD_EXIT_UNKNOWN");
            }finally{Child.Dispose();}
        }
    }
}

internal static partial class CiSynthetic
{
    // Reuse the D208 independent oracle and state decoding without copying
    // the hosted launcher, temporary PFX, bypass client or execution gates.
    internal static State LocalProofReadState(JsonElement e)=>ReadState(e);
    internal static State LocalProofExpected(string fixtureHash,string actor,int cursor)=>Expected(fixtureHash,actor,cursor);
}
