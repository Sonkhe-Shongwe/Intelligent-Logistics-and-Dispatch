# D-188 | LAP-P019-PREFLIGHT-01 | Approved read-only inventory, one attempt.
# No dependency acquisition, subprocess, private key retrieval or network probes.
# Execute only after verifying the exact file SHA256 against the handoff.
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$operation = 'LAP-P019-PREFLIGHT-01'
$baseline = '767789e2f2e93aafe70e9b6a5289d499d8c0e0f3'
$started = [DateTime]::UtcNow.ToString('o')
$reason = 'PREFLIGHT_GUARD_OR_READ_FAILURE'
function LocalPath([string]$p) {
    if ([string]::IsNullOrWhiteSpace($p) -or $p -notmatch '^[A-Za-z]:\\') { throw 'NONLOCAL_PATH' }
    $full = [IO.Path]::GetFullPath($p)
    $root = [IO.Path]::GetPathRoot($full)
    if ([IO.DriveInfo]::new($root).DriveType -ne [IO.DriveType]::Fixed) { throw 'NONFIXED_DRIVE' }
    # Inspect ancestors first; never traverse an existing reparse point.
    $part = $root
    foreach ($segment in ($full.Substring($root.Length) -split '\\' | Where-Object { $_ -ne '' })) {
        $part = Join-Path $part $segment
        if (Test-Path -LiteralPath $part) {
            $item = Get-Item -LiteralPath $part -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'REPARSE' }
        }
    }
    return $full
}
function Hash512([string]$p) {
    $stream = [IO.File]::OpenRead($p)
    $sha = [Security.Cryptography.SHA512]::Create()
    try { [Convert]::ToBase64String($sha.ComputeHash($stream)) }
    finally { $sha.Dispose(); $stream.Dispose() }
}
# id|version|archive bytes|raw archive SHA512|historical signed content SHA512
$pins = @'
microsoft.aspnetcore.identity.entityframeworkcore|10.0.15|96814|1sPd+vja6FAden0wA3EVn8X4gCqXGLxYgIQu8ixhTjYCyYXLGjZC8d3GnPHqQeSFtlFrlws33+u5RYFmA9I0mw==|vazYMsviWu/+efWfWiD95ZHZZ/SUf10MAfWeJ8ADK8oa5SjLO41NE7ii0eVQhHqWBBXh4s0zMQor2F8J25Oh5g==
microsoft.data.sqlite.core|10.0.15|208451|eGkeotCCTox6XLG5s42KtschJlxmTJnPPzlmdvI8oc8Q4b4eL4Yku8Q39BtzQ04+etzaW34YbdqVsTL5y5zbGA==|mjDz/zleAF78J1KRN9FludN2bzbsMWoXYSLVcawADle7RBhZYpFZYivGRvbvlH/RtXT/gjO0yhG99tzdFiET+A==
microsoft.entityframeworkcore|10.0.15|1428052|Mdz83qbhBlsHidzLGR9Yn4fti3mR5BYmo7DnIrfVK/bZ8fvXxExQ1Ohn/LQjtfQZsXGtMHtADlj3NKZtW8Xeaw==|cp0ocqFrk6SXPy5xAI4gf2RlTk7jO4LcybDGWKp5F5zjPKyn2fEulElXIrCWreQFe8/4u01xoVhscrabhOOnhw==
microsoft.entityframeworkcore.abstractions|10.0.15|54046|oRyWy9Ei2lvt5IILzYbzLrP4xAn6p5GCs3M+bC8l/D4MkxxtUw8+Y6xt9neNW47dAXBT+QRPc+nXDvTm1YlJPA==|aLHlTnngp1CcWF5gWbqNwcfROjINCaQVKoySCFpl8O/EQaCdvtW+miv9KoSpKDtWIN+W7lZ8yr4KnbK3hp9oYQ==
microsoft.entityframeworkcore.analyzers|10.0.15|52002|R4O1gQkeRva4PBso1KutuZkj6nD++72xFG5xBCJpCjcZiMLrrp+PCdh//2W3VE+oj1XhS8BVU5taQEmWUEynWw==|13C007jEmO1JVsoJ+Vvn0AzOaR5bpGsDsaOB9nQt6denQR8hmv1eWmQ0qGarvz+1Zu5b511uF74A90BQigdYHA==
microsoft.entityframeworkcore.relational|10.0.15|1043731|ZwyzheFgjM/FJuPJePTaS3OeX36qe1nZRRInQEKvMF0kfdpi+WGs6Gh51bw9yCBHzl2iRmzXmzBuYurYw3dfJw==|8rEj7IN4+cW1fXkENqCsHeqDrty3izIvWIw6YlXA3sYLPpie1S1MMAWrF3/QjPSI9AWL3sXT6tQqBeNeX6QWEw==
microsoft.entityframeworkcore.sqlite.core|10.0.15|185880|3sYUy+3YNo85uqP1w/yZ3tZtSCgToPAR6aBYqZDuDdoRprXxbqXiO08Llcu7ZwJ5FDL9gtyeSCRLIbkE1Bt3WA==|+StxCQ7r+6JOt37kltnnJo07Ik7KZEPYCNRWgOM0x2Cy4fKYaE8kB3YOwJF//4uIXZdkzvNgtE+6V6HsLZcQMQ==
microsoft.extensions.dependencymodel|10.0.15|269162|HTnr+2XqwxY4/MGJk0QsyeyYySiB3xZDBGT5sEDFyu32SlM/AdkQlCZlE61VDFtMTs7xi+5JTq51BTkeePuBDw==|087ome/PndkacsUGmB6OoTyhQ3UwoSRqv9odKbvdD4h3o6TqSIVIK/v1WaNKZ/oiMUVuMcV0l2yXdt55RHRxGw==
sqlite|3.54.1|27581786|rXvPt6zM1qg3cdynrl/X+Bz7Idgpe4TL/v65t3XfcsQ1ZaktBxhJAJEWEj0C+j5NO75F49PGegoSM0c5xqyRDg==|PVpXeQFwnsQ1vXFEiZR3JYYdzmsPLtxObig62uHVfeVOVX8hAemTpr3bRC1n+eVvrohV2BQ/fuQpXaj59uVnHw==
sqlitepclraw.bundle_e_sqlite3|3.0.5|16152|EvmAAUwl8MPiDHszFBiTP8hMdjW2VZfOqwnCDqAMBVBDyGa++GFOprw416SE2P8znUOHu+dgvIkvTicCzSOrLw==|SW8iASIyWMrLzqabUHYQRvALhvD4ylSBsj4PgEVGwc36kQjc9xT5kSV/XQ9rU7nIpBWD+LPyX3Hlw5FzyUzGeQ==
sqlitepclraw.config.e_sqlite3|3.0.5|31081|CiXpXuMj3f64/JINJlUbSv7YVKPZ3agzw1BzMasgQ+DJ8W1iwhAFYDc6/CDlTT9p9Cq91tpude99zA6oYbWvEg==|aSk8WE5tF2MybESMgtZAEyMVCAWA0nBqOMc48HFoa9UoSdtm3goDXVzNRnefeKIwE6bV9NaNXptn1F9ReMQI0Q==
sqlitepclraw.core|3.0.5|58944|JCCdZVJ+D4K7ThUbYQGV05y0cyiRzh8OK6CWU3HaOB8eY2zZJWrn3Ft2xgTjbTO3ymOv3gnmqKQKmy/LXwGqAw==|k81AYXXRCw3Zj8rOhyBoCsx/U97KYDFI2CSKr/ijl5BwpsW/hX/4kBiDmerFaoust8nxBwa0IHQFw8MmSHRtnQ==
sqlitepclraw.provider.e_sqlite3|3.0.5|78260|cW7pWhJGlc5bLiyDRQnmaZFYW1rRhDtMxtE1/geN/i0uhnoug5eN7wm4aRgzNwgDJR95JTflkgNFUFSsJPgsyQ==|um8YSWduhhuskTG2bHfZrBqMNQOydfU8pcseT+cu5RivOGyoUbCrGXxgoRNTmRYw2VbMWnEZVVFcneZT/5dsBg==
'@
try {
    $reason = 'ADMIN_X64_REQUIRED'
    $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) -or -not [Environment]::Is64BitProcess) { throw 'ADMIN_X64_REQUIRED' }
    $reason = 'SOURCE_IDENTITY'
    $scriptHash = (Get-FileHash -LiteralPath (LocalPath $PSCommandPath) -Algorithm SHA256).Hash.ToLowerInvariant()
    $reason = 'MANIFEST_OR_CACHE_OVERRIDE'
    $lines = @($pins -split '\r?\n' | Where-Object { $_ -ne '' })
    if ($lines.Count -ne 13) { throw 'MANIFEST_COUNT' }
    $cache = LocalPath (Join-Path $env:USERPROFILE '.nuget\packages')
    if ($env:NUGET_PACKAGES) {
        if ($env:NUGET_PACKAGES -notmatch '^[A-Za-z]:\\' -or [IO.Path]::GetFullPath($env:NUGET_PACKAGES).TrimEnd('\') -ne $cache.TrimEnd('\')) { throw 'CACHE_OVERRIDE' }
    }
    $reason = 'PACKAGE_READ'
    $rows = @()
    foreach ($line in $lines) {
        $id,$version,$length,$raw,$content = $line.Split('|')
        if ($id -notmatch '^[a-z0-9._-]+$' -or $version -notmatch '^[0-9.]+$') { throw 'PIN_FORMAT' }
        $p = LocalPath (Join-Path (Join-Path (Join-Path $cache $id) $version) ($id+'.'+$version+'.nupkg'))
        $present = Test-Path -LiteralPath $p -PathType Leaf
        $lenOk = $false; $rawOk = $false; $contentOk = $false
        if ($present) {
            $lenOk = (Get-Item -LiteralPath $p).Length -eq [long]$length
            if ($lenOk) { $rawOk = (Hash512 $p) -ceq $raw }
            $side = LocalPath ($p+'.sha512')
            if (Test-Path -LiteralPath $side -PathType Leaf) {
                if ((Get-Item -LiteralPath $side).Length -le 256) { $contentOk = (Get-Content -LiteralPath $side -Raw).Trim() -ceq $content }
            }
        }
        $rows += [ordered]@{id=$id;version=$version;present=$present;size_match=$lenOk;raw_match=$rawOk;sidecar_match=$contentOk}
    }
    $reason = 'SDK_OR_DISK_READ'
    $dotnet = LocalPath (Join-Path $env:ProgramFiles 'dotnet')
    $sdk = Test-Path -LiteralPath (LocalPath (Join-Path $dotnet 'sdk\10.0.404')) -PathType Container
    $runtime = Test-Path -LiteralPath (LocalPath (Join-Path $dotnet 'shared\Microsoft.NETCore.App\10.0.15')) -PathType Container
    $asp = Test-Path -LiteralPath (LocalPath (Join-Path $dotnet 'shared\Microsoft.AspNetCore.App\10.0.15')) -PathType Container
    $hostPresent = Test-Path -LiteralPath (LocalPath (Join-Path $dotnet 'dotnet.exe')) -PathType Leaf
    $scratch = LocalPath $env:TEMP
    $free = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($scratch)).AvailableFreeSpace
    $reason = 'CERTIFICATE_METADATA_READ'
    # Metadata only: no chain validation, private-key export/use or revocation lookup.
    $now = Get-Date
    $candidateCount = @(Get-ChildItem -LiteralPath 'Cert:\CurrentUser\My' | Where-Object {
        $_.HasPrivateKey -and $_.NotBefore -le $now -and $_.NotAfter -gt $now -and
        @($_.DnsNameList | Where-Object { $_.Unicode -eq 'localhost' }).Count -gt 0
    }).Count
    $all = @($rows | Where-Object { $_.raw_match -and $_.sidecar_match }).Count
    $result = [ordered]@{
        operation_id=$operation;source_baseline=$baseline;script_sha256=$scriptHash;started_utc=$started;finished_utc=[DateTime]::UtcNow.ToString('o')
        status='REVIEW_REQUIRED';admin_shell=$true;process_64bit=$true;cache_override=$false;packages=$rows;matching_archives=$all
        historical_sdk_directory=$sdk;historical_runtime_directory=$runtime;historical_aspnet_directory=$asp;dotnet_host_present=$hostPresent
        scratch_free_sufficient=($free -ge 2147483648);localhost_certificate_candidates=$candidateCount
        tls_trust_verified=$false;actual_runtime_verified=$false;fresh_security_admitted=$false;signature_verified_this_run=$false
        package_requests=0;provider_requests=0;script_writes=0
    }
    Write-Output ('LAP_P019_PREFLIGHT '+($result | ConvertTo-Json -Depth 8 -Compress))
} catch {
    $result = [ordered]@{operation_id=$operation;source_baseline=$baseline;started_utc=$started;finished_utc=[DateTime]::UtcNow.ToString('o');status='HELD';reason=$reason}
    Write-Output ('LAP_P019_PREFLIGHT '+($result | ConvertTo-Json -Compress))
    exit 2
}
