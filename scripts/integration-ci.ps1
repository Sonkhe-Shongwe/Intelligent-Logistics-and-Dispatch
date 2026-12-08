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
    if($request.request_id -ceq 'INTEGRATION-CI-04'){$env:LAP_D236_TOKEN_QUERY='INTEGRATION-CI-04'}
    & $dotnet 'bin/Release/net10.0/win-x64/RecoveryProof.dll' '--ci-synthetic'
    if($LASTEXITCODE -ne 0){throw "INTEGRATION_EXIT $LASTEXITCODE"}
    if($request.request_id -ceq 'INTEGRATION-CI-24'){
        $sampler=Join-Path $PSScriptRoot 'measure-target-workload.ps1'
        $tokens=$null;$errors=$null
        [void][System.Management.Automation.Language.Parser]::ParseFile($sampler,[ref]$tokens,[ref]$errors)
        if(@($errors).Count -ne 0){throw 'TARGET_SAMPLER_PARSE'}
        $samples=@(& $sampler -Stage Baseline -Seconds 10 -Interval 5)
        if(@($samples|Where-Object {$_ -like 'PERF_HELD*'}).Count -ne 0){throw 'TARGET_SAMPLER_HELD'}
        $rows=@($samples|Where-Object {$_ -like 'PERF_SAMPLE *'}|ForEach-Object {$_.Substring(12)|ConvertFrom-Json})
        if($rows.Count -lt 2 -or @($samples|Where-Object {$_ -like 'PERF_CAPTURE_COMPLETE stage=Baseline * acceptance=NOT_EVALUATED'}).Count -ne 1){throw 'TARGET_SAMPLER_COUNT'}
        foreach($row in $rows){
            if($row.stage -cne 'Baseline' -or $row.availableBytes -le 0 -or $row.committedBytes -le 0 -or $row.commitLimitBytes -lt $row.committedBytes -or $row.host.observed -gt $row.host.discovered -or $row.browser.observed -gt $row.browser.discovered -or $row.pagesInputPerSecond -lt 0 -or $row.pagesOutputPerSecond -lt 0){throw 'TARGET_SAMPLER_NUMERIC'}
        }
        Write-Output 'TARGET_SAMPLER_PASS parser=PASS numeric=PASS physical=NOT_RUN'
    }
    if($request.request_id -ceq 'INTEGRATION-CI-04'){Write-Output 'INTEGRATION_CI_PASS physical=NOT_RUN browser=NOT_RUN independent_process=NOT_RUN'}
    else{Write-Output 'INTEGRATION_CI_PASS physical=NOT_RUN browser=NOT_RUN independent_process=PASS'}
} finally {
    Remove-Item Env:LAP_D236_TOKEN_QUERY -ErrorAction SilentlyContinue
    Remove-Item Env:LAP_D203_SYNTHETIC -ErrorAction SilentlyContinue
}
