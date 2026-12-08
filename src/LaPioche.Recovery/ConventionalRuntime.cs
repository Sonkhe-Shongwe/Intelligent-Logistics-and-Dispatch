// D234 bounded fictional local preview. Existing CI and proof routes remain separate.
using System.Net.NetworkInformation;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Security.Principal;

internal static class ConventionalRuntime
{
    internal const int Port=53130;
    const string CertificateHash="c962002be905c8d06b0a58ed740b70f2bc3a17fc5e1518a504361af9b20cfc49";
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static void CheckPath(string path)
    {
        for(string? p=Path.GetFullPath(path);p is not null;p=Path.GetDirectoryName(p))
            Need((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0,"PREVIEW_REPARSE");
    }
    static void Private(string path,string sid,bool root=false)
    {
        CheckPath(path);
        var acl=Directory.Exists(path)?(FileSystemSecurity)new DirectoryInfo(path).GetAccessControl():new FileInfo(path).GetAccessControl();
        var owner=acl.GetOwner(typeof(SecurityIdentifier))?.Value;
        // Windows can assign the Administrators group as the default owner of
        // files created in an elevated session. Keep the private root user-owned
        // and retain the existing user/SYSTEM-only access rules below.
        Need(owner==sid||(!root&&(owner=="S-1-5-18"||owner=="S-1-5-32-544")),"PREVIEW_OWNER");
        var rules=acl.GetAccessRules(true,true,typeof(SecurityIdentifier)).Cast<FileSystemAccessRule>().ToArray();
        Need(rules.Length>0&&rules.All(r=>r.AccessControlType==AccessControlType.Allow&&(r.IdentityReference.Value==sid||r.IdentityReference.Value=="S-1-5-18")),"PREVIEW_ACL");
        if(root)Need(acl.AreAccessRulesProtected&&rules.Any(r=>r.IdentityReference.Value==sid&&(r.FileSystemRights&FileSystemRights.FullControl)==FileSystemRights.FullControl),"PREVIEW_PRIVATE_ROOT");
    }
    static void PrivateDirectory(string path,string sid)
    {
        if(!Directory.Exists(path)){
            var acl=new DirectorySecurity();
            acl.SetOwner(new SecurityIdentifier(sid));
            acl.SetAccessRuleProtection(true,false);
            foreach(var id in new[]{sid,"S-1-5-18"})
                acl.AddAccessRule(new FileSystemAccessRule(new SecurityIdentifier(id),FileSystemRights.FullControl,InheritanceFlags.ContainerInherit|InheritanceFlags.ObjectInherit,PropagationFlags.None,AccessControlType.Allow));
            new DirectoryInfo(path).Create(acl);
        }
        Private(path,sid,true);
    }
    static void CheckTree(string path,string sid)
    {
        foreach(var entry in Directory.EnumerateFileSystemEntries(path)){
            Private(entry,sid);
            if(Directory.Exists(entry))CheckTree(entry,sid);
        }
    }
    static string Password()
    {
        Need(!Console.IsInputRedirected,"PREVIEW_INTERACTIVE_REQUIRED");
        // Generated password is shown once locally, never stored in a log or receipt.
        var password="Aa1!"+Convert.ToHexString(RandomNumberGenerator.GetBytes(16));
        Console.WriteLine("Fictional preview account: fictional-writer");
        Console.WriteLine("Save this password privately for later restarts: "+password);
        Console.WriteLine("Do not share the password or screenshot it. Press Enter when saved.");
        Need(Console.ReadLine() is not null,"PREVIEW_SEED_CANCELLED");
        return password;
    }
    internal static async Task<int> Run()
    {
        StreamWriter? log=null;
        string stage="ADMISSION";
        void Stage(string value){
            stage=value;
            log?.WriteLine(DateTimeOffset.UtcNow.ToString("o")+" "+value);
            Console.WriteLine("LaPioche preview: "+value);
            if(value=="READY"){
                Console.WriteLine("Open your ordinary browser: https://localhost:"+Port+"/");
                Console.WriteLine("Press Ctrl+C here to stop the application gracefully.");
            }
        }
        try{
            Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess,"WINDOWS_X64");
            // D239: ordinary fictional local development inherits the current Windows
            // session. Do not demand elevation or reject an already elevated session.
            using var identity=WindowsIdentity.GetCurrent();
            var sid=identity.User?.Value??throw new InvalidOperationException("TOKEN_USER");
            var local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            CheckPath(local);
            var root=Path.Combine(local,"LaPioche_LocalPreview_D234");
            PrivateDirectory(root,sid);
            // File lock prevents simultaneous preview instances without a service or controller.
            var lockPath=Path.Combine(root,"preview.lock");
            if(File.Exists(lockPath))Private(lockPath,sid);
            using var instance=new FileStream(lockPath,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None);
            var logs=Path.Combine(root,"logs");
            PrivateDirectory(logs,sid);
            var logPath=Path.Combine(logs,"startup-"+Guid.NewGuid().ToString("N")+".log");
            log=new StreamWriter(new FileStream(logPath,FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Private(logPath,sid);
            Stage("VALIDATING_LOCAL_INPUTS");
            var data=Path.Combine(root,"data");
            PrivateDirectory(data,sid);
            CheckTree(data,sid);
            var publish=Path.TrimEndingDirectorySeparator(Path.GetFullPath(AppContext.BaseDirectory));
            CheckPath(publish);
            Need(!root.StartsWith(publish+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)&&!publish.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)&&root!=publish,"PREVIEW_SEPARATION");
            var fixture=Path.Combine(publish,"fixture.json");
            var web=Path.Combine(publish,"web");
            CheckPath(fixture);CheckPath(web);
            foreach(var name in new[]{"index.html","ui.css","ui.js","workspace-requests.js","workspace-projections.js"})CheckPath(Path.Combine(web,name));
            Need(!IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners().Any(p=>p.Port==Port),"PREVIEW_PORT_IN_USE");
            Stage("VALIDATING_EXISTING_CERTIFICATE");
            LocalRecoveryAdmission.CheckConnectedCertificate(CertificateHash);
            using var store=new X509Store(StoreName.My,StoreLocation.CurrentUser);
            store.Open(OpenFlags.ReadOnly|OpenFlags.OpenExistingOnly);
            var matches=store.Certificates.Cast<X509Certificate2>().Where(c=>c.HasPrivateKey&&c.GetCertHashString(HashAlgorithmName.SHA256).Equals(CertificateHash,StringComparison.OrdinalIgnoreCase)).ToArray();
            Need(matches.Length==1,"TLS_IDENTITY");
            using var cert=matches[0];
            var fresh=!File.Exists(Path.Combine(data,"proof.db"));
            if(fresh)Need(!Directory.EnumerateFileSystemEntries(data).Any(),"PREVIEW_DATA_NOT_EMPTY");
            Stage(fresh?"FIRST_START":"REOPENING_EXISTING_DATA");
            string? password=fresh?Password():null;
            return await Program.RunHost(data,fixture,web,Port,cert,null,conventionalStage:Stage,initialPassword:password);
        }catch(Exception e){
            var code=e is InvalidOperationException&&System.Text.RegularExpressions.Regex.IsMatch(e.Message,"^[A-Z][A-Z0-9_]{2,80}$")?e.Message:e.GetType().Name;
            var line="HELD stage="+stage+" code="+code;
            try{log?.WriteLine(DateTimeOffset.UtcNow.ToString("o")+" "+line);}catch{/* Preserve original failure. */}
            Console.WriteLine(line);
            if(!Console.IsInputRedirected){Console.WriteLine("Press Enter to close. Do not retry before reviewing the failure.");Console.ReadLine();}
            return 2;
        }finally{log?.Dispose();}
    }
}
