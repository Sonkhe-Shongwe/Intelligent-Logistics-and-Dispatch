// D227 reviews ordinary-browser guidance for the existing fixed local-proof controller.
// The separate runtime admission must supply exact, private, reviewed inputs.
// Existing Program.SourceOnly remains true.
using System.Diagnostics;
using System.Net;
using System.Net.NetworkInformation;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;

internal static class LocalRecoveryForeground
{
    // This is an input contract, not proof of admission. A separately reviewed
    // activation loader must validate the entire publish inventory, owner SID,
    // session, private ACLs, current process safety and ordinary HTTPS trust.
    internal sealed record Admission(string Sid,int Session,string AppHostHash,
        string Root,string FixtureHash,string CertificateHash,int Port,string Operation,string DescriptorHash);
    internal sealed record NetworkFacts(bool OsNetworkAvailable,bool ActiveGateway,bool ActiveTunnel,bool ActiveNonLoopback);
    internal sealed record Result(string Status,string? Failure,IReadOnlyList<object> Evidence);
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static string FileHash(string path){using var f=File.OpenRead(path);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    static bool Hex64(string value)=>value.Length==64&&value.All(Uri.IsHexDigit);
    static string Fixture=>Path.Combine(AppContext.BaseDirectory,"fixture.json");
    static string Web=>Path.Combine(AppContext.BaseDirectory,"web");
    const string NativePin="922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f";

    [DllImport("user32.dll",EntryPoint="MessageBoxW",CharSet=CharSet.Unicode,ExactSpelling=true)]
    static extern int MessageBox(IntPtr owner,string message,string caption,uint flags);

    static async Task Confirm(string message,CancellationToken token)
    {
        token.ThrowIfCancellationRequested();
        // A native foreground modal prompt, not another terminal or UI framework.
        // The future top-level entry must exit on timeout; the thread-pool prompt
        // is not an independent service and is not reused after a cancellation.
        int choice=await Task.Run(()=>MessageBox(IntPtr.Zero,message,
            "LaPioché Logistique | Local recovery proof",0x00000001u|0x00000040u|0x00010000u),token).WaitAsync(token);
        Need(choice==1,"OWNER_CANCELLED");
    }
    static void CheckPath(string path)
    {
        for(string? cursor=Path.GetFullPath(path);cursor is not null;cursor=Path.GetDirectoryName(cursor))
            Need((File.GetAttributes(cursor)&FileAttributes.ReparsePoint)==0,"LOCAL_REPARSE");
    }
    static void CheckAdmission(Admission a)
    {
        Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess,"WINDOWS_X64");
        using var self=Process.GetCurrentProcess();
        LocalRecoveryProcess.Admit(LocalRecoveryProcess.Observe(self),a.Sid,a.Session);
        Need(RuntimeInformation.FrameworkDescription==".NET 10.0.15","RUNTIME_IDENTITY");
        Need(Hex64(a.AppHostHash)&&Hex64(a.FixtureHash)&&Hex64(a.CertificateHash)&&a.Port is >=49152 and <=65535,"ADMISSION_IDENTITY");
        var root=Path.GetFullPath(a.Root);
        var local=Path.GetFullPath(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData));
        Need(Path.GetDirectoryName(root)?.Equals(local,StringComparison.OrdinalIgnoreCase)==true,"LOCAL_PRIVATE_ROOT");
        foreach(var path in new[]{root,Lane(a,"original"),Lane(a,"restored"),Fixture,Web})CheckPath(path);
        var publish=Path.TrimEndingDirectorySeparator(Path.GetFullPath(AppContext.BaseDirectory));
        Need(!root.Equals(publish,StringComparison.OrdinalIgnoreCase)&&!publish.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"LOCAL_SEPARATION");
        Need(FileHash(Fixture)==a.FixtureHash,"FIXTURE_HASH");
        var host=Path.Combine(publish,"RecoveryProof.exe");
        CheckPath(host);
        Need(string.Equals(Environment.ProcessPath,host,StringComparison.OrdinalIgnoreCase)&&FileHash(host)==a.AppHostHash,"APPHOST_HASH");
    }
    static string Lane(Admission a,string lane)
    {
        Need(lane is "original" or "restored","LOCAL_LANE");
        return Path.Combine(a.Root,lane);
    }
    static NetworkFacts Network()
    {
        var active=NetworkInterface.GetAllNetworkInterfaces().Where(n=>n.OperationalStatus==OperationalStatus.Up&&n.NetworkInterfaceType!=NetworkInterfaceType.Loopback).ToArray();
        bool gateway=active.Any(n=>n.GetIPProperties().GatewayAddresses.Any(g=>
            !g.Address.Equals(IPAddress.Any)&&!g.Address.Equals(IPAddress.IPv6Any)&&!IPAddress.IsLoopback(g.Address)));
        return new(NetworkInterface.GetIsNetworkAvailable(),gateway,active.Any(n=>n.NetworkInterfaceType==NetworkInterfaceType.Tunnel),active.Length!=0);
    }
    static void Connected(NetworkFacts n)=>Need(n.OsNetworkAvailable&&n.ActiveGateway,"CONNECTED_AMBIGUOUS");
    static void Offline(NetworkFacts n)=>Need(!n.OsNetworkAvailable&&!n.ActiveGateway&&!n.ActiveTunnel&&!n.ActiveNonLoopback,"OFFLINE_AMBIGUOUS");
    static State Expected(Admission a,string actor,int cursor)=>CiSynthetic.LocalProofExpected(a.FixtureHash,actor,cursor);
    static int Count(JsonElement e,string name)=>e.GetProperty("counts").TryGetProperty(name,out var n)?n.GetInt32():0;
    static async Task<JsonElement> Snapshot(LocalRecoveryProcess.OwnedChild child,State expected,CancellationToken budget)
    {
        var e=await child.Command("SNAPSHOT",budget);
        Need(CiSynthetic.LocalProofReadState(e)==expected&&e.GetProperty("keys_protected").GetBoolean(),"SNAPSHOT_ORACLE");
        return e;
    }
    static void TreeCheck(string path)
    {
        CheckPath(path);
        // Explicit traversal never follows an unadmitted directory link.
        foreach(var child in Directory.EnumerateFileSystemEntries(path)){
            CheckPath(child);
            if(Directory.Exists(child))TreeCheck(child);
        }
    }
    static string ReadActor(Admission a)
    {
        var path=Path.Combine(AppContext.BaseDirectory,"e_sqlite3.dll");
        CheckPath(path);Need(FileHash(path)==NativePin,"PARENT_NATIVE_PIN");
        CheckPath(Path.Combine(Lane(a,"original"),"proof.db"));
        SQLitePCL.Batteries_V2.Init();
        var actor=CiSynthetic.LocalProofActor(Lane(a,"original"));
        using var proc=Process.GetCurrentProcess();
        var mods=proc.Modules.Cast<ProcessModule>().Where(m=>m.ModuleName.Equals("e_sqlite3.dll",StringComparison.OrdinalIgnoreCase)).ToArray();
        Need(mods.Length==1&&Path.GetFullPath(mods[0].FileName).Equals(path,StringComparison.OrdinalIgnoreCase)&&FileHash(mods[0].FileName)==NativePin,"PARENT_NATIVE_LOADED");
        return actor;
    }

    // Future fixed child dispatcher: not reachable from Program.Main in this revision.
    // The admission is loaded independently in the future child entry, never from
    // arbitrary argv paths or parent-forwarded user credentials.
    internal static async Task<int> DispatchChild(Admission a,string lane)
    {
        CheckAdmission(a);
        string root=Lane(a,lane);
        await LocalRecoveryProcess.AwaitAdmission(lane,a.Sid,a.Session);
        using var store=new X509Store(StoreName.My,StoreLocation.CurrentUser);
        store.Open(OpenFlags.ReadOnly|OpenFlags.OpenExistingOnly);
        var now=DateTime.Now;
        var matches=store.Certificates.Cast<X509Certificate2>().Where(c=>c.GetCertHashString(HashAlgorithmName.SHA256).Equals(a.CertificateHash,StringComparison.OrdinalIgnoreCase)&&c.HasPrivateKey&&c.NotBefore<=now&&c.NotAfter>now).ToArray();
        Need(matches.Length==1,"CERTIFICATE_IDENTITY");
        using var cert=matches[0];
        // The exact certificate's SAN/EKU, trust and actual key access must have
        // been separately admitted before activation. No import or trust bypass.
        bool fresh=!File.Exists(Path.Combine(root,"proof.db"));
        Need(!fresh||lane=="original","RESTORE_FRESH");
        Need(string.IsNullOrEmpty(Environment.GetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD")),"SEED_ENVIRONMENT");
        try{
            if(fresh){
                Need(!Directory.EnumerateFileSystemEntries(root).Any(),"FRESH_LANE_NOT_EMPTY");
                var password="Aa1!"+Convert.ToHexString(RandomNumberGenerator.GetBytes(12));
                using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(90));
                await Confirm("Fictional test account: fictional-writer\n\nTemporary password: "+password+
                    "\n\nKeep it available privately for this session only. Do not save it in GitHub, a screenshot or a receipt. Select OK when ready.",timeout.Token);
                Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
            }
            return await Program.RunHost(root,Fixture,Web,a.Port,cert,null);
        }finally{Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",null);}
    }

    // Future parent entry. This returns reviewable observations, not formal
    // acceptance. No source-only call site, auto launch or provider requests.
    internal static async Task<Result> Run(Admission a)
    {
        var evidence=new List<object>();
        using var deadline=new CancellationTokenSource(TimeSpan.FromSeconds(870)); // reserve 30s for owned cleanup and final receipt
        var token=deadline.Token;
        void Budget()=>token.ThrowIfCancellationRequested();
        void Record(string stage,object observed)=>evidence.Add(new{stage,observed});
        async Task<LocalRecoveryProcess.OwnedChild> Start(string lane)
        {
            Budget();
            return await LocalRecoveryProcess.OwnedChild.Start(lane,a.Sid,a.Session,a.AppHostHash,a.Operation,a.DescriptorHash,token);
        }
        async Task Close(LocalRecoveryProcess.OwnedChild child,int pid)
        {
            try{await child.DisposeAsync();}
            finally{Record("OWNED_CLEANUP",new{pid,child.ExitConfirmed,child.ForcedCleanup});}
        }
        string url="https://localhost:"+a.Port.ToString(System.Globalization.CultureInfo.InvariantCulture);
        try{
            CheckAdmission(a);
            string original=Lane(a,"original"),restored=Lane(a,"restored");
            Need(!Directory.EnumerateFileSystemEntries(original).Any()&&!Directory.EnumerateFileSystemEntries(restored).Any(),"LANE_NOT_FRESH");
            var connected=Network();Connected(connected);
            Record("NETWORK_INITIAL",connected);
            int firstPid;
            string actor;
            State saved;
            var first=await Start("original");firstPid=first.Child.Id;
            try{
                var initial=await first.Ready(true,Expected(a,"",0),120,token);
                Budget();Record("R01_COLD_READY",new{pid=firstPid,state=initial});
                await Confirm("Open your existing ordinary browser manually at "+url+
                    ". Do not bypass a certificate warning. Sign in using the temporary fictional account. Overview shows stock and committed events; Operations directory, Fleet directory and Customers contain fictional reference lists. Open Recovery & connectivity, expand Recovery diagnostics and check denied workspace and missing CSRF rejection. Open Event ledger and commit E01 only; return to Overview, verify cursor 1 and stock 7. Select OK only after all these observations.",token);
                actor=ReadActor(a);
                var before=await Snapshot(first,Expected(a,actor,1),token);
                Need(Count(before,"login_ok")>=1&&Count(before,"read_ok")>=1&&Count(before,"scope_denied")>=1&&Count(before,"csrf_denied")>=1&&Count(before,"committed")==1,"CONNECTED_HTTP_EVIDENCE");
                Record("R01_R02_BROWSER_ATTESTED",before);

                await Confirm("Disconnect the internet manually; preserve loopback. Do not submit another transaction yet. If any other active network connection remains, cancel. Select OK after disconnecting.",token);
                var offline=Network();Offline(offline);Record("R03_OS_OFFLINE",offline);
                await Confirm("Remain offline. Sign out and sign in again. Open Event ledger, commit E02 only, then open Overview and verify cursor 2 and stock 5. Open Recovery & connectivity, verify basemap and routing unavailable, then select Record browser connectivity indication. Select OK only if all observations succeeded.",token);
                Offline(Network());
                saved=Expected(a,actor,2);
                var after=await Snapshot(first,saved,token);
                Need(Count(after,"login_ok")>Count(before,"login_ok")&&Count(after,"logout")>Count(before,"logout")&&Count(after,"committed")==2&&Count(after,"browser_offline")>Count(before,"browser_offline"),"OFFLINE_HTTP_EVIDENCE");
                Record("R04_BROWSER_ATTESTED",after);
                var backup=await first.Command("BACKUP",token);
                Need(CiSynthetic.LocalProofReadState(backup)==saved&&backup.GetProperty("integrity").GetBoolean()&&backup.GetProperty("foreign_keys").GetBoolean()&&backup.GetProperty("bytes").GetInt64()>0&&backup.GetProperty("elapsed_ms").GetInt64()>=0,"BACKUP_ORACLE");
                Record("R07_BACKUP",backup);
                Need(await first.Stop(token)==saved,"FIRST_STOP_STATE");
                Record("R05_FIRST_EXIT",new{pid=firstPid,exit=0});
            }finally{await Close(first,firstPid);}
            TreeCheck(original);TreeCheck(restored);
            Need(!Directory.EnumerateFileSystemEntries(restored).Any(),"RESTORE_NOT_EMPTY");
            var restoreClock=Stopwatch.StartNew();
            CiSynthetic.LocalProofCloneBackup(original,restored);
            restoreClock.Stop();
            var restoreCopyMs=restoreClock.ElapsedMilliseconds;
            var backupPath=Path.Combine(original,"isolated-backup.db");
            var backupHash=FileHash(backupPath);
            Offline(Network());
            var clock=Stopwatch.StartNew();
            var second=await Start("original");int secondPid=second.Child.Id;
            State final=Expected(a,actor,3);
            try{
                var ready=await second.Ready(false,saved,30,token);clock.Stop();
                Need(secondPid!=firstPid&&clock.ElapsedMilliseconds<=30000,"RESTART_PID_TIME");
                Record("R05_RESTART",new{old_pid=firstPid,new_pid=secondPid,elapsed_ms=clock.ElapsedMilliseconds,state=ready});
                await Confirm("Remain offline. Refresh the ordinary browser and sign in again. Open Recovery & connectivity and expand Recovery diagnostics. Select Replay committed E02, then Reject conflicting E03; return to Overview and verify cursor stays 2 and stock 5. Open Event ledger, commit E03 normally; return to Overview and verify cursor 3 and stock 4. Open Recovery & connectivity, select Record browser connectivity indication and select OK.",token);
                Offline(Network());
                var resumed=await Snapshot(second,final,token);
                Need(Count(resumed,"login_ok")>=1&&Count(resumed,"duplicate")>=1&&Count(resumed,"conflict")>=1&&Count(resumed,"committed")==1&&Count(resumed,"browser_offline")>=1,"REPLAY_RESUME_EVIDENCE");
                Record("R06_BROWSER_ATTESTED",resumed);
                Need(await second.Stop(token)==final,"SECOND_STOP_STATE");
                Record("R05_SECOND_EXIT",new{pid=secondPid,exit=0});
            }finally{await Close(second,secondPid);}
            var originalPath=Path.Combine(original,"proof.db");
            var originalHash=FileHash(originalPath);
            var restoreReadyClock=Stopwatch.StartNew();
            var third=await Start("restored");int thirdPid=third.Child.Id;
            try{
                Need(thirdPid!=secondPid,"RESTORE_PID");
                var restoredReady=await third.Ready(false,saved,30,token);
                restoreReadyClock.Stop();
                Record("R07_RESTORED_READY",new{pid=thirdPid,state=restoredReady,copy_elapsed_ms=restoreCopyMs,ready_elapsed_ms=restoreReadyClock.ElapsedMilliseconds});
                await Confirm("Still offline, refresh the browser and sign in to the isolated restored copy. In Overview verify cursor 2 and stock 5; open Event ledger and commit E03. Return to Overview and verify cursor 3 and stock 4. Select OK.",token);
                Offline(Network());
                var restoredFinal=await Snapshot(third,final,token);
                Need(Count(restoredFinal,"login_ok")>=1&&Count(restoredFinal,"committed")==1,"RESTORE_HTTP_EVIDENCE");
                Record("R07_RESTORE_BROWSER_ATTESTED",restoredFinal);
                await Confirm("Reconnect the internet manually. Select Refresh workspace; in Overview confirm cursor 3 and stock 4. Open Recovery & connectivity, verify basemap and routing still unavailable, then select Record browser connectivity indication. Select OK after the transition.",token);
                var reconnected=Network();Connected(reconnected);Record("R08_OS_CONNECTED",reconnected);
                var rejoined=await Snapshot(third,final,token);
                Need(Count(rejoined,"browser_online")>=1&&Count(rejoined,"committed")==1,"RECONNECT_EVIDENCE");
                Record("R08_BROWSER_ATTESTED",rejoined);
                Need(await third.Stop(token)==final,"RESTORE_STOP_STATE");
                Record("R07_RESTORE_EXIT",new{pid=thirdPid,exit=0});
            }finally{await Close(third,thirdPid);}
            Need(FileHash(originalPath)==originalHash&&FileHash(backupPath)==backupHash,"ORIGINAL_MUTATED");
            Budget();
            Record("R09_DATA_RETAINED",new{original_unchanged=true,backup_unchanged=true,cleanup="PENDING_RECEIPT_REVIEW"});
            return new("REVIEW_REQUIRED",null,evidence);
        }catch(Exception e){
            var code=e is OperationCanceledException?"SESSION_TIMEOUT":
                e is InvalidOperationException&&System.Text.RegularExpressions.Regex.IsMatch(e.Message,"^[A-Z][A-Z0-9_]{2,80}$")?e.Message:"LOCAL_PROOF_HELD";
            return new("HELD",code,evidence);
        }
    }
}
internal static partial class CiSynthetic
{
    internal static string LocalProofActor(string root)=>Actor(root);
    internal static void LocalProofCloneBackup(string original,string target)=>CloneBackup(original,target);
}
