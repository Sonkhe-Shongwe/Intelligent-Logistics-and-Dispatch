# Focused test: disposable placeholder binaries, exact source web files, no application build.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$PSNativeCommandUseErrorActionPreference=$false
if($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_OS -cne 'Windows' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or $env:GITHUB_RUN_ATTEMPT -cne '1'){throw 'VALIDATOR_TEST_SCOPE'}
$root=Join-Path $env:RUNNER_TEMP ('publish-validator-'+[Guid]::NewGuid().ToString('N'))
$source=Join-Path $PSScriptRoot '../src/LaPioche.Recovery'
$validator=Join-Path $PSScriptRoot 'validate-development-publish.ps1'
$windowsPS=Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
function Assert-Case([string]$label,[int]$expectedCode,[string]$expectedText){
    # Same ordinary Windows PowerShell -File boundary used by Build.bat.
    $output=@(& $windowsPS -NoProfile -NonInteractive -File $validator -Candidate $root 2>&1)
    $actual=$LASTEXITCODE
    $message=($output|ForEach-Object{[string]$_}) -join [Environment]::NewLine
    Write-Output "P6_VALIDATOR_CASE $label expected=$expectedCode actual=$actual message=$message"
    if($actual -ne $expectedCode -or $message -cne $expectedText){throw "VALIDATOR_CASE_FAILED $label"}
}
New-Item -ItemType Directory -Path (Join-Path $root 'web') -ErrorAction Stop|Out-Null
try{
    foreach($name in @('RecoveryProof.exe','RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json','e_sqlite3.dll')){
        [IO.File]::WriteAllBytes((Join-Path $root $name),[byte[]]@(1))
    }
    foreach($name in @('fixture.json','web/index.html','web/ui.css','web/ui.js','web/workspace-requests.js','web/workspace-projections.js','web/operational-map.mjs')){
        Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path $root $name)
    }
    Assert-Case 'complete' 0 'PUBLISH_LAYOUT_PASS core=5 content=7'
    $map=Join-Path $root 'web/operational-map.mjs'
    Move-Item -LiteralPath $map -Destination ($map+'.held')
    Assert-Case 'missing' 1 'PUBLISH_HELD missing web/operational-map.mjs'
    Move-Item -LiteralPath ($map+'.held') -Destination $map
    $exe=Join-Path $root 'RecoveryProof.exe'
    [IO.File]::WriteAllBytes($exe,[byte[]]@())
    Assert-Case 'empty' 1 'PUBLISH_HELD empty RecoveryProof.exe'
    [IO.File]::WriteAllBytes($exe,[byte[]]@(1))
    [IO.File]::AppendAllText($map,' ')
    Assert-Case 'modified' 1 'PUBLISH_HELD content mismatch web/operational-map.mjs'
    Copy-Item -LiteralPath (Join-Path $source 'web/operational-map.mjs') -Destination $map -Force
    Assert-Case 'restored' 0 'PUBLISH_LAYOUT_PASS core=5 content=7'
    Write-Output 'P6_VALIDATOR_ISOLATED_PASS cases=5 restore=NOT_RUN compile=NOT_RUN application=NOT_RUN'
}finally{
    Remove-Item -LiteralPath $root -Recurse -Force
    if(Test-Path -LiteralPath $root){throw 'VALIDATOR_TEST_CLEANUP'}
    Write-Output 'P6_VALIDATOR_ISOLATED_CLEANUP verified'
}
