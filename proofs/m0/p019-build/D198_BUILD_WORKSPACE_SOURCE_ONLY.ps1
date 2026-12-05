param([Parameter(Mandatory=$true)][byte[]]$WorkspacePackBytes)
# Fixed tracked Workspace adapter. No direct owner invocation while PREPARED.
throw 'SOURCE_ONLY: D198 Workspace transport not activated'
& {
    # LAP-P019-BUILD-01: same reviewed literal body, Workspace transport candidate.
    # Existing Admin Windows PowerShell 5.1; exact pack supplied by fixed adapter.
    $ErrorActionPreference='Stop'
    $verifiedBody=$null;$entered=$false;$packVerified=$false;$supervision=[ordered]@{}
    $payload = {
param([byte[]]$markerBytes,[string]$markerBlob,[byte[]]$manifestBytes,[byte[]]$payloadBytes,[System.Collections.IDictionary]$components,[System.Collections.IDictionary]$supervision)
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

function Test-D194ArchiveInputs($pins) {
    # Integrator must bind exact manifest bytes and initialise $sw before invocation.
    if ($pins.decision -cne 'D-194' -or $pins.packages.Count -ne 13 -or @($pins.reviewed_build_documents.PSObject.Properties).Count -ne 9) { throw 'MANIFEST_SCOPE' }
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    $sid=$identity.User.Value
    $system='S-1-5-18';$admins='S-1-5-32-544'
    $private=@($sid,$system);$parentAllowed=@($sid,$system,$admins)
    $parent=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
    Check-Acl $parent $parentAllowed $parentAllowed $false
    $q=FixedLocal (Join-Path $parent 'LaPioche_P019_Quarantine_D190_01')
    Check-Acl $q @($sid) $private $true
    $expected=@('operation.json','receipt.json')+@($pins.packages | ForEach-Object { $_.id+'.'+$_.version+'.nupkg' })
    $files=@(Get-ChildItem -LiteralPath $q -Force)
    if ($files.Count -ne 15 -or @($files | Where-Object { $_.PSIsContainer -or $_.Name -cnotin $expected -or ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) }).Count) { throw 'QUARANTINE_SET' }
    $held=[Collections.Generic.Dictionary[string,IO.FileStream]]::new([StringComparer]::Ordinal)
    $transferred=$false
    $output=[ordered]@{raw_hashes=@();build_document_hashes=@();quarantine_receipt_match=$false;native_hash_match=$false}
    try {
        foreach($it in $files) {
            Check-Acl $it.FullName $parentAllowed $private $false
            foreach($ace in (Get-Acl -LiteralPath $it.FullName).GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
                if ($ace.AccessControlType -eq 'Allow' -and $ace.IdentityReference.Value -notin $private) { throw 'PRIVATE_FILE_ACL' }
            }
            $held.Add($it.Name,[IO.File]::Open($it.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read))
        }
        if ((Hash-File (Join-Path $q 'receipt.json') 'SHA256') -cne $pins.quarantine_receipt_sha256) { throw 'D190_RECEIPT_CHANGED' }
        $output.quarantine_receipt_match=$true
        Add-Type -AssemblyName System.IO.Compression
        foreach($p in $pins.packages) {
            Need-Time
            $f=FixedLocal (Join-Path $q ($p.id+'.'+$p.version+'.nupkg'))
            if ((Get-Item -LiteralPath $f).Length -ne $p.bytes -or (Hash-File $f 'SHA512') -cne $p.raw_sha512) { throw 'RAW_IDENTITY' }
            $output.raw_hashes+= [ordered]@{id=$p.id;version=$p.version;matched=$true}
            [void](Assert-D198ZipHeaders $held[($p.id+'.'+$p.version+'.nupkg')] $pins.limits.entry_max_per_archive)
            $prefix=$p.id+'/'+$p.version+'/'
            $rows=@($pins.reviewed_build_documents.PSObject.Properties | Where-Object { $_.Name.StartsWith($prefix,[StringComparison]::Ordinal) })
            $isNative=(($p.id+'/'+$p.version) -ceq $pins.native.package)
            if ($rows.Count -eq 0 -and -not $isNative) { continue }
            $stream=[IO.File]::Open($f,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
            try {
                $zip=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read,$true)
                try {
                    if ($zip.Entries.Count -gt 4096) { throw 'ENTRY_COUNT' }
                    foreach($row in $rows) {
                        $name=$row.Name.Substring($prefix.Length)
                        $matches=@($zip.Entries | Where-Object { $_.FullName -ceq $name })
                        if ($matches.Count -ne 1 -or $matches[0].Length -le 0 -or $matches[0].Length -gt 65536) { throw 'BUILD_ENTRY_SCOPE' }
                        $e=$matches[0];$data=[byte[]]::new([int]$e.Length);$z=$e.Open()
                        try {
                            $offset=0
                            while($offset -lt $data.Length) {
                                Need-Time
                                $n=$z.Read($data,$offset,$data.Length-$offset)
                                if ($n -le 0) { throw 'ENTRY_SHORT' }
                                $offset+=$n
                            }
                            if ($z.ReadByte() -ne -1) { throw 'ENTRY_EXTRA' }
                        } finally { $z.Dispose() }
                        $digest=Hash-Bytes $data
                        if ($digest -cne $row.Value) { throw 'BUILD_DOCUMENT_HASH' }
                        # Decode only for review; never evaluate MSBuild XML.
                        $text=[Text.UTF8Encoding]::new($false,$true).GetString($data)
                        $output.build_document_hashes+= [ordered]@{path=$row.Name;sha256=$digest;bytes=$data.Length;utf8=$true;semantics_review_required=$true}
                    }
                    if ($isNative) {
                        $e=@($zip.Entries | Where-Object { $_.FullName -ceq $pins.native.entry })
                        if ($e.Count -ne 1 -or $e[0].Length -le 0 -or $e[0].Length -gt 64MB) { throw 'NATIVE_SCOPE' }
                        $z=$e[0].Open();$sha=[Security.Cryptography.SHA256]::Create()
                        try {
                            $buf=[byte[]]::new(65536);$total=0L
                            while (($n=$z.Read($buf,0,$buf.Length)) -gt 0) {
                                Need-Time;$total+=$n
                                if ($total -gt $e[0].Length) { throw 'NATIVE_SIZE' }
                                [void]$sha.TransformBlock($buf,0,$n,$buf,0)
                            }
                            [void]$sha.TransformFinalBlock([byte[]]::new(0),0,0)
                            if ($total -ne $e[0].Length -or [BitConverter]::ToString($sha.Hash).Replace('-','').ToLowerInvariant() -cne $pins.native.sha256) { throw 'NATIVE_HASH' }
                            $output.native_hash_match=$true
                        } finally { $sha.Dispose();$z.Dispose() }
                    }
                } finally { $zip.Dispose() }
            } finally { $stream.Dispose() }
        }
        if ($output.raw_hashes.Count -ne 13 -or $output.build_document_hashes.Count -ne 9 -or -not $output.native_hash_match) { throw 'INPUT_COVERAGE' }
        # Transfer the read leases only on complete preflight; the caller must close in finally.
        $lease=[ordered]@{handles=$held;evidence=$output;sid=$sid;staged=$false;closed=$false}
        $transferred=$true
        return $lease
    } finally { if (-not $transferred) { foreach($stream in $held.Values) { $stream.Dispose() } } }
}

# The integrator must keep the returned lease through mandatory audit and staging.
# Do not serialise the lease; only its evidence is suitable for a sanitised receipt.
function Close-D194ArchiveLease($lease) {
    if ($null -ne $lease -and -not $lease.closed) {
        foreach($stream in $lease.handles.Values) { $stream.Dispose() }
        $lease.closed=$true
    }
}
function Copy-D194ArchiveFeed($pins,$lease,[System.Collections.IDictionary]$auditResult,[System.Collections.IDictionary]$stageResult) {
    # Caller owns fixed private scratch, stopwatch, Scratch-Check and partial receipt.
    # No alternate source, overwrite, extraction, restore, network or cleanup.
    if ($null -eq $lease -or $lease.closed -or $lease.staged -or $lease.handles.Count -ne 15 -or
        $lease.evidence.raw_hashes.Count -ne 13 -or $lease.evidence.build_document_hashes.Count -ne 9 -or
        -not $lease.evidence.quarantine_receipt_match -or -not $lease.evidence.native_hash_match) { throw 'ARCHIVE_LEASE' }
    if ($auditResult.gate -isnot [bool] -or -not $auditResult.gate -or $auditResult.advisories.Count -ne 0 -or
        $auditResult.packages.Count -ne 13 -or $auditResult.pages.Count -lt 3 -or
        $auditResult.pages.Count -gt 18 -or $auditResult.requests -ne $auditResult.pages.Count) { throw 'AUDIT_GATE' }
    if ($stageResult.gate -ne $false -or $stageResult.packages.Count -ne 0) { throw 'STAGE_INITIAL_STATE' }
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    if ($sid -cne $lease.sid) { throw 'LEASE_OWNER' }
    $private=@($sid,'S-1-5-18')
    $root=FixedLocal $scratch
    $local=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
    if (-not [string]::Equals([IO.Path]::GetDirectoryName($root),$local,[StringComparison]::OrdinalIgnoreCase)) { throw 'STAGE_ROOT' }
    Check-Acl $root @($sid) $private $true
    $feed=FixedLocal (Join-Path $root 'feed')
    Check-Acl $feed @($sid) $private $true
    if (-not (Get-Item -LiteralPath $feed -Force).PSIsContainer -or @(Get-ChildItem -LiteralPath $feed -Force).Count -ne 0) { throw 'FEED_NOT_EMPTY' }
    foreach($p in $pins.packages) {
        $a=@($auditResult.packages | Where-Object { $_.id -ceq $p.id -and $_.version -ceq $p.version -and $_.advisory -ceq 'NO_MATCH_IN_RETRIEVED_FEED' })
        if ($a.Count -ne 1) { throw 'AUDIT_PIN' }
    }
    # Consume this in-memory staging lease before the first write; never retry partial work.
    $lease.staged=$true
    foreach($p in $pins.packages) {
        Need-Time
        $used=[long](Scratch-Check)
        if ($used + [long]$p.bytes -gt 480MB) { throw 'STAGE_SCRATCH_CAP' }
        $name=$p.id+'.'+$p.version+'.nupkg'
        if (-not $lease.handles.ContainsKey($name)) { throw 'STAGE_SOURCE_PIN' }
        $archiveStream=$lease.handles[$name]
        if ($archiveStream.Length -ne $p.bytes) { throw 'STAGE_SOURCE_SIZE' }
        $archiveStream.Position=0
        $target=FixedLocal (Join-Path $feed $name)
        $row=[ordered]@{id=$p.id;version=$p.version;bytes=0;matched=$false}
        $stageResult.packages+= $row
        $out=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try {
            $buf=[byte[]]::new(65536)
            while (($n=$archiveStream.Read($buf,0,$buf.Length)) -gt 0) {
                Need-Time
                if ($row.bytes+$n -gt $p.bytes) { throw 'STAGE_SOURCE_EXTRA' }
                $out.Write($buf,0,$n);$row.bytes+=$n
            }
            $out.Flush($true)
        } finally { $out.Dispose() }
        Check-Acl $target @($sid) $private $false
        foreach($ace in (Get-Acl -LiteralPath $target).GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            if ($ace.AccessControlType -eq 'Allow' -and $ace.IdentityReference.Value -notin $private) { throw 'STAGE_FILE_ACL' }
        }
        if ($row.bytes -ne $p.bytes -or (Get-Item -LiteralPath $target).Length -ne $p.bytes -or
            (Hash-File $target 'SHA512') -cne $p.raw_sha512) { throw 'STAGE_RAW_IDENTITY' }
        $row.matched=$true
        [void](Scratch-Check)
    }
    if ($stageResult.packages.Count -ne 13 -or @($stageResult.packages | Where-Object { -not $_.matched }).Count -ne 0 -or
        @(Get-ChildItem -LiteralPath $feed -Force).Count -ne 13) { throw 'STAGE_COVERAGE' }
    $stageResult.gate=$true
}

function Parse-NuGetEndpoint([string]$value) {
    $value = $value.Trim()
    $m = [regex]::Match($value,'^([0-9]+(?:\.[0-9]+){0,3})(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$')
    if (-not $m.Success) { throw 'UNSUPPORTED_VERSION_ENDPOINT' }
    $parts = @(0,0,0,0)
    $i = 0
    foreach ($x in $m.Groups[1].Value.Split('.')) {
        $n = 0
        if (-not [int]::TryParse($x,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$n)) { throw 'VERSION_COMPONENT' }
        $parts[$i] = $n; $i++
    }
    $pre = @()
    if ($m.Groups[2].Success) { $pre = @($m.Groups[2].Value.Split('.')) }
    return [pscustomobject]@{number=[Version]::new($parts[0],$parts[1],$parts[2],$parts[3]);pre=$pre}
}
function Compare-NuGetEndpoint($a,$b) {
    $n = $a.number.CompareTo($b.number)
    if ($n -ne 0) { return $n }
    if ($a.pre.Count -eq 0 -and $b.pre.Count -eq 0) { return 0 }
    if ($a.pre.Count -eq 0) { return 1 }
    if ($b.pre.Count -eq 0) { return -1 }
    for ($i=0; $i -lt [Math]::Min($a.pre.Count,$b.pre.Count); $i++) {
        $x = [string]$a.pre[$i]; $y = [string]$b.pre[$i]
        $xn = $x -match '^[0-9]+$'; $yn = $y -match '^[0-9]+$'
        if ($xn -and $yn) {
            # NuGet numeric prerelease components are compared numerically.
            $xi=0; $yi=0
            if (-not [int]::TryParse($x,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$xi) -or -not [int]::TryParse($y,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$yi)) { throw 'PRERELEASE_COMPONENT' }
            $n = $xi.CompareTo($yi)
        } elseif ($xn -ne $yn) {
            if ($xn) { return -1 }; return 1
        } else { $n = [StringComparer]::OrdinalIgnoreCase.Compare($x,$y) }
        if ($n -ne 0) { return $n }
    }
    return $a.pre.Count.CompareTo($b.pre.Count)
}
function Test-NuGetStableRange([string]$version,[string]$range) {
    $v = Parse-NuGetEndpoint $version
    if ($v.pre.Count -ne 0) { throw 'NON_STABLE_PIN' }
    $range=$range.Trim()
    if (-not $range -or $range.Length -gt 512) { throw 'RANGE_LENGTH' }
    if ($range -match '^\[([^,\[\]\(\)]+)\]$') {
        return ((Compare-NuGetEndpoint $v (Parse-NuGetEndpoint $Matches[1])) -eq 0)
    }
    if ($range -match '^([\[\(])([^,\[\]\(\)]*),([^,\[\]\(\)]*)([\]\)])$') {
        $left=$Matches[1]; $lower=$Matches[2].Trim(); $upper=$Matches[3].Trim(); $right=$Matches[4]
        if ((-not $lower -and $left -ne '(') -or (-not $upper -and $right -ne ')') -or (-not $lower -and -not $upper)) { throw 'RANGE_UNBOUNDED' }
        $l=$null; $u=$null
        if ($lower) { $l=Parse-NuGetEndpoint $lower }
        if ($upper) { $u=Parse-NuGetEndpoint $upper }
        if ($null -ne $l -and $null -ne $u) {
            $n=Compare-NuGetEndpoint $l $u
            if ($n -gt 0 -or ($n -eq 0 -and ($left -ne '[' -or $right -ne ']'))) { throw 'RANGE_EMPTY_OR_REVERSED' }
        }
        if ($null -ne $l) {
            $n=Compare-NuGetEndpoint $v $l
            if ($n -lt 0 -or ($n -eq 0 -and $left -eq '(')) { return $false }
        }
        if ($null -ne $u) {
            $n=Compare-NuGetEndpoint $v $u
            if ($n -gt 0 -or ($n -eq 0 -and $right -eq ')')) { return $false }
        }
        return $true
    }
    # A bare NuGet version is an inclusive lower bound. Floating ranges are held.
    return ((Compare-NuGetEndpoint $v (Parse-NuGetEndpoint $range)) -ge 0)
}
function Test-RangeFixtures {
    $cases = @(
        @('10.0.15','[10.0.15]',$true), @('10.0.15','[10.0.14]',$false),
        @('10.0.15','[10.0.0,10.0.15)',$false), @('10.0.15','[10.0.0,10.0.15]',$true),
        @('10.0.15','(10.0.15,11.0)',$false), @('10.0.15','[10.0.15,11.0)',$true),
        @('10.0.15','(,10.0.15]',$true), @('10.0.15','(,10.0.15)',$false),
        @('10.0.15','[10.0.15,)',$true), @('10.0.15','(10.0.15,)',$false),
        @('10.0.15','10.0.14',$true), @('10.0.15','10.0.16',$false),
        @('3.54.1','[3.54.01.0]',$true), @('3.0.5','[3.0.5+metadata]',$true),
        @('3.0.5','[3.0.5-rc.2,3.0.5)',$false), @('3.0.5','[3.0.5-rc.2,3.0.5]',$true),
        @('3.0.5','[3.0.5,3.0.6-rc.1)',$true), @('3.0.5','(,3.0.5-rc.1]',$false),
        @('3.0.5','[3.0.4-rc.10,3.0.5]',$true), @('3.0.5','[3.0.5.1,)',$false)
    )
    $passed=0
    foreach($c in $cases) {
        if ((Test-NuGetStableRange $c[0] $c[1]) -ne $c[2]) { throw 'RANGE_FIXTURE' }
        $passed++
    }
    foreach($bad in @('*','3.*','(3.0.5)','[3.0.6,3.0.5]','[3.0.5,3.0.5)','[3.0.5,,3.0.6]','[3.0.5,]','[,3.0.5]','(,)','[x]')) {
        $failed=$false
        try { [void](Test-NuGetStableRange '3.0.5' $bad) } catch { $failed=$true }
        if (-not $failed) { throw 'RANGE_REJECTION_FIXTURE' }
        $passed++
    }
    return $passed
}



    function Remaining-Ms([int]$limitSeconds) {
        Need-Time
        return [int][Math]::Max(1,[Math]::Min($limitSeconds*1000,1440000-$sw.ElapsedMilliseconds))
    }

    function Assert-StrictJson([string]$json,[bool]$checkAuditDeadline) {
        if (-not $json -or $json.Length -gt 32MB) { throw 'JSON_LENGTH' }
        $lexer=[regex]::new('\G(?:[ \t\r\n]+|"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null|[\[\]{}:,])',[Text.RegularExpressions.RegexOptions]::CultureInvariant,[TimeSpan]::FromSeconds(2))
        $stack=[Collections.Generic.Stack[object]]::new()
        $stack.Push(@{kind='root';state='value';keys=$null})
        $offset=0;$tokens=0
        while($offset -lt $json.Length) {
            if (($tokens % 256) -eq 0) {
                Need-Time
                if ($checkAuditDeadline -and ($null -eq $auditDeadline -or $auditDeadline.IsCancellationRequested)) { throw 'AUDIT_JSON_DEADLINE' }
            }
            $m=$lexer.Match($json,$offset)
            if (-not $m.Success -or $m.Index -ne $offset -or $m.Length -le 0) { throw 'JSON_TOKEN' }
            $offset += $m.Length;$tokens++
            if ($tokens -gt 2000000) { throw 'JSON_TOKEN_CAP' }
            $t=$m.Value
            if ($t[0] -in @(' ',[char]9,[char]10,[char]13)) { continue }
            $frame=$stack.Peek()
            if ($frame.state -eq 'done') { throw 'JSON_TRAILING' }
            if ($frame.state -in @('key','keyOrEnd')) {
                if ($t -ceq '}' -and $frame.state -eq 'keyOrEnd') { [void]$stack.Pop();continue }
                if ($t[0] -ne '"' -or $t.Length -lt 3) { throw 'JSON_KEY' }
                $name=$t.Substring(1,$t.Length-2)
                if ($name -notmatch '^[A-Za-z0-9_@.$-]{1,512}$' -or -not $frame.keys.Add($name)) { throw 'JSON_DUPLICATE_OR_UNSUPPORTED_KEY' }
                $frame.state='colon';continue
            }
            if ($frame.state -eq 'colon') {
                if ($t -cne ':') { throw 'JSON_COLON' }
                $frame.state='value';continue
            }
            if ($frame.state -eq 'commaOrEnd') {
                if (($frame.kind -eq 'object' -and $t -ceq '}') -or ($frame.kind -eq 'array' -and $t -ceq ']')) { [void]$stack.Pop();continue }
                if ($t -cne ',') { throw 'JSON_COMMA_OR_END' }
                if ($frame.kind -eq 'object') { $frame.state='key' } else { $frame.state='value' }
                continue
            }
            if ($frame.state -eq 'valueOrEnd' -and $t -ceq ']') { [void]$stack.Pop();continue }
            if ($frame.state -notin @('value','valueOrEnd')) { throw 'JSON_STATE' }
            if ($frame.kind -eq 'root') { $frame.state='done' } else { $frame.state='commaOrEnd' }
            if ($t -ceq '{') {
                $stack.Push(@{kind='object';state='keyOrEnd';keys=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)})
            } elseif ($t -ceq '[') {
                $stack.Push(@{kind='array';state='valueOrEnd';keys=$null})
            } elseif ($t -in @('}',']',':',',')) { throw 'JSON_VALUE' }
            if ($stack.Count -gt 64) { throw 'JSON_DEPTH' }
        }
        if ($stack.Count -ne 1 -or $stack.Peek().state -ne 'done') { throw 'JSON_INCOMPLETE' }
    }
    function Test-JsonGuardFixtures {
        $valid=@('{}','[]','{"a":1,"b":[true,false,null,{"a":"escaped \" quote"}]}','{"a":1,"b":{"a":2}}','{"@name":"base","@updated":"2026-12-03T00:00:00Z"}','{"id":[{"severity":0,"url":"https://example.invalid/advisory","versions":"(, 2.0.0)"}]}','{"a":-1.25e+3}','{"a":"\u0061"}',' [ ] ','{"a":{"b":[]},"A2":{}}')
        $invalid=@('{"a":1,"a":2}','{"a":1,"A":2}','{"a":1,"\u0061":2}','{"x":{"a":1,"a":2}}','{"a":1,}','[1,]','{"a":01}','{"a":true false}','{"a" 1}','{"a":}','{"a":"\x41"}','{"a":1}[]','{"":1}','{"a":1 /*x*/}','{"a":[1,2}','[1 2]','{"a":+1}','{"a":1.}','{"a":NaN}','{"a":Infinity}')
        $n=0
        foreach($x in $valid) { Assert-StrictJson $x $false;$n++ }
        foreach($x in $invalid) {
            $rejected=$false
            try { Assert-StrictJson $x $false } catch { $rejected=$true }
            if (-not $rejected) { throw 'JSON_REJECTION_FIXTURE' }
            $n++
        }
        return $n
    }
    # Assignment first: WinPS 5.1 emits a top-level JSON array as one pipeline object.
    # Enumerate exactly its direct elements; never recursively flatten a nested row.
    function Read-AdvisoryIndex([string]$json) {
        if (-not $json.TrimStart().StartsWith('[')) { throw 'VULNERABILITY_INDEX_SHAPE' }
        $decoded = ConvertFrom-Json -InputObject $json
        if ($decoded -isnot [Array] -or $decoded.Count -lt 1 -or $decoded.Count -gt 16) { throw 'VULNERABILITY_PAGE_COUNT' }
        foreach($ad in $decoded) {
            if ($null -eq $ad -or $ad -isnot [pscustomobject] -or $ad.'@name' -isnot [string] -or $ad.'@id' -isnot [string] -or $ad.'@updated' -isnot [string]) { throw 'ADVISORY_INDEX_ROW_TYPE' }
            if ($ad.'@updated' -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$') { throw 'ADVISORY_INDEX_TIMESTAMP_FORMAT' }
            $ad
        }
    }
    function Test-AdvisoryIndexFixtures {
        $fixture=$pins.correction.array_recovery.fixture
        if ((Hash-Bytes ([Text.Encoding]::UTF8.GetBytes($fixture))) -cne $pins.correction.array_recovery.index_sha256) { throw 'INDEX_FIXTURE_HASH' }
        Assert-StrictJson $fixture $false
        $rows=@(Read-AdvisoryIndex $fixture)
        if ($rows.Count -ne 2 -or $rows[0].'@name' -cne 'base' -or $rows[1].'@name' -cne 'update') { throw 'INDEX_FIXTURE_TWO_ROWS' }
        $one='[{"@name":"base","@id":"https://data.nuget.org/v3-vulnerabilities/2026.11.30.23.39.07/vulnerability.base.json","@updated":"2026-11-30T23:39:07.7194407Z"}]'
        if (@(Read-AdvisoryIndex $one).Count -ne 1) { throw 'INDEX_FIXTURE_SINGLE_ROW' }
        $n=2
        foreach($bad in @('[]','{}','[[{"@name":"base","@id":"x","@updated":"2026-11-30T23:39:07Z"}]]','[{"@name":["base"],"@id":"x","@updated":"2026-11-30T23:39:07Z"}]','[{"@name":"base","@id":"x","@updated":"bad"}]','[null]','[{"@name":"base","@id":"x"}]')) {
            $rejected=$false
            try { $null=@(Read-AdvisoryIndex $bad) } catch { $rejected=$true }
            if (-not $rejected) { throw 'INDEX_FIXTURE_REJECTION' }
            $n++
        }
        return $n
    }
    function Get-OfficialPage([string]$url,[long]$limit,[string]$kind) {
        Need-Time
        if ($auditDeadline.IsCancellationRequested -or $r.requests -ge 18) { throw 'AUDIT_REQUEST_CAP' }
        $u=[Uri]$url
        if ($u.Scheme -cne 'https' -or $u.Host -notin @('data.nuget.org','api.nuget.org') -or -not $u.IsDefaultPort -or $u.UserInfo -or $u.Query -or $u.Fragment -or $u.OriginalString -cne $u.AbsoluteUri) { throw 'AUDIT_URL' }
        if ($kind -eq 'service') {
            if ($url -cne 'https://data.nuget.org/v3/index.json') { throw 'AUDIT_SERVICE_URL' }
        } elseif ($kind -eq 'index') {
            if ($u.AbsolutePath -cne '/v3/vulnerabilities/index.json') { throw 'AUDIT_INDEX_URL' }
        } elseif ($kind -eq 'page') {
            if ($u.AbsolutePath -notmatch '^/v3-vulnerabilities/[0-9.]+/(?:[0-9.]+/)?vulnerability\.(base|update)\.json$') { throw 'AUDIT_PAGE_URL' }
        } else { throw 'AUDIT_KIND' }
        $cts=[Threading.CancellationTokenSource]::CreateLinkedTokenSource($globalDeadline.Token,$auditDeadline.Token)
        $requestClock=[Diagnostics.Stopwatch]::StartNew()
        $requestLimit=Remaining-Ms 180
        $cts.CancelAfter($requestLimit)
        $response=$null;$stream=$null;$attempt=$null;$ms=[IO.MemoryStream]::new()
        try {
            $r.requests++
            $attempt=[ordered]@{kind=$kind;url=$url;status_code=$null;residual_encodings=@();elapsed_ms=$null;content_length=$null}
            $r.http_attempts+= $attempt
            $req=$client.GetAsync($u,[Net.Http.HttpCompletionOption]::ResponseHeadersRead,$cts.Token)
            if (-not $req.Wait($requestLimit) -or $cts.IsCancellationRequested) { $cts.Cancel();throw 'AUDIT_HEADER_TIMEOUT' }
            $response=$req.GetAwaiter().GetResult()
            $attempt.status_code=[int]$response.StatusCode
            $enc=@($response.Content.Headers.ContentEncoding)
            $attempt.residual_encodings=@($enc | Select-Object -First 8 | ForEach-Object { if ($_ -match '^[a-zA-Z0-9_-]{1,24}$') { [string]$_ } else { 'UNRECOGNISED' } })
            $attempt.content_length=$response.Content.Headers.ContentLength
            if ($attempt.status_code -ne 200) { throw 'AUDIT_HTTP_STATUS' }
            if ($enc.Count -ne 0) { throw 'AUDIT_UNSUPPORTED_RESIDUAL_ENCODING' }
            $len=$response.Content.Headers.ContentLength
            if ($null -ne $len -and ($len -gt $limit -or $len -gt (64MB-$r.body_bytes))) { throw 'AUDIT_LENGTH' }
            $get=$response.Content.ReadAsStreamAsync()
            $left=[int][Math]::Max(0,$requestLimit-$requestClock.ElapsedMilliseconds)
            if ($left -le 0 -or -not $get.Wait($left) -or $cts.IsCancellationRequested) { $cts.Cancel();throw 'AUDIT_STREAM_TIMEOUT' }
            $stream=$get.GetAwaiter().GetResult();$buf=[byte[]]::new(65536)
            while ($true) {
                Need-Time
                if ($cts.IsCancellationRequested) { throw 'AUDIT_DEADLINE' }
                $wanted=[int][Math]::Min($buf.Length,[Math]::Min(($limit-$ms.Length),(64MB-$r.body_bytes)))
                if ($wanted -le 0) { throw 'AUDIT_CAP_AT_BOUNDARY' }
                $read=$stream.ReadAsync($buf,0,$wanted,$cts.Token)
                $left=[int][Math]::Max(0,$requestLimit-$requestClock.ElapsedMilliseconds)
                if ($left -le 0 -or -not $read.Wait([Math]::Min(20000,$left)) -or $cts.IsCancellationRequested) { $cts.Cancel();throw 'AUDIT_READ_TIMEOUT' }
                $n=$read.GetAwaiter().GetResult()
                if ($n -eq 0) { break }
                $ms.Write($buf,0,$n);$r.body_bytes+=$n
            }
            if ($null -ne $len -and $ms.Length -ne $len) { throw 'AUDIT_TRUNCATED' }
            if ($requestClock.ElapsedMilliseconds -ge $requestLimit -or $cts.IsCancellationRequested) { throw 'AUDIT_REQUEST_DEADLINE' }
            $raw=$ms.ToArray();$text=[Text.UTF8Encoding]::new($false,$true).GetString($raw)
            $page=[ordered]@{kind=$kind;url=$url;bytes=$raw.Length;sha256=(Hash-Bytes $raw);updated=$null;elapsed_ms=$requestClock.ElapsedMilliseconds}
            $r.pages+= $page
            SaveNew (Join-Path $scratch ('advisory_'+$r.requests+'.json')) $text
            [void](Scratch-Check)
            return [pscustomobject]@{record=$page;text=$text}
        } finally {
            if ($null -ne $attempt) { $attempt.elapsed_ms=$requestClock.ElapsedMilliseconds }
            $ms.Dispose();if ($null -ne $stream) { $stream.Dispose() };if ($null -ne $response) { $response.Dispose() };$cts.Dispose()
        }
    }
function Invoke-D195MandatoryAudit {
    # Integrator owns $sw, $scratch, $owned, $pins, SaveNew and Scratch-Check.
    # Caller must preserve $auditResult on a hold; never restore unless gate is true.
    param([System.Collections.IDictionary]$auditResult)
    $r=$auditResult
    if ($r.gate -ne $false -or $r.requests -ne 0 -or $r.pages.Count -ne 0 -or $r.packages.Count -ne 0 -or $r.advisories.Count -ne 0 -or $pins.packages.Count -ne 13) { throw 'AUDIT_INITIAL_STATE' }
    foreach($p in $pins.packages) { $r.packages+= [ordered]@{id=$p.id;version=$p.version;advisory='NOT_RUN'} }
    $client=$null;$handler=$null;$auditDeadline=$null;$globalDeadline=$null
    try {
        $globalDeadline=[Threading.CancellationTokenSource]::new((Remaining-Ms 1500))
        if ((Test-RangeFixtures) -ne 30 -or (Test-JsonGuardFixtures) -ne 30 -or (Test-AdvisoryIndexFixtures) -ne 9) { throw 'AUDIT_FIXTURES' }
        Add-Type -AssemblyName System.Net.Http
        $handler=[Net.Http.HttpClientHandler]::new()
        $handler.AllowAutoRedirect=$false;$handler.UseProxy=$false;$handler.UseCookies=$false;$handler.UseDefaultCredentials=$false
        $handler.CheckCertificateRevocationList=$true
        if (-not $handler.SupportsAutomaticDecompression) { throw 'AUDIT_GZIP_UNSUPPORTED' }
        $handler.AutomaticDecompression=[Net.DecompressionMethods]::GZip
        $client=[Net.Http.HttpClient]::new($handler);$client.Timeout=[TimeSpan]::FromSeconds(180)
        $auditDeadline=[Threading.CancellationTokenSource]::new((Remaining-Ms 600))
        $service=Get-OfficialPage 'https://data.nuget.org/v3/index.json' 1MB 'service'
        Assert-StrictJson $service.text $true
        $index=ConvertFrom-Json -InputObject $service.text
        if ($index.version -isnot [string] -or $index.version -notmatch '^3\.[0-9]+\.[0-9]+$' -or $index.resources -isnot [Array]) { throw 'SERVICE_INDEX_SCHEMA' }
        $resources=@($index.resources | Where-Object { @($_.'@type') -contains 'VulnerabilityInfo/6.7.0' })
        if ($resources.Count -ne 1) { throw 'VULNERABILITY_RESOURCE' }
        $idx=Get-OfficialPage $resources[0].'@id' 1MB 'index'
        if (-not $idx.text.TrimStart().StartsWith('[')) { throw 'VULNERABILITY_INDEX_SHAPE' }
        Assert-StrictJson $idx.text $true
        $advertised=@(Read-AdvisoryIndex $idx.text)
        if ($advertised.Count -lt 1 -or $advertised.Count -gt 16) { throw 'VULNERABILITY_PAGE_COUNT' }
        $names=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        $urls=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        $latest=[DateTimeOffset]::MinValue;$now=[DateTimeOffset]::UtcNow
        foreach($ad in $advertised) {
            if ($ad.'@name' -notmatch '^[A-Za-z0-9_-]{1,32}$' -or -not $names.Add($ad.'@name') -or -not $urls.Add($ad.'@id')) { throw 'VULNERABILITY_INDEX_ID' }
            if ($ad.'@updated' -isnot [string] -or $ad.'@updated' -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$' -or $ad.'@id' -isnot [string] -or $ad.'@name' -isnot [string]) { throw 'ADVISORY_INDEX_FIELDS' }
            $stamp=[DateTimeOffset]::Parse($ad.'@updated',[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::None)
            if ($stamp -gt $now) { throw 'ADVISORY_FUTURE' };if ($stamp -gt $latest) { $latest=$stamp }
        }
        if (($now-$latest).TotalDays -gt 7) { throw 'ADVISORY_STALE' }
        foreach($ad in $advertised) {
            $page=Get-OfficialPage $ad.'@id' 32MB 'page'
            $page.record.updated=[string]$ad.'@updated'
            $body=$page.text.Trim()
            Assert-StrictJson $body $true
            if ($body -match '^\[\s*\]$') { continue }
            if (-not $body.StartsWith('{') -or -not $body.EndsWith('}')) { throw 'ADVISORY_PAGE_SHAPE' }
            $doc=ConvertFrom-Json -InputObject $body
            foreach($prop in $doc.PSObject.Properties) {
                Need-Time
                if ($auditDeadline.IsCancellationRequested) { throw 'AUDIT_DEADLINE' }
                if ($prop.Name -cne $prop.Name.ToLowerInvariant() -or $prop.Name -notmatch '^[a-z0-9._-]+$' -or $prop.Value -isnot [Array] -or $prop.Value.Count -lt 1) { throw 'ADVISORY_PACKAGE_SHAPE' }
                foreach($adv in $prop.Value) {
                    if ($null -eq $adv -or ($adv.severity -isnot [int] -and $adv.severity -isnot [long]) -or $adv.severity -notin @(0,1,2,3) -or $adv.url -isnot [string] -or $adv.versions -isnot [string] -or -not $adv.versions.Trim()) { throw 'ADVISORY_ROW_SHAPE' }
                    $uri=$null
                    if (-not [Uri]::TryCreate($adv.url,[UriKind]::Absolute,[ref]$uri) -or $uri.Scheme -cne 'https' -or $uri.UserInfo) { throw 'ADVISORY_REFERENCE' }
                }
                for($i=0;$i -lt 13;$i++) {
                    $p=$pins.packages[$i]
                    if ($prop.Name -cne $p.id) { continue }
                    foreach($adv in $prop.Value) {
                        if (Test-NuGetStableRange $p.version $adv.versions) {
                            $r.advisories+= [ordered]@{id=$p.id;version=$p.version;severity=[int]$adv.severity;url=$adv.url;range=$adv.versions;page_sha256=$page.record.sha256}
                        }
                    }
                }
            }
        }
        if ($r.pages.Count -ne ($advertised.Count+2) -or $r.requests -ne $r.pages.Count -or $auditDeadline.IsCancellationRequested) { throw 'ADVISORY_COVERAGE' }
        foreach($row in $r.packages) {
            if (@($r.advisories | Where-Object { $_.id -ceq $row.id -and $_.version -ceq $row.version }).Count) { $row.advisory='MATCH_REVIEW_REQUIRED' } else { $row.advisory='NO_MATCH_IN_RETRIEVED_FEED' }
        }
        if ($r.advisories.Count -ne 0) { throw 'AUDIT_MATCH_HOLD' }
        if ($r.packages.Count -ne 13 -or @($r.packages | Where-Object { $_.advisory -cne 'NO_MATCH_IN_RETRIEVED_FEED' }).Count -ne 0) { throw 'AUDIT_PACKAGE_COVERAGE' }
        $r.gate=$true
    } finally {
        if ($null -ne $client) { $client.Dispose() } elseif ($null -ne $handler) { $handler.Dispose() }
        if ($null -ne $auditDeadline) { $auditDeadline.Dispose() }
        if ($null -ne $globalDeadline) { $globalDeadline.Dispose() }
    }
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
function Copy-D194FrozenSource($pins,$bundle,[System.Collections.IDictionary]$result) {
    # Caller must bind exact manifest and payload blobs, and reserve private scratch/source/web.
    if ($result.gate -ne $false -or $result.files.Count -ne 0 -or $bundle.schema_version -ne 1 -or
        $bundle.status -cne 'SOURCE_ONLY_PAYLOAD_NOT_ACTIVATION' -or $bundle.source_commit -cne $pins.source_commit -or
        $bundle.source_tree -cne $pins.source_tree -or $pins.source_files.Count -ne 17 -or $bundle.files.Count -ne 17) { throw 'SOURCE_SCOPE' }
    $allowed=@('Program.cs','README.md','RecoveryProof.csproj','RecoveryStore.cs','activation-template.json','controller.ps1','dependency-pins.json','fixture.json','medium_launcher.py','packages.lock.json','parent.py','preflight.ps1','receipt-template.json','recovery_worker.py','web/index.html','web/ui.css','web/ui.js')
    $files=[Collections.Generic.Dictionary[string,byte[]]]::new([StringComparer]::Ordinal)
    foreach($p in $pins.source_files) {
        Need-Time
        if ($p.path -notmatch '^proofs/m0/p019/([A-Za-z0-9._/-]+)$') { throw 'SOURCE_PATH' }
        $rel=$Matches[1]
        if ($rel -cnotin $allowed -or $files.ContainsKey($rel) -or $p.bytes -le 0 -or $p.bytes -gt 65536) { throw 'SOURCE_PIN' }
        $row=@($bundle.files | Where-Object { $_.path -ceq $p.path })
        if ($row.Count -ne 1 -or $row[0].blob -cne $p.blob -or $row[0].bytes -ne $p.bytes -or $row[0].base64.Length -gt 90000) { throw 'SOURCE_ROW' }
        $data=[Convert]::FromBase64String($row[0].base64)
        if ($data.Length -ne $p.bytes -or (Get-D194GitBlob $data) -cne $p.blob) { throw 'SOURCE_BLOB' }
        $files.Add($rel,$data)
    }
    if ($files.Count -ne 17) { throw 'SOURCE_COVERAGE' }
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $private=@($sid,'S-1-5-18')
    $root=FixedLocal $scratch
    $local=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData))
    if (-not [string]::Equals([IO.Path]::GetDirectoryName($root),$local,[StringComparison]::OrdinalIgnoreCase)) { throw 'SOURCE_ROOT' }
    $dst=FixedLocal (Join-Path $root 'source')
    $web=FixedLocal (Join-Path $dst 'web')
    foreach($dir in @($root,$dst,$web)) { Check-Acl $dir @($sid) $private $true }
    $initial=@(Get-ChildItem -LiteralPath $dst -Force)
    if ($initial.Count -ne 1 -or $initial[0].Name -cne 'web' -or -not $initial[0].PSIsContainer -or @(Get-ChildItem -LiteralPath $web -Force).Count -ne 0) { throw 'SOURCE_NOT_EMPTY' }
    foreach($p in $pins.source_files) {
        Need-Time
        $rel=$p.path.Substring('proofs/m0/p019/'.Length)
        $data=$files[$rel]
        if ([long](Scratch-Check)+$data.Length -gt 480MB) { throw 'SOURCE_SCRATCH_CAP' }
        $target=FixedLocal (Join-Path $dst ($rel.Replace('/','\')))
        $out=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try { $out.Write($data,0,$data.Length);$out.Flush($true) } finally { $out.Dispose() }
        Check-Acl $target @($sid) $private $false
        foreach($ace in (Get-Acl -LiteralPath $target).GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            if ($ace.AccessControlType -eq 'Allow' -and $ace.IdentityReference.Value -notin $private) { throw 'SOURCE_FILE_ACL' }
        }
        if ((Get-Item -LiteralPath $target).Length -ne $p.bytes -or (Get-D194GitBlob ([IO.File]::ReadAllBytes($target))) -cne $p.blob) { throw 'SOURCE_STAGED_HASH' }
        $result.files+= [ordered]@{path=$p.path;blob=$p.blob;bytes=$p.bytes;matched=$true}
        [void](Scratch-Check)
    }
    $result.gate=($result.files.Count -eq 17)
    if (-not $result.gate) { throw 'SOURCE_STAGE_COVERAGE' }
}
function Test-D194InstalledDotnet($pins,[System.Collections.IDictionary]$result) {
    # Selected .NET provenance checks; full platform admission additionally needs an admitted Python interpreter.
    if ($pins.sdk -cne '10.0.404' -or $pins.runtime -cne '10.0.15' -or $pins.rid -cne 'win-x64') { throw 'PLATFORM_PIN' }
    if (-not [Environment]::Is64BitOperatingSystem -or -not [Environment]::Is64BitProcess -or
        $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) { throw 'PLATFORM_SHELL' }
    $id=[Security.Principal.WindowsIdentity]::GetCurrent()
    if (-not ([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'ADMIN_SHELL_REQUIRED' }
    if ((Get-ExecutionPolicy) -cne 'RemoteSigned') { throw 'EXECUTION_POLICY' }
    $trusted=@('S-1-5-18','S-1-5-32-544','S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464')
    $pf=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles))
    $root=FixedLocal (Join-Path $pf 'dotnet')
    $sdk=FixedLocal (Join-Path $root ('sdk\'+$pins.sdk))
    $fxr=FixedLocal (Join-Path $root ('host\fxr\'+$pins.runtime))
    $rt=FixedLocal (Join-Path $root ('shared\Microsoft.NETCore.App\'+$pins.runtime))
    $asp=FixedLocal (Join-Path $root ('shared\Microsoft.AspNetCore.App\'+$pins.runtime))
    $ref=FixedLocal (Join-Path $root ('packs\Microsoft.NETCore.App.Ref\'+$pins.runtime+'\ref\net10.0'))
    $aspRef=FixedLocal (Join-Path $root ('packs\Microsoft.AspNetCore.App.Ref\'+$pins.runtime+'\ref\net10.0'))
    foreach($dir in @($pf,$root,$sdk,$fxr,$rt,$asp,$ref,$aspRef)) {
        $p=$dir
        while ($p) {
            Check-Acl $p $trusted $trusted $false
            if (-not (Get-Item -LiteralPath $p -Force).PSIsContainer) { throw 'PLATFORM_DIRECTORY' }
            if ([string]::Equals($p,$pf,[StringComparison]::OrdinalIgnoreCase)) { break }
            $p=[IO.Path]::GetDirectoryName($p)
        }
        if (-not $p) { throw 'PLATFORM_ROOT' }
    }
    $paths=[ordered]@{dotnet_host=(Join-Path $root 'dotnet.exe');hostfxr=(Join-Path $fxr 'hostfxr.dll');hostpolicy=(Join-Path $rt 'hostpolicy.dll');coreclr=(Join-Path $rt 'coreclr.dll');sdk_dotnet=(Join-Path $sdk 'dotnet.dll')}
    foreach($name in @('NuGet.Commands','NuGet.Packaging','NuGet.Versioning','NuGet.Protocol','NuGet.Configuration','NuGet.Common','NuGet.Frameworks','NuGet.Credentials','NuGet.ProjectModel')) { $paths[$name]=Join-Path $sdk ($name+'.dll') }
    $prior=ConvertFrom-Json -InputObject @'
[{"label":"dotnet_host","sha256":"0a1b7ca731245de1f267a9c3c4d1ef8705e0821923fcdd6e0d61c31132f51240","signature_status":"Valid","pe_machine":"AMD64_PE32_PLUS","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"hostfxr","sha256":"2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25","signature_status":"Valid","pe_machine":"AMD64_PE32_PLUS","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"hostpolicy","sha256":"20405152b719ccb8d4e0361f3259db8875d8d4f3c97d1fbea4e1ca6cc6d21902","signature_status":"Valid","pe_machine":"AMD64_PE32_PLUS","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"coreclr","sha256":"a6988fc77326c245873986446de4f15218df929664750d333cb2d42486c071da","signature_status":"Valid","pe_machine":"AMD64_PE32_PLUS","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"sdk_dotnet","sha256":"17b294d599d2417bbc4e9670f85fd299512132f0082ed937a2a17e6901380665","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"b89f8f6bf4f50250528995fd16e228f1b24ee0017d8f87b0c756c1b85b82f58c"},{"label":"NuGet.Commands","sha256":"d6b65b2a5b3346be0774b4723a66d77c74e08e154fa72402b7628f1e9b58ed82","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"NuGet.Packaging","sha256":"79daf2acbca08ef54637ef4103d40a087cde751e9c21e81c6ce3b1369b034184","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"b89f8f6bf4f50250528995fd16e228f1b24ee0017d8f87b0c756c1b85b82f58c"},{"label":"NuGet.Versioning","sha256":"ac9b0539255e62923a3ce60b89b8464344e061eb2a8057ce1ef7709322c1530f","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"NuGet.Protocol","sha256":"1b4574272dacff801f3506a079dee30c8775e930cea0962c30836adf8c5633dc","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"NuGet.Configuration","sha256":"90ce536ff844fed1b53aa1b6d77a37d90af1f78bc4f3d491e0094b27b35d83f8","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"NuGet.Common","sha256":"deeb7bd662ee42289a05de1d947bee5ad4095b206e4e8145b47562da8e29ff4f","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"NuGet.Frameworks","sha256":"31e1138a2085b997091ca5484cd04324461117d2e1ddb03f9585724952082b9c","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"35e68cd82f647085ef7da13ce37929fa2d298fae6cb1d41c66a00709d00c8eae"},{"label":"NuGet.Credentials","sha256":"38b74c488e54cc0e537ee2d5bcfb9145349678b1232a4768007ec531bb9cdfd4","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"b89f8f6bf4f50250528995fd16e228f1b24ee0017d8f87b0c756c1b85b82f58c"},{"label":"NuGet.ProjectModel","sha256":"5cda4e949f264bdf663a66a62e625e8f491830ac7c96563a93f010ba986ab578","signature_status":"Valid","pe_machine":"MANAGED_OR_UNCHECKED","signer_sha256":"b89f8f6bf4f50250528995fd16e228f1b24ee0017d8f87b0c756c1b85b82f58c"}]
'@
    foreach($label in $paths.Keys) {
        Need-Time
        $row=@($prior | Where-Object { $_.label -ceq $label })
        if ($row.Count -ne 1 -or $row[0].signature_status -cne 'Valid') { throw 'PLATFORM_PRIOR_PIN' }
        $p=FixedLocal $paths[$label];Check-Acl $p $trusted $trusted $false
        $hash=Hash-File $p 'SHA256'
        if ($hash -cne $row[0].sha256) { throw 'PLATFORM_TOOL_HASH' }
        if ($row[0].pe_machine -ceq 'AMD64_PE32_PLUS' -and (Read-PeX64 $p) -cne 'AMD64_PE32_PLUS') { throw 'PLATFORM_ARCH' }
        $result.tools+= [ordered]@{label=$label;sha256=$hash;prior_signature_valid=$true}
    }
    if ($result.tools.Count -ne 14) { throw 'PLATFORM_TOOL_COVERAGE' }
    $extra=[ordered]@{msbuild=(Join-Path $sdk 'MSBuild.dll');csc=(Join-Path $sdk 'Roslyn\bincore\csc.dll');aspnet=(Join-Path $asp 'Microsoft.AspNetCore.dll');aspnet_hosting=(Join-Path $asp 'Microsoft.AspNetCore.Hosting.dll');net_reference=(Join-Path $ref 'System.Runtime.dll');asp_reference=(Join-Path $aspRef 'Microsoft.AspNetCore.dll')}
    foreach($label in $extra.Keys) {
        Need-Time
        $p=FixedLocal $extra[$label]
        $parent=[IO.Path]::GetDirectoryName($p)
        while ($parent -and -not [string]::Equals($parent,$root,[StringComparison]::OrdinalIgnoreCase)) {
            Check-Acl $parent $trusted $trusted $false
            $parent=[IO.Path]::GetDirectoryName($parent)
        }
        if (-not $parent) { throw 'PLATFORM_EXTRA_ROOT' }
        Check-Acl $p $trusted $trusted $false
        # Compiler and runtime assemblies execute code; require credible Microsoft
        # Authenticode provenance using existing Windows trust. Reference-only
        # assemblies are not executed; retain protected SDK path and exact metadata.
        $hash=Hash-File $p 'SHA256'
        $signature=Get-AuthenticodeSignature -LiteralPath $p
        Need-Time
        $publisher=$null
        if ($null -ne $signature.SignerCertificate) {
            $publisher=$signature.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false)
        }
        $referenceOnly=$label -cin @('net_reference','asp_reference')
        if ($signature.Status -eq [System.Management.Automation.SignatureStatus]::Valid) {
            if ($publisher -cne 'Microsoft Corporation') { throw 'PLATFORM_EXTRA_PUBLISHER' }
            $disposition='MICROSOFT_AUTHENTICODE_VALID'
        } elseif ($referenceOnly -and $signature.Status -eq [System.Management.Automation.SignatureStatus]::NotSigned) {
            $disposition='REFERENCE_ONLY_PROTECTED_SDK_ORIGIN'
        } else { throw 'PLATFORM_EXTRA_SIGNATURE' }
        if ((Hash-File $p 'SHA256') -cne $hash) { throw 'PLATFORM_EXTRA_CHANGED' }
        $result.additional+= [ordered]@{label=$label;sha256=$hash;version=[Diagnostics.FileVersionInfo]::GetVersionInfo($p).FileVersion;signature_status=$signature.Status.ToString();admission=$disposition}
    }
    if ($result.additional.Count -ne 6) { throw 'PLATFORM_EXTRA_COVERAGE' }
    $result.dotnet_path=$paths.dotnet_host
    $result.dotnet_sha256=($result.tools | Where-Object { $_.label -ceq 'dotnet_host' }).sha256
    $result.metadata_gate=$true
    $result.dotnet_identity_gate=$true
    # Not an automatic full-platform pass: Python startup provenance and
    # executable/stdlib identity are still unresolved. No launch on this revision.
    $result.platform_admitted=$false
}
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
function Test-D194TlsMetadata([System.Collections.IDictionary]$result) {
    # No certificate creation/import/export or private key operation.
    $now=[DateTime]::UtcNow
    $candidates=@()
    foreach($cert in @(Get-ChildItem Cert:\CurrentUser\My)) {
        Need-Time
        if (-not $cert.HasPrivateKey -or $cert.NotBefore.ToUniversalTime() -gt $now -or $cert.NotAfter.ToUniversalTime() -le $now) { continue }
        $san=@($cert.Extensions | Where-Object { $_.Oid.Value -ceq '2.5.29.17' })
        if ($san.Count -ne 1 -or -not (Test-D194LocalhostSan $san[0].RawData)) { continue }
        $eku=@($cert.Extensions | Where-Object { $_.Oid.Value -ceq '2.5.29.37' })
        if ($eku.Count -ne 1) { continue }
        $typed=[Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension]::new($eku[0],$eku[0].Critical)
        if (@($typed.EnhancedKeyUsages | Where-Object { $_.Value -ceq '1.3.6.1.5.5.7.3.1' }).Count -ne 1) { continue }
        $candidates+= $cert
    }
    $result.candidate_count=$candidates.Count
    if ($candidates.Count -ne 1) { throw 'TLS_EXACT_CANDIDATE' }
    $cert=$candidates[0]
    $result.san_localhost=$true;$result.server_auth_eku=$true;$result.validity=$true;$result.has_private_key_metadata=$true
    # Existing-trust revocation only in the final authorised supervised lane.
    $chain=[Security.Cryptography.X509Certificates.X509Chain]::new()
    try {
        $chain.ChainPolicy.RevocationMode=[Security.Cryptography.X509Certificates.X509RevocationMode]::Online
        $chain.ChainPolicy.RevocationFlag=[Security.Cryptography.X509Certificates.X509RevocationFlag]::ExcludeRoot
        $chain.ChainPolicy.VerificationFlags=[Security.Cryptography.X509Certificates.X509VerificationFlags]::NoFlag
        $chain.ChainPolicy.UrlRetrievalTimeout=[TimeSpan]::FromSeconds(15)
        [void]$chain.ChainPolicy.ApplicationPolicy.Add([Security.Cryptography.Oid]::new('1.3.6.1.5.5.7.3.1'))
        Need-Time
        $result.chain_valid=$chain.Build($cert)
        $result.chain_status=@($chain.ChainStatus | ForEach-Object { $_.Status.ToString() })
        Need-Time
        if (-not $result.chain_valid -or @($chain.ChainStatus | Where-Object { $_.Status -ne [Security.Cryptography.X509Certificates.X509ChainStatusFlags]::NoError }).Count) { throw 'TLS_CHAIN' }
    } finally { $chain.Dispose() }
    $result.metadata_gate=$true
    $result.medium_key_access=$false;$result.browser_trust_verified=$false
    return [pscustomobject]@{certificate=$cert;der_sha256=(Hash-Bytes $cert.RawData)} # internal only; never serialise
}


# D-196: approved isolated interpreter acquisition; inert until exact composite
# and separate one-use acquisition write-ahead are reviewed and issued.
# Caller owns sanitised terminal receipt and must never retry a reserved attempt.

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


# D-198 native PowerShell build lane, SOURCE ONLY. Not an owner command.
# Uses existing D194 FixedLocal, Need-Time, Hash-File, Hash-Bytes,
# Get-D194GitBlob, Scratch-Check and parent/admission controls.
# Supervisor, parser/API compatibility and actual Windows tests remain required.
# retained worker definitions only; worker guard stays true in parent

$D198WorkerSourceOnly=$true
$D198ManifestBlob='a9668e1cdcd8e4b765cce6da930641b867853e9a'
$D198NativeSha='922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f'

function Read-D198Bytes([string]$path,[long]$cap) {
    Need-Time
    $p=FixedLocal $path
    $f=[IO.File]::Open($p,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    try {
        if ($f.Length -le 0 -or $f.Length -gt $cap) { throw 'D198_INPUT_SIZE' }
        $b=[byte[]]::new([int]$f.Length);$at=0
        while ($at -lt $b.Length) {
            Need-Time
            $n=$f.Read($b,$at,$b.Length-$at)
            if ($n -le 0) { throw 'D198_INPUT_SHORT' }
            $at+=$n
        }
        if ($f.ReadByte() -ne -1) { throw 'D198_INPUT_CHANGED' }
        return ,$b
    } finally { $f.Dispose() }
}

function Read-D198Json([string]$path,[long]$cap) {
    $text=[Text.UTF8Encoding]::new($false,$true).GetString((Read-D198Bytes $path $cap)).TrimStart([char]0xFEFF)
    Assert-D198BuildJson $text
    return ConvertFrom-Json -InputObject $text
}

function Assert-D198Set($actual,$expected,[string]$code) {
    $a=@($actual | Sort-Object -CaseSensitive)
    $b=@($expected | Sort-Object -CaseSensitive)
    if ($a.Count -ne $b.Count) { throw $code }
    for($i=0;$i -lt $a.Count;$i++) { if ($a[$i] -cne $b[$i]) { throw $code } }
}

function Get-D198Relative([string]$value) {
    if (-not $value -or $value.Length -gt 1024 -or $value -match '[\\:\x00-\x1f<>"|?*]') { throw 'D198_ASSET_PATH' }
    foreach($part in $value.Split('/')) {
        if (-not $part -or $part -in @('.','..') -or $part -ne $part.TrimEnd([char[]]@(' ','.')) -or $part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') { throw 'D198_ASSET_PATH' }
    }
    return $value.ToLowerInvariant()
}

function Read-D198Xml([byte[]]$bytes) {
    $text=[Text.UTF8Encoding]::new($false,$true).GetString($bytes).TrimStart([char]0xFEFF)
    $settings=[Xml.XmlReaderSettings]::new()
    $settings.DtdProcessing=[Xml.DtdProcessing]::Prohibit
    $settings.XmlResolver=$null;$settings.MaxCharactersInDocument=131072
    $reader=[Xml.XmlReader]::Create([IO.StringReader]::new($text),$settings)
    try {
        $doc=[Xml.XmlDocument]::new();$doc.XmlResolver=$null;$doc.Load($reader)
        return ,$doc
    } finally { $reader.Dispose() }
}

function Assert-D198FrozenSource([string]$source,$pins) {
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach($row in $pins.source_files) {
        Need-Time
        $prefix='proofs/m0/p019/'
        if (-not $row.path.StartsWith($prefix,[StringComparison]::Ordinal)) { throw 'D198_SOURCE_PREFIX' }
        $rel=$row.path.Substring($prefix.Length)
        [void](Get-D198Relative $rel)
        if (-not $seen.Add($rel)) { throw 'D198_SOURCE_DUPLICATE' }
        $b=Read-D198Bytes (Join-Path $source ($rel.Replace('/','\'))) 65536
        if ($b.Length -ne $row.bytes -or (Get-D194GitBlob $b) -cne $row.blob) { throw 'D198_SOURCE_BLOB' }
    }
    if ($seen.Count -ne 17) { throw 'D198_SOURCE_COUNT' }
    return @($seen)
}

function Get-D198StreamSha([IO.Stream]$stream,[long]$length) {
    $h=[Security.Cryptography.SHA256]::Create()
    try {
        $buf=[byte[]]::new(65536);$nTotal=0L
        while(($n=$stream.Read($buf,0,$buf.Length)) -gt 0) {
            Need-Time
            $nTotal+=$n
            if ($nTotal -gt $length) { throw 'D198_ENTRY_OVERFLOW' }
            [void]$h.TransformBlock($buf,0,$n,$buf,0)
        }
        [void]$h.TransformFinalBlock($buf,0,0)
        if ($nTotal -ne $length) { throw 'D198_ENTRY_SHORT' }
        return [BitConverter]::ToString($h.Hash).Replace('-','').ToLowerInvariant()
    } finally {$h.Dispose()}
}

# Bounded standard ZIP central/local header inspection. No extraction or
# custom decompressor. Pinned ordinary non-ZIP64 archives only.
function Assert-D198ZipHeaders([IO.Stream]$stream,[int]$cap) {
    Need-Time
    if(-not $stream.CanSeek -or $stream.Length -lt 22 -or $stream.Length -gt 32MB){throw 'D198_ZIP_ENVELOPE'}
    $reader=[IO.BinaryReader]::new($stream,[Text.Encoding]::UTF8,$true)
    try{
        $tailSize=[int][Math]::Min($stream.Length,65557L)
        $stream.Position=$stream.Length-$tailSize
        $tail=$reader.ReadBytes($tailSize)
        if($tail.Length -ne $tailSize){throw 'D198_ZIP_TAIL'}
        $eocd=-1
        for($i=$tail.Length-22;$i -ge 0;$i--){
            if([BitConverter]::ToUInt32($tail,$i) -eq 0x06054b50 -and $i+22+[BitConverter]::ToUInt16($tail,$i+20) -eq $tail.Length){$eocd=$i;break}
        }
        if($eocd -lt 0){throw 'D198_ZIP_END'}
        $endPos=$stream.Length-$tailSize+$eocd
        $count=[int][BitConverter]::ToUInt16($tail,$eocd+10)
        $size=[long][BitConverter]::ToUInt32($tail,$eocd+12)
        $start=[long][BitConverter]::ToUInt32($tail,$eocd+16)
        if([BitConverter]::ToUInt16($tail,$eocd+4) -ne 0 -or [BitConverter]::ToUInt16($tail,$eocd+6) -ne 0 -or
            [BitConverter]::ToUInt16($tail,$eocd+8) -ne $count -or $count -le 0 -or $count -gt $cap -or
            $size -lt 46L*$count -or $start+$size -ne $endPos){throw 'D198_ZIP_DIRECTORY_SCOPE'}
        $next=$start
        $localOffsets=[Collections.Generic.HashSet[long]]::new()
        for($i=0;$i -lt $count;$i++){
            Need-Time
            if($next+46 -gt $endPos){throw 'D198_ZIP_CENTRAL_BOUNDS'}
            $stream.Position=$next
            $h=$reader.ReadBytes(46)
            if($h.Length -ne 46 -or [BitConverter]::ToUInt32($h,0) -ne 0x02014b50){throw 'D198_ZIP_CENTRAL'}
            $flags=[BitConverter]::ToUInt16($h,8);$method=[BitConverter]::ToUInt16($h,10)
            $compressed=[long][BitConverter]::ToUInt32($h,20);$expanded=[long][BitConverter]::ToUInt32($h,24)
            $nameLen=[int][BitConverter]::ToUInt16($h,28);$extraLen=[int][BitConverter]::ToUInt16($h,30);$commentLen=[int][BitConverter]::ToUInt16($h,32)
            $local=[long][BitConverter]::ToUInt32($h,42)
            if($method -notin @(0,8) -or ($flags -band 0x2041) -or [BitConverter]::ToUInt16($h,34) -ne 0 -or
                $nameLen -le 0 -or $nameLen -gt 4096 -or $expanded -gt 64MB -or $compressed -gt $stream.Length -or
                $local+30 -gt $start -or -not $localOffsets.Add($local)){throw 'D198_ZIP_METHOD_OR_FLAGS'}
            $next+=46+$nameLen+$extraLen+$commentLen
            if($next -gt $endPos){throw 'D198_ZIP_CENTRAL_BOUNDS'}
            $name=$reader.ReadBytes($nameLen)
            if($name.Length -ne $nameLen){throw 'D198_ZIP_NAME'}
            $stream.Position=$local
            $lh=$reader.ReadBytes(30)
            if($lh.Length -ne 30 -or [BitConverter]::ToUInt32($lh,0) -ne 0x04034b50 -or
                [BitConverter]::ToUInt16($lh,6) -ne $flags -or [BitConverter]::ToUInt16($lh,8) -ne $method -or
                [BitConverter]::ToUInt16($lh,26) -ne $nameLen){throw 'D198_ZIP_LOCAL_HEADER'}
            $localExtra=[int][BitConverter]::ToUInt16($lh,28)
            if($local+30+$nameLen+$localExtra+$compressed -gt $start){throw 'D198_ZIP_LOCAL_BOUNDS'}
            $localName=$reader.ReadBytes($nameLen)
            if($localName.Length -ne $nameLen -or [Convert]::ToBase64String($localName) -cne [Convert]::ToBase64String($name)){throw 'D198_ZIP_LOCAL_NAME'}
            if(-not ($flags -band 8) -and ([BitConverter]::ToUInt32($lh,18) -ne $compressed -or [BitConverter]::ToUInt32($lh,22) -ne $expanded)){throw 'D198_ZIP_LOCAL_SIZE'}
        }
        if($next -ne $endPos){throw 'D198_ZIP_DIRECTORY_END'}
        return $count
    }finally{$reader.Dispose();$stream.Position=0}
}

# Exact local feed identity, headers and assets before locked restore.
function Get-D198ArchiveIndex([string]$feed,$pins) {
    Add-Type -AssemblyName System.IO.Compression
    $index=@{};$documents=@{};$exec=@();$entries=0;$declared=0L
    $buildSuffix='\.(props|targets|tasks|proj|ps1|cmd|bat|sh|csx|fsx)$'
    $execSuffix='\.(dll|exe|so|dylib|ps1|cmd|bat|sh|csx|fsx)$'
    $expected=@($pins.packages | ForEach-Object {$_.id+'.'+$_.version+'.nupkg'})
    Assert-D198Set @(Get-ChildItem -LiteralPath (FixedLocal $feed) -Force | ForEach-Object {$_.Name}) $expected 'D198_FEED_SET'
    foreach($p in $pins.packages) {
        Need-Time
        $key=$p.id+'/'+$p.version
        $path=FixedLocal (Join-Path $feed ($p.id+'.'+$p.version+'.nupkg'))
        if ((Get-Item -LiteralPath $path).Length -ne $p.bytes -or (Hash-File $path 'SHA512') -cne $p.raw_sha512) { throw 'D198_FEED_HASH' }
        $f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        $zip=$null
        try {
            $headerCount=Assert-D198ZipHeaders $f $pins.limits.entry_max_per_archive
            $zip=[IO.Compression.ZipArchive]::new($f,[IO.Compression.ZipArchiveMode]::Read,$true)
            if ($zip.Entries.Count -ne $headerCount) { throw 'D198_ZIP_COUNT' }
            $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
            $files=@{}
            foreach($e in $zip.Entries) {
                Need-Time
                $name=$e.FullName;$rel=Get-D198Relative ($name.TrimEnd([char]'/'))
                if($name.EndsWith('//') -or $rel -in @($p.id+'.'+$p.version+'.nupkg',$p.id+'.'+$p.version+'.nupkg.sha512','.nupkg.metadata')){throw 'D198_ZIP_ALIAS'}
                if (-not $seen.Add($rel)) { throw 'D198_ZIP_ALIAS' }
                $entries++;$declared+=$e.Length
                if ($e.Length -lt 0 -or $e.Length -gt $pins.limits.entry_bytes_max -or $entries -gt $pins.limits.entry_max_total -or $declared -gt $pins.limits.uncompressed_max) { throw 'D198_ZIP_CAP' }
                if ($name.EndsWith('/')) { if ($e.Length -ne 0) { throw 'D198_ZIP_DIRECTORY' };continue }
                $asset=$key+'/'+$name
                $files[$rel]=[ordered]@{entry=$name;bytes=$e.Length}
                if ($rel -match $buildSuffix) {
                    $prop=$pins.reviewed_build_documents.PSObject.Properties[$asset]
                    if ($null -eq $prop -or $e.Length -gt 65536 -or $e.Length -le 0) { throw 'D198_BUILD_XML_SCOPE' }
                    $z=$e.Open()
                    try {
                        $buf=[byte[]]::new([int]$e.Length);$at=0
                        while($at -lt $buf.Length) { Need-Time;$n=$z.Read($buf,$at,$buf.Length-$at);if($n -le 0){throw 'D198_XML_SHORT'};$at+=$n }
                        if($z.ReadByte() -ne -1){throw 'D198_XML_EXTRA'}
                    } finally {$z.Dispose()}
                    $hash=Hash-Bytes $buf
                    if ($hash -cne $prop.Value) {throw 'D198_XML_HASH'}
                    $doc=Read-D198Xml $buf
                    if ($doc.DocumentElement.LocalName -cne 'Project' -or @($doc.SelectNodes("//*[local-name()='UsingTask' or local-name()='Exec' or local-name()='Import']")).Count) {throw 'D198_XML_LOGIC'}
                    $documents[$asset]=$hash
                }
                if ($rel.Split('/')[0] -in @('analyzers','tools','build','buildtransitive','buildmultitargeting','contentfiles') -and $rel -match $execSuffix) {$exec+=$asset}
            }
            if ($key -ceq $pins.native.package) {
                $e=$zip.GetEntry($pins.native.entry)
                if ($null -eq $e) {throw 'D198_NATIVE_ENTRY'}
                $z=$e.Open();try {if ((Get-D198StreamSha $z $e.Length) -cne $D198NativeSha){throw 'D198_NATIVE_ARCHIVE'}}finally{$z.Dispose()}
            }
            $index[$key]=$files
        } finally {if($null -ne $zip){$zip.Dispose()};$f.Dispose()}
    }
    Assert-D198Set @($documents.Keys) @($pins.reviewed_build_documents.PSObject.Properties.Name) 'D198_DOCUMENT_SET'
    Assert-D198Set $exec @($pins.excluded_analyzer) 'D198_EXEC_ASSET_SET'
    if ($index.Count -ne 13) {throw 'D198_FEED_COUNT'}
    return $index
}

function Get-D198TreeFiles([string]$root) {
    $base=(FixedLocal $root).TrimEnd('\')
    $queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($base)
    $items=0
    while($queue.Count) {
        Need-Time
        foreach($item in @(Get-ChildItem -LiteralPath ($queue.Dequeue()) -Force)) {
            if (++$items -gt 32768 -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'D198_TREE_LIMIT_OR_LINK'}
            if($item.PSIsContainer){$queue.Enqueue($item.FullName)}else{
                $rel=$item.FullName.Substring($base.Length+1).Replace('\','/')
                [void](Get-D198Relative $rel)
                [pscustomobject]@{path=$rel;full=$item.FullName;bytes=$item.Length}
            }
        }
    }
}

function Test-D198Restore([string]$root,$pins,$index) {
    $source=FixedLocal (Join-Path $root 'source')
    $cache=FixedLocal (Join-Path $root 'packages')
    $feed=FixedLocal (Join-Path $root 'feed')
    if ((Get-D194GitBlob (Read-D198Bytes (Join-Path $source 'packages.lock.json') 65536)) -cne $pins.lock_blob) {throw 'D198_LOCK_CHANGED'}
    $rows=@{};foreach($p in $pins.packages){$rows[$p.id+'/'+$p.version]=$p}
    $lock=Read-D198Json (Join-Path $source 'packages.lock.json') 65536
    $lockSeen=@{}
    foreach($target in $lock.dependencies.PSObject.Properties){
        if ($target.Name -cnotin @('net10.0','net10.0/win-x64')){throw 'D198_LOCK_TARGET'}
        foreach($dep in $target.Value.PSObject.Properties){
            $key=$dep.Name.ToLowerInvariant()+'/'+$dep.Value.resolved
            if (-not $rows.ContainsKey($key) -or $dep.Value.contentHash -cne $rows[$key].content_sha512){throw 'D198_LOCK_IDENTITY'}
            $lockSeen[$key]=$true
        }
    }
    Assert-D198Set @($lockSeen.Keys) @($rows.Keys) 'D198_LOCK_SET'
    $assets=Read-D198Json (Join-Path $source 'obj\project.assets.json') 4MB
    Assert-D198Set @($assets.targets.PSObject.Properties.Name) @('net10.0','net10.0/win-x64') 'D198_TARGETS'
    $folders=@($assets.packageFolders.PSObject.Properties.Name)
    if ($folders.Count -ne 1 -or [IO.Path]::GetFullPath($folders[0]).TrimEnd('\') -ine $cache.TrimEnd('\')){throw 'D198_CACHE_ROOT'}
    Assert-D198Set @($assets.libraries.PSObject.Properties | ForEach-Object {$_.Name.ToLowerInvariant()}) @($rows.Keys) 'D198_LIBRARY_SET'
    $selected=@{};foreach($key in $rows.Keys){$selected[$key]=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)}
    foreach($lib in $assets.libraries.PSObject.Properties){
        $key=$lib.Name.ToLowerInvariant()
        if($lib.Value.type -cne 'package' -or $lib.Value.path.ToLowerInvariant() -cne $key -or $lib.Value.sha512 -cne $rows[$key].content_sha512){throw 'D198_LIBRARY_IDENTITY'}
    }
    $assetGroups=@('compile','runtime','native','resource','runtimeTargets','build','buildMultiTargeting','buildTransitive','contentFiles','analyzers')
    foreach($target in $assets.targets.PSObject.Properties){
        Assert-D198Set @($target.Value.PSObject.Properties | ForEach-Object {$_.Name.ToLowerInvariant()}) @($rows.Keys) 'D198_TARGET_GRAPH'
        foreach($lib in $target.Value.PSObject.Properties){
            $key=$lib.Name.ToLowerInvariant()
            if($lib.Value.type -cne 'package'){throw 'D198_TARGET_TYPE'}
            foreach($group in $lib.Value.PSObject.Properties){
                if($group.Name -cin @('type','dependencies','frameworkAssemblies','frameworkReferences')){continue}
                if($group.Name -cnotin $assetGroups -or $group.Value -isnot [pscustomobject]){throw 'D198_ASSET_GROUP'}
                foreach($asset in $group.Value.PSObject.Properties){
                    $rel=Get-D198Relative $asset.Name
                    if($group.Name.StartsWith('build',[StringComparison]::Ordinal) -and ($key+'/'+$rel) -notin $pins.expected_imports -and -not $rel.EndsWith('/_._')){throw 'D198_BUILD_SELECTION'}
                    if($group.Name -ceq 'analyzers' -and ($key+'/'+$rel) -ine $pins.excluded_analyzer){throw 'D198_ANALYZER_SELECTION'}
                    [void]$selected[$key].Add($rel)
                }
            }
        }
    }
    $observedKeys=@()
    foreach($id in @(Get-ChildItem -LiteralPath $cache -Force)){
        if(-not $id.PSIsContainer){throw 'D198_CACHE_DIRECTORY'}
        [void](FixedLocal $id.FullName)
        foreach($ver in @(Get-ChildItem -LiteralPath $id.FullName -Force)){
            if(-not $ver.PSIsContainer){throw 'D198_CACHE_DIRECTORY'}
            [void](FixedLocal $ver.FullName);$observedKeys+=($id.Name+'/'+$ver.Name)
        }
    }
    Assert-D198Set $observedKeys @($rows.Keys) 'D198_CACHE_SET'
    $count=0;$total=0L
    foreach($key in $rows.Keys){
        Need-Time
        $p=$rows[$key];$base=FixedLocal (Join-Path $cache ($key.Replace('/','\')))
        $name=$p.id+'.'+$p.version+'.nupkg'
        $archive=FixedLocal (Join-Path $feed $name)
        $generated=@($name,$name+'.sha512','.nupkg.metadata')
        if((Hash-File (Join-Path $base $name) 'SHA512') -cne $p.raw_sha512 -or
            [Text.UTF8Encoding]::new($false,$true).GetString((Read-D198Bytes (Join-Path $base ($name+'.sha512')) 256)).TrimStart([char]0xFEFF).Trim() -cne $p.raw_sha512){throw 'D198_CACHE_RAW'}
        $meta=Read-D198Json (Join-Path $base '.nupkg.metadata') 65536
        if($meta.contentHash -cne $p.content_sha512 -or [IO.Path]::GetFullPath($meta.source).TrimEnd('\') -ine $feed.TrimEnd('\')){throw 'D198_CACHE_CONTENT_SOURCE'}
        if((Hash-File $archive 'SHA512') -cne $p.raw_sha512){throw 'D198_ARCHIVE_CHANGED'}
        $f=[IO.File]::Open($archive,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        $zip=$null;$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        try {
            $zip=[IO.Compression.ZipArchive]::new($f,[IO.Compression.ZipArchiveMode]::Read,$true)
            foreach($file in @(Get-D198TreeFiles $base)){
                Need-Time;$rel=Get-D198Relative $file.path
                if(-not $seen.Add($rel)){throw 'D198_CACHE_ALIAS'}
                if($rel -in $generated){continue}
                if(-not $index[$key].ContainsKey($rel)){throw 'D198_EXTRA_FILE'}
                $expected=$index[$key][$rel]
                if($file.bytes -ne $expected.bytes -or $file.bytes -gt $pins.limits.entry_bytes_max){throw 'D198_EXTRACTED_SIZE'}
                $count++;$total+=$file.bytes
                if($count -gt $pins.limits.entry_max_total -or $total -gt $pins.limits.uncompressed_max){throw 'D198_COMPARE_CAP'}
                $entry=$zip.GetEntry($expected.entry)
                if($null -eq $entry){throw 'D198_ENTRY_CHANGED'}
                $z=$entry.Open();try{$hash=Get-D198StreamSha $z $entry.Length}finally{$z.Dispose()}
                if((Hash-File $file.full 'SHA256') -cne $hash){throw 'D198_EXTRACTED_HASH'}
            }
            foreach($rel in @($generated)+@($selected[$key])){if(-not $seen.Contains($rel)){throw 'D198_SELECTED_MISSING'}}
        }finally{if($null -ne $zip){$zip.Dispose()};$f.Dispose()}
    }
    $imports=@()
    foreach($suffix in @('props','targets')){
        $doc=Read-D198Xml (Read-D198Bytes (Join-Path $source ('obj\RecoveryProof.csproj.nuget.g.'+$suffix)) 128KB)
        if(@($doc.SelectNodes("//*[local-name()='UsingTask' or local-name()='Target' or local-name()='Exec' or local-name()='Choose']")).Count){throw 'D198_GENERATED_LOGIC'}
        foreach($node in $doc.SelectNodes("//*[local-name()='Import']")){
            $value=$node.GetAttribute('Project').Replace('\','/');$prefix='$(NuGetPackageRoot)'
            if(-not $value.StartsWith($prefix,[StringComparison]::Ordinal)){throw 'D198_IMPORT_ROOT'}
            $rel=$value.Substring($prefix.Length).TrimStart('/')
            if($rel -cnotin $pins.expected_imports -or $rel -cin $imports){throw 'D198_IMPORT_SELECTION'}
            if((Hash-File (Join-Path $cache ($rel.Replace('/','\'))) 'SHA256') -cne $pins.reviewed_build_documents.PSObject.Properties[$rel].Value){throw 'D198_IMPORT_HASH'}
            $imports+=$rel
        }
    }
    Assert-D198Set $imports @($pins.expected_imports) 'D198_IMPORT_SET'
    $native=Join-Path $cache (($pins.native.package+'/'+$pins.native.entry).Replace('/','\'))
    if((Hash-File $native 'SHA256') -cne $D198NativeSha){throw 'D198_NATIVE_CACHE'}
    return [ordered]@{packages=13;targets=@('net10.0','net10.0/win-x64');imports=$imports;extracted_files=$count;extracted_bytes=$total;native_sha256=$D198NativeSha}
}

function Get-D198BuildCommands([string]$root) {
    $proj=FixedLocal (Join-Path $root 'source\RecoveryProof.csproj')
    $common=@('-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false','-p:RestoreAdditionalProjectSources=','-p:RestoreFallbackFolders=','-p:RestoreAdditionalProjectFallbackFolders=','-p:RestoreIgnoreFailedSources=false','-p:TreatWarningsAsErrors=true','-p:UseSharedCompilation=false')
    return [ordered]@{
        version=@('--version')
        restore=@('restore',$proj,'--configfile',(Join-Path $root 'NuGet.Config'),'--packages',(Join-Path $root 'packages'),'--locked-mode','--no-http-cache','--disable-parallel','--disable-build-servers','--verbosity','normal','-p:ImportProjectExtensionProps=false','-p:ImportProjectExtensionTargets=false','-p:NuGetAudit=false')+$common
        build=@('build',$proj,'--no-restore','--disable-build-servers','-c','Release','--verbosity','normal','-m:1')+$common
    }
}

function Test-D198BuildOutput([string]$root) {
    $out=FixedLocal (Join-Path $root 'source\bin\Release\net10.0\win-x64')
    foreach($name in @('RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json','e_sqlite3.dll')){
        if(-not [IO.File]::Exists((FixedLocal (Join-Path $out $name)))){throw 'D198_OUTPUT_REQUIRED'}
    }
    if((Hash-File (Join-Path $out 'e_sqlite3.dll') 'SHA256') -cne $D198NativeSha){throw 'D198_OUTPUT_NATIVE'}
    $files=@();$bytes=0L
    foreach($file in @(Get-D198TreeFiles $out)){
        $bytes+=$file.bytes
        if($files.Count -ge 8192 -or $bytes -gt 480MB){throw 'D198_OUTPUT_CAP'}
        $files+=[ordered]@{path=$file.path;bytes=$file.bytes;sha256=(Hash-File $file.full 'SHA256')}
    }
    return [ordered]@{files=$files;bytes=$bytes;native_sha256=$D198NativeSha;host_started=$false}
}



function Write-D198New([string]$path,[byte[]]$data) {
    Need-Time
    if ($data.Length -le 0 -or $data.Length -gt 65536) {throw 'D198_CONFIG_SIZE'}
    $p=FixedLocal $path
    $f=[IO.File]::Open($p,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{$f.Write($data,0,$data.Length);$f.Flush($true)}finally{$f.Dispose()}
    if((Hash-File $p 'SHA256') -cne (Hash-Bytes $data)){throw 'D198_CONFIG_CHANGED'}
}

function New-D198BuildConfiguration([string]$root) {
    $feed=FixedLocal (Join-Path $root 'feed')
    $config=Join-Path $root 'NuGet.Config'
    $escaped=[Security.SecurityElement]::Escape($feed)
    $text=@"
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <config><add key="signatureValidationMode" value="require" /></config>
  <packageSources><clear /><add key="verified-local" value="$escaped" /></packageSources>
  <auditSources><clear /></auditSources>
  <fallbackPackageFolders><clear /></fallbackPackageFolders>
  <packageSourceMapping><packageSource key="verified-local"><package pattern="*" /></packageSource></packageSourceMapping>
  <trustedSigners><clear /><repository name="nuget.org" serviceIndex="https://api.nuget.org/v3/index.json">
    <certificate fingerprint="0E5F38F57DC1BCC806D8494F4F90FBCEDD988B46760709CBEEC6F4219AA6157D" hashAlgorithm="SHA256" allowUntrustedRoot="false" />
    <certificate fingerprint="5A2901D6ADA3D18260B9C6DFE2133C95D74B9EEF6AE0E5DC334C8454D1477DF4" hashAlgorithm="SHA256" allowUntrustedRoot="false" />
    <certificate fingerprint="1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D" hashAlgorithm="SHA256" allowUntrustedRoot="false" />
  </repository></trustedSigners>
</configuration>
"@
    $utf8=[Text.UTF8Encoding]::new($false,$true)
    Write-D198New $config ($utf8.GetBytes($text))
    Write-D198New (Join-Path $root 'source\global.json') ($utf8.GetBytes('{"sdk":{"version":"10.0.404","rollForward":"disable"}}'))
}

function Get-D198CleanEnvironment([string]$root,[string]$dotnet) {
    $system=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::Windows))
    $system32=FixedLocal (Join-Path $system 'System32')
    $dotnetRoot=[IO.Path]::GetDirectoryName((FixedLocal $dotnet))
    $envs=[ordered]@{
        SystemRoot=$system;WINDIR=$system;PATH=($dotnetRoot+';'+$system32);SystemDrive=([IO.Path]::GetPathRoot($system).TrimEnd('\'))
        COMSPEC=(Join-Path $system32 'cmd.exe');PATHEXT='.COM;.EXE;.BAT;.CMD';DOTNET_ROOT=$dotnetRoot
        DOTNET_MULTILEVEL_LOOKUP='0';DOTNET_ROLL_FORWARD='LatestPatch';DOTNET_CLI_TELEMETRY_OPTOUT='1';DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
        DOTNET_GENERATE_ASPNET_CERTIFICATE='false';DOTNET_CLI_UI_LANGUAGE='en-US';DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
        MSBUILDDISABLENODEREUSE='1';NUGET_CERT_REVOCATION_MODE='online'
    }
    $dirs=@{DOTNET_CLI_HOME='cli';USERPROFILE='home';HOME='home';APPDATA='appdata';LOCALAPPDATA='localappdata';TEMP='temp';TMP='temp';NUGET_PACKAGES='packages';NUGET_HTTP_CACHE_PATH='http';NUGET_PLUGINS_CACHE_PATH='plugins';NUGET_SCRATCH='scratch'}
    foreach($key in $dirs.Keys){$envs[$key]=FixedLocal (Join-Path $root $dirs[$key])}
    return $envs
}

function Invoke-D198BuildWorker([string]$root,[string]$dotnet,[byte[]]$manifestBytes,$admission,$audit,[System.Collections.IDictionary]$result) {
    if($D198WorkerSourceOnly){throw 'SOURCE_ONLY'}
    # Actual admission must be produced and held by the fixed native
    # coordinator. No supplied or owner-entered Booleans are accepted there.
    if($result.Count -ne 0 -or (Get-D194GitBlob $manifestBytes) -cne $D198ManifestBlob){throw 'D198_MANIFEST_BINDING'}
    $manifestText=[Text.UTF8Encoding]::new($false,$true).GetString($manifestBytes)
    Assert-D198BuildJson $manifestText
    $pins=ConvertFrom-Json -InputObject $manifestText
    if($pins.sdk -cne '10.0.404' -or $pins.runtime -cne '10.0.15' -or $pins.rid -cne 'win-x64' -or $pins.framework -cne 'net10.0' -or $pins.native.sha256 -cne $D198NativeSha -or $pins.packages.Count -ne 13 -or $pins.execution_enabled -or $pins.restore_enabled -or $pins.build_enabled -or $pins.host_enabled){throw 'D198_MANIFEST_SCOPE'}
    foreach($key in @('platform_admitted','medium_token_verified','medium_tls_key_access','source_staged','feed_staged','build_xml_semantics_reviewed','input_leases_held','operation_reserved')){
        if($admission[$key] -isnot [bool] -or -not $admission[$key]){throw 'D198_ADMISSION_HOLD'}
    }
    if($audit.gate -isnot [bool] -or -not $audit.gate -or $audit.advisories.Count -ne 0 -or $audit.requests -lt 3 -or $audit.requests -gt 18 -or $audit.pages.Count -ne $audit.requests -or $audit.body_bytes -le 0 -or $audit.body_bytes -gt 64MB -or $audit.packages.Count -ne 13){throw 'D198_AUDIT_HOLD'}
    foreach($p in $pins.packages){
        if(@($audit.packages|Where-Object {$_.id -ceq $p.id -and $_.version -ceq $p.version -and $_.advisory -ceq 'NO_MATCH_IN_RETRIEVED_FEED'}).Count -ne 1){throw 'D198_AUDIT_PINS'}
    }
    $source=FixedLocal (Join-Path $root 'source')
    $expected=@(Assert-D198FrozenSource $source $pins)
    Assert-D198Set @(Get-ChildItem -LiteralPath $source -Force|ForEach-Object {$_.Name}) @($expected|ForEach-Object {($_ -split '/')[0]}|Sort-Object -Unique) 'D198_SOURCE_ROOT_SET'
    $index=Get-D198ArchiveIndex (Join-Path $root 'feed') $pins
    New-D198BuildConfiguration $root
    $commands=Get-D198BuildCommands $root
    $environment=Get-D198CleanEnvironment $root $dotnet
    # The separately pinned fixed supervisor binds the actual executable,
    # environment, job, time/storage/exit/logs. Source-only here.
    $version=Invoke-D198FixedCommand 'sdk_version' $commands.version $environment 30
    if($version.Trim() -cne '10.0.404'){throw 'D198_SDK_VERSION'}
    [void](Invoke-D198FixedCommand 'locked_restore' $commands.restore $environment 180)
    $result.restore=Test-D198Restore $root $pins $index
    [void](Assert-D198FrozenSource $source $pins)
    [void](Invoke-D198FixedCommand 'compile' $commands.build $environment 120)
    $result.output=Test-D198BuildOutput $root
    $result.status='REVIEW_REQUIRED'
}

# No public invocation, no admitted flag, no arbitrary command callback.
# Final native coordinator must bind actual admission, read leases, exact
# configuration, clean environment and owned job, and run these fixed steps
# in order: frozen source/feed -> SDK -> restore -> restore review ->
# frozen source recheck -> compile -> output review. D195 before restore.

# Adapted exact D195 lexer, permitting decoded asset/Windows path keys;
# duplicate decoded keys remain rejected, including case aliases.
    function Assert-D198BuildJson([string]$json) {
        if (-not $json -or $json.Length -gt 32MB) { throw 'JSON_LENGTH' }
        $lexer=[regex]::new('\G(?:[ \t\r\n]+|"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null|[\[\]{}:,])',[Text.RegularExpressions.RegexOptions]::CultureInvariant,[TimeSpan]::FromSeconds(2))
        $stack=[Collections.Generic.Stack[object]]::new()
        $stack.Push(@{kind='root';state='value';keys=$null})
        $offset=0;$tokens=0
        while($offset -lt $json.Length) {
            if (($tokens % 256) -eq 0) {
                Need-Time
            }
            $m=$lexer.Match($json,$offset)
            if (-not $m.Success -or $m.Index -ne $offset -or $m.Length -le 0) { throw 'JSON_TOKEN' }
            $offset += $m.Length;$tokens++
            if ($tokens -gt 2000000) { throw 'JSON_TOKEN_CAP' }
            $t=$m.Value
            if ($t[0] -in @(' ',[char]9,[char]10,[char]13)) { continue }
            $frame=$stack.Peek()
            if ($frame.state -eq 'done') { throw 'JSON_TRAILING' }
            if ($frame.state -in @('key','keyOrEnd')) {
                if ($t -ceq '}' -and $frame.state -eq 'keyOrEnd') { [void]$stack.Pop();continue }
                if ($t[0] -ne '"' -or $t.Length -lt 2) { throw 'JSON_KEY' }
                $name=(ConvertFrom-Json -InputObject ('{"key":'+$t+'}')).key
                if ($name -isnot [string] -or $name.Length -gt 2048 -or -not $frame.keys.Add($name)) { throw 'JSON_DUPLICATE_OR_UNSUPPORTED_KEY' }
                $frame.state='colon';continue
            }
            if ($frame.state -eq 'colon') {
                if ($t -cne ':') { throw 'JSON_COLON' }
                $frame.state='value';continue
            }
            if ($frame.state -eq 'commaOrEnd') {
                if (($frame.kind -eq 'object' -and $t -ceq '}') -or ($frame.kind -eq 'array' -and $t -ceq ']')) { [void]$stack.Pop();continue }
                if ($t -cne ',') { throw 'JSON_COMMA_OR_END' }
                if ($frame.kind -eq 'object') { $frame.state='key' } else { $frame.state='value' }
                continue
            }
            if ($frame.state -eq 'valueOrEnd' -and $t -ceq ']') { [void]$stack.Pop();continue }
            if ($frame.state -notin @('value','valueOrEnd')) { throw 'JSON_STATE' }
            if ($frame.kind -eq 'root') { $frame.state='done' } else { $frame.state='commaOrEnd' }
            if ($t -ceq '{') {
                $stack.Push(@{kind='object';state='keyOrEnd';keys=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)})
            } elseif ($t -ceq '[') {
                $stack.Push(@{kind='array';state='valueOrEnd';keys=$null})
            } elseif ($t -in @('}',']',':',',')) { throw 'JSON_VALUE' }
            if ($stack.Count -gt 64) { throw 'JSON_DEPTH' }
        }
        if ($stack.Count -ne 1 -or $stack.Peek().state -ne 'done') { throw 'JSON_INCOMPLETE' }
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

Invoke-D198NativePreparation $markerBytes $markerBlob $manifestBytes $payloadBytes $components $supervision
}
    $utf8=[Text.UTF8Encoding]::new($false,$true)
    function Get-ExactGitBlob([byte[]]$bytes) {
        $sha=[Security.Cryptography.SHA1]::Create()
        try {
            $header=[Text.Encoding]::ASCII.GetBytes('blob '+$bytes.Length+[char]0)
            [void]$sha.TransformBlock($header,0,$header.Length,$header,0)
            [void]$sha.TransformFinalBlock($bytes,0,$bytes.Length)
            return [BitConverter]::ToString($sha.Hash).Replace('-','').ToLowerInvariant()
        }finally{$sha.Dispose()}
    }
    function Assert-PastedParse([string]$value) {
        $tokens=$null;$errors=$null
        [void][System.Management.Automation.Language.Parser]::ParseInput($value,[ref]$tokens,[ref]$errors)
        if(@($errors).Count -ne 0){throw 'D198_FINAL_PARSE_HOLD'}
    }
    try {
        $id=[Security.Principal.WindowsIdentity]::GetCurrent()
        try{$admin=([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}finally{$id.Dispose()}
        if(-not $admin -or -not [Environment]::Is64BitProcess -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or (Get-ExecutionPolicy) -cne 'RemoteSigned'){throw 'D198_WRAPPER_SHELL'}
        foreach($candidate in @($payload.Ast.Extent.Text,('{'+$payload.ToString()+'}'))){
            $canonical=$candidate.Replace(([string][char]13+[char]10),[string][char]10)
            if((Get-ExactGitBlob ($utf8.GetBytes($canonical))) -ceq 'e02ec10c965c65ae675c842fae822649392279f1'){$verifiedBody='e02ec10c965c65ae675c842fae822649392279f1';break}
        }
        if(-not $verifiedBody){throw 'D198_PASTED_SOURCE_IDENTITY'}
        Assert-PastedParse ('& '+$canonical)
        $raw=$WorkspacePackBytes
        if($raw.Length -le 0 -or $raw.Length -gt 512KB -or (Get-ExactGitBlob $raw) -cne '614429f70cdb8b82b5619d4f0d17521620816af9'){throw 'D198_PACK_IDENTITY'}
        $pack=ConvertFrom-Json -InputObject ($utf8.GetString($raw))
        if($pack.schema_version -ne 1 -or $pack.basis -cne '71b609b4b4b5e0796882078b12a18d082d935400' -or @($pack.sources.PSObject.Properties).Count -ne 8){throw 'D198_PACK_SCOPE'}
        $markerBytes=$utf8.GetBytes([string]$pack.marker)
        $markerBlob='738f2d14bbead7cc5d392c72bb78dfd573c3d62b'
        if((Get-ExactGitBlob $markerBytes) -cne $markerBlob){throw 'D198_WRAPPER_MARKER'}
        $pins=[ordered]@{
            archive='c10140b3a35420dffabce2d52c1d1e35deb3d2d7'
            audit='986f8eb2e15208baa82576d5c402c8311b40e693'
            platform='603ba3f514144f61a857c2bc72192f673702b77c'
            parent='e8e5413b81300ea30117d47517eb266ae52c1e83'
            worker='66d1f954fd3b6e4e363e39fced4d8c34143b567f'
            coordinator='e431ab3e3c6369a17265cef757090cdf551a9d07'
            manifest='a9668e1cdcd8e4b765cce6da930641b867853e9a'
            payload='9d8a8080e11069b33307b5d24b137ce0e08ea4c3'
        }
        $components=[ordered]@{};$manifestBytes=$null;$frozenBytes=$null
        foreach($key in $pins.Keys){
            $value=$pack.sources.PSObject.Properties[$key].Value
            if($value -isnot [string]){throw 'D198_PACK_SOURCE_TYPE'}
            $bytes=$utf8.GetBytes($value)
            if($bytes.Length -le 0 -or $bytes.Length -gt 131072 -or (Get-ExactGitBlob $bytes) -cne $pins[$key]){throw 'D198_PACK_COMPONENT'}
            if($key -ceq 'manifest'){$manifestBytes=$bytes}
            elseif($key -ceq 'payload'){$frozenBytes=$bytes}
            else {Assert-PastedParse $value;$components[$key]=$bytes}
        }
        $packVerified=$true
        $entered=$true
        # Literal, reviewed body only. Data pack is not evaluated as code.
        $output=@(& $payload $markerBytes $markerBlob $manifestBytes $frozenBytes $components $supervision)
        $terminal=@($output|Where-Object {$_ -is [string] -and $_.StartsWith('LAP_P019_BUILD ')})
        if($terminal.Count -ne 1){throw 'D198_TERMINAL_COVERAGE'}
        $receipt=ConvertFrom-Json -InputObject ($terminal[0].Substring('LAP_P019_BUILD '.Length))
        if($receipt.operation_id -cne 'LAP-P019-BUILD-01'){throw 'D198_TERMINAL_IDENTITY'}
        $receipt|Add-Member -NotePropertyName source_body_blob -NotePropertyValue $verifiedBody
        $receipt|Add-Member -NotePropertyName write_ahead_blob -NotePropertyValue $markerBlob
        $receipt|Add-Member -NotePropertyName source_pack_blob -NotePropertyValue '614429f70cdb8b82b5619d4f0d17521620816af9'
        $receipt|Add-Member -NotePropertyName wrapper_pack_verified -NotePropertyValue $true
        Write-Output ('LAP_P019_BUILD '+($receipt|ConvertTo-Json -Depth 20 -Compress))
    }catch{
        $msg=$_.Exception.Message
        if($msg -cnotmatch '^[A-Z_0-9]{3,100}$'){$msg='D198_WRAPPER_EXCEPTION'}
        $receipt=[ordered]@{operation_id='LAP-P019-BUILD-01';terminal_status='HELD';reason=$msg;phase='WRAPPER';source_body_blob=$verifiedBody;pack_verified=$packVerified;body_entered=$entered;receipt_written=$false;child_exit_unknown=$entered;recovery='DO_NOT_REPEAT_RECONCILE_ACTUAL_OUTCOME'}
        Write-Output ('LAP_P019_BUILD '+($receipt|ConvertTo-Json -Compress))
    }
}
