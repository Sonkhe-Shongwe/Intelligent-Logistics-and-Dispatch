# D211 source-only candidate. Do not execute until separately authorised.
# Read-only process snapshot, no private command line output or writes.
& {
    $ErrorActionPreference='Stop'
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    try {
        if(-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMIN_REQUIRED'}
    }finally{$identity.Dispose()}
    $historical=Join-Path $env:LOCALAPPDATA 'LaPioche_P019_Validate_D202_01'
    $rows=@(Get-CimInstance -ClassName Win32_Process -Property Name,ProcessId,SessionId,CommandLine -OperationTimeoutSec 10)
    $matched=0;$unknown=0
    foreach($p in $rows){
        if([int]$p.ProcessId -eq $PID){continue}
        if($p.Name -in @('powershell.exe','pwsh.exe','python.exe','pythonw.exe','dotnet.exe','RecoveryProof.exe')){
            if([string]::IsNullOrWhiteSpace($p.CommandLine)){$unknown++;continue}
            if($p.Name -ieq 'RecoveryProof.exe' -or $p.CommandLine.IndexOf($historical,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or $p.CommandLine -match 'LAP-P019-VALIDATE-01|LaPioche_P019_Validate_D202_01'){$matched++}
        }
    }
    [ordered]@{
        historical_exit='UNKNOWN_PRESERVED'
        matching_processes=$matched
        uninspectable_candidates=$unknown
        result=if($matched -eq 0 -and $unknown -eq 0){'REVIEW_REQUIRED'}else{'HELD'}
        observed_utc=[DateTimeOffset]::UtcNow.ToString('o')
        scope='COMMAND_LINE_SNAPSHOT_ONLY'
        additional_expenditure_zar=0
    } | ConvertTo-Json -Compress
}
