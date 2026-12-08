# Read-only package validation. Compatible with Windows PowerShell 5.1 and PowerShell 7.
param([Parameter(Mandatory=$true)][string]$Candidate)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
try {
    $source=Join-Path $PSScriptRoot '../src/LaPioche.Recovery'
    foreach($name in @('RecoveryProof.exe','RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json','e_sqlite3.dll')){
        $path=Join-Path $Candidate $name
        if(-not (Test-Path -LiteralPath $path -PathType Leaf)){throw "PUBLISH_HELD missing $name"}
        if((Get-Item -LiteralPath $path).Length -le 0){throw "PUBLISH_HELD empty $name"}
    }
    foreach($name in @('fixture.json','web/index.html','web/ui.css','web/ui.js','web/workspace-requests.js','web/workspace-projections.js','web/operational-map.mjs')){
        $path=Join-Path $Candidate $name
        if(-not (Test-Path -LiteralPath $path -PathType Leaf)){throw "PUBLISH_HELD missing $name"}
        $expected=Join-Path $source $name
        if(-not (Test-Path -LiteralPath $expected -PathType Leaf)){throw "PUBLISH_HELD source missing $name"}
        if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -cne (Get-FileHash -LiteralPath $expected -Algorithm SHA256).Hash){throw "PUBLISH_HELD content mismatch $name"}
    }
    Write-Output 'PUBLISH_LAYOUT_PASS core=5 content=7'
    exit 0
}catch{
    Write-Output $_.Exception.Message
    exit 1
}
