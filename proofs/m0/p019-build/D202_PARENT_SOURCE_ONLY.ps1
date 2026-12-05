# D-194/D-195 parent preparation coordinator. Source only; not an owner command.
# Requires the separately pinned inert archive, audit and platform definitions.
# A future reviewed composite must bind the issued marker and parse exact bodies.
throw 'SOURCE_ONLY: D194 parent preparation not activated'

$D194ParentSourceOnly=$true
$D194ManifestBlob='a9668e1cdcd8e4b765cce6da930641b867853e9a'
$D194PayloadBlob='9d8a8080e11069b33307b5d24b137ce0e08ea4c3'
$D194GuardBlob='c10140b3a35420dffabce2d52c1d1e35deb3d2d7'
$D194AuditBlob='986f8eb2e15208baa82576d5c402c8311b40e693'
$D194PlatformBlob='603ba3f514144f61a857c2bc72192f673702b77c'
$D194WorkerBlob='41eeca2441c2af0e9229c3143e27e406f04fbe28'
$D194LauncherBlob='223dbe5bd47e3ef5da350cb6ccc461002bfc1af6'
$D194ChildBlob='2e021f3c772572ce449190b9172a6be256d984ae'

    function Scratch-Check([switch]$Final) {
        if ($Final) { if ($sw.Elapsed.TotalSeconds -ge 1500) { throw 'FINAL_DEADLINE' } } else { Need-Time }
        $cap=480MB
        if ($Final) { $cap=512MB }
        if ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($scratch)).AvailableFreeSpace -lt 2GB) { throw 'FREE_SPACE' }
        $q=[Collections.Generic.Queue[string]]::new();$q.Enqueue($scratch)
        $sum=0L;$count=0
        while ($q.Count) {
            if ($Final) { if ($sw.Elapsed.TotalSeconds -ge 1500) { throw 'FINAL_DEADLINE' } } else { Need-Time }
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
    if ($bytes.Length -eq 0 -or ([long](Scratch-Check)+$bytes.Length) -gt 480MB) { throw 'SCRATCH_PREWRITE_CAP' }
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

function Hold-D194StagedInputs($pins,[System.Collections.Generic.List[IO.FileStream]]$held) {
    # Preserve read leases through child termination and receipt reconciliation.
    if ($held.Count -ne 0) { throw 'STAGED_LEASE_INITIAL' }
    $source=FixedLocal (Join-Path $scratch 'source')
    $feed=FixedLocal (Join-Path $scratch 'feed')
    $sourceNames=@()
    foreach($p in $pins.source_files) {
        Need-Time
        $rel=$p.path.Substring('proofs/m0/p019/'.Length)
        $path=FixedLocal (Join-Path $source ($rel.Replace('/','\')))
        Hold-D194PrivateInput $path 65536 $held
        $raw=[IO.File]::ReadAllBytes($path)
        if ($raw.Length -ne $p.bytes -or (Get-D194GitBlob $raw) -cne $p.blob) { throw 'STAGED_SOURCE_BLOB' }
        $sourceNames+= $rel
    }
    $observed=@(Get-ChildItem -LiteralPath $source -Force)
    $expectedRoot=@($sourceNames | ForEach-Object { ($_ -split '/')[0] } | Select-Object -Unique)
    if ($observed.Count -ne $expectedRoot.Count -or @($observed | Where-Object { $_.Name -cnotin $expectedRoot }).Count) { throw 'STAGED_SOURCE_ROOT_SET' }
    $web=@(Get-ChildItem -LiteralPath (Join-Path $source 'web') -Force)
    if ($web.Count -ne 3 -or @($web | Where-Object { $_.PSIsContainer -or ('web/'+$_.Name) -cnotin $sourceNames }).Count) { throw 'STAGED_WEB_SET' }
    $expectedFeed=@($pins.packages | ForEach-Object { $_.id+'.'+$_.version+'.nupkg' })
    $items=@(Get-ChildItem -LiteralPath $feed -Force)
    if ($items.Count -ne 13 -or @($items | Where-Object { $_.PSIsContainer -or $_.Name -cnotin $expectedFeed }).Count) { throw 'STAGED_FEED_SET' }
    foreach($p in $pins.packages) {
        Need-Time
        $path=FixedLocal (Join-Path $feed ($p.id+'.'+$p.version+'.nupkg'))
        Hold-D194PrivateInput $path $p.bytes $held
        if ((Get-Item -LiteralPath $path).Length -ne $p.bytes -or (Hash-File $path 'SHA512') -cne $p.raw_sha512) { throw 'STAGED_FEED_HASH' }
    }
    if ($held.Count -ne 30) { throw 'STAGED_LEASE_COVERAGE' }
}

function Get-D194BoundAudit($pins,[System.Collections.IDictionary]$audit,[System.Collections.Generic.List[IO.FileStream]]$held,[DateTimeOffset]$started,[DateTimeOffset]$finished) {
    # The result must come from this invocation of Invoke-D195MandatoryAudit.
    Need-Time
    if ($audit.gate -isnot [bool] -or -not $audit.gate -or $audit.advisories.Count -ne 0 -or
        $audit.packages.Count -ne 13 -or $audit.requests -lt 3 -or $audit.requests -gt 18 -or
        $audit.requests -ne $audit.pages.Count -or $audit.requests -ne $audit.http_attempts.Count -or
        $audit.body_bytes -le 0 -or $audit.body_bytes -gt 64MB) { throw 'AUDIT_BOUND_GATE' }
    if ($finished -lt $started -or ($finished-$started).TotalSeconds -gt 600 -or $finished -gt [DateTimeOffset]::UtcNow) { throw 'AUDIT_BOUND_TIME' }
    $total=0L;$latest=[DateTimeOffset]::MinValue
    for($i=0;$i -lt $audit.pages.Count;$i++) {
        Need-Time
        $page=$audit.pages[$i];$attempt=$audit.http_attempts[$i]
        $expectedKind=if($i -eq 0){'service'}elseif($i -eq 1){'index'}else{'page'}
        $cap=if($i -lt 2){1MB}else{32MB}
        if ($page.kind -cne $expectedKind -or $attempt.kind -cne $expectedKind -or
            $page.url -cne $attempt.url -or $attempt.status_code -ne 200 -or
            $page.bytes -le 0 -or $page.bytes -gt $cap -or $page.sha256 -notmatch '^[a-f0-9]{64}$' -or
            $attempt.elapsed_ms -lt 0 -or $attempt.elapsed_ms -gt 180000 -or @($attempt.residual_encodings).Count) { throw 'AUDIT_BOUND_PAGE' }
        $file=FixedLocal (Join-Path $scratch ('advisory_'+($i+1)+'.json'))
        Hold-D194PrivateInput $file $cap $held
        if ((Get-Item -LiteralPath $file).Length -ne $page.bytes -or (Hash-File $file 'SHA256') -cne $page.sha256) { throw 'AUDIT_BOUND_BODY' }
        $total+=[long]$page.bytes
        if ($i -ge 2) {
            $stamp=[DateTimeOffset]::Parse($page.updated,[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::None)
            if ($stamp -gt $finished) { throw 'AUDIT_BOUND_FUTURE' }
            if ($stamp -gt $latest) { $latest=$stamp }
        }
    }
    if ($total -ne $audit.body_bytes -or $total -gt 64MB -or ($finished-$latest).TotalDays -gt 7) { throw 'AUDIT_BOUND_COVERAGE' }
    foreach($p in $pins.packages) {
        if (@($audit.packages | Where-Object { $_.id -ceq $p.id -and $_.version -ceq $p.version -and $_.advisory -ceq 'NO_MATCH_IN_RETRIEVED_FEED' }).Count -ne 1) { throw 'AUDIT_BOUND_PIN' }
    }
    $bound=[ordered]@{schema_version=1;manifest_blob=$D194ManifestBlob;started_utc=$started.ToString('o');finished_utc=$finished.ToString('o');gate=$true;requests=$audit.requests;body_bytes=$audit.body_bytes;pages=$audit.pages;packages=$audit.packages;advisories=@()}
    $path=Join-Path $scratch 'bound-audit.json'
    SaveNew $path ($bound | ConvertTo-Json -Depth 12 -Compress)
    Hold-D194PrivateInput $path 1MB $held
    return [ordered]@{sha256=(Hash-File $path 'SHA256');record=$bound}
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

function Read-D194Control([string]$name) {
    Need-Time
    if ($name -notin @('build-ready.json','build-child-terminal.json','build-launcher-terminal.json')) { throw 'CONTROL_NAME' }
    $target=FixedLocal (Join-Path $scratch $name)
    Hold-D194PrivateInput $target 1MB $controlHeld
    $raw=[IO.File]::ReadAllBytes($target)
    if ($raw.Length -le 0 -or $raw.Length -gt 1MB) { throw 'CONTROL_SIZE' }
    $text=[Text.UTF8Encoding]::new($false,$true).GetString($raw)
    Assert-StrictJson $text $false
    return [ordered]@{record=(ConvertFrom-Json -InputObject $text);sha256=(Hash-Bytes $raw)}
}

function Stage-D194ControlComponent([string]$name,[string]$blob,[byte[]]$raw) {
    if ($name -notin @('D194_BUILD_INPUTS.json','D194_BUILD_WORKER_SOURCE_ONLY.py','D194_MEDIUM_LAUNCHER_SOURCE_ONLY.py','D194_BUILD_CHILD_SOURCE_ONLY.py') -or
        $raw.Length -le 0 -or $raw.Length -gt 65536 -or (Get-D194GitBlob $raw) -cne $blob) { throw 'CONTROL_COMPONENT' }
    $target=FixedLocal (Join-Path $scratch $name)
    SaveNew $target ([Text.UTF8Encoding]::new($false,$true).GetString($raw))
    Hold-D194PrivateInput $target 65536 $controlHeld
    if ((Get-D194GitBlob ([IO.File]::ReadAllBytes($target))) -cne $blob) { throw 'CONTROL_COMPONENT_STAGED' }
    return (Hash-File $target 'SHA256')
}

function Start-D194FixedLauncher([string]$python,[string]$expectedHash,[string]$configHash) {
    Need-Time
    $python=FixedLocal $python
    if ([IO.Path]::GetFileName($python) -ine 'python.exe' -or
        (Hash-File $python 'SHA256') -cne $expectedHash -or $configHash -notmatch '^[a-f0-9]{64}$') { throw 'LAUNCHER_INTERPRETER' }
    $script=FixedLocal (Join-Path $scratch 'D194_MEDIUM_LAUNCHER_SOURCE_ONLY.py')
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$python
    $info.Arguments='-I -S -B "'+$script+'" '+$configHash
    $info.WorkingDirectory=$scratch
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.EnvironmentVariables.Clear()
    foreach($name in @('SystemRoot','WINDIR','SystemDrive','ComSpec','ProgramFiles','USERPROFILE','LOCALAPPDATA','APPDATA')) {
        $value=[Environment]::GetEnvironmentVariable($name)
        if ($value) { $info.EnvironmentVariables[$name]=$value }
    }
    $info.EnvironmentVariables['PATH']=(Join-Path $env:SystemRoot 'System32')
    $info.EnvironmentVariables['TEMP']=(Join-Path $scratch 'temp')
    $info.EnvironmentVariables['TMP']=(Join-Path $scratch 'temp')
    $proc=[Diagnostics.Process]::Start($info)
    if ($null -eq $proc) { throw 'LAUNCHER_START' }
    return $proc
}

function Invoke-D194ParentPreparation($issuedMarkerBytes,[string]$reviewedMarkerBlob,$manifestBytes,$payloadBytes,[System.Collections.IDictionary]$components,[System.Collections.IDictionary]$supervision) {
    # No issued marker exists at this revision. This guard remains unconditional.
    if ($D194ParentSourceOnly) { throw 'SOURCE_ONLY' }
    if ($supervision.Count -ne 0) { throw 'SUPERVISION_INITIAL_STATE' }
    Set-StrictMode -Version Latest
    $ErrorActionPreference='Stop'
    $sw=[Diagnostics.Stopwatch]::StartNew()
    $qpcStart=[Diagnostics.Stopwatch]::GetTimestamp()
    $scratch=$null;$owned=$false;$archiveLease=$null
    $held=[Collections.Generic.List[IO.FileStream]]::new()
    $auditHeld=[Collections.Generic.List[IO.FileStream]]::new()
    $controlHeld=[Collections.Generic.List[IO.FileStream]]::new()
    $launcherProc=$null;$launcherTerminalConfirmed=$false
    $supervision.peak_observed_scratch_bytes=0L
    $supervision.preparation_complete=$false
    $supervision.reservation_created=$false
    $supervision.terminal_status='HELD'
    $supervision.reason='NOT_COMPLETED'
    $supervision.child_exit_unknown=$false
    $supervision.phase='BIND_INPUTS'
    $supervision.operation_id='LAP-P019-BUILD-01'
    $supervision.receipt_written=$false
    $supervision.host_started=$false
    try {
        if ($reviewedMarkerBlob -notmatch '^[a-f0-9]{40}$' -or
            (Get-D194GitBlob $issuedMarkerBytes) -cne $reviewedMarkerBlob -or
            (Get-D194GitBlob $manifestBytes) -cne $D194ManifestBlob -or
            (Get-D194GitBlob $payloadBytes) -cne $D194PayloadBlob) { throw 'PARENT_BLOB_BINDING' }
        $utf8=[Text.UTF8Encoding]::new($false,$true)
        $markerText=$utf8.GetString($issuedMarkerBytes)
        $manifestText=$utf8.GetString($manifestBytes)
        $payloadText=$utf8.GetString($payloadBytes)
        Assert-StrictJson $markerText $false
        # The manifest is exact Git-blob-bound above; its nine reviewed XML keys contain '/'.
        # The advisory lexer deliberately rejects such keys. Parse only the exact pinned bytes here.
        Assert-StrictJson $payloadText $false
        $marker=ConvertFrom-Json -InputObject $markerText
        $pins=ConvertFrom-Json -InputObject $manifestText
        $bundle=ConvertFrom-Json -InputObject $payloadText
        # Exact marker schema must be bound by a separately reviewed issued composite.
        # No generic owner-supplied activation or boolean admission is accepted here.
        if ($marker.operation_id -cne 'LAP-P019-BUILD-01' -or $marker.state -cne 'ISSUED' -or
            $marker.manifest_blob -cne $D194ManifestBlob -or $marker.payload_blob -cne $D194PayloadBlob -or
            $marker.worker_blob -cne $D194WorkerBlob -or $marker.launcher_blob -cne $D194LauncherBlob -or
            $marker.child_blob -cne $D194ChildBlob -or $marker.archive_guard_blob -cne $D194GuardBlob -or
            $marker.audit_blob -cne $D194AuditBlob -or $marker.platform_blob -cne $D194PlatformBlob) { throw 'PARENT_MARKER_SCOPE' }
        if ($pins.execution_enabled -or $pins.restore_enabled -or $pins.build_enabled -or $pins.host_enabled) { throw 'FROZEN_FLAGS' }
        $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
        $local=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
        $root=FixedLocal (Join-Path $local 'LaPioche_P019_Build_D194_01')
        $supervision.phase='RESERVE'
        $scratch=New-D194PrivateDirectory $root $sid
        $owned=$true
        # A fixed existing root is a hold even if the receipt is missing.
        $supervision.reservation_created=$true
        SaveNew (Join-Path $scratch 'operation.json') (([ordered]@{operation_id=$marker.operation_id;status='RESERVED_NO_REPLAY';issued_marker_blob=$reviewedMarkerBlob;manifest_blob=$D194ManifestBlob;started_utc=[DateTimeOffset]::UtcNow.ToString('o');qpc_start=[string]$qpcStart;qpc_frequency=[string][Diagnostics.Stopwatch]::Frequency}) | ConvertTo-Json -Compress)
        foreach($name in @('source','feed','cli','home','appdata','localappdata','temp','packages','http','plugins','scratch')) {
            [void](New-D194PrivateDirectory (Join-Path $scratch $name) $sid)
        }
        [void](New-D194PrivateDirectory (Join-Path $scratch 'source\web') $sid)
        $supervision.phase='PLATFORM_METADATA'
        $platform=[ordered]@{tools=@();additional=@();metadata_gate=$false;dotnet_identity_gate=$false;platform_admitted=$false;python_path=$null;python_sha256=$null;dotnet_path=$null;dotnet_sha256=$null}
        Test-D194InstalledDotnet $pins $platform
        $supervision.platform=[ordered]@{tools=$platform.tools;additional=$platform.additional;metadata_gate=$platform.metadata_gate;dotnet_identity_gate=$platform.dotnet_identity_gate;platform_admitted=$platform.platform_admitted}
        # The current metadata-only component deliberately sets platform_admitted=false.
        # A reviewed actual .NET/Python security and provenance admission is required
        # before invoking even the fixed interpreter; never take a caller Boolean.
        if (-not $platform.platform_admitted) { throw 'PLATFORM_SECURITY_ADMISSION' }
        if (-not [Diagnostics.Stopwatch]::IsHighResolution -or
            $platform.python_sha256 -notmatch '^[a-f0-9]{64}$' -or
            $platform.dotnet_sha256 -notmatch '^[a-f0-9]{64}$') { throw 'PLATFORM_BINDING' }
        $supervision.phase='ARCHIVE_INPUTS'
        $archiveLease=Test-D194ArchiveInputs $pins
        $supervision.archives=$archiveLease.evidence
        if ($archiveLease.evidence.build_document_hashes.Count -ne 9) { throw 'XML_BYTE_COVERAGE' }
        # All nine retained text semantics were independently reconciled on 5 Dec.
        # Test-D194ArchiveInputs rehashes exact actual bytes against those pins.
        $supervision.phase='TLS_METADATA'
        $tls=[ordered]@{metadata_gate=$false;medium_key_access=$false;browser_trust_verified=$false}
        $supervision.tls=$tls
        $tlsInternal=Test-D194TlsMetadata $tls
        if (-not $tls.metadata_gate -or $tlsInternal.der_sha256 -notmatch '^[a-f0-9]{64}$') { throw 'TLS_METADATA' }
        $supervision.phase='MEDIUM_CHILD'
        if ($components.Count -ne 3) { throw 'COMPONENT_COUNT' }
        $componentNames=@('D194_BUILD_WORKER_SOURCE_ONLY.py','D194_MEDIUM_LAUNCHER_SOURCE_ONLY.py','D194_BUILD_CHILD_SOURCE_ONLY.py')
        foreach($name in $componentNames) { if (-not $components.Contains($name)) { throw 'COMPONENT_SET' } }
        [void](Stage-D194ControlComponent 'D194_BUILD_INPUTS.json' $D194ManifestBlob $manifestBytes)
        $workerHash=Stage-D194ControlComponent $componentNames[0] $D194WorkerBlob $components[$componentNames[0]]
        $launcherHash=Stage-D194ControlComponent $componentNames[1] $D194LauncherBlob $components[$componentNames[1]]
        $runnerHash=Stage-D194ControlComponent $componentNames[2] $D194ChildBlob $components[$componentNames[2]]
        Hold-D194PrivateInput (Join-Path $scratch 'operation.json') 65536 $controlHeld
        $launchRecord=[ordered]@{schema_version=1;operation_id=$marker.operation_id;issued_marker_blob=$reviewedMarkerBlob;manifest_blob=$D194ManifestBlob;operation_sha256=(Hash-File (Join-Path $scratch 'operation.json') 'SHA256');python_sha256=$platform.python_sha256;runner_sha256=$runnerHash;worker_sha256=$workerHash;worker_blob=$D194WorkerBlob;launcher_sha256=$launcherHash;dotnet_sha256=$platform.dotnet_sha256;dotnet_path=$platform.dotnet_path;cert_der_sha256=$tlsInternal.der_sha256;start_monotonic=($qpcStart/[double][Diagnostics.Stopwatch]::Frequency);parent_pid=$PID}
        $configHash=Save-D194Control 'build-launch.json' $launchRecord
        $launcherProc=Start-D194FixedLauncher $platform.python_path $platform.python_sha256 $configHash
        $supervision.child_exit_unknown=$true
        while (-not (Test-Path -LiteralPath (Join-Path $scratch 'build-ready.json'))) {
            Need-Time
            [void](Scratch-Check)
            if ($launcherProc.WaitForExit(250)) { throw 'LAUNCHER_EXIT_BEFORE_READY' }
        }
        $ready=Read-D194Control 'build-ready.json'
        if ($ready.record.operation_id -cne $marker.operation_id -or
            $ready.record.config_sha256 -cne $configHash -or
            $ready.record.medium_tls_key_access -isnot [bool] -or -not $ready.record.medium_tls_key_access -or
            $ready.record.medium_token_observed -isnot [bool] -or -not $ready.record.medium_token_observed -or
            $launcherProc.HasExited) { throw 'MEDIUM_READY' }
        $tls.medium_key_access=$true
        $supervision.phase='MANDATORY_AUDIT'
        $audit=[ordered]@{gate=$false;requests=0;pages=@();packages=@();advisories=@();http_attempts=@();body_bytes=0L}
        $supervision.audit=$audit
        $auditStarted=[DateTimeOffset]::UtcNow
        Invoke-D195MandatoryAudit $audit
        $auditFinished=[DateTimeOffset]::UtcNow
        $bound=Get-D194BoundAudit $pins $audit $auditHeld $auditStarted $auditFinished
        if ($launcherProc.HasExited) { throw 'LAUNCHER_EXIT_DURING_AUDIT' }
        $supervision.phase='STAGE'
        $sourceResult=[ordered]@{gate=$false;files=@()}
        $feedResult=[ordered]@{gate=$false;packages=@()}
        $supervision.source=$sourceResult;$supervision.feed=$feedResult
        Copy-D194FrozenSource $pins $bundle $sourceResult
        Copy-D194ArchiveFeed $pins $archiveLease $audit $feedResult
        Hold-D194StagedInputs $pins $held
        if (-not $sourceResult.gate -or -not $feedResult.gate -or $held.Count -ne 30 -or $launcherProc.HasExited) { throw 'BUILD_STAGE_GATE' }
        $admission=[ordered]@{platform_admitted=$platform.platform_admitted;medium_token_verified=$ready.record.medium_token_observed;medium_tls_key_access=$tls.medium_key_access;source_staged=$sourceResult.gate;feed_staged=$feedResult.gate;build_xml_semantics_reviewed=($archiveLease.evidence.build_document_hashes.Count -eq 9);input_leases_held=($held.Count -eq 30);operation_reserved=$supervision.reservation_created}
        $gate=[ordered]@{operation_id=$marker.operation_id;config_sha256=$configHash;ready_sha256=$ready.sha256;audit_sha256=$bound.sha256;admission=$admission}
        $supervision.phase='BUILD'
        [void](Save-D194Control 'build-admission.json' $gate)
        while (-not $launcherProc.WaitForExit(250)) {
            Need-Time
            [void](Scratch-Check)
        }
        $supervision.phase='RECONCILE'
        $launchReceipt=Read-D194Control 'build-launcher-terminal.json'
        $lt=$launchReceipt.record
        if ($lt.operation_id -cne $marker.operation_id -or $lt.config_sha256 -cne $configHash -or
            -not $lt.child_exit_confirmed -or -not $lt.job_empty_confirmed -or -not $lt.token_verified -or $lt.child_exit_unknown) { throw 'JOB_EXIT_UNCONFIRMED' }
        $launcherTerminalConfirmed=$true
        $supervision.child_exit_unknown=$false
        $supervision.launcher=[ordered]@{sha256=$launchReceipt.sha256;exit_code=$launcherProc.ExitCode;child_exit_code=$lt.child_exit_code;job_empty_confirmed=$true;token_verified=$true;status=$lt.status}
        if ($launcherProc.ExitCode -ne 0 -or $lt.child_exit_code -ne 0 -or $lt.status -cne 'REVIEW_REQUIRED') { throw 'BUILD_HELD' }
        $childReceipt=Read-D194Control 'build-child-terminal.json'
        $ct=$childReceipt.record
        if ($childReceipt.sha256 -cne $lt.child_receipt_sha256 -or $ct.operation_id -cne $marker.operation_id -or $ct.config_sha256 -cne $configHash -or
            $ct.status -cne 'REVIEW_REQUIRED' -or $ct.host_started -or -not $ct.medium_tls_key_access -or $ct.commands.Count -ne 3 -or
            @($ct.commands | Where-Object { $_.exit_code -ne 0 -or -not $_.exit_confirmed -or -not $_.descendants_quiescent -or $_.warning_pattern_match }).Count -ne 0 -or
            $ct.output.native_sha256 -cne $pins.native.sha256 -or $ct.output.host_started) { throw 'CHILD_TERMINAL_GATE' }
        # Only relative output identities, bounded counts and hashes may be shared.
        $files=@($ct.output.files)
        if ($files.Count -lt 4 -or $files.Count -gt 8192 -or @($files | Where-Object { $_.path -notmatch '^[A-Za-z0-9._/-]{1,1024}$' -or $_.path -match '(^|/)\.\.(/|$)' -or $_.sha256 -notmatch '^[a-f0-9]{64}$' -or $_.bytes -lt 0 }).Count) { throw 'OUTPUT_RECEIPT_SCOPE' }
        $supervision.child=[ordered]@{sha256=$childReceipt.sha256;commands=$ct.commands;restore=$ct.restore;output=$ct.output;host_started=$false}
        [void](Scratch-Check)
        $supervision.preparation_complete=$true
        $supervision.reason='BUILD_OUTPUT_REVIEW_REQUIRED'
        $supervision.terminal_status='REVIEW_REQUIRED'
    } catch {
        $message=$_.Exception.Message
        $supervision.reason=if($message -match '^[A-Z_0-9]{3,100}$'){$message}else{'PARENT_EXCEPTION'}
        $supervision.terminal_status='HELD'
    } finally {
        if ($null -ne $launcherProc) {
            if (-not $launcherProc.HasExited) {
                # Create-new abort marker within final reserve; never remove it.
                try {
                    [void](Scratch-Check -Final)
                    $abort=FixedLocal (Join-Path $scratch 'abort.json')
                    $signal=[IO.File]::Open($abort,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                    try { $signal.WriteByte(1);$signal.Flush($true) } finally { $signal.Dispose() }
                } catch { }
                if (-not $launcherProc.WaitForExit(5000)) {
                    # Only the owned launcher; its kill-on-close job handles children.
                    # Without its receipt, child exit remains UNKNOWN, not success.
                    try { $launcherProc.Kill();[void]$launcherProc.WaitForExit(3000) } catch { }
                }
            }
            if (-not $launcherTerminalConfirmed) { $supervision.child_exit_unknown=$true }
            $launcherProc.Dispose()
        }
        if ($null -ne $archiveLease) { Close-D194ArchiveLease $archiveLease }
        foreach($stream in $held) { $stream.Dispose() }
        foreach($stream in $auditHeld) { $stream.Dispose() }
        foreach($stream in $controlHeld) { $stream.Dispose() }
        $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
        # Finalisation uses the existing D-192 60-second/32-MiB reserve.
        if ($owned) {
            try {
                $supervision.receipt_written=$true
                $json=$supervision | ConvertTo-Json -Depth 16 -Compress
                $raw=[Text.UTF8Encoding]::new($false,$true).GetBytes($json)
                if ($raw.Length -gt 1MB -or ([long](Scratch-Check -Final)+$raw.Length) -gt 512MB) { throw 'FINAL_RECEIPT_CAP' }
                $target=FixedLocal (Join-Path $scratch 'build-parent-terminal.json')
                $stream=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                try { $stream.Write($raw,0,$raw.Length);$stream.Flush($true) } finally { $stream.Dispose() }
                $supervision.receipt_sha256=Hash-Bytes $raw
                [void](Scratch-Check -Final)
            } catch {
                $supervision.receipt_written=$false
                $supervision.terminal_status='HELD'
                $supervision.reason='RECEIPT_FINALISATION_HOLD'
            }
        }
        $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
        if ($supervision.elapsed_seconds -gt 1500 -or $supervision.child_exit_unknown) {
            $supervision.terminal_status='HELD'
        }
        # No cleanup, overwrite, replay or assertion of terminal success.
        Write-Output ('LAP_P019_BUILD '+($supervision | ConvertTo-Json -Depth 16 -Compress))
    }
}
