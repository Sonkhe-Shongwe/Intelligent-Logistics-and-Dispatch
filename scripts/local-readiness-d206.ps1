# D-206: ordinary desktop Command Prompt transport, read-only readiness only.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$ExpectedHead)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
& {
$r=[ordered]@{id='LAP-D206-LOCAL-READY-01';result='HELD';source_head=$null;gates=[ordered]@{};archive_count=0;archive_bytes=0;build_document_count=0;native_hash_match=$false;historical_exit='UNKNOWN_PRESERVED';historical_current_safety=$false;certificate_candidates=0;certificate_chain_status=@();certificate_key_access=$false;ordinary_browser_trust='NOT_RUN';fresh_audit='NOT_RUN';build='NOT_RUN';physical='NOT_RUN';additional_expenditure_zar=0}
function Need([bool]$ok,[string]$code){if(-not $ok){throw $code}}
function Gate([string]$name,[scriptblock]$body){
    try{& $body;$r.gates[$name]='PASS'}
    catch{$code=$_.Exception.Message;$r.gates[$name]=if($code -cmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code}else{'CHECK_FAILED'}}
}
function SafePath([string]$p){
    Need ($p -match '^[A-Za-z]:\\') 'LOCAL_PATH'
    $p=[IO.Path]::GetFullPath($p);$drive=[IO.Path]::GetPathRoot($p)
    Need ([IO.DriveInfo]::new($drive).DriveType -eq 'Fixed') 'FIXED_DRIVE'
    $cursor=$drive
    foreach($part in ($p.Substring($drive.Length) -split '\\' | Where-Object {$_})){
        $cursor=Join-Path $cursor $part
        if(Test-Path -LiteralPath $cursor){Need (-not ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE'}
    }
    return $p
}
function PrivateInput([string]$p,[switch]$root){
    $null=SafePath $p
    $a=Get-Acl -LiteralPath $p
    $owner=$a.GetOwner([Security.Principal.SecurityIdentifier]).Value
    $rules=@($a.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    Need ($rules.Count -ge 2 -and @($rules|Where-Object {$_.AccessControlType -ne 'Allow' -or $_.IdentityReference.Value -notin @($sid,'S-1-5-18')}).Count -eq 0) 'PRIVATE_ACL'
    Need (@($rules.IdentityReference.Value|Select-Object -Unique).Count -eq 2) 'PRIVATE_PRINCIPALS'
    if($root){Need ($a.AreAccessRulesProtected -and $owner -eq $sid) 'PRIVATE_ROOT_OWNER'}
    else{Need ($owner -in @($sid,'S-1-5-18','S-1-5-32-544')) 'RETAINED_OWNER'}
}
function FileHash([string]$p,[string]$alg){return (Get-FileHash -LiteralPath $p -Algorithm $alg).Hash.ToLowerInvariant()}
function StreamHash($stream){$sha=[Security.Cryptography.SHA256]::Create();try{return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}}
function Read-D194DerLength([byte[]]$data,[ref]$offset) {
    $i=[int]$offset.Value
    if ($i -ge $data.Length) { throw 'SAN_DER_LENGTH' }
    $n=[int]$data[$i];$i++
    if ($n -band 128) {
        $k=$n -band 127
        if ($k -lt 1 -or $k -gt 2 -or $i+$k -gt $data.Length -or $data[$i] -eq 0) { throw 'SAN_DER_LENGTH' }
        $n=0
        for($j=0;$j -lt $k;$j++) { $n=($n -shl 8)+$data[$i];$i++ }
        if ($n -lt 128 -or ($k -eq 2 -and $n -lt 256)) { throw 'SAN_DER_NONCANONICAL' }
    }
    if ($n -gt $data.Length-$i) { throw 'SAN_DER_BOUNDS' }
    $offset.Value=$i
    return $n
}
function Test-D194LocalhostSan([byte[]]$data) {
    if ($data.Length -lt 2 -or $data.Length -gt 8192 -or $data[0] -ne 0x30) { throw 'SAN_DER_SEQUENCE' }
    $i=1;$n=Read-D194DerLength $data ([ref]$i)
    if ($i+$n -ne $data.Length) { throw 'SAN_DER_TRAILING' }
    $found=$false
    while ($i -lt $data.Length) {
        $tag=$data[$i];$i++
        $n=Read-D194DerLength $data ([ref]$i)
        if ($tag -eq 0x82 -and $n -eq 9 -and [Text.Encoding]::ASCII.GetString($data,$i,$n) -ieq 'localhost') { $found=$true }
        $i+=$n
    }
    return $found
}

try {
    $id=[Security.Principal.WindowsIdentity]::GetCurrent()
    try{$sid=$id.User.Value;$admin=([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}finally{$id.Dispose()}
    $groups=@(& "$env:SystemRoot\System32\whoami.exe" /groups /fo csv /nh)
    Need ($LASTEXITCODE -eq 0 -and -not $admin -and (($groups -join "\n") -match '(?<![\d-])S-1-16-(8192|8448)(?![\d-])') -and (($groups -join "\n") -notmatch 'S-1-16-(12288|16384|20480)')) 'MEDIUM_SESSION_REQUIRED'
    Need ([Environment]::Is64BitProcess -and $PSVersionTable.PSVersion.Major -eq 5 -and $PSVersionTable.PSVersion.Minor -eq 1 -and (Get-ExecutionPolicy) -eq 'RemoteSigned') 'WINPS_X64_REMOTESIGNED'
    $session=[Diagnostics.Process]::GetCurrentProcess().SessionId
    Need ($session -gt 0) 'INTERACTIVE_SESSION'
    $shells=@(Get-CimInstance Win32_Process -Filter "Name='explorer.exe' AND SessionId=$session" -OperationTimeoutSec 10)
    $matching=0
    foreach($shell in $shells){$who=Invoke-CimMethod -InputObject $shell -MethodName GetOwnerSid -OperationTimeoutSec 10;if($who.ReturnValue -eq 0 -and $who.Sid -eq $sid){$matching++}}
    Need ($matching -ge 1) 'SAME_USER_DESKTOP'
    $self=Get-CimInstance Win32_Process -Filter "ProcessId=$PID" -OperationTimeoutSec 10
    Need ($null -ne $self -and $self.ParentProcessId -gt 0) 'CMD_PARENT'
    $parent=Get-CimInstance Win32_Process -Filter "ProcessId=$($self.ParentProcessId)" -OperationTimeoutSec 10
    Need ($null -ne $parent -and $parent.Name -ieq 'cmd.exe' -and $parent.SessionId -eq $session -and $parent.ExecutablePath -ieq (Join-Path $env:SystemRoot 'System32\cmd.exe')) 'CMD_PARENT'
    $parentOwner=Invoke-CimMethod -InputObject $parent -MethodName GetOwnerSid -OperationTimeoutSec 10
    Need ($parentOwner.ReturnValue -eq 0 -and $parentOwner.Sid -eq $sid) 'CMD_PARENT_USER'
    $r.gates['session']='PASS'
    $root=SafePath (Split-Path -Parent $PSScriptRoot)
    $git=(Get-Command git.exe -CommandType Application -ErrorAction Stop).Source
    $head=& $git -C $root rev-parse HEAD
    Need ($LASTEXITCODE -eq 0 -and $head -cmatch '^[a-f0-9]{40}$') 'SOURCE_HEAD'
    Need ($head -ceq $ExpectedHead) 'EXPECTED_HEAD'
    $r.source_head=$head
    $state=Get-Content -LiteralPath (Join-Path $root 'CONTINUATION_STATE.json') -Raw|ConvertFrom-Json
    Need ($state.operation.id -ceq $r.id -and $state.operation.state -ceq 'ISSUED' -and $state.operation.execution_issued -eq $true -and $null -eq $state.operation.consumed) 'NOT_ISSUED'
    $marker=Get-Content -LiteralPath (Join-Path $root 'docs\engineering\D206_LOCAL_READY_01_WRITE_AHEAD.json') -Raw|ConvertFrom-Json
    Need ($marker.id -ceq $r.id -and $marker.state -ceq 'ISSUED' -and $marker.authority -ceq 'D-206' -and $marker.execution_issued -eq $true -and $null -eq $marker.consumed -and $state.operation.marker_path -ceq 'docs/engineering/D206_LOCAL_READY_01_WRITE_AHEAD.json') 'MARKER_ID'
    Need ($marker.source_sha -ceq (& $git -C $root rev-parse 'HEAD^') -and $marker.source_sha -ceq $state.operation.source_sha) 'SOURCE_PARENT'
    Need ($marker.script_blob -ceq $state.operation.script_blob -and $marker.script_blob -ceq (& $git -C $root hash-object -- scripts/local-readiness-d206.ps1)) 'SCRIPT_IDENTITY'
    Need ($LASTEXITCODE -eq 0 -and $marker.pins_blob -ceq (& $git -C $root hash-object -- src/LaPioche.Recovery/ci-pins.json)) 'PINS_IDENTITY'
    Need ($LASTEXITCODE -eq 0) 'GIT_HASH'
    $r.gates['source']='PASS'
    $pins=Get-Content -LiteralPath (Join-Path $root 'src\LaPioche.Recovery\ci-pins.json') -Raw|ConvertFrom-Json
    $local=SafePath ([Environment]::GetFolderPath('LocalApplicationData'))
    Gate 'historical' {
        $old=SafePath (Join-Path $local 'LaPioche_P019_Validate_D202_01')
        PrivateInput $old -root
        $terminal=Join-Path $old 'validation-terminal.json';PrivateInput $terminal
        Need ((Get-Item -LiteralPath $terminal).Length -le 65536 -and (FileHash $terminal 'SHA256') -ceq '1cf0207add7aeff437de71ec7004694bc92dc251c2c11891e0a080248a8888d4') 'HISTORICAL_TERMINAL_HASH'
        $oldReceipt=Get-Content -LiteralPath $terminal -Raw|ConvertFrom-Json
        Need ($oldReceipt.operation_id -ceq 'LAP-P019-VALIDATE-01' -and $oldReceipt.reason -ceq 'D198_MEDIUM_TOKEN' -and $oldReceipt.child_exit_unknown -eq $true -and $oldReceipt.host_started -eq $false) 'HISTORICAL_TERMINAL_ID'
        $journal=SafePath (Join-Path $root '.runtime\workspace\LAP-P019-VALIDATE-01-WORKSPACE\started.json')
        Need ((Get-Item -LiteralPath $journal).Length -le 65536) 'JOURNAL_SIZE'
        $j=Get-Content -LiteralPath $journal -Raw|ConvertFrom-Json
        Need ($j.task_id -ceq 'LAP-P019-VALIDATE-01-WORKSPACE' -and $j.source_sha -ceq 'e91e8fe6f797cac97a0ee378f02f64f4848b157e' -and $j.manifest_head -ceq 'c4cad14e06033954ece8060e746a147cf23268de') 'JOURNAL_ID'
        $entry=Join-Path $old 'native-child.ps1';PrivateInput $entry
        $entrySha=FileHash $entry 'SHA256'
        $cfgPath=Join-Path $old 'build-launch.json';PrivateInput $cfgPath
        Need ((Get-Item -LiteralPath $cfgPath).Length -le 65536) 'HISTORICAL_CONFIG_SIZE'
        $cfg=Get-Content -LiteralPath $cfgPath -Raw|ConvertFrom-Json
        Need ($cfg.operation_id -ceq 'LAP-P019-VALIDATE-01' -and $cfg.lane -ceq 'SYNTHETIC_ONLY' -and $cfg.parent_pid -gt 0) 'HISTORICAL_CONFIG_ID'
        $boot=(Get-CimInstance Win32_OperatingSystem -OperationTimeoutSec 10).LastBootUpTime
        $r.historical_boot_after_terminal=([DateTime]$boot).ToUniversalTime() -gt (Get-Item -LiteralPath $terminal).LastWriteTimeUtc
        $live=@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe' OR Name='pwsh.exe'" -OperationTimeoutSec 10)
        foreach($p in $live){
            if($p.ProcessId -eq $PID){continue}
            if($p.CommandLine){
                Need ($p.CommandLine.IndexOf($entry,[StringComparison]::OrdinalIgnoreCase) -lt 0 -and $p.CommandLine.IndexOf($entrySha,[StringComparison]::OrdinalIgnoreCase) -lt 0) 'HISTORICAL_CHILD_LIVE'
            }elseif(-not $r.historical_boot_after_terminal){
                $who=Invoke-CimMethod -InputObject $p -MethodName GetOwnerSid -OperationTimeoutSec 10
                Need ($who.ReturnValue -eq 0 -and $who.Sid -ne $sid) 'HISTORICAL_PROCESS_UNOBSERVABLE'
            }
        }
        Need ($r.historical_boot_after_terminal -or @($live|Where-Object {$_.ProcessId -eq $cfg.parent_pid}).Count -eq 0) 'HISTORICAL_PARENT_PID_PRESENT'
        $r.historical_current_safety=$true
    }
    Gate 'storage' {
        $drive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($local))
        Need ($drive.AvailableFreeSpace -ge 2GB) 'FREE_SPACE'
        Need (-not (Test-Path -LiteralPath (Join-Path $local 'LaPioche_D206_LocalBuild_01'))) 'BUILD_PATH_EXISTS'
        $a=Get-Acl -LiteralPath $local
        Need ($a.GetOwner([Security.Principal.SecurityIdentifier]).Value -eq $sid) 'LOCAL_DATA_OWNER'
        Need (@($a.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])|Where-Object {$_.AccessControlType -eq 'Allow' -and $_.IdentityReference.Value -notin @($sid,'S-1-5-18','S-1-5-32-544') -and ($_.FileSystemRights -band [Security.AccessControl.FileSystemRights]::Write)}).Count -eq 0) 'LOCAL_DATA_WRITE_ACL'
    }
    Gate 'toolchain' {
        $dotnet=SafePath (Join-Path $env:ProgramFiles 'dotnet\dotnet.exe')
        $sig=Get-AuthenticodeSignature -LiteralPath $dotnet
        Need ($sig.Status -eq 'Valid' -and $sig.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false) -in @('Microsoft Corporation','.NET')) 'DOTNET_SIGNATURE'
        $sdks=@(& $dotnet --list-sdks);Need ($LASTEXITCODE -eq 0 -and @($sdks -match '^10\.0\.404 \[').Count -eq 1) 'SDK_PIN'
        $rt=@(& $dotnet --list-runtimes);Need ($LASTEXITCODE -eq 0 -and @($rt -match '^Microsoft\.NETCore\.App 10\.0\.15 \[').Count -eq 1 -and @($rt -match '^Microsoft\.AspNetCore\.App 10\.0\.15 \[').Count -eq 1) 'RUNTIME_PIN'
    }
    Gate 'archives' {
        $q=SafePath (Join-Path $local 'LaPioche_P019_Quarantine_D190_01')
        PrivateInput $q -root
        Need ($pins.packages.Count -eq 13) 'PACKAGE_COUNT'
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        foreach($p in $pins.packages){
            $file=Join-Path $q ($p.id+'.'+$p.version+'.nupkg');PrivateInput $file
            Need ((Get-Item -LiteralPath $file).Length -eq $p.bytes) 'PACKAGE_LENGTH'
            $hex=(Get-FileHash -LiteralPath $file -Algorithm SHA512).Hash
            $bytes=[byte[]]::new(64);for($i=0;$i -lt 64;$i++){$bytes[$i]=[Convert]::ToByte($hex.Substring($i*2,2),16)}
            Need ([Convert]::ToBase64String($bytes) -ceq $p.raw_sha512) 'PACKAGE_RAW_HASH'
            $r.archive_count++;$r.archive_bytes+=$p.bytes
            $prefix=$p.id+'/'+$p.version+'/'
            $zip=[IO.Compression.ZipFile]::OpenRead($file)
            try {
                foreach($d in $pins.reviewed_build_documents.PSObject.Properties){
                    if(-not $d.Name.StartsWith($prefix,[StringComparison]::Ordinal)){continue}
                    $name=$d.Name.Substring($prefix.Length)
                    $entries=@($zip.Entries|Where-Object {$_.FullName -ceq $name})
                    Need ($entries.Count -eq 1 -and $entries[0].Length -le 2MB) 'BUILD_DOCUMENT_ENTRY'
                    $stream=$entries[0].Open();try{Need ((StreamHash $stream) -ceq $d.Value) 'BUILD_DOCUMENT_HASH'}finally{$stream.Dispose()}
                    $r.build_document_count++
                }
                if(($p.id+'/'+$p.version) -ceq $pins.native.package){
                    $entries=@($zip.Entries|Where-Object {$_.FullName -ceq $pins.native.entry})
                    Need ($entries.Count -eq 1 -and $entries[0].Length -le 64MB) 'NATIVE_ENTRY'
                    $stream=$entries[0].Open();try{$r.native_hash_match=(StreamHash $stream) -ceq $pins.native.sha256}finally{$stream.Dispose()}
                    Need $r.native_hash_match 'NATIVE_HASH'
                }
            }finally{$zip.Dispose()}
        }
        Need ($r.archive_count -eq 13 -and $r.archive_bytes -eq 31104361 -and $r.build_document_count -eq 9 -and $r.native_hash_match) 'ARCHIVE_CLOSURE'
    }
    Gate 'tls' {
        $now=[DateTime]::UtcNow;$candidates=@()
        foreach($cert in @(Get-ChildItem Cert:\CurrentUser\My)){
            if(-not $cert.HasPrivateKey -or $cert.NotBefore.ToUniversalTime() -gt $now -or $cert.NotAfter.ToUniversalTime() -le $now){continue}
            $san=@($cert.Extensions|Where-Object {$_.Oid.Value -ceq '2.5.29.17'})
            $eku=@($cert.Extensions|Where-Object {$_.Oid.Value -ceq '2.5.29.37'})
            if($san.Count -ne 1 -or -not (Test-D194LocalhostSan $san[0].RawData) -or $eku.Count -ne 1){continue}
            $typed=[Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension]::new($eku[0],$eku[0].Critical)
            if(@($typed.EnhancedKeyUsages|Where-Object {$_.Value -ceq '1.3.6.1.5.5.7.3.1'}).Count -eq 1){$candidates+=$cert}
        }
        $r.certificate_candidates=$candidates.Count
        Need ($candidates.Count -eq 1) 'TLS_EXACT_CANDIDATE'
        $cert=$candidates[0]
        $chain=[Security.Cryptography.X509Certificates.X509Chain]::new()
        try {
            $chain.ChainPolicy.RevocationMode='Online';$chain.ChainPolicy.RevocationFlag='ExcludeRoot';$chain.ChainPolicy.VerificationFlags='NoFlag'
            $chain.ChainPolicy.UrlRetrievalTimeout=[TimeSpan]::FromSeconds(15)
            [void]$chain.ChainPolicy.ApplicationPolicy.Add([Security.Cryptography.Oid]::new('1.3.6.1.5.5.7.3.1'))
            $valid=$chain.Build($cert)
            $r.certificate_chain_status=@($chain.ChainStatus|ForEach-Object {$_.Status.ToString()})
            Need ($valid -and @($chain.ChainStatus|Where-Object {$_.Status -ne 'NoError'}).Count -eq 0) 'TLS_CHAIN'
        }finally{$chain.Dispose()}
        $key=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
        Need ($null -ne $key) 'TLS_RSA_KEY'
        $public=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPublicKey($cert)
        try {
            $challenge=[Text.Encoding]::ASCII.GetBytes('LAP-D206-LOCAL-READY-01-key-access')
            $signature=$key.SignData($challenge,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
            $r.certificate_key_access=$public.VerifyData($challenge,$signature,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
            Need $r.certificate_key_access 'TLS_KEY_ACCESS'
        }finally{$key.Dispose();if($null -ne $public){$public.Dispose()}}
    }
    if(@($r.gates.Values|Where-Object {$_ -ne 'PASS'}).Count -eq 0 -and $r.gates.Count -eq 7){$r.result='REVIEW_REQUIRED'}
}catch{
    $code=$_.Exception.Message
    $r.gates['admission']=if($code -cmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code}else{'ADMISSION_FAILED'}
}
$out='LAP_D206_READINESS '+($r|ConvertTo-Json -Depth 6 -Compress)
Write-Output $out
try{Set-Clipboard -Value $out}catch{}
}
