# D218: existing non-browser synthetic integration suite only.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:GITHUB_WORKFLOW_REF -cne 'Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/integration-ci.yml@refs/heads/main'){throw 'WORKFLOW_SCOPE'}
& (Join-Path $PSScriptRoot 'fast-ci.ps1') -Lane Integration
$root=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../src/LaPioche.Recovery')).Path
Set-Location -LiteralPath $root
$dotnet=Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
$env:LAP_D203_SYNTHETIC='LAP-D218-INTEGRATION'
$request=Get-Content -LiteralPath '../../docs/continuation/INTEGRATION_CI_REQUEST.json' -Raw|ConvertFrom-Json
try {
    if($request.request_id -ceq 'INTEGRATION-CI-03'){$env:LAP_D236_TOKEN_QUERY='INTEGRATION-CI-03'}
    & $dotnet 'bin/Release/net10.0/win-x64/RecoveryProof.dll' '--ci-synthetic'
    if($LASTEXITCODE -ne 0){throw "INTEGRATION_EXIT $LASTEXITCODE"}
    Write-Output 'INTEGRATION_CI_PASS physical=NOT_RUN browser=NOT_RUN independent_process=NOT_RUN'
} finally {
    Remove-Item Env:LAP_D236_TOKEN_QUERY -ErrorAction SilentlyContinue
    Remove-Item Env:LAP_D203_SYNTHETIC -ErrorAction SilentlyContinue
}
