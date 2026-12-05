# D-194 source-only component; not a runnable owner handoff.
# Reuses reviewed D-191 helpers and exact D-194 manifest; standalone entry remains inert.
throw 'SOURCE_ONLY: D194 archive input guard not activated'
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
        $out=New-D202PrivateFile $target ([IO.FileShare]::None)
        try {
            $buf=[byte[]]::new(65536)
            while (($n=$archiveStream.Read($buf,0,$buf.Length)) -gt 0) {
                Need-Time
                if ($row.bytes+$n -gt $p.bytes) { throw 'STAGE_SOURCE_EXTRA' }
                $out.Write($buf,0,$n);$row.bytes+=$n
            }
            $out.Flush($true)
        } finally { $out.Dispose() }
        Assert-D202PrivateFile $target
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
