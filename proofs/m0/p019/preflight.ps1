# P0.19 D-187 source-only. Do not execute until reviewed activation exists.
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# This sentinel is deliberately immutable in this revision. A separate reviewed
# activation must replace it and bind the exact source/manifest before use.
$ApprovedReadOnlyActivation = $false
if (-not $ApprovedReadOnlyActivation) { throw 'SOURCE_ONLY: preflight not authorised' }
function LocalPath([string]$p) {
    $full = [IO.Path]::GetFullPath($p)
    if ($full.StartsWith('\\') -or -not [IO.Path]::IsPathRooted($full)) { throw 'NONLOCAL_PATH' }
    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($full))
    if ($drive.DriveType -ne [IO.DriveType]::Fixed) { throw 'NONFIXED_DRIVE' }
    $part = $full
    while ($part) {
        if (Test-Path -LiteralPath $part) {
            $i = Get-Item -LiteralPath $part -Force
            if ($i.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'REPARSE' }
        }
        $parent = [IO.Path]::GetDirectoryName($part)
        if (-not $parent -or $parent -eq $part) { break }
        $part = $parent
    }
    return $full
}
function Hash512([string]$p) {
    $stream=[IO.File]::OpenRead($p)
    $sha=[Security.Cryptography.SHA512]::Create()
    try { [Convert]::ToBase64String($sha.ComputeHash($stream)) }
    finally { $sha.Dispose(); $stream.Dispose() }
}
try {
    $principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    $admin=$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $admin) { throw 'ADMIN_SHELL_REQUIRED' }
    $here=LocalPath $PSScriptRoot
    $manifest=Get-Content -LiteralPath (LocalPath (Join-Path $here 'dependency-pins.json')) -Raw | ConvertFrom-Json
    if ($manifest.packages.Count -ne 13) { throw 'MANIFEST_COUNT' }
    $defaultRoot=Join-Path $env:USERPROFILE '.nuget\packages'
    $cache=LocalPath $defaultRoot
    # An overridden cache is not silently traversed. Review its location separately.
    $override= [bool]($env:NUGET_PACKAGES -and ([IO.Path]::GetFullPath($env:NUGET_PACKAGES) -ne $cache))
    $rows=@()
    foreach($pin in $manifest.packages) {
        if ($pin.id -notmatch '^[a-z0-9._-]+$' -or $pin.version -notmatch '^[0-9.]+$') { throw 'PIN_FORMAT' }
        $p=LocalPath (Join-Path (Join-Path (Join-Path $cache $pin.id) $pin.version) ($pin.id+'.'+$pin.version+'.nupkg'))
        $present=Test-Path -LiteralPath $p -PathType Leaf
        $lenOk=$false; $rawOk=$false; $contentOk=$false
        if($present) {
            $lenOk=(Get-Item -LiteralPath $p).Length -eq $pin.bytes
            if($lenOk) { $rawOk=(Hash512 $p) -ceq $pin.raw_sha512 }
            $side=LocalPath ($p+'.sha512')
            if(Test-Path -LiteralPath $side -PathType Leaf) {
                if((Get-Item -LiteralPath $side).Length -le 256) {
                    $contentOk=(Get-Content -LiteralPath $side -Raw).Trim() -ceq $pin.content_sha512
                }
            }
        }
        $rows += [ordered]@{id=$pin.id;version=$pin.version;present=$present;size_match=$lenOk;raw_match=$rawOk;sidecar_match=$contentOk}
    }
    # Inventory the existing default x64 installation only; do not launch dotnet.
    $dotnet=LocalPath (Join-Path $env:ProgramFiles 'dotnet')
    $sdk=Test-Path -LiteralPath (LocalPath (Join-Path $dotnet ('sdk\'+$manifest.sdk))) -PathType Container
    $runtime=Test-Path -LiteralPath (LocalPath (Join-Path $dotnet ('shared\Microsoft.NETCore.App\'+$manifest.runtime))) -PathType Container
    $asp=Test-Path -LiteralPath (LocalPath (Join-Path $dotnet ('shared\Microsoft.AspNetCore.App\'+$manifest.runtime))) -PathType Container
    $hostPresent=Test-Path -LiteralPath (LocalPath (Join-Path $dotnet 'dotnet.exe')) -PathType Leaf
    $scratch=LocalPath $env:TEMP
    $free=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($scratch)).AvailableFreeSpace
    # Inventory current-user certificates only. Do not build chains, access
    # private keys or contact revocation endpoints. Presence is NOT trust.
    $now=Get-Date
    $candidateCount=@(Get-ChildItem Cert:\CurrentUser\My | Where-Object {
        $_.HasPrivateKey -and $_.NotBefore -le $now -and $_.NotAfter -gt $now -and
        @($_.DnsNameList | Where-Object {$_.Unicode -eq 'localhost'}).Count -gt 0
    }).Count
    $all=@($rows | Where-Object {$_.raw_match -and $_.sidecar_match}).Count
    $result=[ordered]@{
        status='REVIEW_REQUIRED';admin_shell=$admin;os_64bit=[Environment]::Is64BitOperatingSystem
        cache_override=$override;packages=$rows;matching_archives=$all
        historical_sdk_directory=$sdk;historical_runtime_directory=$runtime;historical_aspnet_directory=$asp
        dotnet_host_present=$hostPresent;scratch_free_sufficient=($free -ge $manifest.limits.scratch_free_min)
        localhost_certificate_candidates=$candidateCount;tls_trust_verified=$false
        actual_runtime_verified=$false;fresh_security_admitted=$false;signature_verified_this_run=$false
        package_requests=0;provider_requests=0;writes=0
    }
    Write-Output ('LAP_P019_PREFLIGHT '+($result | ConvertTo-Json -Depth 8 -Compress))
} catch {
    # Never print raw exception text, environment, certificate details or paths.
    Write-Output 'LAP_P019_PREFLIGHT {"status":"HELD","reason":"PREFLIGHT_GUARD_OR_READ_FAILURE"}'
    exit 2
}
