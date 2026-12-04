# D-194/D-195 parent preparation coordinator. Source only; not an owner command.
# Requires the separately pinned inert archive, audit and platform definitions.
# A future reviewed composite must bind the issued marker and parse exact bodies.
throw 'SOURCE_ONLY: D194 parent preparation not activated'

$D194ParentSourceOnly=$true
$D194ManifestBlob='a9668e1cdcd8e4b765cce6da930641b867853e9a'
$D194PayloadBlob='9d8a8080e11069b33307b5d24b137ce0e08ea4c3'
$D194GuardBlob='c10140b3a35420dffabce2d52c1d1e35deb3d2d7'
$D194AuditBlob='986f8eb2e15208baa82576d5c402c8311b40e693'
$D194PlatformBlob='ef5517d8fad865855d07e895fdbf9c0732e71d78'
$D194WorkerBlob='f83846392873effc893604ac2e3e1982fb729f75'
$D194LauncherBlob='a3ca83bdb4ac572e48c68a832573ea779d751830'
$D194ChildBlob='f763827c542866c3ed5b9663852116d6453aa0ff'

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
    $f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $f.Write($bytes,0,$bytes.Length);$f.Flush($true) } finally { $f.Dispose() }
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

function Invoke-D194ParentPreparation($issuedMarkerBytes,[string]$reviewedMarkerBlob,$manifestBytes,$payloadBytes,[System.Collections.IDictionary]$supervision) {
    # No issued marker exists at this revision. This guard remains unconditional.
    if ($D194ParentSourceOnly) { throw 'SOURCE_ONLY' }
    Set-StrictMode -Version Latest
    $ErrorActionPreference='Stop'
    $sw=[Diagnostics.Stopwatch]::StartNew()
    $qpcStart=[Diagnostics.Stopwatch]::GetTimestamp()
    $scratch=$null;$owned=$false;$archiveLease=$null
    $held=[Collections.Generic.List[IO.FileStream]]::new()
    $auditHeld=[Collections.Generic.List[IO.FileStream]]::new()
    $supervision.peak_observed_scratch_bytes=0L
    $supervision.preparation_complete=$false
    $supervision.reservation_created=$false
    $supervision.terminal_status='HELD'
    $supervision.phase='BIND_INPUTS'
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
        Assert-StrictJson $manifestText $false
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
        $platform=[ordered]@{tools=@();additional=@();metadata_gate=$false;platform_admitted=$false}
        $supervision.platform=$platform
        Test-D194InstalledDotnet $pins $platform
        $supervision.phase='TLS_METADATA'
        $tls=[ordered]@{metadata_gate=$false;medium_key_access=$false;browser_trust_verified=$false}
        $supervision.tls=$tls
        $tlsInternal=Test-D194TlsMetadata $tls
        if (-not $tls.metadata_gate -or $tlsInternal.der_sha256 -notmatch '^[a-f0-9]{64}
        # Do not consume the fresh advisory lane until these prerequisites are wired.
        throw 'INTEGRATION_HOLD_PLATFORM_PYTHON_XML_TLS'
        # Reviewed future continuation order, deliberately unreachable at this revision:
        # 1. Acquire archive read lease and complete exact document semantic review.
        # 2. Obtain source staging and current platform admission, then supervised D195 audit.
        # 3. Bind the audit bodies with Get-D194BoundAudit; stage feed from held archive.
        # 4. Hold-D194StagedInputs; verify child identities, actual token/TLS and fixed environment.
        # 5. Launch one child within the shared QPC deadline; reconcile terminal/owned-job exit.
        # 6. Close all read leases only after child exit or explicit unknown-outcome hold.
    } finally {
        if ($null -ne $archiveLease) { Close-D194ArchiveLease $archiveLease }
        foreach($stream in $held) { $stream.Dispose() }
        foreach($stream in $auditHeld) { $stream.Dispose() }
        $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
        # No cleanup, overwrite, replay or assertion of terminal success.
    }
}
) { throw 'TLS_METADATA' }
        # Keep the DER identity internal and bind it to the eventual medium child.
        # Platform/Python admission, actual medium TLS and semantic XML are still unresolved.
        # Do not consume the fresh advisory lane until these prerequisites are wired.
        throw 'INTEGRATION_HOLD_PLATFORM_PYTHON_XML_TLS'
        # Reviewed future continuation order, deliberately unreachable at this revision:
        # 1. Acquire archive read lease and complete exact document semantic review.
        # 2. Obtain source staging and current platform admission, then supervised D195 audit.
        # 3. Bind the audit bodies with Get-D194BoundAudit; stage feed from held archive.
        # 4. Hold-D194StagedInputs; verify child identities, actual token/TLS and fixed environment.
        # 5. Launch one child within the shared QPC deadline; reconcile terminal/owned-job exit.
        # 6. Close all read leases only after child exit or explicit unknown-outcome hold.
    } finally {
        if ($null -ne $archiveLease) { Close-D194ArchiveLease $archiveLease }
        foreach($stream in $held) { $stream.Dispose() }
        foreach($stream in $auditHeld) { $stream.Dispose() }
        $supervision.elapsed_seconds=[Math]::Round($sw.Elapsed.TotalSeconds,3)
        # No cleanup, overwrite, replay or assertion of terminal success.
    }
}
