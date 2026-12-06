# D228: Administrator compile only; no application start.
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{40}$')][string]$ExpectedHead)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
& {
$r=[ordered]@{id='LAP-D228-LOCAL-COMPILE-01';result='HELD';source_head=$null;source_sha=$null;source_tree=$null;stage='ADMISSION';admin=$false;archive_count=0;archive_bytes=0;build_document_count=0;native_hash_match=$false;fresh_audit='NOT_RUN';locked_restore='NOT_RUN';compile='NOT_RUN';outputs=[ordered]@{};staging_peak_bytes=0;elapsed_ms=0;last_exit=$null;historical_exit='UNKNOWN_PRESERVED';historical_current_safety='DEFERRED_BEFORE_RUNTIME';ordinary_browser_trust='NOT_RUN';host_started=$false;physical='NOT_RUN';additional_expenditure_zar=0}
$ownsStage=$false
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
function G([string[]]$argv){$o=@(& $git -C $repo @argv);Need ($LASTEXITCODE -eq 0) 'GIT_FAILED';$o}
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
    $repo=SafePath (Split-Path -Parent $PSScriptRoot)
    $git=(Get-Command git.exe -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
    Need ($env:GIT_CONFIG_PARAMETERS -ceq "'filter.lfs.clean=' 'filter.lfs.smudge=' 'filter.lfs.process=' 'filter.lfs.required=false'") 'LFS_ISOLATION'
    foreach($key in @('clean','smudge','process','required')){
        $value=@(G @('config','--get',('filter.lfs.'+$key))) -join ''
        $want=if($key -ceq 'required'){'false'}else{''}
        Need ($value -ceq $want) 'LFS_EFFECTIVE_CONFIG'
    }
    Need ((G @('rev-parse','HEAD')) -ceq $ExpectedHead) 'SOURCE_HEAD'
    $r.source_head=$ExpectedHead
    Need ((G @('symbolic-ref','--short','HEAD')) -ceq 'main') 'BRANCH'
    Need (@(G @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'DIRTY'
    $marker=Get-Content -LiteralPath (Join-Path $repo 'docs\engineering\D228_LOCAL_COMPILE_01_WRITE_AHEAD.json') -Raw|ConvertFrom-Json
    $state=Get-Content -LiteralPath (Join-Path $repo 'CONTINUATION_STATE.json') -Raw|ConvertFrom-Json
    Need ($marker.id -ceq $r.id -and $state.operation.id -ceq $r.id) 'WA_OPERATION_ID'
    Need ($marker.authority -ceq 'D-228' -and $state.operation.authority -ceq $marker.authority) 'WA_AUTHORITY'
    Need ($marker.state -ceq 'ISSUED' -and $state.operation.state -ceq 'ISSUED') 'WA_STATE'
    Need ($marker.execution_issued -eq $true -and $state.operation.execution_issued -eq $true) 'WA_ISSUED'
    Need ($null -eq $marker.consumed -and $null -eq $state.operation.consumed) 'WA_CONSUMED'
    Need ($state.operation.source_sha -ceq $marker.source_sha -and (G @('rev-parse','HEAD^')) -ceq $marker.source_sha) 'WA_SOURCE'
    Need ($state.operation.source_tree -ceq $marker.source_tree) 'WA_SOURCE_TREE'
    Need ($marker.script_path -ceq 'scripts/local-compile-d228.ps1' -and $state.operation.script_path -ceq $marker.script_path -and $state.operation.script_blob -ceq $marker.script_blob) 'WA_SCRIPT_BINDING'
    Need ((G @('rev-parse',($marker.source_sha+':src/LaPioche.Recovery'))) -ceq $marker.source_tree) 'SOURCE_TREE'
    $r.source_sha=$marker.source_sha;$r.source_tree=$marker.source_tree
    Need ((G @('rev-parse','HEAD:scripts/local-compile-d228.ps1')) -ceq $marker.script_blob -and (G @('hash-object','--','scripts/local-compile-d228.ps1')) -ceq $marker.script_blob) 'SCRIPT_BLOB'
    $local=SafePath ([Environment]::GetFolderPath('LocalApplicationData'))
    $scratch=SafePath (Join-Path $local 'LaPioche_D228_LocalCompile_01')
    Need (-not (Test-Path -LiteralPath $scratch)) 'STAGING_EXISTS'
    Need ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($local)).AvailableFreeSpace -ge 2GB) 'FREE_SPACE'
    $acl=Get-Acl -LiteralPath $local
    Need ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -eq $sid) 'LOCAL_OWNER'
    Need (@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])|Where-Object {$_.AccessControlType -eq 'Allow' -and $_.IdentityReference.Value -notin @($sid,'S-1-5-18','S-1-5-32-544') -and ($_.FileSystemRights -band [Security.AccessControl.FileSystemRights]::Write)}).Count -eq 0) 'LOCAL_WRITE_ACL'
    New-Item -ItemType Directory -Path $scratch|Out-Null;$ownsStage=$true
    $r.stage='SOURCE'
    $zip=Join-Path $scratch 'source.zip'
    $null=G @('-c','core.autocrlf=false','-c','core.eol=lf','archive','--format=zip',("--output="+$zip),$marker.source_sha,'src/LaPioche.Recovery')
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($zip,$scratch)
    $source=SafePath (Join-Path $scratch 'src\LaPioche.Recovery')
    $expectedFiles=@($marker.source_files.PSObject.Properties)
    $actualFiles=@(Get-ChildItem -LiteralPath $source -File -Recurse -Force|ForEach-Object {$_.FullName.Substring($source.Length+1).Replace('\','/')})
    Assert-Set $actualFiles @($expectedFiles.Name) 'SOURCE_FILES'
    foreach($entry in $expectedFiles){
        if((Blob (SafePath (Join-Path $source $entry.Name))) -cne $entry.Value){
            $r.source_mismatch_file=$entry.Name
            throw 'SOURCE_BYTES'
        }
    }
    Need ((Blob (Join-Path $source 'ci-pins.json')) -ceq $marker.pins_blob) 'PINS'
    Need ((Get-Content -LiteralPath (Join-Path $source 'LocalRecoveryAdmission.cs') -Raw).Contains('d.CompileOperation=="LAP-D228-LOCAL-COMPILE-01"')) 'SUCCESSOR_BINDING'
    Need ((Get-Content -LiteralPath (Join-Path $source 'Program.cs') -Raw).Contains('static bool SourceOnly()=>true')) 'LOCAL_GUARD'
    Need ((Get-Content -LiteralPath (Join-Path $source 'Program.cs') -Raw).Contains('if(LocalRecoveryEntry.IsFixedRoute(args))return await LocalRecoveryEntry.Dispatch(args);')) 'FIXED_LOCAL_ROUTE'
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
$line='LAP_D228_COMPILE '+($r|ConvertTo-Json -Depth 8 -Compress)
if($ownsStage){try{[IO.File]::WriteAllText((Join-Path $scratch 'compile-receipt.json'),($r|ConvertTo-Json -Depth 8))}catch{$r.result='HELD';$r.failure='RECEIPT_WRITE';$line='LAP_D228_COMPILE '+($r|ConvertTo-Json -Depth 8 -Compress)}}
if($ownsStage){Set-Location -LiteralPath $repo}
Write-Output $line
try{Set-Clipboard -Value $line}catch{}
}
