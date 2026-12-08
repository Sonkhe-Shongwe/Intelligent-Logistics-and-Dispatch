// D228 compile-only successor binding. Physical activation still requires separate approval.
using System.Diagnostics;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Security.Principal;
using System.Text.Json;

internal static class LocalRecoveryAdmission
{
    internal sealed record Descriptor(string Operation,string SourceSha,string ActivationSha,
        string Sid,int Session,string CertificateHash,int Port,string CompileOperation,string CompileActivationSha,string CompileReceiptHash,
        string CurrentSafetyReceiptHash,Dictionary<string,string> Outputs);
    internal sealed record Prepared(Descriptor Binding,LocalRecoveryForeground.Admission Input,string DescriptorHash);
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static bool Hex(string? s,int length)=>s is not null&&s.Length==length&&s.All(c=>c is >= '0' and <= '9' or >= 'a' and <= 'f');
    static string Hash(string p){using var f=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    static void Private(string path,string sid,bool root=false)
    {
        for(string? p=Path.GetFullPath(path);p is not null;p=Path.GetDirectoryName(p))
            Need((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0,"ADMISSION_REPARSE");
        FileSystemSecurity acl=Directory.Exists(path)?new DirectoryInfo(path).GetAccessControl():new FileInfo(path).GetAccessControl();
        var owner=acl.GetOwner(typeof(SecurityIdentifier))?.Value;
        Need(owner==sid||(!root&&(owner=="S-1-5-18"||owner=="S-1-5-32-544")),"ADMISSION_OWNER");
        var rules=acl.GetAccessRules(true,true,typeof(SecurityIdentifier)).Cast<FileSystemAccessRule>().ToArray();
        Need(rules.Length>0&&rules.All(r=>r.AccessControlType==AccessControlType.Allow&&
            (r.IdentityReference.Value==sid||r.IdentityReference.Value=="S-1-5-18"||(!root&&r.IdentityReference.Value=="S-1-5-32-544"))),"ADMISSION_ACL");
        if(root)Need(acl.AreAccessRulesProtected&&rules.Any(r=>r.IdentityReference.Value==sid&&(r.FileSystemRights&FileSystemRights.FullControl)==FileSystemRights.FullControl),"ADMISSION_PRIVATE_ROOT");
    }
    static IEnumerable<string> Files(string root,string sid)
    {
        Private(root,sid);
        foreach(var entry in Directory.EnumerateFileSystemEntries(root)){
            Private(entry,sid);
            if(Directory.Exists(entry)){foreach(var f in Files(entry,sid))yield return f;}
            else yield return entry;
        }
    }
    // The expected descriptor hash and operation must be established by the
    // future approved activation path, never read from the descriptor itself.
    internal static Prepared Load(string expectedOperation,string expectedHash,bool parent)
    {
        Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess,"WINDOWS_X64");
        Need(expectedOperation=="LAP-P019-LOCAL-PHYSICAL-01"&&Hex(expectedHash,64),"ACTIVATION_EXPECTATION");
        using var self=Process.GetCurrentProcess();
        var token=LocalRecoveryProcess.Observe(self);
        LocalRecoveryProcess.Admit(token,token.Sid,token.Session);
        string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),expectedOperation);
        Private(root,token.Sid,true);
        string manifest=Path.Combine(root,"activation.json");Private(manifest,token.Sid);
        using var stream=new FileStream(manifest,FileMode.Open,FileAccess.Read,FileShare.Read);
        Need(stream.Length is >0 and <=65536,"ACTIVATION_LENGTH");
        byte[] bytes=new byte[(int)stream.Length];stream.ReadExactly(bytes);
        Need(Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant()==expectedHash,"ACTIVATION_HASH");
        var d=JsonSerializer.Deserialize<Descriptor>(bytes)??throw new InvalidOperationException("ACTIVATION_JSON");
        Need(d.Operation==expectedOperation&&Hex(d.SourceSha,40)&&Hex(d.ActivationSha,40)&&d.CompileOperation=="LAP-D228-LOCAL-COMPILE-01"&&Hex(d.CompileActivationSha,40)&&Hex(d.CompileReceiptHash,64)&&Hex(d.CurrentSafetyReceiptHash,64)&&Hex(d.CertificateHash,64)&&d.Port is >=49152 and <=65535,"ACTIVATION_BINDING");
        LocalRecoveryProcess.Admit(token,d.Sid,d.Session);
        foreach(var (name,hash) in new[]{("compile-receipt.json",d.CompileReceiptHash),("current-safety.json",d.CurrentSafetyReceiptHash)}){
            var path=Path.Combine(root,name);Private(path,d.Sid);Need(Hash(path)==hash,"ACTIVATION_RECEIPT_HASH");
        }
        using var compile=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"compile-receipt.json")));
        var c=compile.RootElement;
        Need(c.GetProperty("id").GetString()==d.CompileOperation&&c.GetProperty("source_head").GetString()==d.CompileActivationSha&&
            c.GetProperty("source_sha").GetString()==d.SourceSha&&Hex(c.GetProperty("source_tree").GetString(),40)&&
            c.GetProperty("result").GetString()=="REVIEW_REQUIRED"&&c.GetProperty("stage").GetString()=="COMPLETE"&&
            c.GetProperty("admin").GetBoolean()&&c.GetProperty("archive_count").GetInt32()==13&&
            c.GetProperty("archive_bytes").GetInt64()==31104361&&c.GetProperty("build_document_count").GetInt32()==9&&
            c.GetProperty("native_hash_match").GetBoolean()&&c.GetProperty("fresh_audit").GetString()=="PASS"&&
            c.GetProperty("locked_restore").GetString()=="PASS"&&c.GetProperty("compile").GetString()=="PASS"&&
            c.GetProperty("last_exit").GetInt32()==0&&!c.GetProperty("host_started").GetBoolean()&&
            c.GetProperty("physical").GetString()=="NOT_RUN"&&c.GetProperty("historical_exit").GetString()=="UNKNOWN_PRESERVED"&&
            c.GetProperty("additional_expenditure_zar").GetInt32()==0&&c.GetProperty("elapsed_ms").GetInt64()<=900000&&
            c.GetProperty("staging_peak_bytes").GetInt64()<=536870912,"COMPILE_RECEIPT_SEMANTICS");
        var compiledAt=c.GetProperty("completed_utc").GetDateTimeOffset();
        var compileAge=DateTimeOffset.UtcNow-compiledAt;
        Need(compileAge>=TimeSpan.Zero&&compileAge<=TimeSpan.FromHours(24),"COMPILE_RECEIPT_AGE");
        var receiptOutputs=c.GetProperty("outputs").EnumerateObject().ToArray();
        Need(d.Outputs is not null&&receiptOutputs.Length==d.Outputs.Count&&receiptOutputs.All(x=>d.Outputs.TryGetValue(x.Name,out var hash)&&x.Value.GetString()==hash),"COMPILE_OUTPUT_BINDING");
        using var safety=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"current-safety.json")));
        var e=safety.RootElement;
        Need(e.GetProperty("historical_exit").GetString()=="UNKNOWN_PRESERVED"&&e.GetProperty("matching_processes").GetInt32()==0&&e.GetProperty("uninspectable_candidates").GetInt32()==0&&e.GetProperty("result").GetString()=="REVIEW_REQUIRED"&&e.GetProperty("scope").GetString()=="COMMAND_LINE_SNAPSHOT_ONLY","CURRENT_SAFETY");
        if(parent){
            var age=DateTimeOffset.UtcNow-e.GetProperty("observed_utc").GetDateTimeOffset();
            Need(age>=TimeSpan.Zero&&age<=TimeSpan.FromMinutes(10),"CURRENT_SAFETY_AGE");
            Need(!File.Exists(Path.Combine(root,"physical-started.json"))&&!File.Exists(Path.Combine(root,"physical-result.json")),"PHYSICAL_ALREADY_RESERVED");
        }
        foreach(var lane in new[]{"original","restored"}){
            var path=Path.Combine(root,lane);Private(path,d.Sid,true);
            if(parent)Need(!Directory.EnumerateFileSystemEntries(path).Any(),"ACTIVATION_LANE_NOT_EMPTY");
            else foreach(var _ in Files(path,d.Sid)){}
        }
        var publish=Path.TrimEndingDirectorySeparator(Path.GetFullPath(AppContext.BaseDirectory));
        Need(!publish.Equals(root,StringComparison.OrdinalIgnoreCase)&&!publish.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)&&!root.StartsWith(publish+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"ACTIVATION_SEPARATION");
        string[] required={"RecoveryProof.exe","RecoveryProof.dll","RecoveryProof.deps.json","RecoveryProof.runtimeconfig.json","e_sqlite3.dll","fixture.json","web/index.html","web/ui.css","web/ui.js","web/workspace-requests.js","web/workspace-projections.js"};
        var outputs=d.Outputs??throw new InvalidOperationException("OUTPUT_INVENTORY");
        Need(outputs.Count>=required.Length&&outputs.Count<=128&&required.All(outputs.ContainsKey),"OUTPUT_INVENTORY");
        var actual=new HashSet<string>(StringComparer.Ordinal);
        foreach(var file in Files(publish,d.Sid)){
            var relative=Path.GetRelativePath(publish,file).Replace('\\','/');
            Need(actual.Add(relative)&&outputs.TryGetValue(relative,out var hash)&&Hex(hash,64)&&Hash(file)==hash,"OUTPUT_BYTES");
        }
        Need(actual.SetEquals(outputs.Keys),"OUTPUT_SET");
        if(parent)Need(!System.Net.NetworkInformation.IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners().Any(p=>p.Port==d.Port),"PORT_IN_USE");
        return new Prepared(d,new(d.Sid,d.Session,outputs["RecoveryProof.exe"],root,outputs["fixture.json"],d.CertificateHash,d.Port,d.Operation,expectedHash),expectedHash);
    }

    // Future connected parent only, after separate consent. No trust modification.
    internal static void CheckConnectedCertificate(string expectedHash)
    {
        using var store=new X509Store(StoreName.My,StoreLocation.CurrentUser);
        store.Open(OpenFlags.ReadOnly|OpenFlags.OpenExistingOnly);
        var now=DateTime.Now;
        var matches=store.Certificates.Cast<X509Certificate2>().Where(c=>c.GetCertHashString(HashAlgorithmName.SHA256).Equals(expectedHash,StringComparison.OrdinalIgnoreCase)&&c.HasPrivateKey&&c.NotBefore<=now&&c.NotAfter>now).ToArray();
        Need(matches.Length==1,"TLS_IDENTITY");
        using var cert=matches[0];
        var san=cert.Extensions.Cast<X509Extension>().Where(e=>e.Oid?.Value=="2.5.29.17").ToArray();
        Need(san.Length==1&&new X509SubjectAlternativeNameExtension(san[0].RawData,san[0].Critical).EnumerateDnsNames().Any(n=>n.Equals("localhost",StringComparison.OrdinalIgnoreCase)),"TLS_LOCALHOST_SAN");
        var eku=cert.Extensions.OfType<X509EnhancedKeyUsageExtension>().ToArray();
        Need(eku.Length==1&&eku[0].EnhancedKeyUsages.Cast<Oid>().Any(o=>o.Value=="1.3.6.1.5.5.7.3.1"),"TLS_SERVER_EKU");
        using var chain=new X509Chain();
        chain.ChainPolicy.RevocationMode=X509RevocationMode.Online;
        chain.ChainPolicy.RevocationFlag=X509RevocationFlag.ExcludeRoot;
        chain.ChainPolicy.VerificationFlags=X509VerificationFlags.NoFlag;
        chain.ChainPolicy.UrlRetrievalTimeout=TimeSpan.FromSeconds(10);
        chain.ChainPolicy.DisableCertificateDownloads=true;
        chain.ChainPolicy.ApplicationPolicy.Add(new Oid("1.3.6.1.5.5.7.3.1"));
        Need(chain.Build(cert),"TLS_CHAIN");
        var challenge=RandomNumberGenerator.GetBytes(32);
        using var rsa=cert.GetRSAPrivateKey();
        if(rsa is not null){
            using var pub=cert.GetRSAPublicKey();
            Need(pub is not null&&pub.VerifyData(challenge,rsa.SignData(challenge,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1),HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1),"TLS_KEY");
        }else{
            using var ec=cert.GetECDsaPrivateKey();using var pub=cert.GetECDsaPublicKey();
            Need(ec is not null&&pub is not null&&pub.VerifyData(challenge,ec.SignData(challenge,HashAlgorithmName.SHA256),HashAlgorithmName.SHA256),"TLS_KEY");
        }
        // Ordinary browser trust remains an actual observation.
    }
    static void SaveNew(string path,object value)
    {
        var bytes=JsonSerializer.SerializeToUtf8Bytes(value);
        Need(bytes.Length<=262144,"RECEIPT_LIMIT");
        using var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None);
        f.Write(bytes);f.Flush(true);
    }
    internal static void Reserve(Prepared p)
    {
        SaveNew(Path.Combine(p.Input.Root,"physical-started.json"),new{
            operation=p.Binding.Operation,source=p.Binding.SourceSha,activation=p.Binding.ActivationSha,
            descriptor_hash=p.DescriptorHash,parent_pid=Environment.ProcessId,
            started_utc=DateTimeOffset.UtcNow,historical_exit="UNKNOWN_PRESERVED",state="RESERVED_NO_REPLAY"});
    }
    internal static void Finish(Prepared p,LocalRecoveryForeground.Result result,long elapsedMs)
    {
        Need(File.Exists(Path.Combine(p.Input.Root,"physical-started.json")),"PHYSICAL_RESERVATION");
        SaveNew(Path.Combine(p.Input.Root,"physical-result.json"),new{
            operation=p.Binding.Operation,source=p.Binding.SourceSha,activation=p.Binding.ActivationSha,
            descriptor_hash=p.DescriptorHash,compile_receipt_hash=p.Binding.CompileReceiptHash,fixture_hash=p.Input.FixtureHash,
            historical_exit="UNKNOWN_PRESERVED",status=result.Status,failure=result.Failure,elapsed_ms=elapsedMs,
            evidence=result.Evidence,cleanup="RETAINED_FOR_REVIEW",additional_expenditure_zar=0});
    }
}
