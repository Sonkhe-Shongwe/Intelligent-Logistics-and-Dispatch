param([Parameter(Mandatory=$true)][byte[]]$WorkspacePackBytes,
      [Parameter(Mandatory=$true)][string]$WorkspaceManifestHead,
      [Parameter(Mandatory=$true)][string]$WorkspaceJournal)
# Fixed tracked adapter. Only the checked Workspace call is supported.
$ErrorActionPreference='Stop'
$expectedCaller=Join-Path (Get-Location).ProviderPath 'scripts\workspace.ps1'
if($MyInvocation.ScriptName -ine $expectedCaller -or $WorkspaceManifestHead -cnotmatch '^[a-f0-9]{40}$'){
    throw 'D199_FIXED_WORKSPACE_CALL_REQUIRED'
}
$expectedJournal=Join-Path (Get-Location).ProviderPath '.runtime\workspace\LAP-P019-VALIDATE-01-WORKSPACE'
if([IO.Path]::GetFullPath($WorkspaceJournal) -ine [IO.Path]::GetFullPath($expectedJournal) -or
    -not (Test-Path -LiteralPath (Join-Path $WorkspaceJournal 'started.json') -PathType Leaf) -or
    (Test-Path -LiteralPath (Join-Path $WorkspaceJournal 'receipt.json'))){throw 'D199_JOURNAL_BINDING'}
$started=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText((Join-Path $WorkspaceJournal 'started.json'),[Text.UTF8Encoding]::new($false,$true)))
if($started.task_id -cne 'LAP-P019-VALIDATE-01-WORKSPACE' -or $started.manifest_head -cne $WorkspaceManifestHead){throw 'D199_JOURNAL_BINDING'}
& {
    $ErrorActionPreference='Stop'
    $verifiedBody=$null;$entered=$false;$packVerified=$false;$supervision=[ordered]@{}
    $payload = {
param([byte[]]$childBytes,[string]$expectedChild)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$D198CoordinatorSourceOnly=$false
    function FixedLocal([string]$p) {
        if ($p -notmatch '^[A-Za-z]:\\') { throw 'PATH' }
        $p = [IO.Path]::GetFullPath($p)
        $drive = [IO.Path]::GetPathRoot($p)
        if ([IO.DriveInfo]::new($drive).DriveType -ne [IO.DriveType]::Fixed) { throw 'DRIVE' }
        $part = $drive
        foreach ($piece in ($p.Substring($drive.Length) -split '\\' | Where-Object { $_ })) {
            $part = Join-Path $part $piece
            if (Test-Path -LiteralPath $part) {
                if ((Get-Item -LiteralPath $part -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'REPARSE' }
            }
        }
        return $p
    }
    function Need-Time {
        if ($sw.Elapsed.TotalSeconds -ge 1440) { throw 'WORK_DEADLINE' }
    }
    function Hash-File([string]$p,[string]$algorithm) {
        Need-Time
        $stream=[IO.File]::Open($p,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        try {
            if ($algorithm -eq 'SHA512') { $h=[Security.Cryptography.SHA512]::Create() } else { $h=[Security.Cryptography.SHA256]::Create() }
            try {
                $buffer=[byte[]]::new(65536)
                while (($n=$stream.Read($buffer,0,$buffer.Length)) -gt 0) {
                    Need-Time
                    [void]$h.TransformBlock($buffer,0,$n,$buffer,0)
                }
                [void]$h.TransformFinalBlock([byte[]]::new(0),0,0)
                if ($algorithm -eq 'SHA512') { return [Convert]::ToBase64String($h.Hash) }
                return ([BitConverter]::ToString($h.Hash).Replace('-','').ToLowerInvariant())
            } finally { $h.Dispose() }
        } finally { $stream.Dispose() }
    }
    function Hash-Bytes([byte[]]$bytes) {
        $h=[Security.Cryptography.SHA256]::Create()
        try { return [BitConverter]::ToString($h.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() } finally { $h.Dispose() }
    }
    function Check-Acl([string]$p,[string[]]$owners,[string[]]$writers,[bool]$protected) {
        Need-Time
        $p=FixedLocal $p
        $acl=Get-Acl -LiteralPath $p
        if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $owners) { throw 'ACL_OWNER' }
        if ($protected -and -not $acl.AreAccessRulesProtected) { throw 'ACL_INHERITANCE' }
        $mask=[Security.AccessControl.FileSystemRights]'Write,Delete,DeleteSubdirectoriesAndFiles,ChangePermissions,TakeOwnership'
        $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
        foreach($ace in $rules) {
            if ($ace.AccessControlType -eq 'Allow' -and ($ace.FileSystemRights -band $mask) -and
                -not ($ace.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly) -and
                $ace.IdentityReference.Value -notin $writers) { throw 'ACL_UNEXPECTED_WRITER' }
        }
        if ($protected) {
            if ($rules.Count -ne 2 -or @($rules | Where-Object { $_.IsInherited -or $_.AccessControlType -ne 'Allow' -or $_.FileSystemRights -ne [Security.AccessControl.FileSystemRights]::FullControl -or $_.IdentityReference.Value -notin $writers }).Count -ne 0 -or @($rules.IdentityReference.Value | Select-Object -Unique).Count -ne 2) { throw 'PRIVATE_ACL' }
        }
    }

# D-202: create new private files with explicit owner, never mutate retained files.
function Assert-D202PrivateFile([string]$path) {
    $path=FixedLocal $path
    $item=Get-Item -LiteralPath $path -Force
    if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'D202_FILE_TYPE'}
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $allowed=@($sid,'S-1-5-18')
    $acl=Get-Acl -LiteralPath $path
    if($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -cne $sid){throw 'D202_FILE_OWNER'}
    if(-not $acl.AreAccessRulesProtected){throw 'D202_FILE_INHERITANCE'}
    $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if($rules.Count -ne 2 -or @($rules|Where-Object {$_.IsInherited -or $_.AccessControlType -ne 'Allow' -or $_.FileSystemRights -ne [Security.AccessControl.FileSystemRights]::FullControl -or $_.IdentityReference.Value -notin $allowed -or $_.InheritanceFlags -ne [Security.AccessControl.InheritanceFlags]::None -or $_.PropagationFlags -ne [Security.AccessControl.PropagationFlags]::None}).Count -ne 0 -or @($rules.IdentityReference.Value|Select-Object -Unique).Count -ne 2){throw 'D202_FILE_ACL'}
}
function New-D202PrivateFile([string]$path,[IO.FileShare]$share) {
    if(-not $owned -or -not $scratch -or $share -notin @([IO.FileShare]::None,[IO.FileShare]::Read)){throw 'D202_CREATE_SCOPE'}
    $path=FixedLocal $path
    $prefix=(FixedLocal $scratch).TrimEnd('\')+'\'
    if(-not $path.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'D202_CREATE_ROOT'}
    if(Test-Path -LiteralPath $path){throw 'D202_FILE_EXISTS'}
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $system=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
    # All callers use fresh private directories. Never open existing targets.
    $acl=[Security.AccessControl.FileSecurity]::new()
    $acl.SetOwner($sid);$acl.SetAccessRuleProtection($true,$false)
    foreach($who in @($sid,$system)){
        $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($who,[Security.AccessControl.FileSystemRights]::FullControl,[Security.AccessControl.AccessControlType]::Allow))
    }
    return [IO.FileStream]::new($path,[IO.FileMode]::CreateNew,[Security.AccessControl.FileSystemRights]::Write,$share,65536,[IO.FileOptions]::None,$acl)
}


    function Scratch-Check([switch]$Final) {
        if ($Final) { if ($sw.Elapsed.TotalSeconds -ge 180) { throw 'FINAL_DEADLINE' } } else { Need-Time }
        $cap=24MB
        if ($Final) { $cap=32MB }
        if ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($scratch)).AvailableFreeSpace -lt 2GB) { throw 'FREE_SPACE' }
        $q=[Collections.Generic.Queue[string]]::new();$q.Enqueue($scratch)
        $sum=0L;$count=0
        while ($q.Count) {
            if ($Final) { if ($sw.Elapsed.TotalSeconds -ge 180) { throw 'FINAL_DEADLINE' } } else { Need-Time }
            foreach($it in @(Get-ChildItem -LiteralPath ($q.Dequeue()) -Force)) {
                if ($it.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'SCRATCH_REPARSE' }
                $count++; if ($count -gt 8192) { throw 'SCRATCH_COUNT' }
                if ($it.PSIsContainer) { $q.Enqueue($it.FullName) } else { $sum += $it.Length }
                if ($sum -gt $supervision.peak_observed_scratch_bytes) { $supervision.peak_observed_scratch_bytes=$sum }
                if ($sum -gt $cap) { throw 'SCRATCH_CAP' }
            }
        }
        return $sum
    }

function New-D194PrivateDirectory([string]$path,[Security.Principal.SecurityIdentifier]$sid) {
    Need-Time
    $path=FixedLocal $path
    if (Test-Path -LiteralPath $path) { throw 'RESERVATION_EXISTS_NO_REPLAY' }
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetOwner($sid)
    $acl.SetAccessRuleProtection($true,$false)
    $system=[Security.Principal.SecurityIdentifier]::new('S-1-5-18')
    foreach($who in @($sid,$system)) {
        $rule=[Security.AccessControl.FileSystemAccessRule]::new(
            $who,[Security.AccessControl.FileSystemRights]::FullControl,
            [Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit',
            [Security.AccessControl.PropagationFlags]::None,
            [Security.AccessControl.AccessControlType]::Allow)
        $acl.AddAccessRule($rule)
    }
    [void][IO.Directory]::CreateDirectory($path,$acl)
    Check-Acl $path @($sid.Value) @($sid.Value,$system.Value) $true
    if (@(Get-ChildItem -LiteralPath $path -Force).Count) { throw 'RESERVATION_NOT_EMPTY' }
    return $path
}

function SaveNew([string]$path,[string]$value) {
    Need-Time
    if (-not $owned -or $null -eq $scratch) { throw 'SCRATCH_UNOWNED' }
    $path=FixedLocal $path
    $prefix=$scratch.TrimEnd('\')+'\'
    if (-not $path.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) { throw 'SCRATCH_WRITE_ROOT' }
    $bytes=[Text.UTF8Encoding]::new($false,$true).GetBytes($value)
    if ($bytes.Length -eq 0 -or ([long](Scratch-Check)+$bytes.Length) -gt 24MB) { throw 'SCRATCH_PREWRITE_CAP' }
    $f=New-D202PrivateFile $path ([IO.FileShare]::None)
    try { $f.Write($bytes,0,$bytes.Length);$f.Flush($true) } finally { $f.Dispose() }
    Assert-D202PrivateFile $path
    [void](Scratch-Check)
}

function Hold-D194PrivateInput([string]$path,[long]$cap,[System.Collections.Generic.List[IO.FileStream]]$held) {
    Need-Time
    $path=FixedLocal $path
    $prefix=$scratch.TrimEnd('\')+'\'
    if (-not $path.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) { throw 'LEASE_ROOT' }
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $private=@($sid,'S-1-5-18')
    $item=Get-Item -LiteralPath $path -Force
    if ($item.PSIsContainer -or $item.Length -le 0 -or $item.Length -gt $cap) { throw 'LEASE_SIZE' }
    Assert-D202PrivateFile $path
    Check-Acl $path @($sid) $private $false
    foreach($ace in (Get-Acl -LiteralPath $path).GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
        if ($ace.AccessControlType -eq 'Allow' -and $ace.IdentityReference.Value -notin $private) { throw 'LEASE_PRIVATE_ACL' }
    }
    $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    try {
        if ($stream.Length -ne $item.Length) { throw 'LEASE_LENGTH_CHANGED' }
        $held.Add($stream)
    } catch { $stream.Dispose();throw }
}


function Save-D194Control([string]$name,$record) {
    # Publish a complete private JSON record by non-overwriting rename.
    if ($name -notin @('build-launch.json','build-admission.json')) { throw 'CONTROL_NAME' }
    $target=FixedLocal (Join-Path $scratch $name)
    $pending=$target+'.pending'
    SaveNew $pending ($record | ConvertTo-Json -Depth 16 -Compress)
    [IO.File]::Move($pending,$target)
    Hold-D194PrivateInput $target 1MB $controlHeld
    return (Hash-File $target 'SHA256')
}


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
    if((Read-D198Frame $session.pipe 1 30) -cne 'R'){throw 'D201_MEDIUM_READY'}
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

function Read-PeX64([string]$path) {
        Need-Time
        $fs=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        try {
            $br=[IO.BinaryReader]::new($fs,[Text.Encoding]::UTF8,$true)
            try {
                if ($fs.Length -lt 512 -or $br.ReadUInt16() -ne 0x5a4d) { throw 'PE_DOS_HEADER' }
                $fs.Position=0x3c;$off=$br.ReadUInt32()
                if ($off -lt 64 -or $off -gt 1MB -or ([long]$off+26) -gt $fs.Length) { throw 'PE_OFFSET' }
                $fs.Position=$off
                if ($br.ReadUInt32() -ne 0x4550 -or $br.ReadUInt16() -ne 0x8664) { throw 'PE_MACHINE_NOT_X64' }
                $fs.Position=[long]$off+20;$optionalSize=$br.ReadUInt16()
                if ($optionalSize -lt 112 -or ([long]$off+24+$optionalSize) -gt $fs.Length) { throw 'PE_OPTIONAL_SIZE' }
                $fs.Position=[long]$off+24
                if ($br.ReadUInt16() -ne 0x20b) { throw 'PE_NOT_PE32_PLUS' }
                return 'AMD64_PE32_PLUS'
            } finally { $br.Dispose() }
        } finally { $fs.Dispose() }
    }

function Get-D194GitBlob([byte[]]$bytes) {
    $sha=[Security.Cryptography.SHA1]::Create()
    try {
        $header=[Text.Encoding]::ASCII.GetBytes("blob "+$bytes.Length+[char]0)
        [void]$sha.TransformBlock($header,0,$header.Length,$header,0)
        [void]$sha.TransformFinalBlock($bytes,0,$bytes.Length)
        return [BitConverter]::ToString($sha.Hash).Replace('-','').ToLowerInvariant()
    } finally { $sha.Dispose() }
}

$sw=[Diagnostics.Stopwatch]::StartNew()
$qpcStart=[Diagnostics.Stopwatch]::GetTimestamp()
function Need-Time { if($sw.Elapsed.TotalSeconds -ge 150){throw 'D202_WORK_DEADLINE'} }
$scratch=$null;$owned=$false
$controlHeld=[Collections.Generic.List[IO.FileStream]]::new()
$session=[ordered]@{job=[IntPtr]::Zero;process=[IntPtr]::Zero;pipe=$null;launch_requested=$false;assigned=$false;medium_ready=$false}
$supervision=[ordered]@{operation_id='LAP-P019-VALIDATE-01';phase='BIND';terminal_status='HELD';reason='NOT_COMPLETED';reservation_created=$false;preparation_complete=$false;receipt_written=$false;child_exit_unknown=$false;host_started=$false;peak_observed_scratch_bytes=0L}
$e=[ordered]@{lane='SYNTHETIC_ONLY';parent_private_files=$false;duplicate_refused=$false;rename_verified=$false;read_lease_verified=$false;write_lease_denied=$false;medium_token_verified=$false;job_membership_verified=$false;pipe_verified=$false;medium_private_files=$false;job_empty_confirmed=$false;project_build_started=$false;package_evaluation_started=$false;network_audit_started=$false;restore_started=$false;host_started=$false}
$supervision.synthetic=$e
try{
    if($expectedChild -cne '26957b775fc87b3b151524254b06a2796e816931' -or (Get-D194GitBlob $childBytes) -cne $expectedChild -or $childBytes.Length -gt 65536){throw 'D202_CHILD_PIN'}
    $utf8=[Text.UTF8Encoding]::new($false,$true)
    $entryText=$utf8.GetString($childBytes)
    $tokens=$null;$errors=$null
    [void][System.Management.Automation.Language.Parser]::ParseInput($entryText,[ref]$tokens,[ref]$errors)
    if(@($errors).Count -ne 0){throw 'D202_CHILD_PARSE'}
    if($null -eq [IO.FileStream].GetConstructor([type[]]@([string],[IO.FileMode],[Security.AccessControl.FileSystemRights],[IO.FileShare],[int],[IO.FileOptions],[Security.AccessControl.FileSecurity]))){throw 'D202_FILE_API'}
    $supervision.phase='PLATFORM'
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

    $e.powershell_sha256=$hash
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $local=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
    Check-Acl $local @($sid.Value,'S-1-5-18','S-1-5-32-544') @($sid.Value,'S-1-5-18','S-1-5-32-544') $false
    $supervision.phase='RESERVE'
    $scratch=New-D194PrivateDirectory (Join-Path $local 'LaPioche_P019_Validate_D202_01') $sid
    $owned=$true;$supervision.reservation_created=$true
    foreach($name in @('temp','source','feed')){[void](New-D194PrivateDirectory (Join-Path $scratch $name) $sid)}
    $supervision.phase='PRIVATE_FILES'
    $fixture=Join-Path $scratch 'parent-fixture.txt'
    SaveNew $fixture 'synthetic-parent-data'
    $original=Hash-File $fixture 'SHA256'
    try{$duplicate=New-D202PrivateFile $fixture ([IO.FileShare]::None);$duplicate.Dispose();throw 'D202_DUPLICATE_CREATED'}catch{if($_.Exception.Message -cne 'D202_FILE_EXISTS'){throw};$e.duplicate_refused=$true}
    foreach($name in @('source','feed')){
        $file=Join-Path (Join-Path $scratch $name) 'fixture.bin'
        $bytes=$utf8.GetBytes('synthetic-'+$name)
        $f=New-D202PrivateFile $file ([IO.FileShare]::None)
        try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}
        Assert-D202PrivateFile $file
        if((Hash-File $file 'SHA256') -cne (Hash-Bytes $bytes)){throw 'D202_FIXTURE_HASH'}
    }
    $pending=Join-Path $scratch 'rename.pending';$renamed=Join-Path $scratch 'rename.json'
    SaveNew $pending '{"fixture":"D202"}'
    $renameHash=Hash-File $pending 'SHA256'
    [IO.File]::Move($pending,$renamed)
    Assert-D202PrivateFile $renamed
    if((Test-Path -LiteralPath $pending) -or (Hash-File $renamed 'SHA256') -cne $renameHash){throw 'D202_RENAME'}
    $e.rename_verified=$true
    Hold-D194PrivateInput $fixture 65536 $controlHeld
    if((Hash-File $fixture 'SHA256') -cne $original){throw 'D202_LEASE_READ'}
    $e.read_lease_verified=$true
    try{
        $write=[IO.File]::Open($fixture,[IO.FileMode]::Open,[IO.FileAccess]::Write,[IO.FileShare]::Read)
        $write.Dispose()
        throw 'D202_LEASE_WRITE_ALLOWED'
    }catch{
        $ex=$_.Exception.GetBaseException()
        if(($ex.HResult -band 65535) -ne 32){throw}
        $e.write_lease_denied=$true
    }
    if((Hash-File $fixture 'SHA256') -cne $original){throw 'D202_LEASE_CHANGED'}
    $entry=Join-Path $scratch 'native-child.ps1'
    SaveNew $entry $entryText
    Hold-D194PrivateInput $entry 65536 $controlHeld
    $entrySha=Hash-File $entry 'SHA256'
    if((Get-D194GitBlob ([IO.File]::ReadAllBytes($entry))) -cne $expectedChild){throw 'D202_STAGED_CHILD'}
    $cfg=[ordered]@{operation_id='LAP-P019-VALIDATE-01';lane='SYNTHETIC_ONLY';parent_pid=$PID;owner_sid=$sid.Value;owner_session=[Diagnostics.Process]::GetCurrentProcess().SessionId;qpc_start=[string]$qpcStart;qpc_frequency=[string][Diagnostics.Stopwatch]::Frequency}
    $configSha=Save-D194Control 'build-launch.json' $cfg
    $e.parent_private_files=$true
    $supervision.phase='MEDIUM_BOOTSTRAP'
    Start-D198SupervisedBootstrap $psExe $entry $entrySha $configSha $session
    $e.medium_token_verified=$session.medium_ready
    $e.job_membership_verified=$session.assigned
    $supervision.child_exit_unknown=$true
    $supervision.phase='SYNTHETIC_PIPE'
    $gate=[ordered]@{operation_id=$cfg.operation_id;config_sha256=$configSha;entry_sha256=$entrySha;fixture='D202_SYNTHETIC_ONLY'}
    $gateSha=Save-D194Control 'build-admission.json' $gate
    Complete-D198SupervisedBootstrap $session $gateSha
    $e.job_empty_confirmed=$session.job_empty
    $e.child_exit_code=$session.exit_code
    $supervision.phase='RECONCILE'
    $ctPath=Join-Path $scratch 'build-child-terminal.json'
    Hold-D194PrivateInput $ctPath 65536 $controlHeld
    $ct=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($ctPath,$utf8))
    if($ct.operation_id -cne $cfg.operation_id -or $ct.config_sha256 -cne $configSha -or $ct.gate_sha256 -cne $gateSha -or $ct.medium_token -ne $true -or $ct.job_quiescent -ne $true -or $ct.pipe_verified -ne $true -or $ct.private_files -ne $true -or $ct.project_build_started -ne $false -or $ct.host_started -ne $false){throw 'D202_CHILD_TERMINAL'}
    $mf=Join-Path $scratch 'medium-fixture.txt';$ml=Join-Path $scratch 'medium-log.txt'
    Hold-D194PrivateInput $mf 65536 $controlHeld
    Hold-D194PrivateInput $ml 65536 $controlHeld
    if($ct.fixture_sha256 -cne (Hash-File $mf 'SHA256') -or $ct.fixture_sha256 -cne (Hash-Bytes ($utf8.GetBytes('synthetic-medium-data'))) -or $ct.log_sha256 -cne (Hash-File $ml 'SHA256') -or $ct.log_sha256 -cne (Hash-Bytes ($utf8.GetBytes('synthetic-log')))){throw 'D202_CHILD_FIXTURE_HASH'}
    $e.medium_private_files=$true;$e.pipe_verified=$true
    $e.child_terminal_sha256=Hash-File $ctPath 'SHA256'
    $e.input_leases_held=$controlHeld.Count
    if($controlHeld.Count -ne 7){throw 'D202_LEASE_COUNT'}
    $supervision.preparation_complete=$true
    $supervision.terminal_status='REVIEW_REQUIRED';$supervision.reason='SYNTHETIC_REVIEW_REQUIRED'
}catch{
    $reason=$_.Exception.Message
    $supervision.reason=if($reason -cmatch '^[A-Z_0-9]{3,100}$'){$reason}else{'D202_PARENT_EXCEPTION'}
    $supervision.terminal_status='HELD'
}finally{
    try{Close-D198SupervisedBootstrap $session $supervision}catch{$supervision.child_exit_unknown=$session.launch_requested;$supervision.terminal_status='HELD'}
    foreach($f in $controlHeld){$f.Dispose()}
    $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
    if($supervision.child_exit_unknown -or $supervision.elapsed_seconds -ge 180){$supervision.terminal_status='HELD'}
    if($owned){
        try{
            $hold=Join-Path $scratch 'child-hold.json'
            if(Test-Path -LiteralPath $hold){
                Assert-D202PrivateFile $hold
                if((Get-Item -LiteralPath $hold).Length -le 1024){
                    $hr=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($hold))
                    if($hr.reason -cmatch '^[A-Z_0-9]{3,100}$'){$e.child_hold_reason=$hr.reason}
                }
            }
            $supervision.receipt_written=$true
            $raw=[Text.UTF8Encoding]::new($false,$true).GetBytes(($supervision|ConvertTo-Json -Depth 10 -Compress))
            if($raw.Length -gt 65536 -or ([long](Scratch-Check -Final)+$raw.Length) -gt 32MB){throw 'D202_FINAL_CAP'}
            $tp=Join-Path $scratch 'validation-terminal.json'
            $f=New-D202PrivateFile $tp ([IO.FileShare]::None)
            try{$f.Write($raw,0,$raw.Length);$f.Flush($true)}finally{$f.Dispose()}
            Assert-D202PrivateFile $tp
            $supervision.receipt_sha256=Hash-Bytes $raw
            [void](Scratch-Check -Final)
        }catch{$supervision.receipt_written=$false;$supervision.terminal_status='HELD';$supervision.reason='D202_RECEIPT_FINALISATION'}
    }
    Write-Output ('LAP_P019_VALIDATE '+($supervision|ConvertTo-Json -Depth 10 -Compress))
}
}
    $utf8=[Text.UTF8Encoding]::new($false,$true)
    function Get-ExactGitBlob([byte[]]$bytes) {
        $sha=[Security.Cryptography.SHA1]::Create()
        try{
            $header=[Text.Encoding]::ASCII.GetBytes('blob '+$bytes.Length+[char]0)
            [void]$sha.TransformBlock($header,0,$header.Length,$header,0)
            [void]$sha.TransformFinalBlock($bytes,0,$bytes.Length)
            return [BitConverter]::ToString($sha.Hash).Replace('-','').ToLowerInvariant()
        }finally{$sha.Dispose()}
    }
    try{
        $id=[Security.Principal.WindowsIdentity]::GetCurrent()
        try{$admin=([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}finally{$id.Dispose()}
        if(-not $admin -or -not [Environment]::Is64BitProcess -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or (Get-ExecutionPolicy) -cne 'RemoteSigned'){throw 'D202_WRAPPER_SHELL'}
        foreach($candidate in @($payload.Ast.Extent.Text,('{'+$payload.ToString()+'}'))){
            $canonical=$candidate.Replace(([string][char]13+[char]10),[string][char]10)
            if((Get-ExactGitBlob ($utf8.GetBytes($canonical))) -ceq '66523596d728cd5d268a0aeec9291bfa19879648'){$verifiedBody='66523596d728cd5d268a0aeec9291bfa19879648';break}
        }
        if(-not $verifiedBody){throw 'D202_BODY_IDENTITY'}
        $tokens=$null;$errors=$null
        [void][System.Management.Automation.Language.Parser]::ParseInput(('& '+$canonical),[ref]$tokens,[ref]$errors)
        if(@($errors).Count -ne 0){throw 'D202_BODY_PARSE'}
        $raw=$WorkspacePackBytes
        if($raw.Length -le 0 -or $raw.Length -gt 128KB -or (Get-ExactGitBlob $raw) -cne 'cbea2aee9a2d26845680ed65431e57dcdb15c02a'){throw 'D202_PACK_IDENTITY'}
        $pack=ConvertFrom-Json -InputObject ($utf8.GetString($raw))
        if($pack.schema_version -ne 1 -or $pack.basis -cne 'db1470f49b9209cacb56a0099fcfc2b6a5d42c54' -or $pack.marker -isnot [string] -or $pack.child -isnot [string]){throw 'D202_PACK_SCOPE'}
        $markerBytes=$utf8.GetBytes($pack.marker)
        $markerBlob='60161723b20668c1eeb01511bb4d881d13f14d62'
        if((Get-ExactGitBlob $markerBytes) -cne $markerBlob){throw 'D202_MARKER_PIN'}
        $marker=ConvertFrom-Json -InputObject $pack.marker
        if($marker.operation_id -cne 'LAP-P019-VALIDATE-01' -or $marker.decision -cne 'D-202' -or $marker.state -cne 'ISSUED' -or $marker.lane -cne 'SYNTHETIC_ONLY' -or $marker.runtime_tls_status -cne 'DEFERRED_NOT_RUN' -or $marker.literal_body_blob -cne $verifiedBody -or $marker.child_blob -cne '26957b775fc87b3b151524254b06a2796e816931'){throw 'D202_MARKER_SCOPE'}
        $childBytes=$utf8.GetBytes($pack.child)
        if((Get-ExactGitBlob $childBytes) -cne $marker.child_blob){throw 'D202_CHILD_PIN'}
        $packVerified=$true;$entered=$true
        $output=@(& $payload $childBytes $marker.child_blob)
        $terminal=@($output|Where-Object {$_ -is [string] -and $_.StartsWith('LAP_P019_VALIDATE ')})
        if($terminal.Count -ne 1){throw 'D202_TERMINAL_COVERAGE'}
        $receipt=ConvertFrom-Json -InputObject ($terminal[0].Substring('LAP_P019_VALIDATE '.Length))
        if($receipt.operation_id -cne 'LAP-P019-VALIDATE-01'){throw 'D202_TERMINAL_IDENTITY'}
        $receipt|Add-Member -NotePropertyName source_body_blob -NotePropertyValue $verifiedBody
        $receipt|Add-Member -NotePropertyName write_ahead_blob -NotePropertyValue $markerBlob
        $receipt|Add-Member -NotePropertyName source_pack_blob -NotePropertyValue 'cbea2aee9a2d26845680ed65431e57dcdb15c02a'
        $receipt|Add-Member -NotePropertyName wrapper_pack_verified -NotePropertyValue $true
        Write-Output ('LAP_P019_VALIDATE '+($receipt|ConvertTo-Json -Depth 16 -Compress))
    }catch{
        $msg=$_.Exception.Message
        if($msg -cnotmatch '^[A-Z_0-9]{3,100}$'){$msg='D202_WRAPPER_EXCEPTION'}
        $receipt=[ordered]@{operation_id='LAP-P019-VALIDATE-01';terminal_status='HELD';reason=$msg;phase='WRAPPER';source_body_blob=$verifiedBody;pack_verified=$packVerified;body_entered=$entered;receipt_written=$false;child_exit_unknown=$entered;recovery='DO_NOT_REPEAT_RECONCILE_ACTUAL_OUTCOME'}
        Write-Output ('LAP_P019_VALIDATE '+($receipt|ConvertTo-Json -Compress))
    }
}
