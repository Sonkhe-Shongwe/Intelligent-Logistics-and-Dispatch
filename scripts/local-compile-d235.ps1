# D235 candidate: exact-source conventional preview compile only; no application start.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$ExpectedHead)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
& {
$r=[ordered]@{id='LAP-D235-LOCAL-COMPILE-01';result='HELD';source_head=$null;source_sha=$null;source_tree=$null;stage='ADMISSION';admin=$false;archive_count=0;archive_bytes=0;build_document_count=0;native_hash_match=$false;fresh_audit='NOT_RUN';locked_restore='NOT_RUN';compile='NOT_RUN';outputs=[ordered]@{};staging_peak_bytes=0;elapsed_ms=0;last_exit=$null;historical_exit='UNKNOWN_PRESERVED';historical_current_safety='DEFERRED_BEFORE_RUNTIME';ordinary_browser_trust='NOT_RUN';host_started=$false;physical='NOT_RUN';additional_expenditure_zar=0}
$ownsStage=$false
$originalLocation=(Get-Location).Path
$clock=[Diagnostics.Stopwatch]::StartNew()
function Need([bool]$ok,[string]$code){if(-not $ok){throw $code}}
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

function Raw-Sha512([string]$p){
    $hex=(Get-FileHash -LiteralPath $p -Algorithm SHA512).Hash
    $bytes=[byte[]]::new(64);for($i=0;$i -lt 64;$i++){$bytes[$i]=[Convert]::ToByte($hex.Substring($i*2,2),16)}
    [Convert]::ToBase64String($bytes)
}
function Blob([string]$p){
    $bytes=[IO.File]::ReadAllBytes($p)
    $header=[Text.Encoding]::ASCII.GetBytes("blob "+$bytes.Length+[char]0)
    $sha=[Security.Cryptography.SHA1]::Create()
    try{[void]$sha.TransformBlock($header,0,$header.Length,$header,0);[void]$sha.TransformFinalBlock($bytes,0,$bytes.Length);[BitConverter]::ToString($sha.Hash).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
}
function Assert-Set($actual,$expected,[string]$label){
    Need (@(Compare-Object @($actual|Sort-Object -Unique) @($expected|Sort-Object -Unique) -CaseSensitive).Count -eq 0) $label
}
function CheckBudget {
    Need ($clock.Elapsed.TotalSeconds -lt 900) 'TIME_LIMIT'
    $sum=(Get-ChildItem -LiteralPath $scratch -Recurse -File -Force|Measure-Object -Property Length -Sum).Sum
    $r.staging_peak_bytes=[Math]::Max([long]$r.staging_peak_bytes,[long]$sum)
    Need ($sum -le 512MB) 'STAGING_LIMIT'
}
function RunDotnet([string]$name,[string[]]$argv){
    CheckBudget
    $pi=[Diagnostics.ProcessStartInfo]::new()
    $pi.FileName=$dotnet;$pi.WorkingDirectory=$source;$pi.UseShellExecute=$false
    $pi.RedirectStandardOutput=$true;$pi.RedirectStandardError=$true;$pi.CreateNoWindow=$true
    $pi.Arguments=(@($argv|ForEach-Object {Need ($_ -notmatch '["\r\n]' -and -not $_.EndsWith('\')) 'ARGUMENT';'"'+$_+'"'}) -join ' ')
    $pi.EnvironmentVariables.Clear()
    foreach($key in @('SystemRoot','WINDIR','SystemDrive','ProgramFiles','ProgramFiles(x86)','ProgramW6432','CommonProgramFiles','CommonProgramFiles(x86)','CommonProgramW6432','USERPROFILE','LOCALAPPDATA','APPDATA','HOMEDRIVE','HOMEPATH','USERNAME','USERDOMAIN','COMPUTERNAME','OS','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS')){
        $v=[Environment]::GetEnvironmentVariable($key);if($v){$pi.EnvironmentVariables[$key]=$v}
    }
    $pi.EnvironmentVariables['PATH']="$env:SystemRoot\System32;$env:SystemRoot;$(Split-Path -Parent $dotnet)"
    $pi.EnvironmentVariables['TEMP']=$temp;$pi.EnvironmentVariables['TMP']=$temp
    $pi.EnvironmentVariables['DOTNET_ROOT']=Split-Path -Parent $dotnet
    $pi.EnvironmentVariables['DOTNET_CLI_HOME']=Join-Path $scratch 'cli'
    $pi.EnvironmentVariables['DOTNET_CLI_TELEMETRY_OPTOUT']='1'
    $pi.EnvironmentVariables['DOTNET_GENERATE_ASPNET_CERTIFICATE']='false'
    $pi.EnvironmentVariables['DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE']='true'
    $pi.EnvironmentVariables['DOTNET_SKIP_FIRST_TIME_EXPERIENCE']='1'
    $pi.EnvironmentVariables['NUGET_CERT_REVOCATION_MODE']='online'
    $pi.EnvironmentVariables['NUGET_PACKAGES']=$packages
    $pi.EnvironmentVariables['NUGET_HTTP_CACHE_PATH']=Join-Path $scratch 'http'
    $pi.EnvironmentVariables['NUGET_PLUGINS_CACHE_PATH']=Join-Path $scratch 'plugins'
    $pi.EnvironmentVariables['NUGET_SCRATCH']=Join-Path $scratch 'nuget-scratch'
    $pi.EnvironmentVariables['MSBUILDDISABLENODEREUSE']='1'
    $proc=[Diagnostics.Process]::Start($pi)
    Need ($null -ne $proc) 'TOOL_START'
    try{
        $stdout=$proc.StandardOutput.ReadToEndAsync();$stderr=$proc.StandardError.ReadToEndAsync()
        while(-not $proc.WaitForExit(750)){CheckBudget}
        $r.last_exit=$proc.ExitCode
        $text=$stdout.GetAwaiter().GetResult()+[Environment]::NewLine+$stderr.GetAwaiter().GetResult()
        [IO.File]::WriteAllText((Join-Path $scratch ($name+'.log')),$text)
        CheckBudget
        Need ($proc.ExitCode -eq 0) ('TOOL_'+$name.ToUpperInvariant()+'_FAILED')
        return $text
    }finally{
        if(-not $proc.HasExited){
            & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.Id /T /F 2>$null|Out-Null
            Need ($proc.WaitForExit(10000)) 'OWNED_TOOL_EXIT_UNKNOWN'
        }
        $proc.Dispose()
    }
}
try{
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    try{$sid=$identity.User.Value;$r.admin=([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}finally{$identity.Dispose()}
    Need ($r.admin -and [Environment]::Is64BitProcess -and [Diagnostics.Process]::GetCurrentProcess().SessionId -gt 0) 'ADMIN_X64_DESKTOP'
    Need ($PSVersionTable.PSEdition -eq 'Desktop') 'WINDOWS_POWERSHELL'
    $r.source_head=$ExpectedHead
    $r.source_sha='414a99807f45ed7177e2ea8f12b29a8ff942805b'
    $r.source_tree='fa351d3655d951ce9216a48610e91dac37388f6b'
    $local=SafePath ([Environment]::GetFolderPath('LocalApplicationData'))
    $scratch=SafePath (Join-Path $local 'LaPioche_D235_LocalCompile_01')
    Need (-not (Test-Path -LiteralPath $scratch)) 'STAGING_EXISTS'
    Need ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($local)).AvailableFreeSpace -ge 2GB) 'FREE_SPACE'
    $acl=Get-Acl -LiteralPath $local
    Need ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -eq $sid) 'LOCAL_OWNER'
    Need (@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])|Where-Object {$_.AccessControlType -eq 'Allow' -and $_.IdentityReference.Value -notin @($sid,'S-1-5-18','S-1-5-32-544') -and ($_.FileSystemRights -band [Security.AccessControl.FileSystemRights]::Write)}).Count -eq 0) 'LOCAL_WRITE_ACL'
    $r.stage='AUTHORITY'
    $base='https://raw.githubusercontent.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/'
    $marker=Invoke-RestMethod -Uri ($base+$ExpectedHead+'/docs/engineering/D235_LOCAL_COMPILE_01_WRITE_AHEAD.json') -UseBasicParsing -TimeoutSec 30
    $state=Invoke-RestMethod -Uri ($base+$ExpectedHead+'/CONTINUATION_STATE.json') -UseBasicParsing -TimeoutSec 30
    if($marker -is [string]){$marker=$marker|ConvertFrom-Json}
    if($state -is [string]){$state=$state|ConvertFrom-Json}
    Need ($marker.id -ceq $r.id -and $marker.authority -ceq 'D-235' -and $marker.state -ceq 'ISSUED' -and $marker.execution_issued -eq $true -and $null -eq $marker.consumed) 'WA_AUTHORITY'
    Need ($state.operation.id -ceq $marker.id -and $state.operation.authority -ceq $marker.authority -and $state.operation.state -ceq $marker.state -and $state.operation.execution_issued -eq $true -and $null -eq $state.operation.consumed) 'WA_STATE'
    Need ($marker.source_sha -ceq $r.source_sha -and $marker.source_tree -ceq $r.source_tree -and $state.operation.source_sha -ceq $marker.source_sha -and $state.operation.source_tree -ceq $marker.source_tree) 'WA_SOURCE'
    Need ($marker.script_path -ceq 'scripts/local-compile-d235.ps1' -and $state.operation.script_path -ceq $marker.script_path -and $state.operation.script_blob -ceq $marker.script_blob -and $state.operation.script_sha256 -ceq $marker.script_sha256) 'WA_SCRIPT'
    New-Item -ItemType Directory -Path $scratch|Out-Null;$ownsStage=$true
    $r.stage='SOURCE'
    $source=Join-Path $scratch 'src'
    New-Item -ItemType Directory -Path $source|Out-Null
    $sourceFiles=[ordered]@{
        'CiProcess.cs'=@{blob='f0097535a70120c8863e783d951dfb17fdfdac70';bytes=18154}
        'CiShellBrowser.cs'=@{blob='8f14277f486b093678e2d478d13fb022744985a3';bytes=5491}
        'CiSynthetic.cs'=@{blob='2cc93c2aa5fee86b6f812831f70cae0f69f9ffb3';bytes=40792}
        'ConventionalRuntime.cs'=@{blob='a9e5596eeb5e2e90899943f9ee83477b3ef91f30';bytes=7651}
        'CustomerReference.cs'=@{blob='03450e89dc7fa24f003da76229d93c9e908c5c6c';bytes=3233}
        'Directory.Solution.targets'=@{blob='b7a656194d8bae15d353077355865b5bf7149ca6';bytes=465}
        'FleetReference.cs'=@{blob='f88abff5b6eb63b6c35e35aa78c53b0d6b317373';bytes=3851}
        'IdentitySchema.cs'=@{blob='7d1c20edb925a19c81e77b963ea840e328ccb204';bytes=5326}
        'LocalRecoveryAdmission.cs'=@{blob='14990fb0d33688b3bd7860d0d6cdeef944ce4a31';bytes=13035}
        'LocalRecoveryEntry.cs'=@{blob='d808eb866eb200be7362de87b28d1de7bafc62ce';bytes=4367}
        'LocalRecoveryForeground.cs'=@{blob='f683d9e25e9cc153d4bb3a3adc08e24dbc0ba04b';bytes=18457}
        'LocalRecoveryProcess.cs'=@{blob='d76f339e49bbe1a8a2832d3e2909c48fcad40a76';bytes=10883}
        'OperationsDirectory.cs'=@{blob='ccb35f1d492572a45338221df35211edd8388d1d';bytes=5510}
        'Program.cs'=@{blob='8a0e9daa4025c497056412092d35a0f3021e7948';bytes=23115}
        'README.md'=@{blob='f8e5e0d4ba939c9647a833679da103ff6585f6b3';bytes=2527}
        'RecoveryProof.csproj'=@{blob='c725a57c8afe6ebd8c47c31c98bf03115b893961';bytes=1768}
        'RecoveryProof.sln'=@{blob='63a442acf3806cf64c9c4aeaf2fde60764caea7a';bytes=881}
        'RecoveryStore.cs'=@{blob='58269e8e65a319c997093f4d3f585533c7d32faf';bytes=14086}
        'app.manifest'=@{blob='8929edce4261ae2f1bc8d627d46bb75d6b1da488';bytes=390}
        'ci-build-d208.ps1'=@{blob='247b4fe6aeb9da32317ed83b3505a08ca0a11895';bytes=7534}
        'ci-build.ps1'=@{blob='4a5dfc7dc0d0b928cb442c64f8638f19aec4e118';bytes=9009}
        'ci-pins.json'=@{blob='15fee3ea0b4896dd9c95912da9402ad75b9bf579';bytes=7418}
        'ci-shell-browser.mjs'=@{blob='ff88e28c20d1f85bf09979ad091d1eb8867f5f0b';bytes=26211}
        'ci.NuGet.Config'=@{blob='69b7905f120418f49aec8564e39ec572814d4a7b';bytes=974}
        'fixture.json'=@{blob='5f7acf97819ca53b9ad24a88f1ec05918c543ece';bytes=1018}
        'global.json'=@{blob='1f4a1376689ff600b99a16acaeba110dcd8daf0b';bytes=105}
        'packages.lock.json'=@{blob='914b02a5e07b4ad73a883809ca7ea3318b213369';bytes=4489}
        'web/index.html'=@{blob='7bb95055b6c955133005756eaf0c50bc7a2337cf';bytes=10258}
        'web/ui.css'=@{blob='cd78e611c192048e70d5ceb0782111d1709b0107';bytes=5938}
        'web/ui.js'=@{blob='bd34a5665b54cdc46ab0bf81ac0e22155ab55588';bytes=16421}
    }
    $r.source_file_count=0;$r.source_bytes=0
    foreach($name in $sourceFiles.Keys){
        $path=SafePath (Join-Path $source $name)
        $dir=Split-Path -Parent $path
        if(-not (Test-Path -LiteralPath $dir)){New-Item -ItemType Directory -Path $dir|Out-Null}
        Need (-not (Test-Path -LiteralPath $path)) 'SOURCE_EXISTS'
        $url=$base+$r.source_sha+'/src/LaPioche.Recovery/'+$name
        Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 30 -MaximumRedirection 0 -OutFile $path -ErrorAction Stop
        if((Get-Item -LiteralPath $path).Length -ne $sourceFiles[$name].bytes -or (Blob $path) -cne $sourceFiles[$name].blob){$r.source_mismatch_file=$name;throw 'SOURCE_BYTES'}
        $r.source_file_count++;$r.source_bytes+=$sourceFiles[$name].bytes
        CheckBudget
    }
    Need ($r.source_file_count -eq 30 -and $r.source_bytes -eq 269357) 'SOURCE_CLOSURE'
    $actualFiles=@(Get-ChildItem -LiteralPath $source -File -Recurse -Force|ForEach-Object {$_.FullName.Substring($source.Length+1).Replace('\','/')})
    Assert-Set $actualFiles @($sourceFiles.Keys) 'SOURCE_FILES'
    Need ((Blob (Join-Path $source 'ci-pins.json')) -ceq '15fee3ea0b4896dd9c95912da9402ad75b9bf579') 'PINS'
    $program=Get-Content -LiteralPath (Join-Path $source 'Program.cs') -Raw
    Need ($program.Contains('if(args.Length==0)return await ConventionalRuntime.Run();') -and $program.Contains('static bool SourceOnly()=>true') -and $program.Contains('if(LocalRecoveryEntry.IsFixedRoute(args))return await LocalRecoveryEntry.Dispatch(args);')) 'RUNTIME_ROUTES'
    $ancestor=Split-Path -Parent $source
    while($ancestor){
        foreach($name in @('Directory.Build.props','Directory.Build.targets','Directory.Build.rsp','Directory.Packages.props','Directory.Solution.props','Directory.Solution.targets','MSBuild.rsp','before.RecoveryProof.sln.targets','after.RecoveryProof.sln.targets')){
            Need (-not (Test-Path -LiteralPath (Join-Path $ancestor $name))) 'ANCESTOR_BUILD_INPUT'
        }
        $parent=Split-Path -Parent $ancestor;if($parent -eq $ancestor){break};$ancestor=$parent
    }
    Set-Location -LiteralPath $source
    $pins=Get-Content -LiteralPath ci-pins.json -Raw|ConvertFrom-Json
    $r.stage='TOOLCHAIN'
    $dotnet=SafePath (Join-Path $env:ProgramFiles 'dotnet\dotnet.exe')
    $sig=Get-AuthenticodeSignature -LiteralPath $dotnet
    Need ($sig.Status -eq 'Valid' -and $sig.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName,$false) -in @('Microsoft Corporation','.NET')) 'DOTNET_SIGNATURE'
    $packages=Join-Path $scratch 'packages';$temp=Join-Path $scratch 'temp';$feed=Join-Path $scratch 'feed'
    foreach($p in @($packages,$temp,$feed)){New-Item -ItemType Directory -Path $p|Out-Null}
    Need ((RunDotnet 'sdk' @('--version')) -match '(?m)^10\.0\.404\s*$' -and $pins.sdk -ceq '10.0.404') 'SDK_PIN'
    $rt=RunDotnet 'runtime' @('--list-runtimes')
    Need ($rt -match '(?m)^Microsoft\.NETCore\.App 10\.0\.15 ' -and $rt -match '(?m)^Microsoft\.AspNetCore\.App 10\.0\.15 ') 'RUNTIME_PIN'
    $r.stage='ARCHIVES'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $q=SafePath (Join-Path $local 'LaPioche_P019_Quarantine_D190_01')
    PrivateInput $q -root
    Need ($pins.packages.Count -eq 13) 'PACKAGE_COUNT'
    foreach($pkg in $pins.packages){
        Need ($pkg.id -cmatch '^[a-z0-9._-]+$' -and $pkg.version -cmatch '^\d+\.\d+\.\d+$') 'PACKAGE_ID'
        $name=$pkg.id+'.'+$pkg.version+'.nupkg';$file=Join-Path $q $name;PrivateInput $file
        Need ((Get-Item -LiteralPath $file).Length -eq $pkg.bytes -and (Raw-Sha512 $file) -ceq $pkg.raw_sha512) 'PACKAGE_RAW_HASH'
        $r.archive_count++;$r.archive_bytes+=$pkg.bytes
        Need ($r.archive_bytes -le 128MB) 'ARCHIVE_LIMIT'
        $copy=Join-Path $feed $name;Copy-Item -LiteralPath $file -Destination $copy
        Need ((Raw-Sha512 $copy) -ceq $pkg.raw_sha512) 'FEED_HASH'
        $prefix=$pkg.id+'/'+$pkg.version+'/'
        $archive=[IO.Compression.ZipFile]::OpenRead($copy)
        try{
            foreach($doc in $pins.reviewed_build_documents.PSObject.Properties){
                if(-not $doc.Name.StartsWith($prefix,[StringComparison]::Ordinal)){continue}
                $name=$doc.Name.Substring($prefix.Length);$entries=@($archive.Entries|Where-Object {$_.FullName -ceq $name})
                Need ($entries.Count -eq 1 -and $entries[0].Length -le 2MB) 'BUILD_DOCUMENT_ENTRY'
                $stream=$entries[0].Open();try{Need ((StreamHash $stream) -ceq $doc.Value) 'BUILD_DOCUMENT_HASH'}finally{$stream.Dispose()}
                $r.build_document_count++
            }
            if(($pkg.id+'/'+$pkg.version) -ceq $pins.native.package){
                $entries=@($archive.Entries|Where-Object {$_.FullName -ceq $pins.native.entry})
                Need ($entries.Count -eq 1 -and $entries[0].Length -le 64MB) 'NATIVE_ENTRY'
                $stream=$entries[0].Open();try{$r.native_hash_match=(StreamHash $stream) -ceq $pins.native.sha256}finally{$stream.Dispose()}
                Need $r.native_hash_match 'NATIVE_HASH'
            }
        }finally{$archive.Dispose()}
        CheckBudget
    }
    Need ($r.archive_count -eq 13 -and $r.archive_bytes -eq 31104361 -and $r.build_document_count -eq 9 -and $r.native_hash_match) 'ARCHIVE_CLOSURE'
    $r.stage='RESTORE'
$config=Join-Path $scratch 'NuGet.Config'
Copy-Item -LiteralPath ci.NuGet.Config -Destination $config
$lock=(Get-FileHash -LiteralPath packages.lock.json -Algorithm SHA256).Hash
# The fresh cache, force restore, explicit audit source and solution-level target enforce audit completeness.
$restoreLog=RunDotnet 'restore' @('restore','RecoveryProof.sln','--configfile',$config,'--packages',$packages,'--locked-mode','--force','--no-http-cache','--disable-parallel','--disable-build-servers','--verbosity','minimal','-p:NuGetAudit=true','-p:NuGetAuditMode=all','-p:NuGetAuditLevel=low','-p:TreatWarningsAsErrors=true','-p:RestoreIgnoreFailedSources=false','-p:RestoreFallbackFolders=','-p:RestoreAdditionalProjectSources=','-p:RestoreAdditionalProjectFallbackFolders=','-p:ImportProjectExtensionProps=false','-p:ImportProjectExtensionTargets=false','-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false')
if((Get-FileHash -LiteralPath packages.lock.json -Algorithm SHA256).Hash -cne $lock){throw 'LOCK_CHANGED'}
Need ($restoreLog -match 'D203_AUDIT projects=1 audited=1 skipped=0' -and $restoreLog -notmatch '(?im)\bwarning\s+NU\d+|\berror\s+NU\d+') 'AUDIT'
$r.fresh_audit='PASS'
$assets=Get-Content -LiteralPath obj/project.assets.json -Raw | ConvertFrom-Json
$expected=@($pins.packages|ForEach-Object{"$($_.id)/$($_.version)"})
Assert-Set @($assets.libraries.PSObject.Properties.Name|ForEach-Object{$_.ToLowerInvariant()}) $expected 'LOCKED_GRAPH'
Assert-Set @($assets.targets.PSObject.Properties.Name) @('net10.0','net10.0/win-x64') 'TARGET_GRAPH'
foreach($p in $pins.packages){
    $pkgDir=Join-Path $packages "$($p.id)/$($p.version)"
    $name="$($p.id).$($p.version).nupkg"
    $meta=Get-Content -LiteralPath (Join-Path $pkgDir '.nupkg.metadata') -Raw | ConvertFrom-Json
    if((Raw-Sha512 (Join-Path $pkgDir $name)) -cne $p.raw_sha512 -or $meta.contentHash -cne $p.content_sha512){throw "CACHE_IDENTITY $($p.id)"}
}
foreach($d in $pins.reviewed_build_documents.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path $packages $d.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $d.Value){throw "BUILD_DOCUMENT $($d.Name)"}
}
$imports=@()
foreach($suffix in @('props','targets')){
    [xml]$doc=Get-Content -LiteralPath "obj/RecoveryProof.csproj.nuget.g.$suffix" -Raw
    foreach($node in $doc.SelectNodes("//*[local-name()='Import']")){
        $value=$node.GetAttribute('Project').Replace('\','/')
        $prefix='$(NuGetPackageRoot)'
        if(-not $value.StartsWith($prefix,[StringComparison]::Ordinal)){throw 'IMPORT_ROOT'}
        $imports+=$value.Substring($prefix.Length).TrimStart('/')
    }
    if($doc.SelectNodes("//*[local-name()='UsingTask' or local-name()='Target' or local-name()='Exec' or local-name()='Choose']").Count){throw 'GENERATED_LOGIC'}
}
Assert-Set $imports $pins.expected_imports 'IMPORT_SET'
$native=Join-Path $packages ($pins.native.package+'/'+$pins.native.entry)
if((Get-FileHash -LiteralPath $native -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pins.native.sha256){throw 'NATIVE_CACHE'}

    $r.locked_restore='PASS';$r.stage='PUBLISH';$r.compile='STARTED'
    $out=Join-Path $scratch 'publish'
    $publishLog=RunDotnet 'publish' @('publish','RecoveryProof.csproj','--no-restore','--disable-build-servers','-c','Release','-r','win-x64','--self-contained','false','--output',$out,'--verbosity','minimal','-m:1','-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false','-p:TreatWarningsAsErrors=true','-p:UseSharedCompilation=false','-p:PublishSingleFile=false','-p:PublishTrimmed=false','-p:PublishReadyToRun=false','-p:UseAppHost=true')
    Need ($publishLog -notmatch '(?im)\bwarning\s+[A-Z]+\d+|\berror\s+[A-Z]+\d+') 'PUBLISH_DIAGNOSTICS'
    foreach($name in @('RecoveryProof.exe','RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json','e_sqlite3.dll','fixture.json','web/index.html','web/ui.css','web/ui.js')){
        Need (Test-Path -LiteralPath (Join-Path $out $name) -PathType Leaf) 'OUTPUT_MISSING'
    }
    Need ((FileHash (Join-Path $out 'e_sqlite3.dll') 'SHA256') -ceq $pins.native.sha256 -and (Get-FileHash -LiteralPath packages.lock.json -Algorithm SHA256).Hash -ceq $lock) 'OUTPUT_IDENTITY'
    foreach($name in @('fixture.json','web/index.html','web/ui.css','web/ui.js')){Need ((FileHash (Join-Path $out $name) 'SHA256') -ceq (FileHash (Join-Path $source $name) 'SHA256')) 'STATIC_OUTPUT'}
    foreach($item in @(Get-ChildItem -LiteralPath $out -Recurse -File -Force|Sort-Object FullName)){
        $null=SafePath $item.FullName
        $name=$item.FullName.Substring($out.Length+1).Replace('\','/')
        $r.outputs[$name]=FileHash $item.FullName 'SHA256'
    }
    CheckBudget
    $r.compile='PASS';$r.result='REVIEW_REQUIRED';$r.stage='COMPLETE'
}catch{
    $code=$_.Exception.Message
    $r.failure=if($code -cmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code}else{'CHECK_FAILED'}
}
$r.elapsed_ms=$clock.ElapsedMilliseconds
$r.completed_utc=[DateTimeOffset]::UtcNow.ToString("o")
$line='LAP_D235_COMPILE '+($r|ConvertTo-Json -Depth 8 -Compress)
if($ownsStage){try{[IO.File]::WriteAllText((Join-Path $scratch 'compile-receipt.json'),($r|ConvertTo-Json -Depth 8))}catch{$r.result='HELD';$r.failure='RECEIPT_WRITE';$line='LAP_D235_COMPILE '+($r|ConvertTo-Json -Depth 8 -Compress)}}
if($ownsStage){Set-Location -LiteralPath $originalLocation}
Write-Output $line
try{Set-Clipboard -Value $line}catch{}
}
