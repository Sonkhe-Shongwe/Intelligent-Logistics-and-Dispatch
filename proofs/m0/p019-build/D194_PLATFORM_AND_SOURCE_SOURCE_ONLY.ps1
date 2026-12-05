# D-194: inert exact source transfer and platform metadata component.
throw 'SOURCE_ONLY: D194 platform/source component not activated'
# Caller supplies FixedLocal, Check-Acl, Need-Time, Hash-File, Scratch-Check.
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
