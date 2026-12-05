# Native Workspace V2.1 fixed foreground entry. Existing Python adapters unchanged.
# Execution requires exact live READY manifest, write-ahead and a new journal.
param([ValidateSet('status','run')][string]$Action='run')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest

# Only the fixed P0.19 build adapter is admitted by this candidate.
# No arbitrary manifest commands, Python, installs, policy changes or force push.
$repoName='Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch'
$taskId='LAP-P019-BUILD-03-WORKSPACE'
$buildId='LAP-P019-BUILD-03'
$manifestPath='workspace/ACTIVE_TASK.json'
$selfPath='scripts/workspace.ps1'
$adapterPath='proofs/m0/p019-build/D201_BUILD_WORKSPACE.ps1'
$packPath='proofs/m0/p019-build/D201_BUILD_DATA_PACK.json'
$markerPath='proofs/m0/p019-build/D201_BUILD_BINDING.json'
$activationPath='proofs/m0/p019-build/D201_WORKSPACE_WRITE_AHEAD.json'
$literalBlob='d1649466e6aab4d54bf409947d3d94565ebde3a0'
$innerMarkerBlob='c92089c4ecc26810fbaebf0a07ce1347814cf8df'
$expectedPackBlob='1f5cbe5fd5a96e4dbd05e36a58f6dc1575f7329e'
$receiptRef='refs/heads/receipts/workspace/lap-p019-build-03-workspace'
$receiptPath='workspace/receipts/LAP-P019-BUILD-03-WORKSPACE.json'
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
    $info.EnvironmentVariables['GIT_NO_LAZY_FETCH']='1'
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
    foreach($name in @('pre-push','post-merge','post-checkout','pre-merge-commit','reference-transaction')){
        $hook=GitText @('rev-parse','--git-path',('hooks/'+$name))
        Need (-not (Test-Path -LiteralPath $hook)) 'CUSTOM_HOOK_REVIEW'
    }
}
function CheckIdentity([byte[]]$actual,[string]$expected){
    Need ((Blob $actual) -ceq (Oid $expected)) 'SOURCE_BLOB'
}
function LoadTask{
    GuardRepo
    $head=RemoteRef 'refs/heads/main';Need ($null -ne $head) 'MAIN_MISSING'
    FetchRef 'refs/heads/main' $head
    # Safe fast-forward of a clean existing main, only after the running
    # entry point is proved unchanged in the new revision. No auto-update
    # of the code currently executing. The initial checkout sync is separate.
    $localHead=GitText @('rev-parse','HEAD')
    if($localHead -cne $head){
        $remoteRunner=GitFile $head $selfPath
        $localRunner=$utf8.GetBytes([IO.File]::ReadAllText($PSCommandPath,$utf8).Replace(([string][char]13+[char]10),[string][char]10))
        Need ((Blob $localRunner) -ceq (Blob $remoteRunner)) 'RUNNER_IDENTITY_SYNC_REQUIRED'
        [void](GitRaw @('merge-base','--is-ancestor',$localHead,$head))
        [void](GitRaw @('merge','--ff-only',$head))
        GuardRepo
        Need ((GitText @('rev-parse','HEAD')) -ceq $head) 'SYNC_REQUIRED'
    }
    $task=ReadJson (GitFile $head $manifestPath) 65536
    $state=ReadJson (GitFile $head 'CONTINUATION_STATE.json') 2MB
    Need ($task.schema -eq 2 -and $task.id -ceq $taskId -and $task.status -ceq 'READY' -and $task.adapter -ceq 'native-p019-build-v3' -and $task.authority -ceq 'D-201/D-159' -and $task.publish -is [bool] -and $task.publish -and $task.s2_suspended -is [bool] -and $task.s2_suspended) 'TASK_NOT_READY'
    Need ($task.network_scope -ceq 'github+nuget-advisory-bounded' -and $task.receipt_ref -ceq $receiptRef -and $task.receipt_path -ceq $receiptPath) 'TASK_SCOPE'
    $limits=$task.limits
    Need (@($limits.PSObject.Properties).Count -eq 7 -and $limits.execution -ceq 'foreground' -and $limits.total_seconds -eq 1500 -and $limits.work_seconds -eq 1440 -and $limits.temporary_max -eq 512MB -and $limits.work_bytes -eq 480MB -and $limits.free_min -eq 2GB -and $limits.audit_requests_max -eq 18) 'TASK_LIMITS'
    Need ($task.predecessor.operation_id -ceq 'LAP-P019-BUILD-02' -and $task.predecessor.disposition -ceq 'HELD_CONSUMED_NO_REPLAY' -and $task.predecessor.commit -ceq '1e65ad50c7a586cb9420c0f64a8d187934b75af4') 'TASK_PREDECESSOR'
    Need ($state.workspace.active_task -ceq $taskId -and $state.workspace.status -ceq 'READY' -and $state.operation.id -ceq $buildId -and $state.operation.state -ceq 'ISSUED' -and $state.operation.execution_issued -is [bool] -and $state.operation.execution_issued -and $null -eq $state.operation.consumed) 'STATE_TASK_HOLD'
    Need ($state.operation.transport -ceq 'NATIVE_WORKSPACE' -and $state.operation.workspace_task -ceq $taskId -and $state.operation.previous_operation.id -ceq 'LAP-P019-BUILD-02' -and $state.operation.previous_operation.state -ceq 'RECONCILED' -and $state.operation.previous_operation.consumed -eq $true -and $state.operation.previous_operation.receipt.commit -ceq '1e65ad50c7a586cb9420c0f64a8d187934b75af4' -and $state.operation.previous_operation.receipt.reason -ceq 'TLS_CHAIN' -and $state.operation.expected_parent_sha -ceq $task.source_sha) 'PRIOR_HANDOFF_HOLD'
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
    Need ($state.operation.source_blob -ceq $expected[$adapterPath] -and $state.operation.inputs_blob -ceq $expected[$packPath] -and $state.operation.inner_marker_blob -ceq $expected[$markerPath] -and $expected[$packPath] -ceq $expectedPackBlob -and $expected[$markerPath] -ceq $innerMarkerBlob) 'OPERATION_PIN_BINDING'
    $activationBytes=GitFile $head $activationPath
    CheckIdentity $activationBytes $state.operation.marker_blob
    $activation=ReadJson $activationBytes 65536
    Need ((Blob (JsonBytes $activation.limits)) -ceq (Blob (JsonBytes $task.limits))) 'ACTIVATION_LIMITS'
    Need ($activation.lane -ceq 'COMPILE_ONLY' -and $activation.runtime_tls_status -ceq 'DEFERRED_NOT_RUN' -and $activation.operation_id -ceq $buildId -and $activation.task_id -ceq $taskId -and $activation.state -ceq 'ISSUED' -and $activation.source_sha -ceq $task.source_sha -and $activation.expected_parent_sha -ceq $task.source_sha -and $activation.source_tree -ceq $task.source_tree -and $activation.runner_blob -ceq $task.runner_blob -and $activation.adapter_blob -ceq $expected[$adapterPath] -and $activation.pack_blob -ceq $expectedPackBlob -and $activation.inner_marker_blob -ceq $innerMarkerBlob -and $activation.literal_body_blob -ceq $literalBlob) 'WRITE_AHEAD_BINDING'
    Need ((GitText @('show','-s','--format=%P',$head)) -ceq $task.source_sha) 'ACTIVATION_PARENT'
    $pack=GitFile $task.source_sha $packPath
    return [pscustomobject]@{task=$task;head=$head;pack=$pack;marker=$state.operation.marker_blob;adapter_blob=$expected[$adapterPath]}
}

# Bounded field projection. A malformed or unrecognised terminal is never
# silently treated as success; the private exact terminal remains available.
function Field($obj,[string]$key){
    if($null -eq $obj){return $null}
    $p=$obj.PSObject.Properties[$key]
    if($null -eq $p){return $null}
    return ,$p.Value
}
function SelectFields($obj,[System.Collections.IDictionary]$spec){
    $o=[ordered]@{}
    foreach($k in $spec.Keys){
        $p=$obj.PSObject.Properties[$k]
        if($null -eq $p -or $null -eq $p.Value){continue}
        $v=$p.Value;$kind=$spec[$k]
        switch($kind){
            'b' {Need ($v -is [bool]) 'RECEIPT_BOOLEAN'}
            'n' {Need ($v -is [int] -or $v -is [long] -or $v -is [double] -or $v -is [decimal]) 'RECEIPT_NUMBER';Need (-not [double]::IsNaN([double]$v) -and -not [double]::IsInfinity([double]$v) -and [double]$v -ge -1 -and [double]$v -le 4294967296) 'RECEIPT_NUMBER_CAP'}
            'h' {Need ($v -is [string] -and $v -cmatch '^[a-f0-9]{64}$') 'RECEIPT_HASH'}
            'g' {Need ($v -is [string] -and $v -cmatch '^[a-f0-9]{40}$') 'RECEIPT_BLOB'}
            'c' {Need ($v -is [string] -and $v -cmatch '^[A-Za-z0-9_.-]{1,128}$') 'RECEIPT_CODE'}
            'p' {Need ($v -is [string] -and $v -cmatch '^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$' -and $v.Length -le 1024 -and $v -notmatch '(^|/)\.\.?(/|$)') 'RECEIPT_RELATIVE_PATH'}
            't' {Need ($v -is [string] -and $v -match '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,7})?(?:Z|[+-]\d\d:\d\d)$') 'RECEIPT_TIME'}
            'u' {Need ($v -is [string] -and $v -cmatch '^https://(?:data|api)\.nuget\.org/[A-Za-z0-9./_-]{1,256}$') 'RECEIPT_OFFICIAL_URL'}
            default {throw 'RECEIPT_SCHEMA'}
        }
        $o[$k]=$v
    }
    return $o
}
function SelectRows($obj,[string]$key,[System.Collections.IDictionary]$spec,[int]$limit){
    $rows=@(Field $obj $key)
    if($rows.Count -eq 1 -and $null -eq $rows[0]){return ,@()}
    # Field returns a single array object; expand explicitly.
    if($rows.Count -eq 1 -and $rows[0] -is [Array]){$rows=@($rows[0])}
    Need ($rows.Count -le $limit) 'RECEIPT_ROWS_CAP'
    $out=@()
    foreach($row in $rows){Need ($null -ne $row) 'RECEIPT_ROW_NULL';$out+=,(SelectFields $row $spec)}
    return ,$out
}
function ProjectReceipt($terminal,$active){
    Need ($terminal.operation_id -ceq $buildId -and $terminal.terminal_status -cin @('HELD','REVIEW_REQUIRED')) 'TERMINAL_IDENTITY'
    $r=[ordered]@{schema=1;task_id=$taskId;authority='D-201/D-159';source_sha=$active.task.source_sha;source_tree=$active.task.source_tree;runner_blob=$active.task.runner_blob;manifest_head=$active.head;kind='owner_local_native_build';result=$terminal.terminal_status;activation_blob=$active.marker;adapter_blob=$active.adapter_blob}
    $r.summary=SelectFields $terminal ([ordered]@{reason='c';phase='c';reservation_created='b';preparation_complete='b';receipt_written='b';child_exit_unknown='b';host_started='b';wrapper_pack_verified='b';pack_verified='b';body_entered='b';source_body_blob='g';write_ahead_blob='g';source_pack_blob='g';receipt_sha256='h';elapsed_seconds='n';peak_observed_scratch_bytes='n';medium_token_verified='b';job_membership_verified='b';job_empty_confirmed='b';child_exit_code='n';input_leases_held='n';bound_audit_sha256='h'})
    $e=[ordered]@{}
    $p=Field $terminal 'platform'
    if($null -ne $p){
        $e.platform=SelectFields $p ([ordered]@{metadata_gate='b';dotnet_identity_gate='b';powershell_sha256='h';powershell_signature='c';framework_compiler_sha256='h';native_platform_admitted='b'})
        $e.platform.tools=SelectRows $p 'tools' ([ordered]@{label='c';sha256='h';prior_signature_valid='b'}) 14
        $e.platform.additional=SelectRows $p 'additional' ([ordered]@{label='c';sha256='h';signature_status='c';admission='c'}) 6
        $runtime=Field $p 'runtime_selection'
        if($null -ne $runtime){
            $e.platform.runtime_selection=SelectFields $runtime ([ordered]@{hostfxr='c';runtime='c';policy='c';sdk='c'})
            $e.platform.runtime_selection.configs=SelectRows $runtime 'configs' ([ordered]@{label='p';sha256='h';requested='c'}) 3
        }
    }
    $p=Field $terminal 'archives'
    if($null -ne $p){
        $e.archives=SelectFields $p ([ordered]@{quarantine_receipt_match='b';native_hash_match='b'})
        $e.archives.raw_hashes=SelectRows $p 'raw_hashes' ([ordered]@{id='c';version='c';matched='b'}) 13
        $e.archives.build_document_hashes=SelectRows $p 'build_document_hashes' ([ordered]@{path='p';sha256='h';bytes='n';utf8='b';semantics_review_required='b'}) 9
    }
    $p=Field $terminal 'tls'
    if($null -ne $p){$e.tls=SelectFields $p ([ordered]@{status='c';metadata_gate='b';medium_key_access='b';browser_trust_verified='b';chain_valid='b'})}
    $p=Field $terminal 'audit'
    if($null -ne $p){
        $e.audit=SelectFields $p ([ordered]@{gate='b';requests='n';body_bytes='n'})
        $e.audit.pages=SelectRows $p 'pages' ([ordered]@{kind='c';url='u';bytes='n';sha256='h';updated='t';elapsed_ms='n'}) 18
        $e.audit.http_attempts=SelectRows $p 'http_attempts' ([ordered]@{kind='c';url='u';status_code='n';elapsed_ms='n';content_length='n'}) 18
        $e.audit.packages=SelectRows $p 'packages' ([ordered]@{id='c';version='c';advisory='c'}) 13
        # Public identity/severity/page hash only; raw advisory URLs/ranges private.
        $e.audit.advisories=SelectRows $p 'advisories' ([ordered]@{id='c';version='c';severity='n';page_sha256='h'}) 4096
    }
    $p=Field $terminal 'source'
    if($null -ne $p){$e.source=SelectFields $p ([ordered]@{gate='b'});$e.source.files=SelectRows $p 'files' ([ordered]@{path='p';blob='g';bytes='n';matched='b'}) 17}
    $p=Field $terminal 'feed'
    if($null -ne $p){$e.feed=SelectFields $p ([ordered]@{gate='b'});$e.feed.packages=SelectRows $p 'packages' ([ordered]@{id='c';version='c';bytes='n';matched='b'}) 13}
    $p=Field $terminal 'child'
    if($null -ne $p){
        $e.child=SelectFields $p ([ordered]@{sha256='h';host_started='b';medium_tls_key_access='b';runtime_tls_status='c'})
        $e.child.commands=SelectRows $p 'commands' ([ordered]@{label='c';started='b';exit_confirmed='b';exit_code='n';descendants_quiescent='b';warning_pattern_match='b';log_bytes='n';log_sha256='h'}) 3
        $rest=Field $p 'restore'
        if($null -ne $rest){
            $e.child.restore=SelectFields $rest ([ordered]@{packages='n';extracted_files='n';extracted_bytes='n';native_sha256='h'})
            foreach($k in @('imports','targets')){
                $vals=@($rest.PSObject.Properties[$k].Value)
                Need ($vals.Count -le 16) 'RECEIPT_RESTORE_ARRAY'
                foreach($v in $vals){Need ($v -is [string] -and $v -match '^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$' -and $v -notmatch '(^|/)\.\.?(/|$)') 'RECEIPT_RESTORE_PATH'}
                $e.child.restore[$k]=$vals
            }
        }
        $out=Field $p 'output'
        if($null -ne $out){$e.child.output=SelectFields $out ([ordered]@{bytes='n';native_sha256='h';host_started='b'});$e.child.output.files=SelectRows $out 'files' ([ordered]@{path='p';bytes='n';sha256='h'}) 8192}
    }
    $r.evidence=$e
    if($r.result -ceq 'REVIEW_REQUIRED'){
        $q=$r.summary
        Need ($q.source_body_blob -ceq $literalBlob -and $q.write_ahead_blob -ceq $innerMarkerBlob -and $q.source_pack_blob -ceq $expectedPackBlob -and $q.wrapper_pack_verified -eq $true -and $q.reservation_created -eq $true -and $q.preparation_complete -eq $true -and $q.receipt_written -eq $true -and $q.child_exit_unknown -eq $false -and $q.host_started -eq $false -and $q.medium_token_verified -eq $true -and $q.job_membership_verified -eq $true -and $q.job_empty_confirmed -eq $true -and $q.child_exit_code -eq 0 -and $q.input_leases_held -eq 30 -and $q.elapsed_seconds -lt 1500 -and $q.peak_observed_scratch_bytes -le 512MB) 'RECEIPT_SUCCESS_FLAGS'
        Need ($e.platform.native_platform_admitted -eq $true -and $e.platform.tools.Count -eq 14 -and $e.platform.additional.Count -eq 6 -and $e.archives.raw_hashes.Count -eq 13 -and $e.archives.build_document_hashes.Count -eq 9 -and $e.archives.native_hash_match -eq $true -and $e.tls.status -ceq 'DEFERRED_NOT_RUN' -and $e.tls.metadata_gate -eq $false -and $e.tls.medium_key_access -eq $false -and $e.tls.chain_valid -eq $false -and $e.tls.browser_trust_verified -eq $false -and $e.child.medium_tls_key_access -eq $false -and $e.child.runtime_tls_status -ceq 'DEFERRED_NOT_RUN' -and $e.audit.gate -eq $true -and $e.audit.requests -ge 3 -and $e.audit.requests -le 18 -and $e.audit.pages.Count -eq $e.audit.requests -and $e.audit.http_attempts.Count -eq $e.audit.requests -and $e.audit.advisories.Count -eq 0 -and $e.audit.packages.Count -eq 13 -and $e.source.gate -eq $true -and $e.source.files.Count -eq 17 -and $e.feed.gate -eq $true -and $e.feed.packages.Count -eq 13) 'RECEIPT_SUCCESS_GATES'
        Need ($e.child.commands.Count -eq 3 -and $e.child.restore.packages -eq 13 -and $e.child.output.files.Count -ge 4 -and $e.child.output.host_started -eq $false -and $e.child.output.native_sha256 -ceq '922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f') 'RECEIPT_SUCCESS_BUILD'
        $labels=@('sdk_version','locked_restore','compile')
        for($i=0;$i -lt 3;$i++){$row=$e.child.commands[$i];Need ($row.label -ceq $labels[$i] -and $row.started -eq $true -and $row.exit_confirmed -eq $true -and $row.exit_code -eq 0 -and $row.descendants_quiescent -eq $true -and $row.warning_pattern_match -eq $false) 'RECEIPT_SUCCESS_COMMAND'}
    }
    return $r
}
function JsonBytes($obj){return ,($utf8.GetBytes(($obj|ConvertTo-Json -Depth 24 -Compress)+[char]10))}
function VerifyPublishedShape($r,$active){
    Need ($r.schema -eq 1 -and $r.task_id -ceq $taskId -and $r.authority -ceq 'D-201/D-159' -and $r.kind -ceq 'owner_local_native_build' -and $r.result -cin @('HELD','REVIEW_REQUIRED') -and $r.activation_blob -ceq $active.marker -and $r.adapter_blob -ceq $active.adapter_blob -and $r.manifest_head -ceq $active.head) 'RECEIPT_IDENTITY'
    foreach($k in @('source_sha','source_tree','runner_blob')){Need ($r.$k -ceq $active.task.$k) 'RECEIPT_SOURCE'}
    # Reprojection validates every allowlisted field and rejects extra fields
    # on already-published or recovered receipts. No new execution evidence.
    $native=[ordered]@{operation_id=$buildId;terminal_status=$r.result}
    foreach($p in $r.summary.PSObject.Properties){$native[$p.Name]=$p.Value}
    foreach($p in $r.evidence.PSObject.Properties){$native[$p.Name]=$p.Value}
    $nativeObject=ConvertFrom-Json -InputObject ($native|ConvertTo-Json -Depth 24 -Compress)
    $projected=ProjectReceipt $nativeObject $active
    Need ((Blob (JsonBytes $projected)) -ceq (Blob (JsonBytes $r))) 'RECEIPT_PROJECTION'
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
    Need ((Blob ([IO.File]::ReadAllBytes((Join-Path $journal 'receipt.json')))) -ceq (Blob $body)) 'LOCAL_RECEIPT_CHANGED'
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
    $expectedSelf=Join-Path $root $selfPath
    Need ($PSCommandPath -ieq $expectedSelf) 'RUN_FROM_REPO_ROOT'
    $gitExe=(Get-Command git.exe -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
    $gitItem=Get-Item -LiteralPath $gitExe -Force
    Need (-not $gitItem.PSIsContainer -and -not ($gitItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'GIT_EXECUTABLE'
    $programFiles=[Environment]::GetFolderPath([Environment+SpecialFolder]::ProgramFiles)
    Need ($gitExe.StartsWith(($programFiles.TrimEnd('\')+'\Git\'),[StringComparison]::OrdinalIgnoreCase)) 'GIT_PROTECTED_INSTALL_REQUIRED'
    $trusted=@('S-1-5-18','S-1-5-32-544','S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464')
    $p=$gitExe
    while($p){
        $i=Get-Item -LiteralPath $p -Force
        Need (-not ($i.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'GIT_INSTALL_LINK'
        $acl=Get-Acl -LiteralPath $p
        Need ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -in $trusted) 'GIT_INSTALL_OWNER'
        $mask=[Security.AccessControl.FileSystemRights]'Write,Delete,DeleteSubdirectoriesAndFiles,ChangePermissions,TakeOwnership'
        foreach($ace in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])){
            if($ace.AccessControlType -eq 'Allow' -and ($ace.FileSystemRights -band $mask) -and -not ($ace.PropagationFlags -band [Security.AccessControl.PropagationFlags]::InheritOnly)){Need ($ace.IdentityReference.Value -in $trusted) 'GIT_INSTALL_WRITER'}
        }
        if($p -ieq $programFiles){break}
        $p=[IO.Path]::GetDirectoryName($p)
    }
    Need ($null -ne $p -and $p -ieq $programFiles) 'GIT_INSTALL_ROOT'
    $active=LoadTask
    if($Action -ceq 'status'){Write-Output ('WORKSPACE_READY '+$taskId+' '+$active.head);return}
    $existing=RemoteRef $receiptRef
    if($null -ne $existing){
        FetchRef $receiptRef $existing
        $raw=GitFile $existing $receiptPath
        VerifyPublishedShape (ReadJson $raw 2MB) $active
        VerifyReceiptCommit $existing $active $raw
        Write-Output ('WORKSPACE_ALREADY_PUBLISHED '+$existing)
        return
    }
    $runtime=SafeDirectory (Join-Path $root '.runtime')
    $workspace=SafeDirectory (Join-Path $runtime 'workspace')
    $journal=Join-Path $workspace $taskId
    $startedPath=Join-Path $journal 'started.json'
    $receipt=Join-Path $journal 'receipt.json'
    $terminalFile=Join-Path $journal 'native-terminal.json'
    $new=$false
    if(-not (Test-Path -LiteralPath $journal)){
        # New-Item without Force must win exclusive directory creation.
        [void](New-Item -ItemType Directory -Path $journal -ErrorAction Stop)
        $new=$true
    }
    [void](SafeDirectory $journal)
    foreach($name in @('started.json','receipt.json','native-terminal.json','publishing.lock','commit.txt','published.txt','receipt.index')){
        $p=Join-Path $journal $name
        if(Test-Path -LiteralPath $p){$i=Get-Item -LiteralPath $p -Force;Need (-not $i.PSIsContainer -and -not ($i.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'JOURNAL_FILE_LINK'}
    }
    if($new){
        # Hold exact adapter bytes through native invocation. No dynamic evaluation.
        $adapter=Join-Path $root $adapterPath
        $lease=[IO.File]::Open($adapter,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        try{
            Need ($lease.Length -le 512KB) 'ADAPTER_SIZE'
            $raw=[byte[]]::new([int]$lease.Length);$at=0
            while($at -lt $raw.Length){$n=$lease.Read($raw,$at,$raw.Length-$at);Need ($n -gt 0) 'ADAPTER_READ';$at+=$n}
            $text=$utf8.GetString($raw)
            CheckIdentity ($utf8.GetBytes($text.Replace(([string][char]13+[char]10),[string][char]10))) $active.adapter_blob
            $tokens=$null;$errors=$null
            [void][System.Management.Automation.Language.Parser]::ParseFile($adapter,[ref]$tokens,[ref]$errors)
            Need (@($errors).Count -eq 0) 'D199_ADAPTER_PARSE_HOLD'
            $again=LoadTask
            Need ($again.head -ceq $active.head -and $null -eq (RemoteRef $receiptRef)) 'TASK_CHANGED_RECONCILE'
            NewFile $startedPath (JsonBytes ([ordered]@{task_id=$taskId;source_sha=$active.task.source_sha;manifest_head=$active.head;activation_blob=$active.marker;adapter_blob=$active.adapter_blob}))
            Write-Host 'WORKSPACE_RUNNING LAP-P019-BUILD-03 (one conditional native attempt)'
            $out=@(& $adapter -WorkspacePackBytes $active.pack -WorkspaceManifestHead $active.head -WorkspaceJournal $journal)
            $lines=@($out|Where-Object {$_ -is [string] -and $_.StartsWith('LAP_P019_BUILD ')})
            Need ($lines.Count -eq 1) 'NATIVE_TERMINAL_UNKNOWN_NO_REPLAY'
            $terminalBytes=$utf8.GetBytes($lines[0].Substring('LAP_P019_BUILD '.Length))
            Need ($terminalBytes.Length -le 2MB) 'NATIVE_TERMINAL_CAP'
            NewFile $terminalFile $terminalBytes
            $body=JsonBytes (ProjectReceipt (ReadJson $terminalBytes 2MB) $active)
            Need ($body.Length -le 2MB) 'RECEIPT_CAP'
            NewFile $receipt $body
        }finally{$lease.Dispose()}
    }else{
        Need ((Test-Path -LiteralPath $startedPath -PathType Leaf) -and (Test-Path -LiteralPath $terminalFile -PathType Leaf) -and (Test-Path -LiteralPath $receipt -PathType Leaf)) 'LOCAL_OUTCOME_UNKNOWN_NO_REPLAY'
        $started=ReadJson ([IO.File]::ReadAllBytes($startedPath)) 65536
        Need ($started.task_id -ceq $taskId -and $started.source_sha -ceq $active.task.source_sha -and $started.manifest_head -ceq $active.head -and $started.activation_blob -ceq $active.marker -and $started.adapter_blob -ceq $active.adapter_blob) 'JOURNAL_IDENTITY'
        $body=[IO.File]::ReadAllBytes($receipt)
        $expected=JsonBytes (ProjectReceipt (ReadJson ([IO.File]::ReadAllBytes($terminalFile)) 2MB) $active)
        Need ((Blob $body) -ceq (Blob $expected)) 'LOCAL_RECEIPT_CHANGED'
    }
    VerifyPublishedShape (ReadJson $body 2MB) $active
    # A publication lock is never removed after an ambiguous push. Reconcile
    # remote ref first on a subsequent status/run; never rerun native code.
    NewFile (Join-Path $journal 'publishing.lock') ($utf8.GetBytes("one foreground publisher"))
    PublishReceipt $active $journal $body
    Write-Output 'Engineering review required; do not repeat the build.'
}catch{
    $reason=$_.Exception.Message
    if($reason -cnotmatch '^[A-Z_0-9]{3,100}$'){$reason='NATIVE_WORKSPACE_EXCEPTION'}
    Write-Output ('WORKSPACE_STOP: '+$reason+'; preserve local journal, reconcile before retry.')
    exit 1
}
