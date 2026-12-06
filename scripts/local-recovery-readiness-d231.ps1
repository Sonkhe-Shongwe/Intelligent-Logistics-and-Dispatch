# D231: exact existing current-user development certificate trust correction and readiness; NO application launch.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$PreparationHead)
& {
    $ErrorActionPreference='Stop'
    Set-StrictMode -Version Latest
    $r=[ordered]@{id='LAP-D231-LOCAL-READINESS-01';authority='D-231';preparation_head=$PreparationHead;result='HELD';stage='ADMISSION';compile_id='LAP-D228-LOCAL-COMPILE-01';source_sha='7062c71509cbaaa9a88af301df475b2251d2cc01';source_tree='cbe0b718a46b70002a766a85b078c14a67884cde';compile_activation='c734b33bb3964cbcb08de4bb823def3425ba458b';compile_receipt_sha256=$null;compile_completed_utc=$null;compile_fresh=$false;output_count=0;output_verified=$false;private_publish=$false;explorer_same_user_session=$false;trust_attempted=$false;trust_exit=$null;trust_check_exit=$null;trust_state='NOT_RUN';trust_root_delta_verified=$false;dev_cert_sha256=$null;attempt_recorded=$false;tls_candidates=0;tls_chain=$false;tls_key=$false;tls_download_control=$false;certificate_sha256=$null;matching_processes=$null;uninspectable_candidates=$null;safety_utc=$null;safety_receipt_sha256=$null;port=$null;descriptor_sha256=$null;shortcut_sha256=$null;shortcut_prepared=$false;private_root_created=$false;root_exists_at_end=$null;host_started=$false;physical='NOT_RUN';historical_exit='UNKNOWN_PRESERVED';additional_expenditure_zar=0}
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
        Need (-not (Test-Path -LiteralPath $root)) 'PHYSICAL_ROOT_EXISTS'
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
        $r.stage='TRUST_ADMISSION'
        $approvedHash='c962002be905c8d06b0a58ed740b70f2bc3a17fc5e1518a504361af9b20cfc49'
        $dotnet=Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
        Safe $dotnet
        $signature=Get-AuthenticodeSignature -LiteralPath $dotnet
        Need ($signature.Status -eq 'Valid' -and $null -ne $signature.SignerCertificate -and $signature.SignerCertificate.Subject -match 'Microsoft Corporation') 'DOTNET_SIGNATURE'
        foreach($name in @('DOTNET_STARTUP_HOOKS','DOTNET_ADDITIONAL_DEPS','DOTNET_SHARED_STORE','CORECLR_ENABLE_PROFILING','CORECLR_PROFILER','CORECLR_PROFILER_PATH','COR_ENABLE_PROFILING','COR_PROFILER','MSBuildSDKsPath','DOTNET_MSBUILD_SDK_RESOLVER_CLI_DIR','DOTNET_MSBUILD_SDK_RESOLVER_SDKS_DIR','DOTNET_MSBUILD_SDK_RESOLVER_SDKS_VER')){
            Need (-not [Environment]::GetEnvironmentVariable($name)) 'DOTNET_RUNTIME_OVERRIDE'
        }
        $dev=@(Get-ChildItem Cert:\CurrentUser\My|Where-Object {@($_.Extensions|Where-Object {$_.Oid.Value -eq '1.3.6.1.4.1.311.84.1.1'}).Count -gt 0})
        Need ($dev.Count -eq 1) 'DEV_CERT_AMBIGUOUS'
        $candidate=$dev[0]
        $r.dev_cert_sha256=CertHash $candidate
        Need ($r.dev_cert_sha256 -ceq $approvedHash -and $candidate.Subject -ceq 'CN=localhost' -and $candidate.Issuer -ceq $candidate.Subject -and $candidate.HasPrivateKey -and $candidate.NotBefore -le (Get-Date) -and $candidate.NotAfter -gt (Get-Date) -and (HasLocalhost $candidate)) 'DEV_CERT_IDENTITY'
        $eku=@($candidate.Extensions|Where-Object {$_.Oid.Value -eq '2.5.29.37'})
        Need ($eku.Count -eq 1 -and @($eku[0].EnhancedKeyUsages|Where-Object {$_.Value -eq '1.3.6.1.5.5.7.3.1'}).Count -eq 1) 'DEV_CERT_EKU'
        $localCandidates=@(Get-ChildItem Cert:\CurrentUser\My|Where-Object {$_.HasPrivateKey -and $_.NotBefore -le (Get-Date) -and $_.NotAfter -gt (Get-Date) -and (HasLocalhost $_)})
        Need ($localCandidates.Count -eq 1 -and (CertHash $localCandidates[0]) -ceq $approvedHash) 'LOCALHOST_CERT_AMBIGUOUS'
        $challenge=[byte[]]::new(32);$rng=[Security.Cryptography.RandomNumberGenerator]::Create();try{$rng.GetBytes($challenge)}finally{$rng.Dispose()}
        $rsa=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($candidate)
        $pub=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPublicKey($candidate)
        Need ($null -ne $rsa -and $null -ne $pub) 'DEV_CERT_RSA'
        try{$sig=$rsa.SignData($challenge,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1);Need ($pub.VerifyData($challenge,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)) 'DEV_CERT_KEY'}finally{$rsa.Dispose();$pub.Dispose()}
        Push-Location -LiteralPath $local
        try{
            $sdk=@(& $dotnet --version 2>&1);$sdkExit=$LASTEXITCODE
            Need ($sdkExit -eq 0 -and @($sdk|ForEach-Object {"$_"}|Where-Object {$_ -ceq '10.0.404'}).Count -eq 1) 'DOTNET_SDK_PIN'
            $null=@(& $dotnet dev-certs https --check 2>&1);$checkExit=$LASTEXITCODE
            Need ($checkExit -eq 0) 'DEV_CERT_OFFICIAL_CHECK'
            $myBefore=@(Get-ChildItem Cert:\CurrentUser\My|ForEach-Object {CertHash $_}|Sort-Object -Unique)
            $userBefore=@(Get-ChildItem Cert:\CurrentUser\Root|ForEach-Object {CertHash $_}|Sort-Object -Unique)
            $machineBefore=@(Get-ChildItem Cert:\LocalMachine\Root|ForEach-Object {CertHash $_}|Sort-Object -Unique)
            Need ($approvedHash -notin $machineBefore) 'DEV_CERT_MACHINE_ROOT_PRESENT'
            $nowDev=@(Get-ChildItem Cert:\CurrentUser\My|Where-Object {@($_.Extensions|Where-Object {$_.Oid.Value -eq '1.3.6.1.4.1.311.84.1.1'}).Count -gt 0})
            Need ($nowDev.Count -eq 1 -and (CertHash $nowDev[0]) -ceq $approvedHash) 'DEV_CERT_CHANGED'
            $age=[DateTimeOffset]::UtcNow-$compiled
            Need ($age -ge [TimeSpan]::Zero -and $age -le [TimeSpan]::FromHours(24)) 'COMPILE_EXPIRED'
            $attempt=Join-Path $stage 'd231-attempt.json'
            Need (-not (Test-Path -LiteralPath $attempt)) 'D231_ALREADY_ATTEMPTED'
            Private $stage
            SaveNew $attempt (JsonBytes ([ordered]@{id=$r.id;preparation_head=$PreparationHead;certificate_sha256=$approvedHash;started_utc=[DateTimeOffset]::UtcNow.ToString('o')}))
            $r.attempt_recorded=$true
            $r.stage='TRUST'
            if($approvedHash -notin $userBefore){
                $r.trust_attempted=$true;$r.trust_state='ATTEMPTED'
                Write-Host 'Windows may request consent to trust the existing localhost development certificate. Approve only that prompt.'
                $null=@(& $dotnet dev-certs https --trust 2>&1);$r.trust_exit=$LASTEXITCODE
            }else{$r.trust_state='ALREADY_PRESENT'}
            $myAfter=@(Get-ChildItem Cert:\CurrentUser\My|ForEach-Object {CertHash $_}|Sort-Object -Unique)
            $userAfter=@(Get-ChildItem Cert:\CurrentUser\Root|ForEach-Object {CertHash $_}|Sort-Object -Unique)
            $machineAfter=@(Get-ChildItem Cert:\LocalMachine\Root|ForEach-Object {CertHash $_}|Sort-Object -Unique)
            $expectedUser=@(($userBefore+@($approvedHash))|Sort-Object -Unique)
            Need (($myBefore -join ',') -ceq ($myAfter -join ',') -and ($machineBefore -join ',') -ceq ($machineAfter -join ',') -and ($expectedUser -join ',') -ceq ($userAfter -join ',')) 'TRUST_STORE_DELTA'
            $r.trust_root_delta_verified=$true
            Need (-not $r.trust_attempted -or $r.trust_exit -eq 0) 'DEV_CERT_TRUST_EXIT'
            $null=@(& $dotnet dev-certs https --check --trust 2>&1);$r.trust_check_exit=$LASTEXITCODE
            Need ($r.trust_check_exit -eq 0) 'DEV_CERT_TRUST_CHECK'
            $r.trust_state='VERIFIED'
        }finally{Pop-Location}
        $r.stage='TLS'
        $certs=@(Get-ChildItem Cert:\CurrentUser\My|Where-Object {$_.HasPrivateKey -and $_.NotBefore -le (Get-Date) -and $_.NotAfter -gt (Get-Date)})
        $trusted=@()
        foreach($cert in $certs){
            if(-not (HasLocalhost $cert)){continue}
            $eku=@($cert.Extensions|Where-Object {$_.Oid.Value -eq '2.5.29.37'})
            if($eku.Count -ne 1 -or @($eku[0].EnhancedKeyUsages|Where-Object {$_.Value -eq '1.3.6.1.5.5.7.3.1'}).Count -eq 0){continue}
            $r.tls_candidates++
            $chain=[Security.Cryptography.X509Certificates.X509Chain]::new()
            try{
                $chain.ChainPolicy.RevocationMode='Online';$chain.ChainPolicy.RevocationFlag='ExcludeRoot';$chain.ChainPolicy.VerificationFlags='NoFlag'
                $chain.ChainPolicy.UrlRetrievalTimeout=[TimeSpan]::FromSeconds(10)
                if($chain.ChainPolicy.PSObject.Properties['DisableCertificateDownloads']){$chain.ChainPolicy.DisableCertificateDownloads=$true;$r.tls_download_control=$true}
                $null=$chain.ChainPolicy.ApplicationPolicy.Add([Security.Cryptography.Oid]::new('1.3.6.1.5.5.7.3.1'))
                if($chain.Build($cert)){$trusted+=@($cert)}
            }finally{$chain.Dispose()}
        }
        Need ($r.tls_candidates -gt 0) 'TLS_NO_LOCALHOST_CERT'
        Need ($trusted.Count -eq 1) 'TLS_TRUST_OR_AMBIGUITY'
        $cert=$trusted[0];Need ((CertHash $cert) -ceq $approvedHash) 'TLS_CERT_IDENTITY';$r.tls_chain=$true
        $challenge=[byte[]]::new(32);$rng=[Security.Cryptography.RandomNumberGenerator]::Create();try{$rng.GetBytes($challenge)}finally{$rng.Dispose()}
        $rsa=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
        if($null -ne $rsa){
            $pub=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPublicKey($cert)
            try{$sig=$rsa.SignData($challenge,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1);$r.tls_key=$pub.VerifyData($challenge,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)}finally{$rsa.Dispose();if($null -ne $pub){$pub.Dispose()}}
        }else{
            $ec=[Security.Cryptography.X509Certificates.ECDsaCertificateExtensions]::GetECDsaPrivateKey($cert)
            $pub=[Security.Cryptography.X509Certificates.ECDsaCertificateExtensions]::GetECDsaPublicKey($cert)
            Need ($null -ne $ec -and $null -ne $pub) 'TLS_KEY_TYPE'
            try{$sig=$ec.SignData($challenge,[Security.Cryptography.HashAlgorithmName]::SHA256);$r.tls_key=$pub.VerifyData($challenge,$sig,[Security.Cryptography.HashAlgorithmName]::SHA256)}finally{$ec.Dispose();$pub.Dispose()}
        }
        Need $r.tls_key 'TLS_KEY'
        $sha=[Security.Cryptography.SHA256]::Create();try{$r.certificate_sha256=[BitConverter]::ToString($sha.ComputeHash($cert.RawData)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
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
        $r.port=53129..53149|Where-Object {$_ -notin $ports}|Select-Object -First 1
        Need ($null -ne $r.port) 'PORT_UNAVAILABLE'
        $r.stage='PREPARE'
        $age=[DateTimeOffset]::UtcNow-$compiled
        Need ($age -ge [TimeSpan]::Zero -and $age -le [TimeSpan]::FromHours(24)) 'COMPILE_EXPIRED'
        Need (-not (Test-Path -LiteralPath $root)) 'PHYSICAL_ROOT_EXISTS'
        NewPrivateDir $root;$r.private_root_created=$true
        NewPrivateDir (Join-Path $root 'original')
        NewPrivateDir (Join-Path $root 'restored')
        $copy=Join-Path $root 'compile-receipt.json';SaveNew $copy $bytes
        Need ((Hash $copy) -ceq $r.compile_receipt_sha256) 'RECEIPT_COPY'
        $safetyPath=Join-Path $root 'current-safety.json'
        $safeReceipt=[ordered]@{historical_exit='UNKNOWN_PRESERVED';matching_processes=$matched;uninspectable_candidates=$unknown;result='REVIEW_REQUIRED';observed_utc=$r.safety_utc;scope='COMMAND_LINE_SNAPSHOT_ONLY';additional_expenditure_zar=0}
        SaveNew $safetyPath (JsonBytes $safeReceipt)
        $r.safety_receipt_sha256=Hash $safetyPath
        $descriptor=[ordered]@{Operation='LAP-P019-LOCAL-PHYSICAL-01';SourceSha=$r.source_sha;ActivationSha=$PreparationHead;Sid=$sid;Session=$session;CertificateHash=$r.certificate_sha256;Port=[int]$r.port;CompileOperation=$r.compile_id;CompileActivationSha=$r.compile_activation;CompileReceiptHash=$r.compile_receipt_sha256;CurrentSafetyReceiptHash=$r.safety_receipt_sha256;Outputs=$expected}
        $descriptorPath=Join-Path $root 'activation.json';SaveNew $descriptorPath (JsonBytes $descriptor)
        $r.descriptor_sha256=Hash $descriptorPath
        $shortcutPath=Join-Path $root 'LaPioche-Recovery.lnk'
        Need (-not (Test-Path -LiteralPath $shortcutPath)) 'SHORTCUT_EXISTS'
        $shell=New-Object -ComObject WScript.Shell
        try{
            $shortcut=$shell.CreateShortcut($shortcutPath)
            $shortcut.TargetPath=Join-Path $publish 'RecoveryProof.exe'
            $shortcut.Arguments='--local-proof LAP-P019-LOCAL-PHYSICAL-01 '+$r.descriptor_sha256
            $shortcut.WorkingDirectory=$publish;$shortcut.Description='Local recovery proof - do not open until approved'
            $shortcut.Save()
            $check=$shell.CreateShortcut($shortcutPath)
            Need ($check.TargetPath -ieq (Join-Path $publish 'RecoveryProof.exe') -and $check.Arguments -ceq $shortcut.Arguments -and $check.WorkingDirectory -ieq $publish) 'SHORTCUT_BINDING'
            [byte[]]$lnk=[IO.File]::ReadAllBytes($shortcutPath)
            Need ($lnk.Length -ge 76 -and [BitConverter]::ToUInt32($lnk,0) -eq 76 -and ([BitConverter]::ToUInt32($lnk,20) -band 8192) -eq 0) 'SHORTCUT_ELEVATION'
            Private $shortcutPath;$r.shortcut_sha256=Hash $shortcutPath;$r.shortcut_prepared=$true
        }finally{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($shell)}
        $r.result='REVIEW_REQUIRED';$r.stage='COMPLETE'
    }catch{
        $code=$_.Exception.Message
        $r.failure=if($code -cmatch '^[A-Z][A-Z0-9_]{2,80}
    }
    if(Get-Variable -Name root -ErrorAction SilentlyContinue){$r.root_exists_at_end=Test-Path -LiteralPath $root}
    $r.completed_utc=[DateTimeOffset]::UtcNow.ToString('o')
    $line='LAP_D231_READINESS '+($r|ConvertTo-Json -Depth 8 -Compress)
    Write-Output $line
    try{Set-Clipboard -Value $line}catch{}
}
){$code}else{'READINESS_CHECK_FAILED'}
        $r.failure_type=$_.Exception.GetType().Name
    }
    if(Get-Variable -Name root -ErrorAction SilentlyContinue){$r.root_exists_at_end=Test-Path -LiteralPath $root}
    $r.completed_utc=[DateTimeOffset]::UtcNow.ToString('o')
    $line='LAP_D231_READINESS '+($r|ConvertTo-Json -Depth 8 -Compress)
    Write-Output $line
    try{Set-Clipboard -Value $line}catch{}
}
