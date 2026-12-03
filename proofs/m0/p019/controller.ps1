# D-187 source-only. Fixed parent launch is not authorised for execution.
param()
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$SourceOnly=$true
if($SourceOnly){throw 'SOURCE_ONLY: controller disabled'}
# Future admission must bind the full source tree, interpreter, private paths
# and activation manifest; no wildcard or arbitrary command execution.
$manifest=Join-Path $PSScriptRoot 'activation.json'
$m=Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
if(-not $m.activation_enabled){throw 'ACTIVATION'}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMIN_SHELL_REQUIRED'}
$exe=$m.python_executable
if((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -cne $m.python_sha256){throw 'PYTHON_PIN'}
$entry=Join-Path $PSScriptRoot 'parent.py'
if((Get-FileHash -LiteralPath $entry -Algorithm SHA256).Hash.ToLowerInvariant() -cne $m.parent_sha256){throw 'PARENT_PIN'}
& $exe -I -B $entry
exit $LASTEXITCODE
