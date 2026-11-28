# Read-only M0 target inventory, v1.2. No installations, network calls or secrets.
# Run in Windows PowerShell. Report unavailable/error explicitly; no raw file paths.
$ErrorActionPreference = 'Stop'
$issues = New-Object System.Collections.Generic.List[string]
function Read-Cim($class, $filter = $null) {
    try {
        if ($filter) { Get-CimInstance -ClassName $class -Filter $filter }
        else { Get-CimInstance -ClassName $class }
    } catch { $issues.Add("${class} unavailable: $($_.Exception.GetType().Name)") }
}
function Read-Version($name, $argsText) {
    $cmd = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $cmd) { return [pscustomobject]@{Tool=$name;Status='UNAVAILABLE';Versions=@()} }
    $process = $null
    try {
        $si = New-Object System.Diagnostics.ProcessStartInfo
        if ($name -eq 'npm.cmd') {
            $node = Get-Command node.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            $cli = Join-Path (Split-Path $cmd.Source) 'node_modules\npm\bin\npm-cli.js'
            if (-not $node -or -not (Test-Path -LiteralPath $cli -PathType Leaf)) { return [pscustomobject]@{Tool=$name;Status='AVAILABLE_VERSION_NOT_READ';Versions=@()} }
            $si.FileName=$node.Source; $si.Arguments='"' + $cli + '" --version'
        } else { $si.FileName=$cmd.Source; $si.Arguments=$argsText }
        $si.UseShellExecute=$false; $si.CreateNoWindow=$true
        $si.RedirectStandardOutput=$true; $si.RedirectStandardError=$true
        $process=[System.Diagnostics.Process]::Start($si)
        $out=$process.StandardOutput.ReadToEndAsync()
        $err=$process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit(6000)) {
            try { $process.Kill() } catch {}
            return [pscustomobject]@{Tool=$name;Status='TIMEOUT';Versions=@()}
        }
        if (-not $out.Wait(1000)) { return [pscustomobject]@{Tool=$name;Status='OUTPUT_TIMEOUT';Versions=@()} }
        # Return version tokens only. Paths, stderr and environment are deliberately omitted.
        $versions=@([regex]::Matches($out.Result,'(?<![\w.])v?\d+\.\d+(?:\.\d+){0,2}(?:[-+][0-9A-Za-z.-]+)?') | ForEach-Object {$_.Value} | Select-Object -Unique)
        $status=if ($process.ExitCode -ne 0) {'VERSION_COMMAND_FAILED'} elseif ($versions.Count -eq 0) {'AVAILABLE_VERSION_NOT_READ'} else {'AVAILABLE'}
        return [pscustomobject]@{Tool=$name;Status=$status;Versions=$versions;ExitCode=$process.ExitCode}
    } catch {
        return [pscustomobject]@{Tool=$name;Status='VERSION_ERROR';Versions=@();ErrorType=$_.Exception.GetType().Name}
    } finally { if ($process) {$process.Dispose()} }
}
$os=Read-Cim 'Win32_OperatingSystem'
$cpu=Read-Cim 'Win32_Processor'
$gpu=Read-Cim 'Win32_VideoController'
$disk=Read-Cim 'Win32_LogicalDisk' 'DriveType=3'
$tools=@(
    Read-Version 'git.exe' '--version'
    Read-Version 'dotnet.exe' '--list-sdks'
    Read-Version 'node.exe' '--version'
    Read-Version 'npm.cmd' '--version'
    Read-Version 'psql.exe' '--version'
    Read-Version 'docker.exe' '--version'
    Read-Version 'Code.exe' '--version'
)
# No machine name, account name, serial, IP, environment variable, credentials or paths.
[pscustomobject]@{
    OS=$os.Caption; Build=$os.BuildNumber; Architecture=$os.OSArchitecture
    CPU=@($cpu | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors)
    RAM_GiB=if($os){[math]::Round($os.TotalVisibleMemorySize/1MB,2)}else{$null}
    AvailableRAM_GiB=if($os){[math]::Round($os.FreePhysicalMemory/1MB,2)}else{$null}
    GPU=@($gpu | Select-Object Name,CurrentHorizontalResolution,CurrentVerticalResolution)
    Disks=@($disk | ForEach-Object {[pscustomobject]@{Drive=$_.DeviceID;FreeGiB=[math]::Round($_.FreeSpace/1GB,2);SizeGiB=[math]::Round($_.Size/1GB,2)}})
    Tools=$tools
    InventoryIssues=@($issues)
} | ConvertTo-Json -Depth 6
