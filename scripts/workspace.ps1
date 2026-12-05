# Native Workspace V2.1 transport candidate. Preserve the existing Python
# adapters and receipt branch design. No task activation from this file.
param([ValidateSet('status','run')][string]$Action='run')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
throw 'SOURCE_ONLY: Workspace native adapter awaits exact review and READY manifest'

# Only the fixed P0.19 build adapter is admitted by this candidate.
# No arbitrary manifest commands, Python, installs, policy changes or force push.
$repoName='Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch'
$taskId='LAP-P019-BUILD-01-WORKSPACE'
$buildId='LAP-P019-BUILD-01'
$manifestPath='workspace/ACTIVE_TASK.json'
$selfPath='scripts/workspace.ps1'
$adapterPath='proofs/m0/p019-build/D198_BUILD_WORKSPACE_SOURCE_ONLY.ps1'
$packPath='proofs/m0/p019-build/D198_BUILD_DATA_PACK.json'
$markerPath='proofs/m0/p019-build/D198_BUILD_ISSUED_WRITE_AHEAD.json'
$receiptRef='refs/heads/receipts/workspace/lap-p019-build-01-workspace'
$receiptPath='workspace/receipts/LAP-P019-BUILD-01-WORKSPACE.json'
$utf8=[Text.UTF8Encoding]::new($false,$true)

function Need([bool]$ok,[string]$code){if(-not $ok){throw $code}}
function Oid([string]$s){Need ($s -cmatch '^[a-f0-9]{40}$') 'INVALID_SHA';return $s}
function Blob([byte[]]$b){
    $h=[Security.Cryptography.SHA1]::Create()
    try{
        $header=[Text.Encoding]::ASCII.GetBytes('blob '+$b.Length+[char]0)
        [void]$h.TransformBlock($header,0,$header.Length,$header,0)
        [void]$h.TransformFinalBlock($b,0,$b.Length)
        return [BitConverter]::ToString($h.Hash).Replace('-','').ToLowerInvariant()
    }finally{$h.Dispose()}
}
function SafeDirectory([string]$path){
    if(-not [IO.Directory]::Exists($path)){[void][IO.Directory]::CreateDirectory($path)}
    $i=Get-Item -LiteralPath $path -Force
    Need ($i.PSIsContainer -and -not ($i.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'LOCAL_LINK_OR_DIRECTORY'
    return $i.FullName
}
function NewFile([string]$path,[byte[]]$bytes){
    $f=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}
}
function GitRaw([string[]]$argv,[byte[]]$data=$null,[hashtable]$extra=@{},[int[]]$allowed=@(0)){
    # Fixed argv at call sites; reject ambiguous Windows argument quoting.
    foreach($a in $argv){Need ($a -notmatch '["\x00\r\n]' -and -not $a.EndsWith('\')) 'GIT_ARGUMENT'}
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$gitExe
    $info.Arguments=(@($argv|ForEach-Object {'"'+$_+'"'}) -join ' ')
    $info.WorkingDirectory=$root
    $info.UseShellExecute=$false;$info.CreateNoWindow=$true
    $info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
    foreach($k in @($info.EnvironmentVariables.Keys)){if($k -match '^GIT_'){$info.EnvironmentVariables.Remove($k)}}
    $info.EnvironmentVariables['GIT_TERMINAL_PROMPT']='0'
    $info.EnvironmentVariables['GIT_NO_REPLACE_OBJECTS']='1'
    foreach($k in $extra.Keys){$info.EnvironmentVariables[$k]=[string]$extra[$k]}
    $p=$null;$ms=[IO.MemoryStream]::new()
    try{
        $p=[Diagnostics.Process]::Start($info);Need ($null -ne $p) 'GIT_START'
        $out=$p.StandardOutput.BaseStream.CopyToAsync($ms);$err=$p.StandardError.ReadToEndAsync()
        if($null -ne $data){$p.StandardInput.BaseStream.Write($data,0,$data.Length)}
        $p.StandardInput.Close()
        Need ($p.WaitForExit(60000) -and $out.Wait(5000) -and $err.Wait(5000)) 'GIT_TIMEOUT_RECONCILE'
        Need ($p.ExitCode -in $allowed -and $ms.Length -le 4MB) 'GIT_FAILED_OR_OUTPUT_CAP'
        return [pscustomobject]@{bytes=$ms.ToArray();code=$p.ExitCode}
    }finally{
        if($null -ne $p){if(-not $p.HasExited){try{$p.Kill()}catch{}};$p.Dispose()}
        $ms.Dispose()
    }
}
function GitText([string[]]$argv,[hashtable]$extra=@{}){
    return $utf8.GetString((GitRaw $argv $null $extra).bytes).Trim()
}
function RemoteRef([string]$ref){
    $r=GitRaw @('ls-remote','--exit-code','--refs','origin',$ref) $null @{} @(0,2)
    if($r.code -eq 2){return $null}
    $line=$utf8.GetString($r.bytes).Trim().Split([char]9)
    Need ($line.Count -eq 2 -and $line[1] -ceq $ref) 'REMOTE_REF_MISMATCH'
    return (Oid $line[0])
}
function FetchRef([string]$ref,[string]$expected){
    [void](GitRaw @('fetch','--no-tags','--no-recurse-submodules','origin',$ref))
    Need ((GitText @('rev-parse','FETCH_HEAD')) -ceq $expected) 'REMOTE_CHANGED'
}
function GitFile([string]$sha,[string]$path){
    [void](Oid $sha)
    $r=GitRaw @('show',($sha+':'+$path))
    return ,$r.bytes
}
function ReadJson([byte[]]$bytes,[long]$cap){
    Need ($bytes.Length -gt 0 -and $bytes.Length -le $cap) 'JSON_CAP'
    return ConvertFrom-Json -InputObject ($utf8.GetString($bytes))
}
function GuardRepo{
    Need ((GitText @('rev-parse','--show-prefix')) -ceq '') 'RUN_FROM_REPO_ROOT'
    Need ((GitText @('branch','--show-current')) -ceq 'main') 'EXPECTED_MAIN'
    Need ((GitText @('rev-parse','--show-object-format')) -ceq 'sha1') 'OBJECT_FORMAT'
    Need ((GitText @('status','--porcelain=v1','--untracked-files=all')) -ceq '') 'DIRTY_WORKTREE_PRESERVED'
    $urls=@(
        ('https://github.com/'+$repoName+'.git')
        ('https://github.com/'+$repoName)
        ('git@github.com:'+$repoName+'.git')
        ('git@github.com:'+$repoName)
        ('ssh://git@github.com/'+$repoName+'.git')
        ('ssh://git@github.com/'+$repoName)
    )
    Need ((GitText @('remote','get-url','--all','origin')) -cin $urls) 'UNEXPECTED_ORIGIN'
    Need ((GitText @('remote','get-url','--push','--all','origin')) -cin $urls) 'UNEXPECTED_PUSH_ORIGIN'
    foreach($key in @('remote.origin.mirror','push.followTags')){
        $r=GitRaw @('config','--bool','--get',$key) $null @{} @(0,1)
        Need ($r.code -eq 1 -or $utf8.GetString($r.bytes).Trim() -ceq 'false') 'UNSAFE_PUSH_CONFIG'
    }
    foreach($key in @('remote.origin.receivepack','remote.origin.uploadpack','push.pushOption','core.hooksPath')){
        $r=GitRaw @('config','--get-all',$key) $null @{} @(0,1)
        Need ($r.code -eq 1) 'CUSTOM_GIT_CONFIG_REVIEW'
    }
    $hook=GitText @('rev-parse','--git-path','hooks/pre-push')
    Need (-not (Test-Path -LiteralPath $hook)) 'PRE_PUSH_HOOK_REVIEW'
}
function CheckIdentity([byte[]]$actual,[string]$expected){
    Need ((Blob $actual) -ceq (Oid $expected)) 'SOURCE_BLOB'
}
function LoadTask{
    GuardRepo
    $head=RemoteRef 'refs/heads/main';Need ($null -ne $head) 'MAIN_MISSING'
    FetchRef 'refs/heads/main' $head
    # Existing local checkout, never auto-merge or discard owner changes.
    Need ((GitText @('rev-parse','HEAD')) -ceq $head) 'SYNC_REQUIRED'
    $task=ReadJson (GitFile $head $manifestPath) 65536
    $state=ReadJson (GitFile $head 'CONTINUATION_STATE.json') 2MB
    Need ($task.schema -eq 2 -and $task.id -ceq $taskId -and $task.status -ceq 'READY' -and $task.adapter -ceq 'native-p019-build-v1' -and $task.authority -ceq 'D-198/D-159' -and $task.publish -is [bool] -and $task.publish -and $task.s2_suspended -is [bool] -and $task.s2_suspended) 'TASK_NOT_READY'
    Need ($task.network_scope -ceq 'github+nuget-advisory-bounded' -and $task.receipt_ref -ceq $receiptRef -and $task.receipt_path -ceq $receiptPath) 'TASK_SCOPE'
    Need ($state.workspace.active_task -ceq $taskId -and $state.workspace.status -ceq 'READY' -and $state.operation.id -ceq $buildId -and $state.operation.state -ceq 'ISSUED' -and $state.operation.execution_issued -is [bool] -and $state.operation.execution_issued -and $null -eq $state.operation.consumed) 'STATE_TASK_HOLD'
    Need ($state.operation.transport -ceq 'NATIVE_WORKSPACE' -and $state.operation.workspace_task -ceq $taskId -and $state.operation.previous_operation.result -ceq 'RETIRED_OWNER_CONFIRMED_NOT_RUN') 'PRIOR_HANDOFF_HOLD'
    foreach($k in @('source_sha','source_tree','runner_blob','receipt_ref','receipt_path')){Need ($state.workspace.$k -ceq $task.$k) 'STATE_TASK_BINDING'}
    [void](GitRaw @('merge-base','--is-ancestor',(Oid $task.source_sha),$head))
    Need ((GitText @('rev-parse',($task.source_sha+'^{tree}'))) -ceq (Oid $task.source_tree)) 'SOURCE_TREE'
    Need ((GitText @('ls-tree','-r','--name-only',$task.source_sha,'--','.github/workflows')) -ceq '') 'WORKFLOWS_PRESENT'
    $issued=[DateTimeOffset]::ParseExact($task.issued_at,'yyyy-MM-ddTHH:mm:ssZ',[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::AssumeUniversal)
    $expires=[DateTimeOffset]::ParseExact($task.expires_at,'yyyy-MM-ddTHH:mm:ssZ',[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::AssumeUniversal)
    Need ($expires -gt $issued -and ($expires-$issued).TotalDays -le 7 -and [DateTimeOffset]::UtcNow -ge $issued -and [DateTimeOffset]::UtcNow -lt $expires) 'TASK_NOT_CURRENT'
    $pins=$task.pins
    Need (@($pins.PSObject.Properties).Count -eq 3) 'TASK_PIN_COUNT'
    $expected=[ordered]@{}
    $expected[$selfPath]=$task.runner_blob
    foreach($p in @($adapterPath,$packPath,$markerPath)){$expected[$p]=$pins.PSObject.Properties[$p].Value}
    foreach($p in $expected.Keys){
        $source=GitFile $task.source_sha $p;CheckIdentity $source $expected[$p]
        CheckIdentity (GitFile $head $p) $expected[$p]
        if($p -in @($selfPath,$adapterPath)){
            $local=Join-Path $root $p
            $i=Get-Item -LiteralPath $local -Force
            Need (-not $i.PSIsContainer -and -not ($i.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'LOCAL_SOURCE_LINK'
            $localBytes=[IO.File]::ReadAllBytes($local)
            $normalized=$utf8.GetBytes($utf8.GetString($localBytes).Replace(([string][char]13+[char]10),[string][char]10))
            CheckIdentity $normalized $expected[$p]
        }
    }
    Need ($state.operation.source_blob -ceq $expected[$adapterPath] -and $state.operation.inputs_blob -ceq $expected[$packPath] -and $state.operation.marker_blob -ceq $expected[$markerPath]) 'OPERATION_PIN_BINDING'
    return [pscustomobject]@{task=$task;head=$head;pack=(GitFile $task.source_sha $packPath)}
}

# Only bounded, allowlisted fields are published. Full terminal remains private.
# This projection is provisional until checked against all native terminal shapes.
function ProjectReceipt($terminal,$active){
    Need ($terminal.operation_id -ceq $buildId -and $terminal.terminal_status -cin @('HELD','REVIEW_REQUIRED')) 'TERMINAL_IDENTITY'
    $r=[ordered]@{schema=1;task_id=$taskId;authority='D-198/D-159';source_sha=$active.task.source_sha;source_tree=$active.task.source_tree;runner_blob=$active.task.runner_blob;manifest_head=$active.head;kind='owner_local_native_build';result=$terminal.terminal_status}
    $r.reason=if($terminal.reason -cmatch '^[A-Z_0-9]{3,100}$'){$terminal.reason}else{'NATIVE_TERMINAL_REASON_HOLD'}
    $r.phase=if($terminal.phase -cmatch '^[A-Z_0-9]{3,100}$'){$terminal.phase}else{'UNKNOWN'}
    $flags=[ordered]@{}
    foreach($key in @('reservation_created','preparation_complete','receipt_written','child_exit_unknown','host_started','wrapper_pack_verified','body_entered')){
        $p=$terminal.PSObject.Properties[$key]
        if($null -ne $p){Need ($p.Value -is [bool]) 'TERMINAL_BOOLEAN';$flags[$key]=$p.Value}
    }
    $r.flags=$flags
    $hashes=[ordered]@{}
    foreach($key in @('source_body_blob','write_ahead_blob','source_pack_blob','receipt_sha256')){
        $p=$terminal.PSObject.Properties[$key]
        if($null -ne $p -and $null -ne $p.Value){Need ($p.Value -cmatch '^(?:[a-f0-9]{40}|[a-f0-9]{64})$') 'TERMINAL_HASH';$hashes[$key]=$p.Value}
    }
    $r.hashes=$hashes
    $counts=[ordered]@{}
    foreach($key in @('elapsed_seconds','peak_observed_scratch_bytes')){
        $p=$terminal.PSObject.Properties[$key]
        if($null -ne $p){$v=[double]$p.Value;Need (-not [double]::IsNaN($v) -and -not [double]::IsInfinity($v) -and $v -ge 0) 'TERMINAL_NUMBER';$counts[$key]=$v}
    }
    $r.counts=$counts
    # Full gate evidence must be projected and verified before READY.
    return $r
}

function VerifyReceiptCommit([string]$commit,$active,[byte[]]$body){
    Need ((GitText @('show','-s','--format=%P',(Oid $commit))) -ceq $active.task.source_sha) 'RECEIPT_PARENT'
    Need ((GitText @('diff-tree','--no-commit-id','--name-only','-r',$commit)) -ceq $receiptPath) 'RECEIPT_DIFF'
    Need ((Blob (GitFile $commit $receiptPath)) -ceq (Blob $body)) 'RECEIPT_CONTENT'
}
function PublishReceipt($active,[string]$journal,[byte[]]$body){
    # Same isolated temporary-index mechanism as Workspace V2.1.
    Need ($null -eq (RemoteRef $receiptRef)) 'RECEIPT_ALREADY_EXISTS_RECONCILE'
    Need ((GitText @('ls-tree','-r','--name-only',$active.task.source_sha,'--',$receiptPath)) -ceq '') 'RECEIPT_ALREADY_IN_SOURCE'
    $indexPath=Join-Path $journal 'receipt.index'
    Need (-not (Test-Path -LiteralPath $indexPath)) 'RECEIPT_INDEX_EXISTS'
    $indexEnv=@{GIT_INDEX_FILE=$indexPath}
    [void](GitRaw @('read-tree',$active.task.source_sha) $null $indexEnv)
    $object=$utf8.GetString((GitRaw @('hash-object','-w','--stdin') $body).bytes).Trim()
    Need ($object -ceq (Blob $body)) 'RECEIPT_BLOB'
    [void](GitRaw @('update-index','--add','--cacheinfo',('100644,'+$object+','+$receiptPath)) $null $indexEnv)
    $tree=GitText @('write-tree') $indexEnv
    $identity=@{GIT_AUTHOR_NAME='LaPioche Workspace';GIT_AUTHOR_EMAIL='workspace@invalid';GIT_COMMITTER_NAME='LaPioche Workspace';GIT_COMMITTER_EMAIL='workspace@invalid'}
    $commit=GitText @('commit-tree',(Oid $tree),'-p',$active.task.source_sha,'-m','Workspace reviewed-task receipt') $identity
    VerifyReceiptCommit $commit $active $body
    NewFile (Join-Path $journal 'commit.txt') ($utf8.GetBytes($commit+[Environment]::NewLine))
    # Recheck the exact manifest and live operation before publishing.
    $again=LoadTask
    Need ($again.head -ceq $active.head -and $again.task.id -ceq $taskId -and $null -eq (RemoteRef $receiptRef)) 'TASK_CHANGED_RECONCILE'
    [void](GitRaw @('push','--porcelain','--no-follow-tags','origin',($commit+':'+$receiptRef)))
    Need ((RemoteRef $receiptRef) -ceq $commit) 'PUSH_NOT_VERIFIED'
    FetchRef $receiptRef $commit
    VerifyReceiptCommit $commit $active $body
    NewFile (Join-Path $journal 'published.txt') ($utf8.GetBytes($commit+[Environment]::NewLine))
    Write-Output ('WORKSPACE_RECEIPT_PUBLISHED '+$commit)
}

try{
    $id=[Security.Principal.WindowsIdentity]::GetCurrent()
    try{$admin=([Security.Principal.WindowsPrincipal]::new($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)}finally{$id.Dispose()}
    Need ($admin -and [Environment]::Is64BitProcess -and $PSVersionTable.PSVersion.Major -eq 5 -and $PSVersionTable.PSVersion.Minor -eq 1 -and (Get-ExecutionPolicy) -ceq 'RemoteSigned') 'EXPECTED_ADMIN_WINPS'
    $root=(Get-Location).ProviderPath
    $gitExe=(Get-Command git.exe -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
    $active=LoadTask
    if($Action -ceq 'status'){Write-Output ('WORKSPACE_READY '+$taskId+' '+$active.head);return}
    # SOURCE ONLY: exact task-ready validation and receipt projection require
    # review. No local journal or native build activation from this candidate.
    throw 'NATIVE_ADAPTER_REVIEW_REQUIRED'
}catch{
    $reason=$_.Exception.Message
    if($reason -cnotmatch '^[A-Z_0-9]{3,100}$'){$reason='NATIVE_WORKSPACE_EXCEPTION'}
    Write-Output ('WORKSPACE_STOP: '+$reason+'; preserve local journal, reconcile before retry.')
}
