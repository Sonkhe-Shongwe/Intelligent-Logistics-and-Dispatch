# D-203: conventional disposable CI build followed by guarded synthetic loopback tests.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or $env:RUNNER_OS -cne 'Windows' -or $env:RUNNER_ARCH -cne 'X64' -or $env:GITHUB_RUN_ATTEMPT -cne '1' -or $env:GITHUB_REPOSITORY -cne 'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch' -or $env:GITHUB_REF -cne 'refs/heads/qa/d205-p1-integration-01'){throw 'CI_SCOPE'}
Set-Location -LiteralPath $PSScriptRoot
function Invoke-Checked([string]$exe,[string[]]$argv) {
    & $exe @argv
    if($LASTEXITCODE -ne 0){throw "Command failed (exit $LASTEXITCODE): $exe"}
}
function Assert-Set($actual,$expected,[string]$label) {
    if(@(Compare-Object @($actual|Sort-Object -Unique) @($expected|Sort-Object -Unique) -CaseSensitive).Count -ne 0){throw "$label mismatch"}
}
function Raw-Sha512([string]$path) {
    $hex=(Get-FileHash -LiteralPath $path -Algorithm SHA512).Hash
    return [Convert]::ToBase64String([Convert]::FromHexString($hex))
}
$chrome=Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
$nodeExe=(Get-Command node.exe -CommandType Application -ErrorAction Stop).Source
if(-not (Test-Path -LiteralPath $chrome -PathType Leaf)){throw 'CHROME_MISSING'}
if((Get-AuthenticodeSignature -LiteralPath $chrome).Status -ne 'Valid'){throw 'CHROME_SIGNATURE'}
$nodeVersion=& $nodeExe --version
if($LASTEXITCODE -ne 0){throw 'NODE_VERSION_COMMAND'}
Write-Output "D203_NODE_VERSION $nodeVersion"
if($nodeVersion -notmatch '^v(22|24)\.(\d+)\.\d+$'){throw 'NODE_LTS_UNAVAILABLE'}
if($Matches[1] -eq '22' -and [int]$Matches[2] -lt 15){throw 'NODE_WEBSOCKET_VERSION'}
& $nodeExe -e "if(typeof WebSocket!=='function'||typeof fetch!=='function'||typeof AbortSignal.timeout!=='function')process.exit(1)"
if($LASTEXITCODE -ne 0){throw 'NODE_WEBSOCKET_CAPABILITY'}
& $nodeExe --check (Join-Path $PSScriptRoot 'ci-shell-browser.mjs')
if($LASTEXITCODE -ne 0){throw 'BROWSER_CONTROLLER_SYNTAX'}
Write-Output "D203_BROWSER_TOOLS chrome=$((Get-Item -LiteralPath $chrome).VersionInfo.ProductVersion) node=$nodeVersion"
$pins=Get-Content -LiteralPath ci-pins.json -Raw | ConvertFrom-Json
$dotnet=Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
if((Get-AuthenticodeSignature -LiteralPath $dotnet).Status -ne 'Valid'){throw 'DOTNET_SIGNATURE'}
if((& $dotnet --version) -cne $pins.sdk -or $LASTEXITCODE -ne 0){throw 'SDK_VERSION'}
$runtimes=@(& $dotnet --list-runtimes)
if($LASTEXITCODE -ne 0 -or -not ($runtimes -match '^Microsoft.NETCore.App 10\.0\.15 ') -or -not ($runtimes -match '^Microsoft.AspNetCore.App 10\.0\.15 ')){throw 'RUNTIME_VERSION'}
Write-Output "D203_PLATFORM sdk=$($pins.sdk) runtime=$($pins.runtime) image=$env:ImageVersion"
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:DOTNET_GENERATE_ASPNET_CERTIFICATE='false'
$env:DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
$env:NUGET_CERT_REVOCATION_MODE='online'
$env:MSBUILDDISABLENODEREUSE='1'
$scratch=Join-Path $env:RUNNER_TEMP 'd205-p1-integration-01-build'
if(Test-Path -LiteralPath $scratch){throw 'SCRATCH_EXISTS'}
New-Item -ItemType Directory -Path $scratch | Out-Null
$env:NUGET_PACKAGES=Join-Path $scratch 'packages'
$env:NUGET_HTTP_CACHE_PATH=Join-Path $scratch 'http'
$env:NUGET_PLUGINS_CACHE_PATH=Join-Path $scratch 'plugins'
$env:NUGET_SCRATCH=Join-Path $scratch 'nuget-scratch'
$env:DOTNET_CLI_HOME=Join-Path $scratch 'cli'
$feed=Join-Path $scratch 'feed'
New-Item -ItemType Directory -Path $feed | Out-Null
if($pins.packages.Count -ne 13){throw 'PACKAGE_COUNT'}
foreach($p in $pins.packages){
    if($p.id -cnotmatch '^[a-z0-9._-]+$' -or $p.version -cnotmatch '^\d+\.\d+\.\d+$'){throw 'PACKAGE_ID'}
    $name="$($p.id).$($p.version).nupkg"
    $path=Join-Path $feed $name
    $url="https://api.nuget.org/v3-flatcontainer/$($p.id)/$($p.version)/$name"
    Invoke-Checked 'curl.exe' @('--fail','--silent','--show-error','--proto','=https','--max-time','90','--max-filesize',([string]$p.bytes),'--output',$path,$url)
    if((Get-Item -LiteralPath $path).Length -ne $p.bytes -or (Raw-Sha512 $path) -cne $p.raw_sha512){throw "PACKAGE_HASH $($p.id)"}
    Write-Output "D203_PACKAGE $($p.id) $($p.version) verified"
}
$config=Join-Path $scratch 'NuGet.Config'
Copy-Item -LiteralPath ci.NuGet.Config -Destination $config
$lock=(Get-FileHash -LiteralPath packages.lock.json -Algorithm SHA256).Hash
# The fresh cache, force restore, explicit audit source and solution-level target enforce audit completeness.
Invoke-Checked $dotnet @('restore','RecoveryProof.sln','--configfile',$config,'--packages',$env:NUGET_PACKAGES,'--locked-mode','--force','--no-http-cache','--disable-parallel','--disable-build-servers','--verbosity','minimal','-p:NuGetAudit=true','-p:NuGetAuditMode=all','-p:NuGetAuditLevel=low','-p:TreatWarningsAsErrors=true','-p:RestoreIgnoreFailedSources=false','-p:RestoreFallbackFolders=','-p:RestoreAdditionalProjectSources=','-p:RestoreAdditionalProjectFallbackFolders=','-p:ImportProjectExtensionProps=false','-p:ImportProjectExtensionTargets=false','-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false')
if((Get-FileHash -LiteralPath packages.lock.json -Algorithm SHA256).Hash -cne $lock){throw 'LOCK_CHANGED'}
$assets=Get-Content -LiteralPath obj/project.assets.json -Raw | ConvertFrom-Json -AsHashtable
$expected=@($pins.packages|ForEach-Object{"$($_.id)/$($_.version)"})
Assert-Set @($assets.libraries.Keys|ForEach-Object{$_.ToLowerInvariant()}) $expected 'LOCKED_GRAPH'
Assert-Set @($assets.targets.Keys) @('net10.0','net10.0/win-x64') 'TARGET_GRAPH'
foreach($p in $pins.packages){
    $dir=Join-Path $env:NUGET_PACKAGES "$($p.id)/$($p.version)"
    $name="$($p.id).$($p.version).nupkg"
    $meta=Get-Content -LiteralPath (Join-Path $dir '.nupkg.metadata') -Raw | ConvertFrom-Json
    if((Raw-Sha512 (Join-Path $dir $name)) -cne $p.raw_sha512 -or $meta.contentHash -cne $p.content_sha512){throw "CACHE_IDENTITY $($p.id)"}
}
foreach($d in $pins.reviewed_build_documents.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path $env:NUGET_PACKAGES $d.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $d.Value){throw "BUILD_DOCUMENT $($d.Name)"}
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
$native=Join-Path $env:NUGET_PACKAGES ($pins.native.package+'/'+$pins.native.entry)
if((Get-FileHash -LiteralPath $native -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pins.native.sha256){throw 'NATIVE_CACHE'}
Write-Output 'D203_RESTORE_PASS packages=13 documents=9 imports=2 native=verified'
Invoke-Checked $dotnet @('build','RecoveryProof.csproj','--no-restore','--disable-build-servers','-c','Release','--verbosity','minimal','-m:1','-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false','-p:TreatWarningsAsErrors=true','-p:UseSharedCompilation=false')
$out='bin/Release/net10.0/win-x64'
foreach($name in @('RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json','e_sqlite3.dll')){
    $path=Join-Path $out $name
    if(-not (Test-Path -LiteralPath $path -PathType Leaf)){throw "OUTPUT_MISSING $name"}
    Write-Output "D203_OUTPUT $name $((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant())"
}
if((Get-FileHash -LiteralPath (Join-Path $out 'e_sqlite3.dll') -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pins.native.sha256){throw 'NATIVE_OUTPUT'}
if((Get-FileHash -LiteralPath packages.lock.json -Algorithm SHA256).Hash -cne $lock){throw 'LOCK_CHANGED'}
Write-Output 'D203_COMPILE_PASS host_started=false physical_acceptance=NOT_RUN'
$env:LAP_D203_SYNTHETIC='LAP-D205-P1-INTEGRATION-01'
$env:LAP_D203_CHROME=$chrome
if(-not (Test-Path -LiteralPath $nodeExe -PathType Leaf) -or [IO.Path]::GetFileName($nodeExe) -ine 'node.exe'){throw 'NODE_EXECUTABLE_BOUNDARY'}
$confirmedNodeVersion=& $nodeExe --version
if($LASTEXITCODE -ne 0 -or $confirmedNodeVersion -cne $nodeVersion){throw 'NODE_EXECUTABLE_CHANGED'}
$env:LAP_D203_NODE=$nodeExe
$env:LAP_D203_NODE_VERSION=$nodeVersion
Write-Output 'D203_NODE_HANDOFF verified'
try {
    Invoke-Checked $dotnet @((Join-Path $out 'RecoveryProof.dll'),'--ci-synthetic')
    Invoke-Checked $dotnet @((Join-Path $out 'RecoveryProof.dll'),'--ci-shell')
} finally {
    Remove-Item Env:LAP_D203_SYNTHETIC,Env:LAP_D203_CHROME,Env:LAP_D203_NODE,Env:LAP_D203_NODE_VERSION -ErrorAction SilentlyContinue
}
