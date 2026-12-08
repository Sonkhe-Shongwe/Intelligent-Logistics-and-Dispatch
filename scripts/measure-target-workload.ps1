# Read-only target-device sampling. Run only when the live state routes owner testing.
# No downloads, elevation, process termination, files, database reads or changes.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('Baseline','HostIdle','Authenticated','MapLocal','Navigation','Inventory','Planning','Simulation1x','Simulation10x','Simulation60x','Analytics','Offline','Reconnected','Reopened','Sustained')]
    [string]$Stage,
    [ValidateSet('chrome','msedge','firefox')]
    [string]$Browser = 'chrome',
    [ValidateRange(10,180)]
    [int]$Seconds = 30,
    [ValidateRange(2,15)]
    [int]$Interval = 5
)
$ErrorActionPreference = 'Stop'
function Measure-Group([string]$Name) {
    $processes = @(Get-Process -Name $Name -ErrorAction SilentlyContinue)
    [long]$private=0; [long]$working=0; [double]$cpu=0
    [int]$observed=0
    foreach($p in $processes){
        try {
            $p.Refresh()
            if($p.HasExited){continue}
            $a=[long]$p.PrivateMemorySize64
            $b=[long]$p.WorkingSet64
            $c=[double]$p.TotalProcessorTime.TotalSeconds
            $private+=$a; $working+=$b; $cpu+=$c; $observed++
        } catch { continue }
    }
    return [ordered]@{observed=$observed; discovered=$processes.Count; privateBytes=$private; summedWorkingSetBytes=$working; cumulativeCpuSeconds=[Math]::Round($cpu,3)}
}
$clock=[Diagnostics.Stopwatch]::StartNew()
$count=0
Write-Output ('PERF_SCOPE stage='+$Stage+' browser='+$Browser+' requestedSeconds='+$Seconds+' intervalSeconds='+$Interval+' browserScope=all_processes_of_selected_name')
do {
    try {
        $memory=Get-CimInstance -ClassName Win32_PerfFormattedData_PerfOS_Memory -ErrorAction Stop
        if($null -eq $memory){throw 'Memory counter unavailable'}
        $hostGroup=Measure-Group 'RecoveryProof'
        $browserGroup=Measure-Group $Browser
        $sample=[ordered]@{
            stage=$Stage; elapsedSeconds=[Math]::Round($clock.Elapsed.TotalSeconds,3)
            availableBytes=[long]$memory.AvailableBytes
            committedBytes=[long]$memory.CommittedBytes
            commitLimitBytes=[long]$memory.CommitLimit
            pagesInputPerSecond=[long]$memory.PagesInputPersec
            pagesOutputPerSecond=[long]$memory.PagesOutputPersec
            host=$hostGroup; browser=$browserGroup
        }
        Write-Output ('PERF_SAMPLE '+($sample|ConvertTo-Json -Depth 4 -Compress))
        $count++
    } catch {
        Write-Output ('PERF_HELD stage='+$Stage+' reason=counter_or_process_sampling_unavailable')
        return
    }
    if($clock.Elapsed.TotalSeconds -ge $Seconds){break}
    $delay=[Math]::Min([double]$Interval,[Math]::Max(0,$Seconds-$clock.Elapsed.TotalSeconds))
    if($delay -gt 0){Start-Sleep -Milliseconds ([int][Math]::Ceiling(1000*$delay))}
} while($true)
Write-Output ('PERF_CAPTURE_COMPLETE stage='+$Stage+' samples='+$count+' acceptance=NOT_EVALUATED')
