# D233: conditional safety refresh only. No certificate modification, compilation or app launch.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$PreparationHead)
& {
    $ErrorActionPreference='Stop'
    Set-StrictMode -Version Latest
    $r=[ordered]@{id='LAP-D233-PHYSICAL-PREP-01';authority='D-233';preparation_head=$PreparationHead;result='HELD';stage='ADMISSION';compile_id='LAP-D228-LOCAL-COMPILE-01';source_sha='7062c71509cbaaa9a88af301df475b2251d2cc01';source_tree='cbe0b718a46b70002a766a85b078c14a67884cde';compile_activation='c734b33bb3964cbcb08de4bb823def3425ba458b';compile_receipt_sha256=$null;compile_completed_utc=$null;compile_fresh=$false;output_count=0;output_verified=$false;private_publish=$false;explorer_same_user_session=$false;matching_processes=$null;uninspectable_candidates=$null;safety_utc=$null;safety_receipt_sha256=$null;descriptor_sha256=$null;shortcut_sha256=$null;port=53129;refresh='NOT_RUN';host_started=$false;physical='NOT_RUN';additional_expenditure_zar=0}
    function Need([bool]$ok,[string]$code){if(-not $ok){throw $code}}
    function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
    function CertHash($cert){
        $sha=[Security.Cryptography.SHA256]::Create()
        try{return [BitConverter]::ToString($sha.ComputeHash($cert.RawData)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
    }
    function Safe([string]$path){
        $p=[IO.Path]::GetFullPath($path)
        Need ($p -match '^[A-Za-z]:\\' -and [IO.DriveInfo]::new([IO.Path]::GetPathRoot($p)).DriveType -eq 'Fixed') 'FIXED_PATH'
        while($p){Need (-not ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE';$parent=[IO.Path]::GetDirectoryName($p);if($parent -eq $p){break};$p=$parent}
    }
    function Private([string]$path,[bool]$root=$false){
        Safe $path
        $acl=Get-Acl -LiteralPath $path
        $owner=$acl.GetOwner([Security.Principal.SecurityIdentifier]).Value
        $allowed=@($sid,'S-1-5-18');if(-not $root){$allowed+='S-1-5-32-544'}
        Need ($owner -in $allowed -and (-not $root -or $owner -eq $sid)) 'PRIVATE_OWNER'
        $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
        Need ($rules.Count -gt 0 -and @($rules|Where-Object {$_.AccessControlType -ne 'Allow' -or $_.IdentityReference.Value -notin $allowed}).Count -eq 0) 'PRIVATE_ACL'
        if($root){
            Need ($acl.AreAccessRulesProtected -and @($rules|Where-Object {$_.IdentityReference.Value -eq $sid -and ($_.FileSystemRights -band [Security.AccessControl.FileSystemRights]::FullControl) -eq [Security.AccessControl.FileSystemRights]::FullControl}).Count -gt 0) 'PRIVATE_ROOT'
        }
    }
    function Inventory([string]$dir){
        Private $dir
        foreach($item in Get-ChildItem -LiteralPath $dir -Force){
            Private $item.FullName
            if($item.PSIsContainer){Inventory $item.FullName}else{$item.FullName}
        }
    }
    function NewPrivateDir([string]$path){
        Need (-not (Test-Path -LiteralPath $path)) 'ROOT_EXISTS'
        $acl=[Security.AccessControl.DirectorySecurity]::new()
        $acl.SetOwner([Security.Principal.SecurityIdentifier]::new($sid))
        $acl.SetAccessRuleProtection($true,$false)
        foreach($who in @($sid,'S-1-5-18')){
            $rule=[Security.AccessControl.FileSystemAccessRule]::new([Security.Principal.SecurityIdentifier]::new($who),[Security.AccessControl.FileSystemRights]::FullControl,([Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [Security.AccessControl.InheritanceFlags]::ObjectInherit),[Security.AccessControl.PropagationFlags]::None,[Security.AccessControl.AccessControlType]::Allow)
            $acl.AddAccessRule($rule)
        }
        $null=[IO.Directory]::CreateDirectory($path,$acl)
        Private $path $true
    }
    function SaveNew([string]$path,[byte[]]$bytes){
        $stream=[IO.FileStream]::new($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try{$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}
        Private $path
    }
    function JsonBytes($obj){return ,([Text.UTF8Encoding]::new($false).GetBytes(($obj|ConvertTo-Json -Depth 8 -Compress)))}
    function ReadLength([byte[]]$bytes,[ref]$i){
        Need ($i.Value -lt $bytes.Length) 'TLS_SAN_ENCODING'
        $n=[int]$bytes[$i.Value];$i.Value++
        if($n -lt 128){return $n}
        $count=$n -band 127;Need ($count -ge 1 -and $count -le 3 -and $i.Value+$count -le $bytes.Length) 'TLS_SAN_ENCODING'
        $n=0;for($j=0;$j -lt $count;$j++){$n=($n*256)+[int]$bytes[$i.Value];$i.Value++}
        return $n
    }
    function HasLocalhost($cert){
        $sans=@($cert.Extensions|Where-Object {$_.Oid.Value -eq '2.5.29.17'})
        if($sans.Count -ne 1){return $false}
        [byte[]]$b=$sans[0].RawData;$i=0
        if($b.Length -lt 2 -or $b[$i] -ne 48){return $false};$i++
        $n=ReadLength $b ([ref]$i);if($i+$n -ne $b.Length){return $false}
        $found=$false
        while($i -lt $b.Length){
            $tag=$b[$i];$i++;$len=ReadLength $b ([ref]$i)
            if($len -lt 0 -or $i+$len -gt $b.Length){return $false}
            if($tag -eq 130 -and [Text.Encoding]::ASCII.GetString($b,$i,$len) -ieq 'localhost'){$found=$true}
            $i+=$len
        }
        return $found
    }
    $expected=[ordered]@{
        'e_sqlite3.dll'='922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f'
        'fixture.json'='805ab7ee1e924a60dd3398c6bb7132fe92ecee7fce1f9d66a3f122a5ed38ac19'
        'Microsoft.AspNetCore.Identity.EntityFrameworkCore.dll'='72730830b673282e5aa4ef6270b13d7a46e73a752eac4aaaf4d0192acd12dda3'
        'Microsoft.Data.Sqlite.dll'='6db4849bbdfd10a8f675cbd30f188903b9e1c193894c9d30f84bdbc41442e202'
        'Microsoft.EntityFrameworkCore.Abstractions.dll'='f31bb4b2260ca542538c75c6998cf05445de0187f0df19a900c792ed7d7bfdff'
        'Microsoft.EntityFrameworkCore.dll'='43d486891d48045957bcd538bc6ed9519510ba3ada75df8ad618c003ac2f15b3'
        'Microsoft.EntityFrameworkCore.Relational.dll'='fcec4758f845b3cf38c5187694d8741d65417da0631a5aa0bc3888151694f869'
        'Microsoft.EntityFrameworkCore.Sqlite.dll'='10c5de64ec8e52abc0e5cd0057e5aeccfdb2aa4d29cdb7a15ed52eb2e3d200c8'
        'Microsoft.Extensions.DependencyModel.dll'='96253269a7f0114c62f5901f9a0909cb1978018ee387ec99370372c58b5cadc6'
        'RecoveryProof.deps.json'='403453c3637f6adea534bee2b2a0905b6ae6d784d4e27886f51374011d2ca282'
        'RecoveryProof.dll'='fc025187430c45f64b80b7969e58b9c4126ee6e6abe738e32323f7eac074c923'
        'RecoveryProof.exe'='f1f865d1c7786bcd28221da0beb13bfa0c840aac7410b5c80e1f326d29880d8e'
        'RecoveryProof.pdb'='2d41dfd7193d8d426adce5731c3c6d2ba617934da0d761730db09bf15d31c8e1'
        'RecoveryProof.runtimeconfig.json'='8cfba0672dbfced94e75ab40bc1bcf26868dfce981aa96fc1739bdb81478e2ca'
        'SQLitePCLRaw.batteries_v2.dll'='1ee3c6ff4d39171690d6ff6f84b4d876ed038ca28e39bb6e74995f52d2aacf8b'
        'SQLitePCLRaw.core.dll'='b72c9dfe1479a568d6b84e249eaf949e76c757888f8056fb6ddb9c0480e0dd25'
        'SQLitePCLRaw.provider.e_sqlite3.dll'='1d4cb69b3aaf6a9cf40dfe179cc16dd678f12bc024b212d4297654e0a29e220d'
        'web/index.html'='5e6a904f2d4403c539edda4baaafd34cc22b5cb10b5d2a4e14ce85b796ba44a1'
        'web/ui.css'='8cea8624a5d670d974c734471261d82c34b8ee90f2c8748d6169f45154cab823'
        'web/ui.js'='35f341912c3f67324fa11e9e2f50fbcfea7f8242a0a84f8bd1da9e4ac8f44bf6'
    }
    try{
        $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
        try{$sid=$identity.User.Value;Need (([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'ADMIN_REQUIRED'}finally{$identity.Dispose()}
        $session=[Diagnostics.Process]::GetCurrentProcess().SessionId
        Need ([Environment]::Is64BitProcess -and $session -gt 0 -and $PSVersionTable.PSEdition -eq 'Desktop') 'WINDOWS_POWERSHELL_X64_DESKTOP'
        $local=[Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
        $stage=Join-Path $local 'LaPioche_D228_LocalCompile_01'
        $publish=Join-Path $stage 'publish'
        $receipt=Join-Path $stage 'compile-receipt.json'
        $root=Join-Path $local 'LAP-P019-LOCAL-PHYSICAL-01'
        Safe $local
        Private $root $true
        $r.stage='COMPILE_RECEIPT';Private $receipt
        $bytes=[IO.File]::ReadAllBytes($receipt)
        Need ($bytes.Length -gt 0 -and $bytes.Length -le 65536) 'RECEIPT_LENGTH'
        $c=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json
        Need ($c.id -ceq $r.compile_id -and $c.source_head -ceq $r.compile_activation -and $c.source_sha -ceq $r.source_sha -and $c.source_tree -ceq $r.source_tree) 'COMPILE_BINDING'
        Need ($c.result -ceq 'REVIEW_REQUIRED' -and $c.stage -ceq 'COMPLETE' -and $c.admin -eq $true -and $c.archive_count -eq 13 -and $c.archive_bytes -eq 31104361 -and $c.build_document_count -eq 9 -and $c.native_hash_match -eq $true -and $c.fresh_audit -ceq 'PASS' -and $c.locked_restore -ceq 'PASS' -and $c.compile -ceq 'PASS' -and $c.last_exit -eq 0 -and $c.host_started -eq $false -and $c.physical -ceq 'NOT_RUN' -and $c.historical_exit -ceq 'UNKNOWN_PRESERVED' -and $c.additional_expenditure_zar -eq 0 -and $c.elapsed_ms -ge 0 -and $c.elapsed_ms -le 900000 -and $c.staging_peak_bytes -ge 0 -and $c.staging_peak_bytes -le 536870912) 'COMPILE_SEMANTICS'
        $compiled=[DateTimeOffset]::Parse($c.completed_utc,[Globalization.CultureInfo]::InvariantCulture)
        $age=[DateTimeOffset]::UtcNow-$compiled
        Need ($age -ge [TimeSpan]::Zero -and $age -le [TimeSpan]::FromHours(24)) 'COMPILE_EXPIRED'
        $r.compile_fresh=$true;$r.compile_completed_utc=$compiled.ToString('o');$r.compile_receipt_sha256=Hash $receipt
        $r.stage='OUTPUTS';$all=@(Inventory $publish)
        Need ($all.Count -eq $expected.Count -and @($c.outputs.PSObject.Properties).Count -eq $expected.Count) 'OUTPUT_COUNT'
        $actual=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach($path in $all){
            $name=$path.Substring($publish.Length+1).Replace('\','/')
            $p=$c.outputs.PSObject.Properties[$name]
            Need ($actual.Add($name) -and $expected.Contains($name) -and $null -ne $p -and $p.Value -ceq $expected[$name]) 'OUTPUT_BINDING'
            Need ((Hash $path) -ceq $expected[$name]) 'OUTPUT_HASH'
            $r.output_count++
        }
        Need ($actual.SetEquals([string[]]@($expected.Keys))) 'OUTPUT_SET'
        $r.private_publish=$true;$r.output_verified=$true
        $r.stage='DESKTOP_NETWORK'
        $explorers=@(Get-CimInstance -ClassName Win32_Process -Filter "Name='explorer.exe' AND SessionId=$session" -OperationTimeoutSec 10)
        foreach($ex in $explorers){$o=Invoke-CimMethod -InputObject $ex -MethodName GetOwnerSid -OperationTimeoutSec 10;if($o.ReturnValue -eq 0 -and $o.Sid -eq $sid){$r.explorer_same_user_session=$true}}
        Need $r.explorer_same_user_session 'EXPLORER_SESSION'
        $active=@([Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()|Where-Object {$_.OperationalStatus -eq 'Up' -and $_.NetworkInterfaceType -ne 'Loopback'})
        $gateway=@($active|ForEach-Object {$_.GetIPProperties().GatewayAddresses}|Where-Object {$_.Address -ne [Net.IPAddress]::Any -and $_.Address -ne [Net.IPAddress]::IPv6Any -and -not [Net.IPAddress]::IsLoopback($_.Address)})
        Need ([Net.NetworkInformation.NetworkInterface]::GetIsNetworkAvailable() -and $gateway.Count -gt 0) 'CONNECTED_AMBIGUOUS'

        $r.stage='EXISTING_BINDING'
        $descriptorPath=Join-Path $root 'activation.json'
        $safetyPath=Join-Path $root 'current-safety.json'
        $shortcutPath=Join-Path $root 'LaPioche-Recovery.lnk'
        $copy=Join-Path $root 'compile-receipt.json'
        foreach($p in @($descriptorPath,$safetyPath,$shortcutPath,$copy)){Private $p}
        Need ((Hash $descriptorPath) -ceq 'fe2dee0750a53718fd55d2c50bfd6bbe9aab4ac67d348d52e98fe3b394dfcded' -and (Hash $safetyPath) -ceq '0f3ebe409dee9785571873c917471de5425d09ff7b06b200880e2acec750bd0f' -and (Hash $shortcutPath) -ceq '0f6605c1861512e23df5ecb05ef18b939f8d94fd217eaa9fe316c53f09435987' -and (Hash $copy) -ceq '7ea26160945cbab78bbaecb5d06d31d1e0d571ed913fc99ac452d6b7059aab1f' -and $r.compile_receipt_sha256 -ceq '7ea26160945cbab78bbaecb5d06d31d1e0d571ed913fc99ac452d6b7059aab1f') 'D232_BINDING'
        foreach($lane in @('original','restored')){
            $p=Join-Path $root $lane;Private $p $true
            Need (@(Get-ChildItem -LiteralPath $p -Force).Count -eq 0) 'LANE_NOT_FRESH'
        }
        foreach($name in @('physical-started.json','physical-result.json','D233-refresh')){
            Need (-not (Test-Path -LiteralPath (Join-Path $root $name))) 'D233_ALREADY_ATTEMPTED'
        }
        $d=Get-Content -LiteralPath $descriptorPath -Raw|ConvertFrom-Json
        Need ($d.Operation -ceq 'LAP-P019-LOCAL-PHYSICAL-01' -and $d.SourceSha -ceq $r.source_sha -and $d.ActivationSha -ceq '1bc550254f015e48f302d6c9072b593e7745ecfe' -and $d.Sid -ceq $sid -and $d.Session -eq $session -and $d.CertificateHash -ceq 'c962002be905c8d06b0a58ed740b70f2bc3a17fc5e1518a504361af9b20cfc49' -and $d.Port -eq 53129 -and $d.CompileOperation -ceq $r.compile_id -and $d.CompileActivationSha -ceq $r.compile_activation -and $d.CompileReceiptHash -ceq $r.compile_receipt_sha256 -and $d.CurrentSafetyReceiptHash -ceq '0f3ebe409dee9785571873c917471de5425d09ff7b06b200880e2acec750bd0f') 'DESCRIPTOR_BINDING'
        Need (@($d.Outputs.PSObject.Properties).Count -eq $expected.Count) 'DESCRIPTOR_OUTPUT_COUNT'
        foreach($n in $expected.Keys){Need ($d.Outputs.PSObject.Properties[$n].Value -ceq $expected[$n]) 'DESCRIPTOR_OUTPUT_BINDING'}
        $priorSafety=Get-Content -LiteralPath $safetyPath -Raw|ConvertFrom-Json
        $observed=[DateTimeOffset]::Parse($priorSafety.observed_utc)
        Need ($observed -eq [DateTimeOffset]::Parse('2026-12-06T10:46:52.1280853+00:00')) 'SAFETY_IDENTITY'
        $r.safety_utc=$observed.ToString('o')
        $r.safety_receipt_sha256=Hash $safetyPath
        $r.descriptor_sha256=Hash $descriptorPath
        $r.shortcut_sha256=Hash $shortcutPath
        $shell=New-Object -ComObject WScript.Shell
        try{
            $check=$shell.CreateShortcut($shortcutPath)
            Need ($check.TargetPath -ieq (Join-Path $publish 'RecoveryProof.exe') -and $check.WorkingDirectory -ieq $publish -and $check.Arguments -ceq ('--local-proof LAP-P019-LOCAL-PHYSICAL-01 '+$r.descriptor_sha256)) 'SHORTCUT_BINDING'
            [byte[]]$lnk=[IO.File]::ReadAllBytes($shortcutPath)
            Need ($lnk.Length -ge 76 -and [BitConverter]::ToUInt32($lnk,0) -eq 76 -and ([BitConverter]::ToUInt32($lnk,20) -band 8192) -eq 0) 'SHORTCUT_ELEVATION'
        }finally{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($shell)}
        $r.stage='FRESHNESS'
        $age=[DateTimeOffset]::UtcNow-$observed
        Need ($age -ge [TimeSpan]::Zero) 'SAFETY_CLOCK'
        if($age -le [TimeSpan]::FromMinutes(10)){
            $r.refresh='NOT_NEEDED'
        }else{
        $r.stage='SAFETY'
        $historical=Join-Path $local 'LaPioche_P019_Validate_D202_01'
        $rows=@(Get-CimInstance -ClassName Win32_Process -Property Name,ProcessId,SessionId,CommandLine -OperationTimeoutSec 10)
        $matched=0;$unknown=0
        foreach($p in $rows){
            if([int]$p.ProcessId -eq $PID){continue}
            if($p.Name -in @('powershell.exe','pwsh.exe','python.exe','pythonw.exe','dotnet.exe','RecoveryProof.exe')){
                if([string]::IsNullOrWhiteSpace($p.CommandLine)){$unknown++;continue}
                if($p.Name -ieq 'RecoveryProof.exe' -or $p.CommandLine.IndexOf($historical,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or $p.CommandLine -match 'LAP-P019-VALIDATE-01|LaPioche_P019_Validate_D202_01|LAP-P019-LOCAL-PHYSICAL-01'){$matched++}
            }
        }
        $r.matching_processes=$matched;$r.uninspectable_candidates=$unknown;$r.safety_utc=[DateTimeOffset]::UtcNow.ToString('o')
        Need ($matched -eq 0 -and $unknown -eq 0) 'CURRENT_SAFETY'

            $ports=@([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()|ForEach-Object {$_.Port})
            Need (53129 -notin $ports) 'PORT_IN_USE'
            $age=[DateTimeOffset]::UtcNow-$compiled
            Need ($age -ge [TimeSpan]::Zero -and $age -le [TimeSpan]::FromHours(24)) 'COMPILE_EXPIRED'
            $r.stage='REFRESH'
            $archive=Join-Path $root 'D233-refresh'
            NewPrivateDir $archive
            $r.refresh='IN_PROGRESS'
            $safeReceipt=[ordered]@{historical_exit='UNKNOWN_PRESERVED';matching_processes=$matched;uninspectable_candidates=$unknown;result='REVIEW_REQUIRED';observed_utc=$r.safety_utc;scope='COMMAND_LINE_SNAPSHOT_ONLY';additional_expenditure_zar=0}
            $newSafety=Join-Path $archive 'new-safety.json'
            SaveNew $newSafety (JsonBytes $safeReceipt)
            $newSafetyHash=Hash $newSafety
            $d.CurrentSafetyReceiptHash=$newSafetyHash
            $newDescriptor=Join-Path $archive 'new-activation.json'
            SaveNew $newDescriptor (JsonBytes $d)
            $newDescriptorHash=Hash $newDescriptor
            $newShortcut=Join-Path $archive 'new-shortcut.lnk'
            $shell=New-Object -ComObject WScript.Shell
            try{
                $shortcut=$shell.CreateShortcut($newShortcut)
                $shortcut.TargetPath=Join-Path $publish 'RecoveryProof.exe'
                $shortcut.Arguments='--local-proof LAP-P019-LOCAL-PHYSICAL-01 '+$newDescriptorHash
                $shortcut.WorkingDirectory=$publish
                $shortcut.Description='Local recovery proof - do not open until reviewed'
                $shortcut.Save()
                $check=$shell.CreateShortcut($newShortcut)
                Need ($check.TargetPath -ieq (Join-Path $publish 'RecoveryProof.exe') -and $check.WorkingDirectory -ieq $publish -and $check.Arguments -ceq $shortcut.Arguments) 'NEW_SHORTCUT_BINDING'
                [byte[]]$lnk=[IO.File]::ReadAllBytes($newShortcut)
                Need ($lnk.Length -ge 76 -and [BitConverter]::ToUInt32($lnk,0) -eq 76 -and ([BitConverter]::ToUInt32($lnk,20) -band 8192) -eq 0) 'NEW_SHORTCUT_ELEVATION'
                Private $newShortcut
            }finally{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($shell)}
            $newShortcutHash=Hash $newShortcut
            Need ((Hash $descriptorPath) -ceq $r.descriptor_sha256 -and (Hash $safetyPath) -ceq $r.safety_receipt_sha256 -and (Hash $shortcutPath) -ceq $r.shortcut_sha256) 'EXISTING_CHANGED'
            foreach($n in @('physical-started.json','physical-result.json')){Need (-not (Test-Path -LiteralPath (Join-Path $root $n))) 'PHYSICAL_ALREADY_RESERVED'}
            [IO.File]::Replace($newSafety,$safetyPath,(Join-Path $archive 'prior-safety.json'))
            [IO.File]::Replace($newDescriptor,$descriptorPath,(Join-Path $archive 'prior-activation.json'))
            [IO.File]::Replace($newShortcut,$shortcutPath,(Join-Path $archive 'prior-shortcut.lnk'))
            foreach($p in @($descriptorPath,$safetyPath,$shortcutPath)){Private $p}
            Need ((Hash $safetyPath) -ceq $newSafetyHash -and (Hash $descriptorPath) -ceq $newDescriptorHash -and (Hash $shortcutPath) -ceq $newShortcutHash) 'REFRESH_HASH'
            Need ((Hash (Join-Path $archive 'prior-safety.json')) -ceq $r.safety_receipt_sha256 -and (Hash (Join-Path $archive 'prior-activation.json')) -ceq $r.descriptor_sha256 -and (Hash (Join-Path $archive 'prior-shortcut.lnk')) -ceq $r.shortcut_sha256) 'PRIOR_PRESERVATION'
            $r.safety_receipt_sha256=$newSafetyHash;$r.descriptor_sha256=$newDescriptorHash;$r.shortcut_sha256=$newShortcutHash
            $r.refresh='COMPLETE'
        }
        $r.safety_expires_utc=([DateTimeOffset]::Parse($r.safety_utc).AddMinutes(10)).ToString('o')
        $r.stage='COMPLETE';$r.result='REVIEW_REQUIRED'
    }catch{
        $code=$_.Exception.Message
        $r.failure=if($code -cmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code}else{'D233_PREPARATION_HELD'}
        $r.failure_type=$_.Exception.GetType().Name
    }
    $r.completed_utc=[DateTimeOffset]::UtcNow.ToString('o')
    $line='LAP_D233_PREP '+($r|ConvertTo-Json -Depth 8 -Compress)
    Write-Output $line
    try{Set-Clipboard -Value $line}catch{}
}
