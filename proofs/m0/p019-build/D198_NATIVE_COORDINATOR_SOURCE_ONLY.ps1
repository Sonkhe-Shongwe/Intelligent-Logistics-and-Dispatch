# D-198 native coordinator source only. No standalone activation.
throw 'SOURCE_ONLY: D198 coordinator not activated'
$D198CoordinatorSourceOnly=$true

# Existing D194/D195 definitions provide path, input lease, scratch, audit,
# platform, frozen source and receipt helpers. This is fixed process supervision,
# not a new generic execution utility. All native calls use Windows system DLLs.
function Initialize-D198Native {
    if ('Lapio164.Native198' -as [type]) { throw 'D198_NATIVE_TYPE_ALREADY_LOADED' }
    $oldTemp=$env:TEMP;$oldTmp=$env:TMP
    try {
        $env:TEMP=FixedLocal (Join-Path $scratch 'temp')
        $env:TMP=$env:TEMP
        Add-Type -Language CSharp -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Principal;
using Microsoft.Win32.SafeHandles;
[assembly: DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
namespace Lapio164 {
 public static class Native198 {
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetNamedPipeClientProcessId(SafePipeHandle p, out uint id);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetNamedPipeServerProcessId(SafePipeHandle p, out uint id);
  [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint access, bool inherit, uint id);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool CloseHandle(IntPtr h);
  [DllImport("kernel32.dll", SetLastError=true)] static extern uint WaitForSingleObject(IntPtr h,uint ms);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetExitCodeProcess(IntPtr h,out uint code);
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool OpenProcessToken(IntPtr h,uint access,out IntPtr t);
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool GetTokenInformation(IntPtr h,int kind,IntPtr p,int n,out int used);
  [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr CreateJobObject(IntPtr attr,IntPtr name);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool SetInformationJobObject(IntPtr h,int kind,ref Extended b,uint n);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool QueryInformationJobObject(IntPtr h,int kind,IntPtr p,uint n,IntPtr actual);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool AssignProcessToJobObject(IntPtr job,IntPtr p);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool IsProcessInJob(IntPtr p,IntPtr job,out bool member);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool TerminateJobObject(IntPtr h,uint code);
  [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr GetCurrentProcess();
  [DllImport("user32.dll")] static extern IntPtr GetShellWindow();
  [DllImport("user32.dll", SetLastError=true)] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
  [DllImport("crypt32.dll", SetLastError=true)] static extern bool CryptAcquireCertificatePrivateKey(IntPtr cert,uint flags,IntPtr reserved,out IntPtr key,out uint spec,out bool free);
  [DllImport("advapi32.dll", SetLastError=true)] static extern bool CryptReleaseContext(IntPtr h,uint flags);
  [DllImport("ncrypt.dll")] static extern int NCryptFreeObject(IntPtr h);
  [StructLayout(LayoutKind.Sequential)] struct Basic { public long ProcessTime,JobTime; public uint Flags; public UIntPtr Min,Max; public uint Active; public UIntPtr Affinity; public uint Priority,Scheduling; }
  [StructLayout(LayoutKind.Sequential)] struct Io { public ulong a,b,c,d,e,f; }
  [StructLayout(LayoutKind.Sequential)] struct Extended { public Basic Basic; public Io Io; public UIntPtr ProcessMemory,JobMemory,PeakProcess,PeakJob; }
  [StructLayout(LayoutKind.Sequential)] struct Accounting { public long a,b,c,d; public uint faults,total,active,terminated; }
  public sealed class Facts { public string Sid; public int Session,Integrity,Elevated; }
  static void Need(bool ok,string reason) { if(!ok) throw new InvalidOperationException(reason); }
  static IntPtr Info(IntPtr t,int kind) {
   int n; GetTokenInformation(t,kind,IntPtr.Zero,0,out n);
   Need(n>0&&n<=65536,"D198_TOKEN_SIZE");
   IntPtr p=Marshal.AllocHGlobal(n);
   if(!GetTokenInformation(t,kind,p,n,out n)){Marshal.FreeHGlobal(p);throw new InvalidOperationException("D198_TOKEN_INFO");}
   return p;
  }
  static int Number(IntPtr t,int kind){IntPtr p=Info(t,kind);try{return Marshal.ReadInt32(p);}finally{Marshal.FreeHGlobal(p);}}
  public static Facts Token(IntPtr process){
   IntPtr t;Need(OpenProcessToken(process,8,out t),"D198_OPEN_TOKEN");
   try{
    Facts f=new Facts();using(WindowsIdentity id=new WindowsIdentity(t)){f.Sid=id.User.Value;}
    f.Session=Number(t,12);f.Elevated=Number(t,20);
    IntPtr p=Info(t,25);try{string sid=new SecurityIdentifier(Marshal.ReadIntPtr(p)).Value;f.Integrity=int.Parse(sid.Substring(sid.LastIndexOf('-')+1));}finally{Marshal.FreeHGlobal(p);}
    return f;
   }finally{CloseHandle(t);}
  }
  public static Facts Self(){return Token(GetCurrentProcess());}
  public static IntPtr Open(uint id){IntPtr h=OpenProcess(0x00101501,false,id);Need(h!=IntPtr.Zero,"D198_PROCESS_HANDLE");return h;}
  public static IntPtr Watch(uint id){IntPtr h=OpenProcess(0x00101000,false,id);Need(h!=IntPtr.Zero,"D198_PARENT_HANDLE");return h;}
  public static void Close(IntPtr h){if(h!=IntPtr.Zero)Need(CloseHandle(h),"D198_CLOSE_HANDLE");}
  public static bool Exited(IntPtr h){uint r=WaitForSingleObject(h,0);Need(r==0||r==258,"D198_PROCESS_WAIT");return r==0;}
  public static uint ExitCode(IntPtr h){uint c=0;Need(Exited(h)&&GetExitCodeProcess(h,out c),"D198_PROCESS_EXIT");return c;}
  public static uint Client(SafePipeHandle p){uint id;Need(GetNamedPipeClientProcessId(p,out id)&&id>0,"D198_PIPE_CLIENT");return id;}
  public static uint Server(SafePipeHandle p){uint id;Need(GetNamedPipeServerProcessId(p,out id)&&id>0,"D198_PIPE_SERVER");return id;}
  public static uint Shell(){uint id=0;IntPtr w=GetShellWindow();Need(w!=IntPtr.Zero&&GetWindowThreadProcessId(w,out id)!=0,"D198_SHELL_WINDOW");return id;}
  public static uint Window(IntPtr w){uint id=0;Need(w!=IntPtr.Zero&&GetWindowThreadProcessId(w,out id)!=0,"D198_WINDOW_PID");return id;}
  public static IntPtr Job(){
   IntPtr h=CreateJobObject(IntPtr.Zero,IntPtr.Zero);Need(h!=IntPtr.Zero,"D198_JOB_CREATE");
   try{
    Extended b=new Extended();b.Basic.Flags=0x2000;
    uint n=(uint)Marshal.SizeOf(typeof(Extended));Need(SetInformationJobObject(h,9,ref b,n),"D198_JOB_LIMIT");
    IntPtr p=Marshal.AllocHGlobal((int)n);try{Need(QueryInformationJobObject(h,9,p,n,IntPtr.Zero),"D198_JOB_LIMIT_QUERY");Extended a=(Extended)Marshal.PtrToStructure(p,typeof(Extended));Need(a.Basic.Flags==0x2000,"D198_JOB_FLAGS");}finally{Marshal.FreeHGlobal(p);}
    return h;
   }catch{CloseHandle(h);throw;}
  }
  public static void Assign(IntPtr j,IntPtr p){Need(AssignProcessToJobObject(j,p),"D198_JOB_ASSIGN");bool member;Need(IsProcessInJob(p,j,out member)&&member,"D198_JOB_MEMBER");}
  public static uint Active(IntPtr j){
   uint n=(uint)Marshal.SizeOf(typeof(Accounting));IntPtr p=Marshal.AllocHGlobal((int)n);
   try{Need(QueryInformationJobObject(j,1,p,n,IntPtr.Zero),"D198_JOB_QUERY");return ((Accounting)Marshal.PtrToStructure(p,typeof(Accounting))).active;}finally{Marshal.FreeHGlobal(p);}
  }
  public static void SelfQuiescent(){bool member;Need(IsProcessInJob(GetCurrentProcess(),IntPtr.Zero,out member)&&member&&Active(IntPtr.Zero)==1,"D198_JOB_NOT_QUIESCENT");}
  public static void Terminate(IntPtr j){Need(TerminateJobObject(j,1),"D198_JOB_TERMINATE");}
  public static void Key(IntPtr cert){
   IntPtr key;uint spec;bool free;
   Need(CryptAcquireCertificatePrivateKey(cert,0x1004c,IntPtr.Zero,out key,out spec,out free),"D198_TLS_KEY_ACCESS");
   try{Need(key!=IntPtr.Zero&&free&&(spec==1||spec==2||spec==0xffffffff),"D198_TLS_KEY_NOT_OWNED");}
   finally{if(key!=IntPtr.Zero&&free)Need(spec==0xffffffff?NCryptFreeObject(key)==0:CryptReleaseContext(key,0),"D198_TLS_KEY_RELEASE");}
  }
 }
}
'@ -ReferencedAssemblies @('System.Core.dll') -ErrorAction Stop
    } finally { $env:TEMP=$oldTemp;$env:TMP=$oldTmp }
}

function Assert-D198Medium($parent,$child) {
    if ($parent.Elevated -ne 1 -or $parent.Integrity -lt 12288 -or $child.Elevated -ne 0 -or
        $child.Integrity -lt 8192 -or $child.Integrity -ge 12288 -or
        $child.Session -ne $parent.Session -or $child.Sid -cne $parent.Sid) { throw 'D198_MEDIUM_TOKEN' }
}

function Read-D198Frame($pipe,[int]$length,[int]$seconds) {
    if ($length -lt 1 -or $length -gt 128) { throw 'D198_FRAME_SCOPE' }
    $clock=[Diagnostics.Stopwatch]::StartNew()
    $data=[byte[]]::new($length);$at=0
    while($at -lt $length) {
        $task=$pipe.ReadAsync($data,$at,$length-$at)
        while(-not $task.Wait(250)) {
            Need-Time
            if ($clock.Elapsed.TotalSeconds -ge $seconds) {throw 'D198_FRAME_TIMEOUT'}
        }
        $n=$task.GetAwaiter().GetResult()
        if ($n -le 0) {throw 'D198_PIPE_CLOSED'}
        $at+=$n
    }
    return [Text.Encoding]::ASCII.GetString($data)
}
function Write-D198Frame($pipe,[string]$text) {
    if ($text -cnotmatch '^[A-Za-z0-9]{1,128}$') {throw 'D198_FRAME_SCOPE'}
    $b=[Text.Encoding]::ASCII.GetBytes($text)
    $task=$pipe.WriteAsync($b,0,$b.Length)
    $clock=[Diagnostics.Stopwatch]::StartNew()
    while(-not $task.Wait(250)){Need-Time;if($clock.Elapsed.TotalSeconds -ge 10){throw 'D198_PIPE_WRITE_TIMEOUT'}}
    [void]$task.GetAwaiter().GetResult()
}

function Start-D198ExplorerBootstrap([string]$psExe,[string]$entry,[string]$entrySha,[string]$pipeName,[string]$configSha,[int]$parentPid) {
    # No user-supplied executable, arbitrary argument, runas or policy switch.
    if ($pipeName -cnotmatch '^LapioP019_[a-f0-9]{32}$' -or $entrySha -cnotmatch '^[a-f0-9]{64}$' -or $configSha -cnotmatch '^[a-f0-9]{64}$' -or $parentPid -ne $PID) {throw 'D198_LAUNCH_SCOPE'}
    $psExe=FixedLocal $psExe;$entry=FixedLocal $entry
    if ((Hash-File $entry 'SHA256') -cne $entrySha) {throw 'D198_ENTRY_HASH'}
    $shell=[Lapio164.Native198]::Shell()
    $h=[Lapio164.Native198]::Watch($shell)
    try { Assert-D198Medium ([Lapio164.Native198]::Self()) ([Lapio164.Native198]::Token($h)) }
    finally { [Lapio164.Native198]::Close($h) }
    $app=$null;$windows=$null;$desktop=$null
    try {
        $app=New-Object -ComObject Shell.Application
        $windows=$app.Windows()
        $location=0;$unused=$null;$hwnd=0
        $desktop=$windows.FindWindowSW([ref]$location,[ref]$unused,8,[ref]$hwnd,1)
        if($null -eq $desktop -or [Lapio164.Native198]::Window([IntPtr]$hwnd) -ne $shell){throw 'D198_DESKTOP_IDENTITY'}
        $args='-NoLogo -NoProfile -NonInteractive -File "'+$entry+'" -PipeName '+$pipeName+' -ConfigSha '+$configSha+' -EntrySha '+$entrySha+' -ParentPid '+$parentPid
        $desktop.Document.Application.ShellExecute($psExe,$args,$scratch,'open',1)
        return $args
    } finally {
        foreach($obj in @($desktop,$windows,$app)){if($null -ne $obj -and [Runtime.InteropServices.Marshal]::IsComObject($obj)){[void][Runtime.InteropServices.Marshal]::ReleaseComObject($obj)}}
    }
}

function Invoke-D198FixedCommand([string]$label,[string[]]$argv,$environment,[int]$seconds) {
    # Child only. Exact fixed sequence and actual admitted executable.
    if($D198CoordinatorSourceOnly -or -not $script:D198ChildAdmitted){throw 'D198_COMMAND_NOT_ADMITTED'}
    $want=Get-D198BuildCommands $scratch
    $labels=@('sdk_version','locked_restore','compile');$caps=@(30,180,120)
    $keys=@('version','restore','build')
    $i=$script:D198CommandIndex
    if($i -ge 3 -or $label -cne $labels[$i] -or $seconds -ne $caps[$i] -or $argv.Count -ne $want[$keys[$i]].Count){throw 'D198_COMMAND_SCOPE'}
    for($j=0;$j -lt $argv.Count;$j++){if($argv[$j] -cne $want[$keys[$i]][$j] -or $argv[$j] -match '["\r\n\x00]'){throw 'D198_COMMAND_ARG'}}
    $script:D198CommandIndex++
    Need-Time
    [Lapio164.Native198]::SelfQuiescent()
    if((Hash-File $script:D198Dotnet 'SHA256') -cne $script:D198DotnetSha){throw 'D198_DOTNET_CHANGED'}
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$script:D198Dotnet
    $info.Arguments=(@($argv|ForEach-Object {'"'+$_+'"'}) -join ' ')
    $info.WorkingDirectory=FixedLocal (Join-Path $scratch 'source')
    $info.UseShellExecute=$false;$info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true;$info.RedirectStandardInput=$true
    $info.EnvironmentVariables.Clear()
    foreach($key in $environment.Keys){$info.EnvironmentVariables[$key]=[string]$environment[$key]}
    $record=[ordered]@{label=$label;started=$false;exit_confirmed=$false;exit_code=$null;descendants_quiescent=$false;warning_pattern_match=$null;log_bytes=0L;log_sha256=$null}
    $script:D198CommandRecords.Add($record)
    $logPath=FixedLocal (Join-Path $scratch ($label+'.log'))
    $log=[IO.File]::Open($logPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
    $p=$null;$clock=[Diagnostics.Stopwatch]::StartNew()
    try {
        $p=[Diagnostics.Process]::Start($info)
        if($null -eq $p){throw 'D198_COMMAND_START'}
        $record.started=$true;$p.StandardInput.Close()
        $streams=@($p.StandardOutput.BaseStream,$p.StandardError.BaseStream)
        $buffers=@([byte[]]::new(65536),[byte[]]::new(65536))
        $tasks=@($streams[0].ReadAsync($buffers[0],0,65536),$streams[1].ReadAsync($buffers[1],0,65536))
        while($null -ne $tasks[0] -or $null -ne $tasks[1] -or -not $p.HasExited){
            Need-Time
            if($clock.Elapsed.TotalSeconds -ge $seconds){throw 'D198_COMMAND_TIMEOUT'}
            [void](Scratch-Check)
            for($k=0;$k -lt 2;$k++){
                if($null -ne $tasks[$k] -and $tasks[$k].IsCompleted){
                    $n=$tasks[$k].GetAwaiter().GetResult()
                    if($n -eq 0){$tasks[$k]=$null;continue}
                    if($record.log_bytes+$n -gt 2MB){throw 'D198_COMMAND_LOG_CAP'}
                    $log.Write($buffers[$k],0,$n);$record.log_bytes+=$n
                    $tasks[$k]=$streams[$k].ReadAsync($buffers[$k],0,65536)
                }
            }
            Start-Sleep -Milliseconds 100
        }
        $record.exit_confirmed=$true;$record.exit_code=$p.ExitCode
        $log.Flush($true)
    } finally {
        $log.Dispose()
        if($null -ne $p){$p.Dispose()} # parent owns termination of the whole job on failure
    }
    $record.log_sha256=Hash-File $logPath 'SHA256'
    $text=[Text.UTF8Encoding]::new($false,$true).GetString([IO.File]::ReadAllBytes($logPath))
    $record.warning_pattern_match=($text -match '(?im)(\bNU\d{4}\b|\b(?:warning|error)\s*(?:[A-Z]+\d+\s*)?:)')
    if($record.exit_code -ne 0 -or $record.warning_pattern_match){throw 'D198_COMMAND_RESULT'}
    [Lapio164.Native198]::SelfQuiescent()
    $record.descendants_quiescent=$true
    return $text
}

function Test-D198MediumKey([string]$hash) {
    if($hash -cnotmatch '^[a-f0-9]{64}$'){throw 'D198_CERT_PIN'}
    $store=[Security.Cryptography.X509Certificates.X509Store]::new('My',[Security.Cryptography.X509Certificates.StoreLocation]::CurrentUser)
    $certs=$null
    try{
        $store.Open([Security.Cryptography.X509Certificates.OpenFlags]'ReadOnly,OpenExistingOnly')
        $certs=$store.Certificates
        if($certs.Count -gt 1024){throw 'D198_CERT_COUNT'}
        $matches=@($certs|Where-Object {(Hash-Bytes $_.RawData) -ceq $hash})
        if($matches.Count -ne 1){throw 'D198_CERT_MATCH'}
        [Lapio164.Native198]::Key($matches[0].Handle)
    }finally{if($null -ne $certs){foreach($c in $certs){$c.Dispose()}};$store.Close()}
}

# Parent owns job, private pipe, all input leases and terminal reconciliation.
# An exact composite must supply the pinned child entry, config, native worker
# and existing D194/D195 definitions. These functions cannot run standalone.
function Start-D198SupervisedBootstrap([string]$psExe,[string]$entry,[string]$entrySha,[string]$configSha,[System.Collections.IDictionary]$session) {
    if($D198CoordinatorSourceOnly){throw 'SOURCE_ONLY'}
    $session.job=[IntPtr]::Zero;$session.process=[IntPtr]::Zero
    $session.launch_requested=$false;$session.assigned=$false;$session.medium_ready=$false
    $session.pipe=$null
    Initialize-D198Native
    $session.job=[Lapio164.Native198]::Job()
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $system=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
    $acl=[IO.Pipes.PipeSecurity]::new()
    $acl.SetAccessRuleProtection($true,$false);$acl.SetOwner($sid)
    foreach($who in @($sid,$system)){
        $acl.AddAccessRule([IO.Pipes.PipeAccessRule]::new($who,[IO.Pipes.PipeAccessRights]::FullControl,[Security.AccessControl.AccessControlType]::Allow))
    }
    $name='LapioP019_'+[Guid]::NewGuid().ToString('N')
    $session.pipe=[IO.Pipes.NamedPipeServerStream]::new($name,[IO.Pipes.PipeDirection]::InOut,1,[IO.Pipes.PipeTransmissionMode]::Byte,[IO.Pipes.PipeOptions]::Asynchronous,4096,4096,$acl)
    $wait=$session.pipe.BeginWaitForConnection($null,$null)
    $session.launch_requested=$true
    $args=Start-D198ExplorerBootstrap $psExe $entry $entrySha $name $configSha $PID
    $clock=[Diagnostics.Stopwatch]::StartNew()
    while(-not $wait.AsyncWaitHandle.WaitOne(250)){Need-Time;[void](Scratch-Check);if($clock.Elapsed.TotalSeconds -ge 30){throw 'D198_BOOTSTRAP_TIMEOUT'}}
    $session.pipe.EndWaitForConnection($wait)
    $clientId=[Lapio164.Native198]::Client($session.pipe.SafePipeHandle)
    $session.process=[Lapio164.Native198]::Open($clientId)
    $facts=[Lapio164.Native198]::Token($session.process)
    Assert-D198Medium ([Lapio164.Native198]::Self()) $facts
    $actual=Get-CimInstance -ClassName Win32_Process -Filter ('ProcessId='+$clientId) -OperationTimeoutSec 10
    if($null -eq $actual -or $actual.ExecutablePath -ine $psExe -or -not $actual.CommandLine.TrimEnd().EndsWith($args,[StringComparison]::Ordinal) -or [Lapio164.Native198]::Exited($session.process)){throw 'D198_BOOTSTRAP_IDENTITY'}
    [Lapio164.Native198]::Assign($session.job,$session.process)
    $session.assigned=$true
    if([Lapio164.Native198]::Active($session.job) -ne 1){throw 'D198_JOB_INITIAL_COUNT'}
    # No application command can start before these actual identity/job checks.
    Write-D198Frame $session.pipe 'J'
    if((Read-D198Frame $session.pipe 1 30) -cne 'T'){throw 'D198_TLS_READY'}
    if([Lapio164.Native198]::Active($session.job) -ne 1 -or [Lapio164.Native198]::Exited($session.process)){throw 'D198_READY_JOB'}
    $session.medium_ready=$true
}

function Complete-D198SupervisedBootstrap($session,[string]$admissionSha) {
    if($D198CoordinatorSourceOnly -or -not $session.medium_ready -or $admissionSha -cnotmatch '^[a-f0-9]{64}$'){throw 'D198_ADMISSION_SCOPE'}
    if([Lapio164.Native198]::Exited($session.process) -or [Lapio164.Native198]::Active($session.job) -ne 1){throw 'D198_ADMISSION_JOB'}
    Write-D198Frame $session.pipe $admissionSha
    while(-not [Lapio164.Native198]::Exited($session.process)){Need-Time;[void](Scratch-Check);Start-Sleep -Milliseconds 250}
    $session.exit_code=[Lapio164.Native198]::ExitCode($session.process)
    $session.job_empty=([Lapio164.Native198]::Active($session.job) -eq 0)
    if($session.exit_code -ne 0 -or -not $session.job_empty){throw 'D198_BUILD_EXIT_OR_JOB'}
}

function Close-D198SupervisedBootstrap($session,[System.Collections.IDictionary]$receipt) {
    # Never kill an unverified PID or global process name. Unknown remains held.
    $receipt.child_exit_unknown=$session.launch_requested
    try {
        if($null -ne $session.pipe){$session.pipe.Dispose()}
        if($session.assigned){
            if([Lapio164.Native198]::Active($session.job) -ne 0){[Lapio164.Native198]::Terminate($session.job)}
            $clock=[Diagnostics.Stopwatch]::StartNew()
            while(([Lapio164.Native198]::Active($session.job) -ne 0 -or -not [Lapio164.Native198]::Exited($session.process)) -and $clock.Elapsed.TotalSeconds -lt 5){Start-Sleep -Milliseconds 100}
            $receipt.child_exit_unknown= -not ([Lapio164.Native198]::Active($session.job) -eq 0 -and [Lapio164.Native198]::Exited($session.process))
        }
    } finally {
        try{if($session.process -ne [IntPtr]::Zero){[Lapio164.Native198]::Close($session.process)}}finally{if($session.job -ne [IntPtr]::Zero){[Lapio164.Native198]::Close($session.job)}}
    }
}


# Child entry is assembled only from exact pinned function definitions by the
# final reviewed composite; the initial trusted OS script does not invoke
# .NET build/package code prior to the actual parent token/job gate.
function Invoke-D198NativeChild([string]$PipeName,[string]$ConfigSha,[string]$EntrySha,[int]$ParentPid) {
    if($D198CoordinatorSourceOnly){throw 'SOURCE_ONLY'}
    $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
    $sw=[Diagnostics.Stopwatch]::StartNew()
    $scratch=FixedLocal $PSScriptRoot
    $owned=$true
    $supervision=[ordered]@{peak_observed_scratch_bytes=0L}
    $script:D198ChildAdmitted=$false;$script:D198CommandIndex=0
    $script:D198CommandRecords=[Collections.Generic.List[object]]::new()
    $pipe=$null;$parentHandle=[IntPtr]::Zero;$cfg=$null;$rc=1
    $result=[ordered]@{operation_id='LAP-P019-BUILD-01';config_sha256=$ConfigSha;status='HELD';reason='CHILD_NOT_COMPLETED';host_started=$false;medium_tls_key_access=$false;commands=@()}
    try {
        if($PipeName -cnotmatch '^LapioP019_[a-f0-9]{32}$' -or $ConfigSha -cnotmatch '^[a-f0-9]{64}$' -or $EntrySha -cnotmatch '^[a-f0-9]{64}$' -or $ParentPid -le 0){throw 'D198_CHILD_SCOPE'}
        if((Get-ExecutionPolicy) -cne 'RemoteSigned' -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or -not [Environment]::Is64BitProcess){throw 'D198_CHILD_SHELL'}
        if((Hash-File (Join-Path $scratch 'native-child.ps1') 'SHA256') -cne $EntrySha){throw 'D198_CHILD_ENTRY'}
        $configPath=FixedLocal (Join-Path $scratch 'build-launch.json')
        if((Hash-File $configPath 'SHA256') -cne $ConfigSha){throw 'D198_CHILD_CONFIG'}
        $cfg=Read-D198Json $configPath 65536
        if($cfg.operation_id -cne $result.operation_id -or $cfg.parent_pid -ne $ParentPid -or $cfg.manifest_blob -cne $D198ManifestBlob -or $cfg.qpc_frequency -cne [string][Diagnostics.Stopwatch]::Frequency){throw 'D198_CHILD_BINDING'}
        $qpcStart=[long]$cfg.qpc_start
        if($qpcStart -le 0 -or $qpcStart -gt [Diagnostics.Stopwatch]::GetTimestamp()){throw 'D198_CHILD_CLOCK'}
        # Override local stopwatch helper with shared QPC deadline and actual
        # held parent process lifetime after connection verification.
        function Need-Time {
            if(([Diagnostics.Stopwatch]::GetTimestamp()-$qpcStart)/[double][Diagnostics.Stopwatch]::Frequency -ge 1440){throw 'WORK_DEADLINE'}
            if($parentHandle -ne [IntPtr]::Zero -and [Lapio164.Native198]::Exited($parentHandle)){throw 'D198_PARENT_EXIT'}
        }
        $pipe=[IO.Pipes.NamedPipeClientStream]::new('.',$PipeName,[IO.Pipes.PipeDirection]::InOut,[IO.Pipes.PipeOptions]::Asynchronous,[Security.Principal.TokenImpersonationLevel]::Identification)
        $pipe.Connect(30000)
        if((Read-D198Frame $pipe 1 30) -cne 'J'){throw 'D198_JOB_SIGNAL'}
        # Parent has verified this process and assigned the owned job.
        # Compile only the reviewed OS interop helper now, inside that job.
        Initialize-D198Native
        if([Lapio164.Native198]::Server($pipe.SafePipeHandle) -ne $ParentPid){throw 'D198_PIPE_SERVER_IDENTITY'}
        $parentHandle=[Lapio164.Native198]::Watch($ParentPid)
        $self=[Lapio164.Native198]::Self()
        if($self.Elevated -ne 0 -or $self.Integrity -lt 8192 -or $self.Integrity -ge 12288 -or $self.Sid -cne $cfg.owner_sid -or $self.Session -ne $cfg.owner_session){throw 'D198_CHILD_TOKEN'}
        [Lapio164.Native198]::SelfQuiescent()
        Test-D198MediumKey $cfg.cert_der_sha256
        $result.medium_tls_key_access=$true
        Write-D198Frame $pipe 'T'
        $gateSha=Read-D198Frame $pipe 64 1440
        if($gateSha -cnotmatch '^[a-f0-9]{64}$'){throw 'D198_ADMISSION_HASH'}
        $gatePath=FixedLocal (Join-Path $scratch 'build-admission.json')
        if((Hash-File $gatePath 'SHA256') -cne $gateSha){throw 'D198_ADMISSION_CHANGED'}
        $gate=Read-D198Json $gatePath 65536
        if($gate.operation_id -cne $result.operation_id -or $gate.config_sha256 -cne $ConfigSha -or $gate.entry_sha256 -cne $EntrySha -or $gate.audit_sha256 -cnotmatch '^[a-f0-9]{64}$'){throw 'D198_ADMISSION_BINDING'}
        $auditPath=FixedLocal (Join-Path $scratch 'bound-audit.json')
        if((Hash-File $auditPath 'SHA256') -cne $gate.audit_sha256){throw 'D198_AUDIT_CHANGED'}
        $audit=Read-D198Json $auditPath 1MB
        $finished=[DateTimeOffset]::Parse($audit.finished_utc,[Globalization.CultureInfo]::InvariantCulture)
        $age=([DateTimeOffset]::UtcNow-$finished).TotalSeconds
        if($audit.manifest_blob -cne $cfg.manifest_blob -or $age -lt 0 -or $age -gt 1440){throw 'D198_AUDIT_FRESHNESS'}
        $admission=[ordered]@{}
        foreach($prop in $gate.admission.PSObject.Properties){$admission[$prop.Name]=$prop.Value}
        $script:D198Dotnet=FixedLocal $cfg.dotnet_path
        $script:D198DotnetSha=$cfg.dotnet_sha256
        if([IO.Path]::GetFileName($script:D198Dotnet) -ine 'dotnet.exe' -or (Hash-File $script:D198Dotnet 'SHA256') -cne $script:D198DotnetSha){throw 'D198_DOTNET_PIN'}
        $manifest=Read-D198Bytes (Join-Path $scratch 'D194_BUILD_INPUTS.json') 65536
        $worker=[ordered]@{}
        $script:D198ChildAdmitted=$true
        Invoke-D198BuildWorker $scratch $script:D198Dotnet $manifest $admission $audit $worker
        if($script:D198CommandIndex -ne 3 -or $worker.status -cne 'REVIEW_REQUIRED'){throw 'D198_COMMAND_COVERAGE'}
        [Lapio164.Native198]::SelfQuiescent()
        $result.restore=$worker.restore;$result.output=$worker.output
        $result.status='REVIEW_REQUIRED';$result.reason='BUILD_OUTPUT_REVIEW_REQUIRED';$rc=0
    } catch {
        $result.status='HELD';$reason=$_.Exception.Message
        $result.reason=if($reason -cmatch '^[A-Z_0-9]{3,100}$'){$reason}else{'D198_CHILD_EXCEPTION'}
    } finally {
        $script:D198ChildAdmitted=$false
        $result.commands=@($script:D198CommandRecords.ToArray())
        try {
            # Do not publish a receipt from a child that never authenticated
            # the parent. Keep the parent-owned operation held in that case.
            if($parentHandle -ne [IntPtr]::Zero){
                $raw=[Text.UTF8Encoding]::new($false,$true).GetBytes(($result|ConvertTo-Json -Depth 16 -Compress))
                if($raw.Length -gt 1MB){throw 'D198_CHILD_RECEIPT_CAP'}
                $f=[IO.File]::Open((FixedLocal (Join-Path $scratch 'build-child-terminal.json')),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                try{$f.Write($raw,0,$raw.Length);$f.Flush($true)}finally{$f.Dispose()}
            }else{$rc=1}
        }catch{$rc=1}
        finally{
            if($null -ne $pipe){$pipe.Dispose()}
            if($parentHandle -ne [IntPtr]::Zero){[Lapio164.Native198]::Close($parentHandle)}
        }
    }
    return $rc
}


function Get-D198Section([string]$text,[string]$start,[string]$end) {
    $starts=[regex]::Matches($text,'(?m)^'+[regex]::Escape($start))
    $ends=[regex]::Matches($text,'(?m)^'+[regex]::Escape($end))
    if($starts.Count -ne 1 -or $ends.Count -ne 1 -or $ends[0].Index -le $starts[0].Index){throw 'D198_SECTION_IDENTITY'}
    return $text.Substring($starts[0].Index,$ends[0].Index-$starts[0].Index)
}

function New-D198ChildEntry($texts) {
    # Only these reviewed, blob-bound definitions are extracted. No old
    # Python launcher, D196 acquisition function, or arbitrary source path.
    $parts=@(
        'param([string]$PipeName,[string]$ConfigSha,[string]$EntrySha,[int]$ParentPid)'
        '$ErrorActionPreference="Stop"'
        '$D198CoordinatorSourceOnly=$false'
        (Get-D198Section $texts.archive '    function FixedLocal(' 'function Test-D194ArchiveInputs(')
        (Get-D198Section $texts.platform 'function Get-D194GitBlob(' 'function Copy-D194FrozenSource(')
        (Get-D198Section $texts.parent '    function Scratch-Check(' 'function New-D194PrivateDirectory(')
        ($texts.worker.Replace("throw 'SOURCE_ONLY: D198 native build worker not activated'","# exact child activation after parent verification").Replace('$D198WorkerSourceOnly=$true','$D198WorkerSourceOnly=$false'))
        (Get-D198Section $texts.coordinator 'function Initialize-D198Native {' 'function Start-D198ExplorerBootstrap(')
        (Get-D198Section $texts.coordinator 'function Invoke-D198FixedCommand(' 'function Start-D198SupervisedBootstrap(')
        (Get-D198Section $texts.coordinator 'function Invoke-D198NativeChild(' 'function Get-D198Section(')
        'exit (Invoke-D198NativeChild $PipeName $ConfigSha $EntrySha $ParentPid)'
    )
    $body=$parts -join [Environment]::NewLine
    if($body.Contains('Receive-D196EmbeddedPython') -or $body.Contains('Start-D194FixedLauncher') -or $body.Contains("throw 'SOURCE_ONLY:") -or $body.Length -gt 131072){throw 'D198_ENTRY_SCOPE'}
    $tokens=$null;$errors=$null
    [void][System.Management.Automation.Language.Parser]::ParseInput($body,[ref]$tokens,[ref]$errors)
    if(@($errors).Count -ne 0){throw 'D198_ENTRY_PARSE'}
    return $body
}

function Test-D198NativePlatform($pins,[System.Collections.IDictionary]$result) {
    # Explicit D198 compilation-only admission. Existing D194 .NET metadata
    # function remains unchanged; the separate Python platform flag is not used.
    Test-D194InstalledDotnet $pins $result
    if(-not $result.metadata_gate -or -not $result.dotnet_identity_gate -or $result.tools.Count -ne 14 -or $result.additional.Count -ne 6 -or $result.dotnet_sha256 -cnotmatch '^[a-f0-9]{64}$'){throw 'D198_DOTNET_METADATA'}
    $windows=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::Windows))
    $psExe=FixedLocal (Join-Path $windows 'System32\WindowsPowerShell\v1.0\powershell.exe')
    $trusted=@('S-1-5-18','S-1-5-32-544','S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464')
    $path=$psExe
    while($path){
        Check-Acl $path $trusted $trusted $false
        if($path -ieq $windows){break}
        $path=[IO.Path]::GetDirectoryName($path)
    }
    if(-not $path -or (Read-PeX64 $psExe) -cne 'AMD64_PE32_PLUS'){throw 'D198_POWERSHELL_PATH'}
    $hash=Hash-File $psExe 'SHA256'
    $sig=Get-AuthenticodeSignature -LiteralPath $psExe
    if($sig.Status -ne [System.Management.Automation.SignatureStatus]::Valid -or $null -eq $sig.SignerCertificate -or
        $sig.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false) -notin @('Microsoft Windows','Microsoft Corporation') -or (Hash-File $psExe 'SHA256') -cne $hash){throw 'D198_POWERSHELL_SIGNATURE'}
    $result.powershell_sha256=$hash
    $result.powershell_signature='VALID_MICROSOFT'
    # Scoped D198 compilation-only admission; no Python or host activation.
    $root=[IO.Path]::GetDirectoryName((FixedLocal $result.dotnet_path))
    $fxr=FixedLocal (Join-Path $root 'host\fxr')
    $core=FixedLocal (Join-Path $root 'shared\Microsoft.NETCore.App')
    foreach($dir in @($fxr,$core)){Check-Acl $dir $trusted $trusted $false}
    $fxrVersions=@()
    foreach($dir in @(Get-ChildItem -LiteralPath $fxr -Directory -Force)){
        [void](FixedLocal $dir.FullName)
        if($dir.Name -cnotmatch '^\d+\.\d+\.\d+$'){throw 'D198_HOSTFXR_SELECTION'}
        $fxrVersions+=[version]$dir.Name
    }
    $runtimeVersions=@()
    foreach($dir in @(Get-ChildItem -LiteralPath $core -Directory -Force)){
        [void](FixedLocal $dir.FullName)
        if($dir.Name -match '^10\.0\.'){
            if($dir.Name -cnotmatch '^10\.0\.\d+$'){throw 'D198_RUNTIME_SELECTION'}
            $runtimeVersions+=[version]$dir.Name
        }
    }
    if($fxrVersions.Count -lt 1 -or $runtimeVersions.Count -lt 1 -or
        ($fxrVersions|Sort-Object -Descending|Select-Object -First 1) -ne [version]$pins.runtime -or
        ($runtimeVersions|Sort-Object -Descending|Select-Object -First 1) -ne [version]$pins.runtime){throw 'D198_RUNTIME_SELECTION'}
    $sdk=FixedLocal (Join-Path $root ('sdk\'+$pins.sdk))
    $configs=@()
    foreach($rel in @('dotnet.runtimeconfig.json','MSBuild.runtimeconfig.json','Roslyn\bincore\csc.runtimeconfig.json')){
        $config=FixedLocal (Join-Path $sdk $rel)
        Check-Acl $config $trusted $trusted $false
        $before=Hash-File $config 'SHA256'
        $opts=(Read-D198Json $config 65536).runtimeOptions
        $frameworks=@()
        if($null -ne $opts.PSObject.Properties['framework']){$frameworks+=@($opts.framework)}
        if($null -ne $opts.PSObject.Properties['frameworks']){$frameworks+=@($opts.frameworks)}
        if($frameworks.Count -ne 1 -or $frameworks[0].name -cne 'Microsoft.NETCore.App' -or
            $frameworks[0].version -cnotmatch '^10\.0\.\d+$' -or [version]$frameworks[0].version -gt [version]$pins.runtime -or
            (Hash-File $config 'SHA256') -cne $before){throw 'D198_RUNTIME_CONFIG'}
        $configs+=[ordered]@{label=$rel.Replace('\','/');sha256=$before;requested=$frameworks[0].version}
    }
    $result.runtime_selection=[ordered]@{hostfxr=$pins.runtime;runtime=$pins.runtime;policy='LatestPatch';configs=$configs;sdk=$pins.sdk}
    $compiler=FixedLocal (Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'csc.exe')
    $cp=$compiler
    while($cp){
        Check-Acl $cp $trusted $trusted $false
        if($cp -ieq $windows){break}
        $cp=[IO.Path]::GetDirectoryName($cp)
    }
    if(-not $cp){throw 'D198_FRAMEWORK_COMPILER_ROOT'}
    $ch=Hash-File $compiler 'SHA256';$csig=Get-AuthenticodeSignature -LiteralPath $compiler
    if($csig.Status -ne [System.Management.Automation.SignatureStatus]::Valid -or $null -eq $csig.SignerCertificate -or
        $csig.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false) -notin @('Microsoft Windows','Microsoft Corporation') -or
        (Hash-File $compiler 'SHA256') -cne $ch){throw 'D198_FRAMEWORK_COMPILER'}
    $result.framework_compiler_sha256=$ch
    $result.native_platform_admitted=$true
    return $psExe
}

function Invoke-D198NativePreparation([byte[]]$issuedMarkerBytes,[string]$reviewedMarkerBlob,[byte[]]$manifestBytes,[byte[]]$payloadBytes,[System.Collections.IDictionary]$components,[System.Collections.IDictionary]$supervision) {
    # Fixed source-only parent. Final composite must pin its exact blob,
    # remove only the reviewed inert guards and independently bind write-ahead.
    if($D198CoordinatorSourceOnly){throw 'SOURCE_ONLY'}
    if($supervision.Count -ne 0){throw 'D198_SUPERVISION_INITIAL'}
    $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
    $sw=[Diagnostics.Stopwatch]::StartNew();$qpcStart=[Diagnostics.Stopwatch]::GetTimestamp()
    $scratch=$null;$owned=$false;$archiveLease=$null
    $held=[Collections.Generic.List[IO.FileStream]]::new()
    $auditHeld=[Collections.Generic.List[IO.FileStream]]::new()
    $controlHeld=[Collections.Generic.List[IO.FileStream]]::new()
    $session=[ordered]@{job=[IntPtr]::Zero;process=[IntPtr]::Zero;pipe=$null;launch_requested=$false;assigned=$false;medium_ready=$false}
    $supervision.operation_id='LAP-P019-BUILD-01'
    $supervision.peak_observed_scratch_bytes=0L
    $supervision.phase='BIND_INPUTS';$supervision.terminal_status='HELD'
    $supervision.reason='NOT_COMPLETED';$supervision.reservation_created=$false
    $supervision.child_exit_unknown=$false;$supervision.receipt_written=$false;$supervision.host_started=$false
    $supervision.preparation_complete=$false
    $D194ManifestBlob='a9668e1cdcd8e4b765cce6da930641b867853e9a'
    try {
        if($reviewedMarkerBlob -cnotmatch '^[a-f0-9]{40}$' -or (Get-D194GitBlob $issuedMarkerBytes) -cne $reviewedMarkerBlob -or
            (Get-D194GitBlob $manifestBytes) -cne $D194ManifestBlob -or (Get-D194GitBlob $payloadBytes) -cne '9d8a8080e11069b33307b5d24b137ce0e08ea4c3'){throw 'D198_INPUT_PINS'}
        $utf8=[Text.UTF8Encoding]::new($false,$true)
        $markerText=$utf8.GetString($issuedMarkerBytes)
        Assert-D198BuildJson $markerText
        $marker=ConvertFrom-Json -InputObject $markerText
        if($marker.operation_id -cne $supervision.operation_id -or $marker.decision -cne 'D-198' -or $marker.state -cne 'ISSUED' -or
            $marker.manifest_blob -cne $D194ManifestBlob -or $marker.payload_blob -cne '9d8a8080e11069b33307b5d24b137ce0e08ea4c3'){throw 'D198_MARKER_SCOPE'}
        $expected=[ordered]@{archive='c10140b3a35420dffabce2d52c1d1e35deb3d2d7';audit='986f8eb2e15208baa82576d5c402c8311b40e693';platform='603ba3f514144f61a857c2bc72192f673702b77c';parent='e8e5413b81300ea30117d47517eb266ae52c1e83';worker='66d1f954fd3b6e4e363e39fced4d8c34143b567f';coordinator=$marker.coordinator_blob}
        if($expected.coordinator -cnotmatch '^[a-f0-9]{40}$' -or $components.Count -ne $expected.Count){throw 'D198_COMPONENT_COUNT'}
        $texts=[ordered]@{}
        foreach($key in $expected.Keys){
            if(-not $components.Contains($key) -or $components[$key].Length -gt 131072 -or (Get-D194GitBlob $components[$key]) -cne $expected[$key] -or
                $marker.PSObject.Properties[$key+'_blob'].Value -cne $expected[$key]){throw 'D198_COMPONENT_PIN'}
            $texts[$key]=$utf8.GetString($components[$key])
        }
        $pins=ConvertFrom-Json -InputObject ($utf8.GetString($manifestBytes))
        $bundle=ConvertFrom-Json -InputObject ($utf8.GetString($payloadBytes))
        if($pins.execution_enabled -or $pins.restore_enabled -or $pins.build_enabled -or $pins.host_enabled){throw 'D198_FROZEN_FLAGS'}
        $entryBody=New-D198ChildEntry $texts
        if($marker.child_blob -cnotmatch '^[a-f0-9]{40}
        $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
        $local=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
        $root=FixedLocal (Join-Path $local 'LaPioche_P019_Build_D194_01')
        $supervision.phase='RESERVE'
        $scratch=New-D194PrivateDirectory $root $sid;$owned=$true
        $supervision.reservation_created=$true
        SaveNew (Join-Path $scratch 'operation.json') (([ordered]@{operation_id=$marker.operation_id;state='RESERVED_NO_REPLAY';issued_marker_blob=$reviewedMarkerBlob;manifest_blob=$D194ManifestBlob;qpc_start=[string]$qpcStart;started_utc=[DateTimeOffset]::UtcNow.ToString('o')})|ConvertTo-Json -Compress)
        foreach($name in @('source','feed','cli','home','appdata','localappdata','temp','packages','http','plugins','scratch')){[void](New-D194PrivateDirectory (Join-Path $scratch $name) $sid)}
        [void](New-D194PrivateDirectory (Join-Path $scratch 'source\web') $sid)
        $supervision.phase='PLATFORM'
        $platform=[ordered]@{tools=@();additional=@();metadata_gate=$false;dotnet_identity_gate=$false;platform_admitted=$false;native_platform_admitted=$false;dotnet_path=$null;dotnet_sha256=$null}
        $psExe=Test-D198NativePlatform $pins $platform
        $supervision.platform=[ordered]@{tools=$platform.tools;additional=$platform.additional;metadata_gate=$platform.metadata_gate;dotnet_identity_gate=$platform.dotnet_identity_gate;powershell_sha256=$platform.powershell_sha256;powershell_signature=$platform.powershell_signature;runtime_selection=$platform.runtime_selection;framework_compiler_sha256=$platform.framework_compiler_sha256;native_platform_admitted=$platform.native_platform_admitted}
        if(-not $platform.native_platform_admitted){throw 'D198_NATIVE_PLATFORM_ADMISSION'}
        if(-not [Diagnostics.Stopwatch]::IsHighResolution){throw 'D198_QPC'}
        $supervision.phase='ARCHIVES'
        $archiveLease=Test-D194ArchiveInputs $pins;$supervision.archives=$archiveLease.evidence
        if($archiveLease.evidence.build_document_hashes.Count -ne 9){throw 'D198_ARCHIVE_XML'}
        $supervision.phase='TLS_METADATA'
        $tls=[ordered]@{metadata_gate=$false;medium_key_access=$false;browser_trust_verified=$false}
        $supervision.tls=$tls;$tlsInternal=Test-D194TlsMetadata $tls
        if(-not $tls.metadata_gate){throw 'D198_TLS_METADATA'}
        $entry=Join-Path $scratch 'native-child.ps1'
        SaveNew $entry $entryBody
        Hold-D194PrivateInput $entry 131072 $controlHeld
        $entrySha=Hash-File $entry 'SHA256'
        SaveNew (Join-Path $scratch 'D194_BUILD_INPUTS.json') ($utf8.GetString($manifestBytes))
        Hold-D194PrivateInput (Join-Path $scratch 'D194_BUILD_INPUTS.json') 65536 $controlHeld
        Hold-D194PrivateInput (Join-Path $scratch 'operation.json') 65536 $controlHeld
        $config=[ordered]@{operation_id=$marker.operation_id;manifest_blob=$D194ManifestBlob;parent_pid=$PID;owner_sid=$sid.Value;owner_session=[Diagnostics.Process]::GetCurrentProcess().SessionId;qpc_start=[string]$qpcStart;qpc_frequency=[string][Diagnostics.Stopwatch]::Frequency;cert_der_sha256=$tlsInternal.der_sha256;dotnet_path=$platform.dotnet_path;dotnet_sha256=$platform.dotnet_sha256}
        $configSha=Save-D194Control 'build-launch.json' $config
        $supervision.phase='MEDIUM_BOOTSTRAP'
        Start-D198SupervisedBootstrap $psExe $entry $entrySha $configSha $session
        $supervision.child_exit_unknown=$true;$tls.medium_key_access=$true
        $supervision.phase='MANDATORY_AUDIT'
        $audit=[ordered]@{gate=$false;requests=0;pages=@();packages=@();advisories=@();http_attempts=@();body_bytes=0L}
        $supervision.audit=$audit;$auditStarted=[DateTimeOffset]::UtcNow
        Invoke-D195MandatoryAudit $audit
        $bound=Get-D194BoundAudit $pins $audit $auditHeld $auditStarted ([DateTimeOffset]::UtcNow)
        if([Lapio164.Native198]::Exited($session.process)){throw 'D198_CHILD_EXIT_DURING_AUDIT'}
        $supervision.phase='STAGE'
        $sourceResult=[ordered]@{gate=$false;files=@()};$feedResult=[ordered]@{gate=$false;packages=@()}
        $supervision.source=$sourceResult;$supervision.feed=$feedResult
        Copy-D194FrozenSource $pins $bundle $sourceResult
        Copy-D194ArchiveFeed $pins $archiveLease $audit $feedResult
        Hold-D194StagedInputs $pins $held
        if(-not $sourceResult.gate -or -not $feedResult.gate -or $held.Count -ne 30){throw 'D198_STAGE_GATE'}
        $admission=[ordered]@{platform_admitted=$platform.native_platform_admitted;medium_token_verified=$session.medium_ready;medium_tls_key_access=$tls.medium_key_access;source_staged=$sourceResult.gate;feed_staged=$feedResult.gate;build_xml_semantics_reviewed=($archiveLease.evidence.build_document_hashes.Count -eq 9);input_leases_held=($held.Count -eq 30);operation_reserved=$supervision.reservation_created}
        $gate=[ordered]@{operation_id=$marker.operation_id;config_sha256=$configSha;entry_sha256=$entrySha;audit_sha256=$bound.sha256;admission=$admission}
        $supervision.phase='BUILD'
        $gateSha=Save-D194Control 'build-admission.json' $gate
        Complete-D198SupervisedBootstrap $session $gateSha
        $supervision.phase='RECONCILE'
        $ctPath=FixedLocal (Join-Path $scratch 'build-child-terminal.json')
        Hold-D194PrivateInput $ctPath 1MB $controlHeld
        $ct=Read-D198Json $ctPath 1MB
        if($ct.operation_id -cne $marker.operation_id -or $ct.config_sha256 -cne $configSha -or $ct.status -cne 'REVIEW_REQUIRED' -or $ct.host_started -or -not $ct.medium_tls_key_access -or $ct.commands.Count -ne 3 -or
            @($ct.commands|Where-Object {$_.exit_code -ne 0 -or -not $_.exit_confirmed -or -not $_.descendants_quiescent -or $_.warning_pattern_match}).Count -ne 0 -or $ct.output.native_sha256 -cne $pins.native.sha256 -or $ct.output.host_started){throw 'D198_CHILD_TERMINAL'}
        $files=@($ct.output.files)
        if($files.Count -lt 4 -or $files.Count -gt 8192 -or @($files|Where-Object {$_.path -cnotmatch '^[A-Za-z0-9._/-]{1,1024}$' -or $_.path -match '(^|/)\.\.(/|$)' -or $_.sha256 -cnotmatch '^[a-f0-9]{64}$' -or $_.bytes -lt 0}).Count){throw 'D198_OUTPUT_SCOPE'}
        $supervision.child=[ordered]@{sha256=(Hash-File $ctPath 'SHA256');commands=$ct.commands;restore=$ct.restore;output=$ct.output;host_started=$false}
        $supervision.preparation_complete=$true;$supervision.terminal_status='REVIEW_REQUIRED';$supervision.reason='BUILD_OUTPUT_REVIEW_REQUIRED'
    } catch {
        $reason=$_.Exception.Message
        $supervision.reason=if($reason -cmatch '^[A-Z_0-9]{3,100}$'){$reason}else{'D198_PARENT_EXCEPTION'}
        $supervision.terminal_status='HELD'
    } finally {
        try{Close-D198SupervisedBootstrap $session $supervision}catch{$supervision.child_exit_unknown=$session.launch_requested;$supervision.terminal_status='HELD'}
        if($null -ne $archiveLease){Close-D194ArchiveLease $archiveLease}
        foreach($list in @($held,$auditHeld,$controlHeld)){foreach($f in $list){$f.Dispose()}}
        $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
        if($supervision.child_exit_unknown -or $supervision.elapsed_seconds -ge 1500){$supervision.terminal_status='HELD'}
        if($owned){
            try{
                $supervision.receipt_written=$true
                $raw=[Text.UTF8Encoding]::new($false,$true).GetBytes(($supervision|ConvertTo-Json -Depth 16 -Compress))
                if($raw.Length -gt 1MB -or ([long](Scratch-Check -Final)+$raw.Length) -gt 512MB){throw 'D198_FINAL_CAP'}
                $f=[IO.File]::Open((FixedLocal (Join-Path $scratch 'build-parent-terminal.json')),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                try{$f.Write($raw,0,$raw.Length);$f.Flush($true)}finally{$f.Dispose()}
                $supervision.receipt_sha256=Hash-Bytes $raw
                [void](Scratch-Check -Final)
            }catch{$supervision.receipt_written=$false;$supervision.terminal_status='HELD';$supervision.reason='D198_RECEIPT_FINALISATION'}
        }
        Write-Output ('LAP_P019_BUILD '+($supervision|ConvertTo-Json -Depth 16 -Compress))
    }
}
 -or (Get-D194GitBlob ($utf8.GetBytes($entryBody))) -cne $marker.child_blob){throw 'D198_CHILD_BLOB_BINDING'}
        $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
        $local=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
        $root=FixedLocal (Join-Path $local 'LaPioche_P019_Build_D194_01')
        $supervision.phase='RESERVE'
        $scratch=New-D194PrivateDirectory $root $sid;$owned=$true
        $supervision.reservation_created=$true
        SaveNew (Join-Path $scratch 'operation.json') (([ordered]@{operation_id=$marker.operation_id;state='RESERVED_NO_REPLAY';issued_marker_blob=$reviewedMarkerBlob;manifest_blob=$D194ManifestBlob;qpc_start=[string]$qpcStart;started_utc=[DateTimeOffset]::UtcNow.ToString('o')})|ConvertTo-Json -Compress)
        foreach($name in @('source','feed','cli','home','appdata','localappdata','temp','packages','http','plugins','scratch')){[void](New-D194PrivateDirectory (Join-Path $scratch $name) $sid)}
        [void](New-D194PrivateDirectory (Join-Path $scratch 'source\web') $sid)
        $supervision.phase='PLATFORM'
        $platform=[ordered]@{tools=@();additional=@();metadata_gate=$false;dotnet_identity_gate=$false;platform_admitted=$false;native_platform_admitted=$false;dotnet_path=$null;dotnet_sha256=$null}
        $psExe=Test-D198NativePlatform $pins $platform
        $supervision.platform=[ordered]@{tools=$platform.tools;additional=$platform.additional;metadata_gate=$platform.metadata_gate;dotnet_identity_gate=$platform.dotnet_identity_gate;powershell_sha256=$platform.powershell_sha256;powershell_signature=$platform.powershell_signature;runtime_selection=$platform.runtime_selection;framework_compiler_sha256=$platform.framework_compiler_sha256;native_platform_admitted=$platform.native_platform_admitted}
        if(-not $platform.native_platform_admitted){throw 'D198_NATIVE_PLATFORM_ADMISSION'}
        if(-not [Diagnostics.Stopwatch]::IsHighResolution){throw 'D198_QPC'}
        $supervision.phase='ARCHIVES'
        $archiveLease=Test-D194ArchiveInputs $pins;$supervision.archives=$archiveLease.evidence
        if($archiveLease.evidence.build_document_hashes.Count -ne 9){throw 'D198_ARCHIVE_XML'}
        $supervision.phase='TLS_METADATA'
        $tls=[ordered]@{metadata_gate=$false;medium_key_access=$false;browser_trust_verified=$false}
        $supervision.tls=$tls;$tlsInternal=Test-D194TlsMetadata $tls
        if(-not $tls.metadata_gate){throw 'D198_TLS_METADATA'}
        $entry=Join-Path $scratch 'native-child.ps1'
        SaveNew $entry $entryBody
        Hold-D194PrivateInput $entry 131072 $controlHeld
        $entrySha=Hash-File $entry 'SHA256'
        SaveNew (Join-Path $scratch 'D194_BUILD_INPUTS.json') ($utf8.GetString($manifestBytes))
        Hold-D194PrivateInput (Join-Path $scratch 'D194_BUILD_INPUTS.json') 65536 $controlHeld
        Hold-D194PrivateInput (Join-Path $scratch 'operation.json') 65536 $controlHeld
        $config=[ordered]@{operation_id=$marker.operation_id;manifest_blob=$D194ManifestBlob;parent_pid=$PID;owner_sid=$sid.Value;owner_session=[Diagnostics.Process]::GetCurrentProcess().SessionId;qpc_start=[string]$qpcStart;qpc_frequency=[string][Diagnostics.Stopwatch]::Frequency;cert_der_sha256=$tlsInternal.der_sha256;dotnet_path=$platform.dotnet_path;dotnet_sha256=$platform.dotnet_sha256}
        $configSha=Save-D194Control 'build-launch.json' $config
        $supervision.phase='MEDIUM_BOOTSTRAP'
        Start-D198SupervisedBootstrap $psExe $entry $entrySha $configSha $session
        $supervision.child_exit_unknown=$true;$tls.medium_key_access=$true
        $supervision.phase='MANDATORY_AUDIT'
        $audit=[ordered]@{gate=$false;requests=0;pages=@();packages=@();advisories=@();http_attempts=@();body_bytes=0L}
        $supervision.audit=$audit;$auditStarted=[DateTimeOffset]::UtcNow
        Invoke-D195MandatoryAudit $audit
        $bound=Get-D194BoundAudit $pins $audit $auditHeld $auditStarted ([DateTimeOffset]::UtcNow)
        if([Lapio164.Native198]::Exited($session.process)){throw 'D198_CHILD_EXIT_DURING_AUDIT'}
        $supervision.phase='STAGE'
        $sourceResult=[ordered]@{gate=$false;files=@()};$feedResult=[ordered]@{gate=$false;packages=@()}
        $supervision.source=$sourceResult;$supervision.feed=$feedResult
        Copy-D194FrozenSource $pins $bundle $sourceResult
        Copy-D194ArchiveFeed $pins $archiveLease $audit $feedResult
        Hold-D194StagedInputs $pins $held
        if(-not $sourceResult.gate -or -not $feedResult.gate -or $held.Count -ne 30){throw 'D198_STAGE_GATE'}
        $admission=[ordered]@{platform_admitted=$platform.native_platform_admitted;medium_token_verified=$session.medium_ready;medium_tls_key_access=$tls.medium_key_access;source_staged=$sourceResult.gate;feed_staged=$feedResult.gate;build_xml_semantics_reviewed=($archiveLease.evidence.build_document_hashes.Count -eq 9);input_leases_held=($held.Count -eq 30);operation_reserved=$supervision.reservation_created}
        $gate=[ordered]@{operation_id=$marker.operation_id;config_sha256=$configSha;entry_sha256=$entrySha;audit_sha256=$bound.sha256;admission=$admission}
        $supervision.phase='BUILD'
        $gateSha=Save-D194Control 'build-admission.json' $gate
        Complete-D198SupervisedBootstrap $session $gateSha
        $supervision.phase='RECONCILE'
        $ctPath=FixedLocal (Join-Path $scratch 'build-child-terminal.json')
        Hold-D194PrivateInput $ctPath 1MB $controlHeld
        $ct=Read-D198Json $ctPath 1MB
        if($ct.operation_id -cne $marker.operation_id -or $ct.config_sha256 -cne $configSha -or $ct.status -cne 'REVIEW_REQUIRED' -or $ct.host_started -or -not $ct.medium_tls_key_access -or $ct.commands.Count -ne 3 -or
            @($ct.commands|Where-Object {$_.exit_code -ne 0 -or -not $_.exit_confirmed -or -not $_.descendants_quiescent -or $_.warning_pattern_match}).Count -ne 0 -or $ct.output.native_sha256 -cne $pins.native.sha256 -or $ct.output.host_started){throw 'D198_CHILD_TERMINAL'}
        $files=@($ct.output.files)
        if($files.Count -lt 4 -or $files.Count -gt 8192 -or @($files|Where-Object {$_.path -cnotmatch '^[A-Za-z0-9._/-]{1,1024}$' -or $_.path -match '(^|/)\.\.(/|$)' -or $_.sha256 -cnotmatch '^[a-f0-9]{64}$' -or $_.bytes -lt 0}).Count){throw 'D198_OUTPUT_SCOPE'}
        $supervision.child=[ordered]@{sha256=(Hash-File $ctPath 'SHA256');commands=$ct.commands;restore=$ct.restore;output=$ct.output;host_started=$false}
        $supervision.preparation_complete=$true;$supervision.terminal_status='REVIEW_REQUIRED';$supervision.reason='BUILD_OUTPUT_REVIEW_REQUIRED'
    } catch {
        $reason=$_.Exception.Message
        $supervision.reason=if($reason -cmatch '^[A-Z_0-9]{3,100}$'){$reason}else{'D198_PARENT_EXCEPTION'}
        $supervision.terminal_status='HELD'
    } finally {
        try{Close-D198SupervisedBootstrap $session $supervision}catch{$supervision.child_exit_unknown=$session.launch_requested;$supervision.terminal_status='HELD'}
        if($null -ne $archiveLease){Close-D194ArchiveLease $archiveLease}
        foreach($list in @($held,$auditHeld,$controlHeld)){foreach($f in $list){$f.Dispose()}}
        $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
        if($supervision.child_exit_unknown -or $supervision.elapsed_seconds -ge 1500){$supervision.terminal_status='HELD'}
        if($owned){
            try{
                $supervision.receipt_written=$true
                $raw=[Text.UTF8Encoding]::new($false,$true).GetBytes(($supervision|ConvertTo-Json -Depth 16 -Compress))
                if($raw.Length -gt 1MB -or ([long](Scratch-Check -Final)+$raw.Length) -gt 512MB){throw 'D198_FINAL_CAP'}
                $f=[IO.File]::Open((FixedLocal (Join-Path $scratch 'build-parent-terminal.json')),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                try{$f.Write($raw,0,$raw.Length);$f.Flush($true)}finally{$f.Dispose()}
                $supervision.receipt_sha256=Hash-Bytes $raw
                [void](Scratch-Check -Final)
            }catch{$supervision.receipt_written=$false;$supervision.terminal_status='HELD';$supervision.reason='D198_RECEIPT_FINALISATION'}
        }
        Write-Output ('LAP_P019_BUILD '+($supervision|ConvertTo-Json -Depth 16 -Compress))
    }
}
