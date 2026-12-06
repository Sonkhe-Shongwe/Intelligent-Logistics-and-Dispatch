# D230 read-only diagnostics. No application launch or configuration changes.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$DiagnosticHead)
& {
    $ErrorActionPreference='Stop'
    Set-StrictMode -Version Latest
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    try{$sid=$identity.User.Value;$admin=([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}finally{$identity.Dispose()}
    if(-not $admin){throw 'ADMIN_REQUIRED'}
    $session=[Diagnostics.Process]::GetCurrentProcess().SessionId
    $local=[Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
    $stage=Join-Path $local 'LaPioche_D228_LocalCompile_01'
    $publish=Join-Path $stage 'publish'
    $receipt=Join-Path $stage 'compile-receipt.json'
    $root=Join-Path $local 'LAP-P019-LOCAL-PHYSICAL-01'
    $exe=Join-Path $publish 'RecoveryProof.exe'
    $results=[ordered]@{}
    function Need([bool]$ok,[string]$code){if(-not $ok){throw $code}}
    function Hash([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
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

    function Section([string]$name,[scriptblock]$body){
        try{$results[$name]=& $body}
        catch{$msg=$_.Exception.Message;$results[$name]=[ordered]@{status='ERROR';code=if($msg -cmatch '^[A-Z][A-Z0-9_]{2,80}$'){$msg}else{$_.Exception.GetType().Name};hresult=$_.Exception.HResult}}
    }
    function BytesHash([byte[]]$data){
        $sha=[Security.Cryptography.SHA256]::Create()
        try{[BitConverter]::ToString($sha.ComputeHash($data)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
    }
    function ChainInfo($cert,[string]$mode){
        $chain=[Security.Cryptography.X509Certificates.X509Chain]::new()
        try{
            $chain.ChainPolicy.RevocationMode=$mode
            $chain.ChainPolicy.RevocationFlag='ExcludeRoot'
            $chain.ChainPolicy.VerificationFlags='NoFlag'
            $chain.ChainPolicy.UrlRetrievalTimeout=[TimeSpan]::FromSeconds(10)
            $controlled=$null -ne $chain.ChainPolicy.PSObject.Properties['DisableCertificateDownloads']
            if($controlled){$chain.ChainPolicy.DisableCertificateDownloads=$true}
            $null=$chain.ChainPolicy.ApplicationPolicy.Add([Security.Cryptography.Oid]::new('1.3.6.1.5.5.7.3.1'))
            $ok=$chain.Build($cert)
            [ordered]@{pass=$ok;flags=@($chain.ChainStatus|ForEach-Object {$_.Status.ToString()});elements=@($chain.ChainElements|ForEach-Object {@($_.ChainElementStatus|ForEach-Object {$_.Status.ToString()}) -join ','});downloads_controlled=$controlled}
        }finally{$chain.Dispose()}
    }
    function KeyInfo($cert){
        if(-not $cert.HasPrivateKey){return 'NO_KEY'}
        $challenge=[byte[]]::new(32);$rng=[Security.Cryptography.RandomNumberGenerator]::Create()
        try{$rng.GetBytes($challenge)}finally{$rng.Dispose()}
        $key=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
        if($null -ne $key){
            $pub=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPublicKey($cert)
            try{$sig=$key.SignData($challenge,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1);return $(if($pub.VerifyData($challenge,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)){'PASS_RSA'}else{'FAIL_RSA'})}
            finally{$key.Dispose();if($null -ne $pub){$pub.Dispose()}}
        }
        $key=[Security.Cryptography.X509Certificates.ECDsaCertificateExtensions]::GetECDsaPrivateKey($cert)
        if($null -eq $key){return 'UNSUPPORTED_KEY'}
        $pub=[Security.Cryptography.X509Certificates.ECDsaCertificateExtensions]::GetECDsaPublicKey($cert)
        try{$sig=$key.SignData($challenge,[Security.Cryptography.HashAlgorithmName]::SHA256);return $(if($pub.VerifyData($challenge,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256)){'PASS_ECDSA'}else{'FAIL_ECDSA'})}
        finally{$key.Dispose();if($null -ne $pub){$pub.Dispose()}}
    }
    Section 'environment' {
        [ordered]@{admin=$admin;windows_x64=[Environment]::Is64BitOperatingSystem;process_x64=[Environment]::Is64BitProcess;powershell=$PSVersionTable.PSVersion.ToString();desktop_edition=$PSVersionTable.PSEdition -eq 'Desktop';interactive_session=$session -gt 0}
    }
    Section 'tls' {
        $items=@()
        $userRoots=@(Get-ChildItem Cert:\CurrentUser\Root|ForEach-Object {$_.Thumbprint})
        $machineRoots=@(Get-ChildItem Cert:\LocalMachine\Root|ForEach-Object {$_.Thumbprint})
        $sanErrors=0
        foreach($cert in Get-ChildItem Cert:\CurrentUser\My){
            try{if(-not (HasLocalhost $cert)){continue}}catch{$sanErrors++;continue}
            $eku=@($cert.Extensions|Where-Object {$_.Oid.Value -eq '2.5.29.37'})
            $server=$eku.Count -eq 1 -and @($eku[0].EnhancedKeyUsages|Where-Object {$_.Value -eq '1.3.6.1.5.5.7.3.1'}).Count -gt 0
            $valid=$cert.NotBefore -le (Get-Date) -and $cert.NotAfter -gt (Get-Date)
            $item=[ordered]@{sha256=BytesHash $cert.RawData;valid=$valid;has_key=$cert.HasPrivateKey;server_eku=$server;dev_cert_marker=@($cert.Extensions|Where-Object {$_.Oid.Value -eq '1.3.6.1.4.1.311.84.1.1'}).Count -gt 0;self_issued=$cert.Subject -ceq $cert.Issuer;user_root=$cert.Thumbprint -in $userRoots;machine_root=$cert.Thumbprint -in $machineRoots;online=$null;no_revocation_comparison=$null;key_test=$null}
            try{$item.online=ChainInfo $cert 'Online'}catch{$item.online=[ordered]@{error=$_.Exception.GetType().Name;hresult=$_.Exception.HResult}}
            try{$item.no_revocation_comparison=ChainInfo $cert 'NoCheck'}catch{$item.no_revocation_comparison=[ordered]@{error=$_.Exception.GetType().Name;hresult=$_.Exception.HResult}}
            try{$item.key_test=KeyInfo $cert}catch{$item.key_test=$_.Exception.GetType().Name}
            $items+=@($item)
        }
        [ordered]@{localhost_count=$items.Count;san_parse_errors=$sanErrors;certificates=$items;comparison_only_not_trust_override=$true}
    }
    Section 'dotnet' {
        $dotnet=Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
        Safe $dotnet
        $signature=Get-AuthenticodeSignature -LiteralPath $dotnet
        Need ($signature.Status -eq 'Valid' -and $null -ne $signature.SignerCertificate -and $signature.SignerCertificate.Subject -match 'Microsoft Corporation') 'DOTNET_SIGNATURE'
        # Refuse runtime injection settings rather than loading arbitrary startup code.
        foreach($name in @('DOTNET_STARTUP_HOOKS','DOTNET_ADDITIONAL_DEPS','DOTNET_SHARED_STORE','CORECLR_ENABLE_PROFILING','CORECLR_PROFILER','CORECLR_PROFILER_PATH','COR_ENABLE_PROFILING','COR_PROFILER')){Need (-not [Environment]::GetEnvironmentVariable($name)) 'DOTNET_RUNTIME_OVERRIDE'}
        $ErrorActionPreference='Continue'
        $rt=@(& $dotnet --list-runtimes 2>&1);$exit=$LASTEXITCODE
        $core=@($rt|Where-Object {$_ -match '^Microsoft\.NETCore\.App 10\.0\.\d+ ' }|ForEach-Object {($_ -split ' ')[1]})
        $asp=@($rt|Where-Object {$_ -match '^Microsoft\.AspNetCore\.App 10\.0\.\d+ ' }|ForEach-Object {($_ -split ' ')[1]})
        $check=@(& $dotnet dev-certs https --check --trust 2>&1);$certExit=$LASTEXITCODE
        [ordered]@{runtime_query_exit=$exit;core10=$core;aspnet10=$asp;exact_core=$core -contains '10.0.15';exact_aspnet=$asp -contains '10.0.15';higher_core_patch=@($core|Where-Object {[version]$_ -gt [version]'10.0.15'}).Count -gt 0;dev_cert_check_exit=$certExit}
    }
    Section 'compile_receipt' {
        Private $receipt
        Need ((Get-Item -LiteralPath $receipt).Length -le 65536) 'RECEIPT_LENGTH'
        $c=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json
        $completed=[DateTimeOffset]::Parse($c.completed_utc,[Globalization.CultureInfo]::InvariantCulture)
        $age=[DateTimeOffset]::UtcNow-$completed
        [ordered]@{hash_matches_previous=(Hash $receipt) -ceq '7ea26160945cbab78bbaecb5d06d31d1e0d571ed913fc99ac452d6b7059aab1f';source_matches=$c.id -ceq 'LAP-D228-LOCAL-COMPILE-01' -and $c.source_head -ceq 'c734b33bb3964cbcb08de4bb823def3425ba458b' -and $c.source_sha -ceq '7062c71509cbaaa9a88af301df475b2251d2cc01' -and $c.source_tree -ceq 'cbe0b718a46b70002a766a85b078c14a67884cde';compile_pass=$c.compile -ceq 'PASS' -and $c.fresh_audit -ceq 'PASS' -and $c.locked_restore -ceq 'PASS' -and $c.stage -ceq 'COMPLETE' -and $c.host_started -eq $false;fresh=$age -ge [TimeSpan]::Zero -and $age -le [TimeSpan]::FromHours(24);expires_utc=$completed.AddHours(24).ToString('o')}
    }
    Section 'publish_files' {
        $all=@(Inventory $publish);$good=0;$bad=@();$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach($path in $all){
            $name=$path.Substring($publish.Length+1).Replace('\','/')
            if(-not $seen.Add($name) -or -not $expected.Contains($name)){$bad+=@('UNEXPECTED_FILE');continue}
            if((Hash $path) -ceq $expected[$name]){$good++}else{$bad+=@($name)}
        }
        $missing=@($expected.Keys|Where-Object {-not $seen.Contains($_)})
        [ordered]@{verified=$good;expected=$expected.Count;count=$all.Count;private_acl=$true;mismatch=$bad;missing=$missing}
    }
    Section 'desktop' {
        $explorerCount=0
        foreach($ex in @(Get-CimInstance -ClassName Win32_Process -Filter "Name='explorer.exe' AND SessionId=$session" -OperationTimeoutSec 10)){
            $o=Invoke-CimMethod -InputObject $ex -MethodName GetOwnerSid -OperationTimeoutSec 10
            if($o.ReturnValue -eq 0 -and $o.Sid -eq $sid){$explorerCount++}
        }
        $runAsAdmin=$false
        foreach($key in @('HKCU:\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers','HKLM:\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers')){
            if(Test-Path -LiteralPath $key){$v=(Get-Item -LiteralPath $key).GetValue($exe);if($null -ne $v -and $v -match '(?i)RUNASADMIN'){$runAsAdmin=$true}}
        }
        [ordered]@{same_user_explorer=$explorerCount;runasadmin_compatibility=$runAsAdmin;compat_env_forces_admin=($env:__COMPAT_LAYER -match '(?i)RUNASADMIN');actual_medium_token='NOT_RUN';ordinary_gui='NOT_RUN'}
    }
    Section 'process_safety' {
        $historical=Join-Path $local 'LaPioche_P019_Validate_D202_01'
        $matched=0;$unknown=0
        foreach($p in @(Get-CimInstance -ClassName Win32_Process -Property Name,ProcessId,SessionId,CommandLine -OperationTimeoutSec 10)){
            if([int]$p.ProcessId -eq $PID){continue}
            if($p.Name -in @('powershell.exe','pwsh.exe','python.exe','pythonw.exe','dotnet.exe','RecoveryProof.exe')){
                if([string]::IsNullOrWhiteSpace($p.CommandLine)){$unknown++;continue}
                if($p.Name -ieq 'RecoveryProof.exe' -or $p.CommandLine.IndexOf($historical,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or $p.CommandLine -match 'LAP-P019-VALIDATE-01|LaPioche_P019_Validate_D202_01|LAP-P019-LOCAL-PHYSICAL-01'){$matched++}
            }
        }
        [ordered]@{matching=$matched;uninspectable=$unknown;historical_exit='UNKNOWN_PRESERVED';scope='SNAPSHOT_ONLY_NOT_ACTIVATION'}
    }
    Section 'ports' {
        $used=@([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()|ForEach-Object {$_.Port})
        $free=@(53129..53149|Where-Object {$_ -notin $used})
        [ordered]@{free_candidates=$free.Count;first_candidate=($free|Select-Object -First 1);actual_bind='NOT_RUN'}
    }
    Section 'network' {
        $active=@([Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()|Where-Object {$_.OperationalStatus -eq 'Up' -and $_.NetworkInterfaceType -ne 'Loopback'})
        $types=@($active|Group-Object NetworkInterfaceType|ForEach-Object {[ordered]@{type=$_.Name;count=$_.Count}})
        $gateway=@($active|ForEach-Object {$_.GetIPProperties().GatewayAddresses}|Where-Object {$_.Address -ne [Net.IPAddress]::Any -and $_.Address -ne [Net.IPAddress]::IPv6Any -and -not [Net.IPAddress]::IsLoopback($_.Address)})
        [ordered]@{os_available=[Net.NetworkInformation.NetworkInterface]::GetIsNetworkAvailable();gateway_present=$gateway.Count -gt 0;active_non_loopback=$active.Count;types=$types;virtual_or_vpn_like=@($active|Where-Object {$_.Description -match '(?i)virtual|vpn|hyper-v|tap|tun|wintun|vmware|vbox|loopback'}).Count;tunnels=@($active|Where-Object {$_.NetworkInterfaceType -eq 'Tunnel'}).Count;offline='NOT_RUN'}
    }
    Section 'firewall' {
        $profiles=@(Get-NetFirewallProfile|ForEach-Object {[ordered]@{profile=$_.Name;enabled=[string]$_.Enabled;inbound=[string]$_.DefaultInboundAction}})
        $blocks=@(Get-NetFirewallRule -PolicyStore ActiveStore -Enabled True -Action Block -Direction Inbound)
        $sample=@($blocks|Select-Object -First 100)
        $appBlocks=0;$portBlocks=0
        foreach($rule in $sample){
            $apps=@($rule|Get-NetFirewallApplicationFilter)
            foreach($app in $apps){if($app.Program -ieq $exe){$appBlocks++;break}}
            $ports=@($rule|Get-NetFirewallPortFilter)
            foreach($pf in $ports){
                $overlap=$false
                foreach($value in @($pf.LocalPort)){
                    if($value -match '^\d+$' -and [int]$value -ge 53129 -and [int]$value -le 53149){$overlap=$true}
                    elseif($value -match '^(\d+)-(\d+)$' -and [int]$Matches[1] -le 53149 -and [int]$Matches[2] -ge 53129){$overlap=$true}
                }
                if($overlap){$portBlocks++;break}
            }
        }
        [ordered]@{profiles=$profiles;inbound_blocks_total=$blocks.Count;examined=$sample.Count;exact_app_blocks=$appBlocks;candidate_port_blocks=$portBlocks;not_exhaustive=$true}
    }
    Section 'browser' {
        $found=@();$pf86=[Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
        $locations=[ordered]@{Edge=(Join-Path $pf86 'Microsoft\Edge\Application\msedge.exe');Chrome=(Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe');ChromeUser=(Join-Path $local 'Google\Chrome\Application\chrome.exe');Firefox=(Join-Path $env:ProgramFiles 'Mozilla Firefox\firefox.exe')}
        foreach($name in $locations.Keys){if(Test-Path -LiteralPath $locations[$name] -PathType Leaf){$found+=@($name)}}
        $defaultRegistered=$false;$key='HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice'
        if(Test-Path -LiteralPath $key){$defaultRegistered=-not [string]::IsNullOrWhiteSpace((Get-Item -LiteralPath $key).GetValue('ProgId'))}
        [ordered]@{common_installations=$found;https_default_registered=$defaultRegistered;actual_trust='NOT_RUN';browser_started=$false}
    }
    Section 'storage_and_shortcut' {
        Safe $local
        $drive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($local))
        $acl=Get-Acl -LiteralPath $local
        $userFull=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])|Where-Object {$_.IdentityReference.Value -eq $sid -and $_.AccessControlType -eq 'Allow' -and ($_.FileSystemRights -band [Security.AccessControl.FileSystemRights]::FullControl) -eq [Security.AccessControl.FileSystemRights]::FullControl}).Count -gt 0
        [ordered]@{free_mib=[int][Math]::Floor($drive.AvailableFreeSpace/1MB);two_gib_available=$drive.AvailableFreeSpace -ge 2GB;local_appdata_user_fullcontrol_rule=$userFull;physical_root_exists=Test-Path -LiteralPath $root;shortcut_exists=Test-Path -LiteralPath (Join-Path $root 'LaPioche-Recovery.lnk');write_test='NOT_RUN'}
    }
    $out=[ordered]@{id='LAP-D230-LOCAL-DIAGNOSTIC-01';authority='D-230';head=$DiagnosticHead;result='REVIEW_REQUIRED';sections=$results;host_started=$false;physical='NOT_RUN';configuration_changed=$false;additional_expenditure_zar=0;completed_utc=[DateTimeOffset]::UtcNow.ToString('o')}
    Write-Output ('LAP_D230_DIAGNOSTIC '+($out|ConvertTo-Json -Depth 12 -Compress))
}
