# D219: existing browser-only synthetic suite, no dependency acquisition beyond shared compile.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:GITHUB_WORKFLOW_REF -cne 'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/browser-ci.yml@refs/heads/main'){throw 'WORKFLOW_SCOPE'}
& (Join-Path $PSScriptRoot 'fast-ci.ps1') -Lane Browser
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../src/LaPioche.Recovery')).Path
Set-Location -LiteralPath $root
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
& $nodeExe --check (Join-Path $root 'ci-shell-browser.mjs')
if($LASTEXITCODE -ne 0){throw 'BROWSER_CONTROLLER_SYNTAX'}
Write-Output "D203_BROWSER_TOOLS chrome=$((Get-Item -LiteralPath $chrome).VersionInfo.ProductVersion) node=$nodeVersion"
$dotnet=Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
$env:LAP_D203_SYNTHETIC='LAP-D219-BROWSER'
$env:LAP_D203_NODE=$nodeExe
$env:LAP_D203_NODE_VERSION=$nodeVersion
$env:LAP_D203_CHROME=$chrome
try {
    & $dotnet 'bin/Release/net10.0/win-x64/RecoveryProof.dll' '--ci-shell'
    if($LASTEXITCODE -ne 0){throw "BROWSER_EXIT $LASTEXITCODE"}
    Write-Output 'BROWSER_CI_PASS physical=NOT_RUN independent_process=NOT_RUN'
} finally {
    Remove-Item Env:LAP_D203_SYNTHETIC,Env:LAP_D203_NODE,Env:LAP_D203_NODE_VERSION,Env:LAP_D203_CHROME -ErrorAction SilentlyContinue
}
