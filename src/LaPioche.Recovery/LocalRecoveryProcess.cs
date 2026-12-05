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

    static T TokenInfo<T>(SafeAccessTokenHandle token,int kind,Func<IntPtr,T> read)
    {
        bool first=GetTokenInformation(token,kind,IntPtr.Zero,0,out int length);
        Need(!first&&Marshal.GetLastWin32Error()==122&&length>0&&length<=4096,"TOKEN_INFO_LENGTH");
        var p=Marshal.AllocHGlobal(length);
        try{
            if(!GetTokenInformation(token,kind,p,length,out int actual))throw new Win32Exception(Marshal.GetLastWin32Error());
            Need(actual>0&&actual<=length,"TOKEN_INFO_SIZE");
            return read(p);
        }finally{Marshal.FreeHGlobal(p);}
    }
    internal static Token Observe(Process process)
    {
        Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess,"WINDOWS_X64");
        if(!OpenProcessToken(process.Handle,0x0008,out var token))throw new Win32Exception(Marshal.GetLastWin32Error());
        using(token){
            using var identity=new WindowsIdentity(token.DangerousGetHandle());
            var sid=identity.User?.Value??throw new InvalidOperationException("TOKEN_USER");
            var label=TokenInfo(token,25,p=>new SecurityIdentifier(Marshal.ReadIntPtr(p)).Value);
            Need(label.StartsWith("S-1-16-",StringComparison.Ordinal),"TOKEN_INTEGRITY_LABEL");
            int il=int.Parse(label.AsSpan(7),System.Globalization.CultureInfo.InvariantCulture);
            int session=TokenInfo(token,12,p=>Marshal.ReadInt32(p));
            int elevated=TokenInfo(token,20,p=>Marshal.ReadInt32(p));
            Need(session==process.SessionId&&elevated is 0 or 1,"TOKEN_SESSION");
            Need(!new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator),"ADMIN_TOKEN");
            return new Token(sid,session,il,elevated!=0);
        }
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
