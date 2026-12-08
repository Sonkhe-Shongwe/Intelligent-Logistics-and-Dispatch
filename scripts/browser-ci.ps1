# D219/D220: browser-only or consolidated milestone, one shared audited compile.
param([ValidateSet('Browser','Milestone')][string]$Lane='Browser')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$expectedWorkflow=if($Lane -ceq 'Milestone'){'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/milestone-ci.yml@refs/heads/main'}else{'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/browser-ci.yml@refs/heads/main'}
if($env:GITHUB_WORKFLOW_REF -cne $expectedWorkflow){throw 'WORKFLOW_SCOPE'}
& (Join-Path $PSScriptRoot 'fast-ci.ps1') -Lane $Lane
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../src/LaPioche.Recovery')).Path
Set-Location -LiteralPath $root
if($Lane -ceq 'Browser'){
    python -B (Join-Path $PSScriptRoot 'stage-map.py') (Join-Path $root 'web/map-vendor')
    if($LASTEXITCODE -ne 0){throw 'MAP_DEPENDENCY_HELD'}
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
& $nodeExe --check (Join-Path $root 'ci-shell-browser.mjs')
if($LASTEXITCODE -ne 0){throw 'BROWSER_CONTROLLER_SYNTAX'}
foreach($webSource in @('web/ui.js','web/workspace-requests.js','web/workspace-projections.js','web/operational-map.mjs')){
    & $nodeExe --check (Join-Path $root $webSource)
    if($LASTEXITCODE -ne 0){throw "APPLICATION_JS_SYNTAX $webSource"}
    Write-Output "APPLICATION_JS_SYNTAX_PASS $webSource"
}
& $nodeExe (Join-Path $root 'workspace-requests.test.mjs')
if($LASTEXITCODE -ne 0){throw 'MX02_TRANSPORT_CONTRACT'}
& $nodeExe (Join-Path $root 'workspace-projections.test.mjs')
if($LASTEXITCODE -ne 0){throw 'MX02_PROJECTION_CONTRACT'}
& $nodeExe (Join-Path $root 'draft-queue.test.mjs')
if($LASTEXITCODE -ne 0){throw 'MX03_DRAFT_QUEUE_CONTRACT'}
Write-Output "D203_BROWSER_TOOLS chrome=$((Get-Item -LiteralPath $chrome).VersionInfo.ProductVersion) node=$nodeVersion"
$dotnet=Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
$env:LAP_D203_SYNTHETIC=if($Lane -ceq 'Milestone'){'LAP-D220-MILESTONE'}else{'LAP-D219-BROWSER'}
$env:LAP_D203_NODE=$nodeExe
$env:LAP_D203_NODE_VERSION=$nodeVersion
$env:LAP_D203_CHROME=$chrome
try {
    if($Lane -ceq 'Milestone'){
        & $dotnet 'bin/Release/net10.0/win-x64/RecoveryProof.dll' '--ci-synthetic'
        if($LASTEXITCODE -ne 0){throw "INTEGRATION_EXIT $LASTEXITCODE"}
        Write-Output 'MILESTONE_INTEGRATION_PASS'
    }
    & $dotnet 'bin/Release/net10.0/win-x64/RecoveryProof.dll' '--ci-shell'
    if($LASTEXITCODE -ne 0){throw "BROWSER_EXIT $LASTEXITCODE"}
    Write-Output 'BROWSER_CI_PASS physical=NOT_RUN independent_process=NOT_RUN'
    if($Lane -ceq 'Milestone'){
        Remove-Item Env:LAP_D203_SYNTHETIC -ErrorAction Stop
        $env:LAP_D208_PROCESS='LAP-D220-MILESTONE-PROCESS'
        & $dotnet 'bin/Release/net10.0/win-x64/RecoveryProof.dll' '--ci-process-parent'
        if($LASTEXITCODE -ne 0){throw "PROCESS_EXIT $LASTEXITCODE"}
        Write-Output 'MILESTONE_CI_PASS physical=NOT_RUN formal_acceptance=UNCHANGED'
    }
} finally {
    Remove-Item Env:LAP_D203_SYNTHETIC,Env:LAP_D203_NODE,Env:LAP_D203_NODE_VERSION,Env:LAP_D203_CHROME,Env:LAP_D208_PROCESS -ErrorAction SilentlyContinue
}
