# D217/D218: shared compile-only lane; never launches application.
param([ValidateSet('Fast','Integration','Browser','Milestone')][string]$Lane='Fast')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or $env:RUNNER_OS -cne 'Windows' -or $env:RUNNER_ARCH -cne 'X64' -or $env:GITHUB_RUN_ATTEMPT -cne '1' -or $env:GITHUB_REPOSITORY -cne 'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch' -or $env:GITHUB_REF -cne 'refs/heads/main'){throw 'CI_SCOPE'}
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $root
$head=(& git rev-parse HEAD)
if($LASTEXITCODE -ne 0 -or $head -cne $env:EXPECTED_HEAD -or $head -cne $env:GITHUB_SHA){throw 'SOURCE_SHA'}
$expectedWorkflow=if($Lane -ceq 'Milestone'){'milestone-ci.yml'}elseif($Lane -ceq 'Browser'){'browser-ci.yml'}elseif($Lane -ceq 'Integration'){'integration-ci.yml'}else{'fast-ci.yml'}
if($env:GITHUB_WORKFLOW_REF -cne "$($env:GITHUB_REPOSITORY)/.github/workflows/$expectedWorkflow@refs/heads/main"){throw 'WORKFLOW_SCOPE'}
$requestPath=if($Lane -ceq 'Milestone'){'docs/continuation/MILESTONE_CI_REQUEST.json'}elseif($Lane -ceq 'Browser'){'docs/continuation/BROWSER_CI_REQUEST.json'}elseif($Lane -ceq 'Integration'){'docs/continuation/INTEGRATION_CI_REQUEST.json'}else{'docs/continuation/FAST_CI_REQUEST.json'}
$authority=if($Lane -ceq 'Milestone'){'D-220'}elseif($Lane -ceq 'Browser'){'D-219'}elseif($Lane -ceq 'Integration'){'D-218'}else{'D-217'}
$pattern=if($Lane -ceq 'Milestone'){'^MILESTONE-CI-[0-9]{2,}$'}elseif($Lane -ceq 'Browser'){'^BROWSER-CI-[0-9]{2,}$'}elseif($Lane -ceq 'Integration'){'^INTEGRATION-CI-[0-9]{2,}$'}else{'^FAST-CI-[0-9]{2,}$'}
$request=Get-Content -LiteralPath $requestPath -Raw | ConvertFrom-Json
if($request.authority -cne $authority -or $request.request_id -cnotmatch $pattern -or $request.source_basis -cnotmatch '^[0-9a-f]{40}$' -or $request.source_tree -cnotmatch '^[0-9a-f]{40}$'){throw 'REQUEST_IDENTITY'}
& git merge-base --is-ancestor $request.source_basis HEAD
if($LASTEXITCODE -ne 0){throw 'SOURCE_ANCESTRY'}
$basisTree=(& git rev-parse "$($request.source_basis):src/LaPioche.Recovery")
if($LASTEXITCODE -ne 0 -or $basisTree -cne $request.source_tree){throw 'REVIEWED_SOURCE_TREE'}
$actualTree=(& git rev-parse 'HEAD:src/LaPioche.Recovery')
if($LASTEXITCODE -ne 0 -or $actualTree -cne $request.source_tree){throw 'SOURCE_TREE'}
$protected=@{
'ci-pins.json'='15fee3ea0b4896dd9c95912da9402ad75b9bf579'
'ci.NuGet.Config'='69b7905f120418f49aec8564e39ec572814d4a7b'
'global.json'='1f4a1376689ff600b99a16acaeba110dcd8daf0b'
'packages.lock.json'='914b02a5e07b4ad73a883809ca7ea3318b213369'
'Directory.Solution.targets'='b7a656194d8bae15d353077355865b5bf7149ca6'
'RecoveryProof.csproj'='c725a57c8afe6ebd8c47c31c98bf03115b893961'
'RecoveryProof.sln'='63a442acf3806cf64c9c4aeaf2fde60764caea7a'
}
foreach($name in $protected.Keys){
    $actual=(& git rev-parse "HEAD:src/LaPioche.Recovery/$name")
    if($LASTEXITCODE -ne 0 -or $actual -cne $protected[$name]){throw "PROTECTED_BUILD_INPUT $name"}
}
Write-Output "FAST_CI_SOURCE $head tree=$actualTree request=$($request.request_id)"
# D238/D240 focused validation: no restore, compile or application execution.
# D257 focused offline Python proof validation, no provider or application invocation.
if($Lane -ceq 'Fast' -and $request.request_id -ceq 'FAST-CI-06'){
    if($request.proof_tree -cnotmatch '^[0-9a-f]{40}
if($Lane -ceq 'Fast' -and $request.request_id -ceq 'FAST-CI-05'){
    & (Join-Path $root 'scripts/test-development-publish-validator.ps1')
    return
}
Set-Location -LiteralPath (Join-Path $root 'src/LaPioche.Recovery')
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
$scratch=Join-Path $env:RUNNER_TEMP 'fast-ci-build'
if(Test-Path -LiteralPath $scratch){throw 'SCRATCH_EXISTS'}
New-Item -ItemType Directory -Path $scratch | Out-Null
try {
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
# Revalidate current core publication for the consolidated MX-07 handoff.
if($Lane -ceq 'Integration' -and ($request.request_id -ceq 'INTEGRATION-CI-20' -or $request.request_id -ceq 'INTEGRATION-CI-23' -or $request.request_id -ceq 'INTEGRATION-CI-24' -or $request.request_id -ceq 'INTEGRATION-CI-26' -or $request.request_id -ceq 'INTEGRATION-CI-27' -or $request.request_id -ceq 'INTEGRATION-CI-28')){
    $candidate=Join-Path $scratch 'publish-candidate'
    Invoke-Checked $dotnet @('publish','RecoveryProof.csproj','--no-restore','--disable-build-servers','-c','Release','-r','win-x64','--self-contained','false','--output',$candidate,'-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false')
    $validator=Join-Path $root 'scripts/validate-development-publish.ps1'
    $windowsPS=Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
    Invoke-Checked $windowsPS @('-NoProfile','-NonInteractive','-File',$validator,'-Candidate',$candidate)
    if((Get-FileHash -LiteralPath (Join-Path $candidate 'e_sqlite3.dll') -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pins.native.sha256){throw 'PUBLISH_NATIVE_HASH'}
    Write-Output 'P6_PUBLISH_PASS framework_dependent=win-x64 core_content=verified native=verified physical=NOT_RUN'
    if($request.request_id -ceq 'INTEGRATION-CI-27' -or $request.request_id -ceq 'INTEGRATION-CI-28'){
        & (Join-Path $root 'scripts/audit-core-publish-inventory.ps1') -Candidate $candidate -Source (Get-Location).Path -PackageRoot $env:NUGET_PACKAGES
    }
}
Write-Output 'D203_COMPILE_PASS host_started=false physical_acceptance=NOT_RUN'
Write-Output 'FAST_CI_COMPILE_PASS runtime=NOT_RUN unit_tests=NOT_RUN physical=NOT_RUN'
} finally {
    Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction Stop
    if(Test-Path -LiteralPath $scratch){throw 'BUILD_SCRATCH_CLEANUP'}
    Write-Output 'FAST_CI_BUILD_CLEANUP verified'
}
){throw 'D257_PROOF_TREE'}
    $actualProof=(& git rev-parse 'HEAD:proofs/m0')
    if($LASTEXITCODE -ne 0 -or $actualProof -cne $request.proof_tree){throw 'D257_PROOF_TREE'}
    $basisProof=(& git rev-parse "$($request.source_basis):proofs/m0")
    if($LASTEXITCODE -ne 0 -or $basisProof -cne $actualProof){throw 'D257_PROOF_BASIS'}
    $env:PYTHONUTF8='1'
    $manifest=Get-Content -LiteralPath 'proofs/m0/hei_d257_ordered_tour_contract.json' -Raw | ConvertFrom-Json
    if($manifest.mode -cne 'APPROVED_PREPARATION_NOT_ACTIVATED'){throw 'D257_NOT_INACTIVE'}
    Write-Output "D257_PROOF_SOURCE $head tree=$actualProof"
    & python -B proofs/m0/hei_d257_ordered_tour.py
    if($LASTEXITCODE -ne 0){throw 'D257_OFFLINE_TESTS'}
    & python -B proofs/m0/hei_d257_ordered_tour.py --pins
    if($LASTEXITCODE -ne 0){throw 'D257_PINS'}
    Write-Output 'D257_OFFLINE_PASS provider_requests=0 app_started=false'
    return
}

if($Lane -ceq 'Fast' -and $request.request_id -ceq 'FAST-CI-05'){
    & (Join-Path $root 'scripts/test-development-publish-validator.ps1')
    return
}
Set-Location -LiteralPath (Join-Path $root 'src/LaPioche.Recovery')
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
$scratch=Join-Path $env:RUNNER_TEMP 'fast-ci-build'
if(Test-Path -LiteralPath $scratch){throw 'SCRATCH_EXISTS'}
New-Item -ItemType Directory -Path $scratch | Out-Null
try {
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
# Revalidate current core publication for the consolidated MX-07 handoff.
if($Lane -ceq 'Integration' -and ($request.request_id -ceq 'INTEGRATION-CI-20' -or $request.request_id -ceq 'INTEGRATION-CI-23' -or $request.request_id -ceq 'INTEGRATION-CI-24' -or $request.request_id -ceq 'INTEGRATION-CI-26' -or $request.request_id -ceq 'INTEGRATION-CI-27' -or $request.request_id -ceq 'INTEGRATION-CI-28')){
    $candidate=Join-Path $scratch 'publish-candidate'
    Invoke-Checked $dotnet @('publish','RecoveryProof.csproj','--no-restore','--disable-build-servers','-c','Release','-r','win-x64','--self-contained','false','--output',$candidate,'-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false')
    $validator=Join-Path $root 'scripts/validate-development-publish.ps1'
    $windowsPS=Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
    Invoke-Checked $windowsPS @('-NoProfile','-NonInteractive','-File',$validator,'-Candidate',$candidate)
    if((Get-FileHash -LiteralPath (Join-Path $candidate 'e_sqlite3.dll') -Algorithm SHA256).Hash.ToLowerInvariant() -cne $pins.native.sha256){throw 'PUBLISH_NATIVE_HASH'}
    Write-Output 'P6_PUBLISH_PASS framework_dependent=win-x64 core_content=verified native=verified physical=NOT_RUN'
    if($request.request_id -ceq 'INTEGRATION-CI-27' -or $request.request_id -ceq 'INTEGRATION-CI-28'){
        & (Join-Path $root 'scripts/audit-core-publish-inventory.ps1') -Candidate $candidate -Source (Get-Location).Path -PackageRoot $env:NUGET_PACKAGES
    }
}
Write-Output 'D203_COMPILE_PASS host_started=false physical_acceptance=NOT_RUN'
Write-Output 'FAST_CI_COMPILE_PASS runtime=NOT_RUN unit_tests=NOT_RUN physical=NOT_RUN'
} finally {
    Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction Stop
    if(Test-Path -LiteralPath $scratch){throw 'BUILD_SCRATCH_CLEANUP'}
    Write-Output 'FAST_CI_BUILD_CLEANUP verified'
}
