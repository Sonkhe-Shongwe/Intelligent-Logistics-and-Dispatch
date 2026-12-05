param([string]$PipeName,[string]$ConfigSha,[string]$EntrySha,[int]$ParentPid)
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
$scratch=FixedLocal $PSScriptRoot
$owned=$true
$supervision=[ordered]@{peak_observed_scratch_bytes=0L}
$parentHandle=[IntPtr]::Zero;$pipe=$null;$rc=1
$qpcStart=[Diagnostics.Stopwatch]::GetTimestamp()
function Need-Time {
    if(([Diagnostics.Stopwatch]::GetTimestamp()-$qpcStart)/[double][Diagnostics.Stopwatch]::Frequency -ge 150){throw 'D202_WORK_DEADLINE'}
    if($parentHandle -ne [IntPtr]::Zero -and [Lapio164.Native198]::Exited($parentHandle)){throw 'D202_PARENT_EXIT'}
}
try {
    if($PipeName -cnotmatch '^LapioP019_[a-f0-9]{32}$' -or $ConfigSha -cnotmatch '^[a-f0-9]{64}$' -or $EntrySha -cnotmatch '^[a-f0-9]{64}$' -or $ParentPid -le 0){throw 'D202_CHILD_SCOPE'}
    if((Get-ExecutionPolicy) -cne 'RemoteSigned' -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or -not [Environment]::Is64BitProcess){throw 'D202_CHILD_SHELL'}
    $entry=FixedLocal (Join-Path $scratch 'native-child.ps1')
    $config=FixedLocal (Join-Path $scratch 'build-launch.json')
    Assert-D202PrivateFile $entry
    Assert-D202PrivateFile $config
    if((Hash-File $entry 'SHA256') -cne $EntrySha -or (Hash-File $config 'SHA256') -cne $ConfigSha){throw 'D202_CHILD_INPUT'}
    $cfg=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($config,[Text.UTF8Encoding]::new($false,$true)))
    if($cfg.operation_id -cne 'LAP-P019-VALIDATE-01' -or $cfg.lane -cne 'SYNTHETIC_ONLY' -or $cfg.parent_pid -ne $ParentPid -or $cfg.qpc_frequency -cne [string][Diagnostics.Stopwatch]::Frequency){throw 'D202_CHILD_BINDING'}
    $qpcStart=[long]$cfg.qpc_start
    if($qpcStart -le 0 -or $qpcStart -gt [Diagnostics.Stopwatch]::GetTimestamp()){throw 'D202_CHILD_CLOCK'}
    $pipe=[IO.Pipes.NamedPipeClientStream]::new('.',$PipeName,[IO.Pipes.PipeDirection]::InOut,[IO.Pipes.PipeOptions]::Asynchronous,[Security.Principal.TokenImpersonationLevel]::Identification)
    $pipe.Connect(30000)
    if((Read-D198Frame $pipe 1 30) -cne 'J'){throw 'D202_JOB_SIGNAL'}
    Initialize-D198Native
    if([Lapio164.Native198]::Server($pipe.SafePipeHandle) -ne $ParentPid){throw 'D202_PIPE_SERVER'}
    $parentHandle=[Lapio164.Native198]::Watch($ParentPid)
    $self=[Lapio164.Native198]::Self()
    if($self.Elevated -ne 0 -or $self.Integrity -lt 8192 -or $self.Integrity -ge 12288 -or $self.Sid -cne $cfg.owner_sid -or $self.Session -ne $cfg.owner_session){throw 'D202_CHILD_TOKEN'}
    [Lapio164.Native198]::SelfQuiescent()
    Write-D198Frame $pipe 'R'
    $gateSha=Read-D198Frame $pipe 64 150
    $gate=FixedLocal (Join-Path $scratch 'build-admission.json')
    Assert-D202PrivateFile $gate
    if((Hash-File $gate 'SHA256') -cne $gateSha){throw 'D202_GATE_HASH'}
    $record=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($gate,[Text.UTF8Encoding]::new($false,$true)))
    if($record.operation_id -cne $cfg.operation_id -or $record.config_sha256 -cne $ConfigSha -or $record.entry_sha256 -cne $EntrySha -or $record.fixture -cne 'D202_SYNTHETIC_ONLY'){throw 'D202_GATE_BINDING'}
    $fixture=Join-Path $scratch 'medium-fixture.txt'
    SaveNew $fixture 'synthetic-medium-data'
    $logPath=Join-Path $scratch 'medium-log.txt'
    $log=New-D202PrivateFile $logPath ([IO.FileShare]::Read)
    try{$bytes=[Text.Encoding]::UTF8.GetBytes('synthetic-log');$log.Write($bytes,0,$bytes.Length);$log.Flush($true)}finally{$log.Dispose()}
    Assert-D202PrivateFile $logPath
    [Lapio164.Native198]::SelfQuiescent()
    SaveNew (Join-Path $scratch 'build-child-terminal.json') (([ordered]@{operation_id=$cfg.operation_id;config_sha256=$ConfigSha;gate_sha256=$gateSha;medium_token=$true;job_quiescent=$true;pipe_verified=$true;private_files=$true;fixture_sha256=(Hash-File $fixture 'SHA256');log_sha256=(Hash-File $logPath 'SHA256');project_build_started=$false;host_started=$false})|ConvertTo-Json -Compress)
    $rc=0
}catch{
    # No raw path/SID/error data. Only bounded diagnostic code after parent authentication.
    if($parentHandle -ne [IntPtr]::Zero){
        try{$reason=$_.Exception.Message;if($reason -cnotmatch '^[A-Z_0-9]{3,100}$'){$reason='D202_CHILD_EXCEPTION'};SaveNew (Join-Path $scratch 'child-hold.json') (([ordered]@{reason=$reason})|ConvertTo-Json -Compress)}catch{}
    }
}finally{if($null -ne $pipe){$pipe.Dispose()};if($parentHandle -ne [IntPtr]::Zero){[Lapio164.Native198]::Close($parentHandle)}}
exit $rc
