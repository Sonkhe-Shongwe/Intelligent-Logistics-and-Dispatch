# Read-only M0 inventory. No installations, network calls or secrets.
$ErrorActionPreference = 'SilentlyContinue'
$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor
$gpu = Get-CimInstance Win32_VideoController
$disk = Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3'
$tools = foreach ($name in @('git','dotnet','node','npm','psql','docker','code')) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    [pscustomobject]@{ Tool=$name; Available=($null -ne $cmd) }
}
[pscustomobject]@{
    OS=$os.Caption; Build=$os.BuildNumber; Architecture=$os.OSArchitecture
    CPU=@($cpu | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors)
    RAM_GiB=[math]::Round($os.TotalVisibleMemorySize/1MB,2)
    AvailableRAM_GiB=[math]::Round($os.FreePhysicalMemory/1MB,2)
    GPU=@($gpu | Select-Object Name,CurrentHorizontalResolution,CurrentVerticalResolution)
    Disks=@($disk | ForEach-Object { [pscustomobject]@{Drive=$_.DeviceID;FreeGiB=[math]::Round($_.FreeSpace/1GB,2);SizeGiB=[math]::Round($_.Size/1GB,2)} })
    Tools=@($tools)
} | ConvertTo-Json -Depth 5
