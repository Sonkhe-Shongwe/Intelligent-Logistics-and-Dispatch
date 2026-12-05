& {
    $ErrorActionPreference='Stop'
    function Assert-D212($ok,$code){if(-not $ok){throw $code}}
    function Git-D212([string[]]$argv){$v=@(& $git @argv);Assert-D212 ($LASTEXITCODE -eq 0) 'GIT_FAILED';$v}
    function Check-FiltersD212([string[]]$paths){
        for($i=0;$i -lt $paths.Count;$i+=32){
            $last=[Math]::Min($i+31,$paths.Count-1)
            $part=@($paths[$i..$last])
            $rows=@(Git-D212 (@('check-attr','filter','--')+$part))
            Assert-D212 ($rows.Count -eq $part.Count) 'FILTER_ATTRIBUTE_COUNT'
            foreach($row in $rows){Assert-D212 ($row -cmatch ': filter: (unspecified|unset)
    try {
        $expected='ACTIVATION_HEAD'
        $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
        try{Assert-D212 (([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'ADMIN_REQUIRED'}finally{$identity.Dispose()}
        $git=(Get-Command git.exe -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
        foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_SSH_COMMAND','GIT_EXEC_PATH')){
            Assert-D212 (-not [Environment]::GetEnvironmentVariable($key)) 'GIT_ENVIRONMENT'
        }
        $root=(Get-Location).Path
        Assert-D212 ((Git-D212 @('rev-parse','--show-toplevel')).Replace('/','\') -ieq $root) 'REPO_ROOT'
        Assert-D212 ((Git-D212 @('symbolic-ref','--short','HEAD')) -ceq 'main') 'BRANCH'
        $matchesFound=@(& $git config --show-scope --name-only --get-regexp '^(core\.(hookspath|fsmonitor|sshcommand|worktree)|filter\.|url\.|remote\.origin\.(uploadpack|receivepack|proxy|vcs)|include\.|includeif\.)')
        $configExit=$LASTEXITCODE
        Assert-D212 ($configExit -in @(0,1)) 'GIT_CONFIG_QUERY'
        Assert-D212 (($configExit -eq 1 -and $matchesFound.Count -eq 0) -or ($configExit -eq 0 -and $matchesFound.Count -gt 0)) 'GIT_CONFIG_RESULT'
        foreach($entry in $matchesFound){
            Assert-D212 ($entry -cmatch '^(system|global)\s+filter\.lfs\.(clean|smudge|process|required)$') 'CUSTOM_GIT_CONFIG'
        }
        $env:GIT_CONFIG_PARAMETERS="'filter.lfs.clean=' 'filter.lfs.smudge=' 'filter.lfs.process=' 'filter.lfs.required=false'"
        $isolationInstalled=$true
        foreach($key in @('clean','smudge','process','required')){
            $value=@(Git-D212 @('config','--get',('filter.lfs.'+$key))) -join ''
            $want=if($key -ceq 'required'){'false'}else{''}
            Assert-D212 ($value -ceq $want) 'LFS_EFFECTIVE_CONFIG'
        }
        foreach($hook in @('post-merge','post-checkout','reference-transaction','pre-merge-commit','pre-auto-gc','post-index-change')){
            Assert-D212 (-not (Test-Path -LiteralPath (Git-D212 @('rev-parse','--git-path',('hooks/'+$hook))))) 'CUSTOM_HOOK'
        }
        $origin=@(Git-D212 @('remote','get-url','--all','origin'))
        $urls=@('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','ssh://git@github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','ssh://git@github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch')
        Assert-D212 ($origin.Count -eq 1 -and $origin[0] -cin $urls) 'ORIGIN'
        Check-FiltersD212 @(Git-D212 @('-c','core.quotePath=false','ls-files'))
        Assert-D212 (@(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'DIRTY'
        $local=Git-D212 @('rev-parse','HEAD')
        Git-D212 @('fetch','--no-tags','--no-recurse-submodules','--no-auto-maintenance','origin','refs/heads/main')|Out-Null
        Assert-D212 ((Git-D212 @('rev-parse','FETCH_HEAD')) -ceq $expected) 'REMOTE_HEAD'
        Git-D212 @('merge-base','--is-ancestor',$local,$expected)|Out-Null
        $targetPaths=@(Git-D212 @('-c','core.quotePath=false','ls-tree','-r','--name-only',$expected))
        Assert-D212 (@($targetPaths|Where-Object {$_ -cmatch '(^|/)\.gitattributes
        Assert-D212 ((Git-D212 @('rev-parse','HEAD')) -ceq $expected -and @(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'SYNC'
        foreach($path in @('scripts/local-compile-d212.ps1','docs/engineering/D212_LOCAL_COMPILE_01_WRITE_AHEAD.json','CONTINUATION_STATE.json')){
            $file=Join-Path $root $path
            $cursor=$file
            while($cursor){
                Assert-D212 (-not ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE'
                $parent=Split-Path -Parent $cursor;if($parent -eq $cursor){break};$cursor=$parent
            }
            $want=Git-D212 @('rev-parse',('HEAD:'+$path))
            $actual=Git-D212 @('hash-object','--no-filters','--',$path)
            if($actual -cne $want){
                $utf8=[Text.UTF8Encoding]::new($false,$true)
                $str=$utf8.GetString([IO.File]::ReadAllBytes($file)).Replace(([string][char]13+[char]10),[string][char]10)
                $bytes=$utf8.GetBytes($str)
                $prefix=[Text.Encoding]::ASCII.GetBytes("blob "+$bytes.Length+[char]0)
                $sha=[Security.Cryptography.SHA1]::Create()
                try{$actual=[BitConverter]::ToString($sha.ComputeHash([byte[]]($prefix+$bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
            }
            Assert-D212 ($actual -ceq $want) 'LOCAL_BLOB'
        }
        Assert-D212 ((Git-D212 @('rev-parse','HEAD:scripts/local-compile-d212.ps1')) -ceq 'D212_SCRIPT_BLOB') 'SCRIPT_IDENTITY'
        & (Join-Path $root 'scripts/local-compile-d212.ps1') -ExpectedHead $expected
    }catch{
        $code=$_.Exception.Message
        if($code -cnotmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code='BOOTSTRAP_FAILED'}
        Write-Output ('LAP_D212_STOP '+$code)
    }finally{
        if($isolationInstalled){Remove-Item Env:GIT_CONFIG_PARAMETERS -ErrorAction Stop}
    }
}) 'ACTIVE_FILTER_ATTRIBUTE'}
        }
    }
    $isolationInstalled=$false
    try {
        $expected='ACTIVATION_HEAD'
        $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
        try{Assert-D212 (([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'ADMIN_REQUIRED'}finally{$identity.Dispose()}
        $git=(Get-Command git.exe -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
        foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_SSH_COMMAND','GIT_EXEC_PATH')){
            Assert-D212 (-not [Environment]::GetEnvironmentVariable($key)) 'GIT_ENVIRONMENT'
        }
        $root=(Get-Location).Path
        Assert-D212 ((Git-D212 @('rev-parse','--show-toplevel')).Replace('/','\') -ieq $root) 'REPO_ROOT'
        Assert-D212 ((Git-D212 @('symbolic-ref','--short','HEAD')) -ceq 'main') 'BRANCH'
        $matchesFound=@(& $git config --show-scope --name-only --get-regexp '^(core\.(hookspath|fsmonitor|sshcommand|worktree)|filter\.|url\.|remote\.origin\.(uploadpack|receivepack|proxy|vcs)|include\.|includeif\.)')
        $configExit=$LASTEXITCODE
        Assert-D212 ($configExit -in @(0,1)) 'GIT_CONFIG_QUERY'
        Assert-D212 (($configExit -eq 1 -and $matchesFound.Count -eq 0) -or ($configExit -eq 0 -and $matchesFound.Count -gt 0)) 'GIT_CONFIG_RESULT'
        foreach($entry in $matchesFound){
            Assert-D212 ($entry -cmatch '^(system|global)\s+filter\.lfs\.(clean|smudge|process|required)$') 'CUSTOM_GIT_CONFIG'
        }
        $env:GIT_CONFIG_PARAMETERS="'filter.lfs.clean=' 'filter.lfs.smudge=' 'filter.lfs.process=' 'filter.lfs.required=false'"
        $isolationInstalled=$true
        foreach($key in @('clean','smudge','process','required')){
            $value=@(Git-D212 @('config','--get',('filter.lfs.'+$key))) -join ''
            $want=if($key -ceq 'required'){'false'}else{''}
            Assert-D212 ($value -ceq $want) 'LFS_EFFECTIVE_CONFIG'
        }
        foreach($hook in @('post-merge','post-checkout','reference-transaction','pre-merge-commit','pre-auto-gc','post-index-change')){
            Assert-D212 (-not (Test-Path -LiteralPath (Git-D212 @('rev-parse','--git-path',('hooks/'+$hook))))) 'CUSTOM_HOOK'
        }
        $origin=@(Git-D212 @('remote','get-url','--all','origin'))
        $urls=@('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','ssh://git@github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','ssh://git@github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch')
        Assert-D212 ($origin.Count -eq 1 -and $origin[0] -cin $urls) 'ORIGIN'
        Assert-D212 (@(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'DIRTY'
        $local=Git-D212 @('rev-parse','HEAD')
        Git-D212 @('fetch','--no-tags','--no-recurse-submodules','--no-auto-maintenance','origin','refs/heads/main')|Out-Null
        Assert-D212 ((Git-D212 @('rev-parse','FETCH_HEAD')) -ceq $expected) 'REMOTE_HEAD'
        Git-D212 @('merge-base','--is-ancestor',$local,$expected)|Out-Null
        Git-D212 @('merge','--ff-only','--no-edit',$expected)|Out-Null
        Assert-D212 ((Git-D212 @('rev-parse','HEAD')) -ceq $expected -and @(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'SYNC'
        foreach($path in @('scripts/local-compile-d212.ps1','docs/engineering/D212_LOCAL_COMPILE_01_WRITE_AHEAD.json','CONTINUATION_STATE.json')){
            $file=Join-Path $root $path
            $cursor=$file
            while($cursor){
                Assert-D212 (-not ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE'
                $parent=Split-Path -Parent $cursor;if($parent -eq $cursor){break};$cursor=$parent
            }
            $want=Git-D212 @('rev-parse',('HEAD:'+$path))
            $actual=Git-D212 @('hash-object','--no-filters','--',$path)
            if($actual -cne $want){
                $utf8=[Text.UTF8Encoding]::new($false,$true)
                $str=$utf8.GetString([IO.File]::ReadAllBytes($file)).Replace(([string][char]13+[char]10),[string][char]10)
                $bytes=$utf8.GetBytes($str)
                $prefix=[Text.Encoding]::ASCII.GetBytes("blob "+$bytes.Length+[char]0)
                $sha=[Security.Cryptography.SHA1]::Create()
                try{$actual=[BitConverter]::ToString($sha.ComputeHash([byte[]]($prefix+$bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
            }
            Assert-D212 ($actual -ceq $want) 'LOCAL_BLOB'
        }
        Assert-D212 ((Git-D212 @('rev-parse','HEAD:scripts/local-compile-d212.ps1')) -ceq 'D212_SCRIPT_BLOB') 'SCRIPT_IDENTITY'
        & (Join-Path $root 'scripts/local-compile-d212.ps1') -ExpectedHead $expected
    }catch{
        $code=$_.Exception.Message
        if($code -cnotmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code='BOOTSTRAP_FAILED'}
        Write-Output ('LAP_D212_STOP '+$code)
    }
}}).Count -eq 0) 'TARGET_ATTRIBUTES'
        Check-FiltersD212 $targetPaths
        Git-D212 @('merge','--ff-only','--no-edit',$expected)|Out-Null
        Check-FiltersD212 @(Git-D212 @('-c','core.quotePath=false','ls-files'))
        Assert-D212 ((Git-D212 @('rev-parse','HEAD')) -ceq $expected -and @(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'SYNC'
        foreach($path in @('scripts/local-compile-d212.ps1','docs/engineering/D212_LOCAL_COMPILE_01_WRITE_AHEAD.json','CONTINUATION_STATE.json')){
            $file=Join-Path $root $path
            $cursor=$file
            while($cursor){
                Assert-D212 (-not ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE'
                $parent=Split-Path -Parent $cursor;if($parent -eq $cursor){break};$cursor=$parent
            }
            $want=Git-D212 @('rev-parse',('HEAD:'+$path))
            $actual=Git-D212 @('hash-object','--no-filters','--',$path)
            if($actual -cne $want){
                $utf8=[Text.UTF8Encoding]::new($false,$true)
                $str=$utf8.GetString([IO.File]::ReadAllBytes($file)).Replace(([string][char]13+[char]10),[string][char]10)
                $bytes=$utf8.GetBytes($str)
                $prefix=[Text.Encoding]::ASCII.GetBytes("blob "+$bytes.Length+[char]0)
                $sha=[Security.Cryptography.SHA1]::Create()
                try{$actual=[BitConverter]::ToString($sha.ComputeHash([byte[]]($prefix+$bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
            }
            Assert-D212 ($actual -ceq $want) 'LOCAL_BLOB'
        }
        Assert-D212 ((Git-D212 @('rev-parse','HEAD:scripts/local-compile-d212.ps1')) -ceq 'D212_SCRIPT_BLOB') 'SCRIPT_IDENTITY'
        & (Join-Path $root 'scripts/local-compile-d212.ps1') -ExpectedHead $expected
    }catch{
        $code=$_.Exception.Message
        if($code -cnotmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code='BOOTSTRAP_FAILED'}
        Write-Output ('LAP_D212_STOP '+$code)
    }
}) 'ACTIVE_FILTER_ATTRIBUTE'}
        }
    }
    $isolationInstalled=$false
    try {
        $expected='ACTIVATION_HEAD'
        $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
        try{Assert-D212 (([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'ADMIN_REQUIRED'}finally{$identity.Dispose()}
        $git=(Get-Command git.exe -CommandType Application -ErrorAction Stop|Select-Object -First 1).Source
        foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_SSH_COMMAND','GIT_EXEC_PATH')){
            Assert-D212 (-not [Environment]::GetEnvironmentVariable($key)) 'GIT_ENVIRONMENT'
        }
        $root=(Get-Location).Path
        Assert-D212 ((Git-D212 @('rev-parse','--show-toplevel')).Replace('/','\') -ieq $root) 'REPO_ROOT'
        Assert-D212 ((Git-D212 @('symbolic-ref','--short','HEAD')) -ceq 'main') 'BRANCH'
        $matchesFound=@(& $git config --show-scope --name-only --get-regexp '^(core\.(hookspath|fsmonitor|sshcommand|worktree)|filter\.|url\.|remote\.origin\.(uploadpack|receivepack|proxy|vcs)|include\.|includeif\.)')
        $configExit=$LASTEXITCODE
        Assert-D212 ($configExit -in @(0,1)) 'GIT_CONFIG_QUERY'
        Assert-D212 (($configExit -eq 1 -and $matchesFound.Count -eq 0) -or ($configExit -eq 0 -and $matchesFound.Count -gt 0)) 'GIT_CONFIG_RESULT'
        foreach($entry in $matchesFound){
            Assert-D212 ($entry -cmatch '^(system|global)\s+filter\.lfs\.(clean|smudge|process|required)$') 'CUSTOM_GIT_CONFIG'
        }
        $env:GIT_CONFIG_PARAMETERS="'filter.lfs.clean=' 'filter.lfs.smudge=' 'filter.lfs.process=' 'filter.lfs.required=false'"
        $isolationInstalled=$true
        foreach($key in @('clean','smudge','process','required')){
            $value=@(Git-D212 @('config','--get',('filter.lfs.'+$key))) -join ''
            $want=if($key -ceq 'required'){'false'}else{''}
            Assert-D212 ($value -ceq $want) 'LFS_EFFECTIVE_CONFIG'
        }
        foreach($hook in @('post-merge','post-checkout','reference-transaction','pre-merge-commit','pre-auto-gc','post-index-change')){
            Assert-D212 (-not (Test-Path -LiteralPath (Git-D212 @('rev-parse','--git-path',('hooks/'+$hook))))) 'CUSTOM_HOOK'
        }
        $origin=@(Git-D212 @('remote','get-url','--all','origin'))
        $urls=@('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','ssh://git@github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','ssh://git@github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch')
        Assert-D212 ($origin.Count -eq 1 -and $origin[0] -cin $urls) 'ORIGIN'
        Assert-D212 (@(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'DIRTY'
        $local=Git-D212 @('rev-parse','HEAD')
        Git-D212 @('fetch','--no-tags','--no-recurse-submodules','--no-auto-maintenance','origin','refs/heads/main')|Out-Null
        Assert-D212 ((Git-D212 @('rev-parse','FETCH_HEAD')) -ceq $expected) 'REMOTE_HEAD'
        Git-D212 @('merge-base','--is-ancestor',$local,$expected)|Out-Null
        Git-D212 @('merge','--ff-only','--no-edit',$expected)|Out-Null
        Assert-D212 ((Git-D212 @('rev-parse','HEAD')) -ceq $expected -and @(Git-D212 @('status','--porcelain=v1','--untracked-files=all')).Count -eq 0) 'SYNC'
        foreach($path in @('scripts/local-compile-d212.ps1','docs/engineering/D212_LOCAL_COMPILE_01_WRITE_AHEAD.json','CONTINUATION_STATE.json')){
            $file=Join-Path $root $path
            $cursor=$file
            while($cursor){
                Assert-D212 (-not ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) 'REPARSE'
                $parent=Split-Path -Parent $cursor;if($parent -eq $cursor){break};$cursor=$parent
            }
            $want=Git-D212 @('rev-parse',('HEAD:'+$path))
            $actual=Git-D212 @('hash-object','--no-filters','--',$path)
            if($actual -cne $want){
                $utf8=[Text.UTF8Encoding]::new($false,$true)
                $str=$utf8.GetString([IO.File]::ReadAllBytes($file)).Replace(([string][char]13+[char]10),[string][char]10)
                $bytes=$utf8.GetBytes($str)
                $prefix=[Text.Encoding]::ASCII.GetBytes("blob "+$bytes.Length+[char]0)
                $sha=[Security.Cryptography.SHA1]::Create()
                try{$actual=[BitConverter]::ToString($sha.ComputeHash([byte[]]($prefix+$bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
            }
            Assert-D212 ($actual -ceq $want) 'LOCAL_BLOB'
        }
        Assert-D212 ((Git-D212 @('rev-parse','HEAD:scripts/local-compile-d212.ps1')) -ceq 'D212_SCRIPT_BLOB') 'SCRIPT_IDENTITY'
        & (Join-Path $root 'scripts/local-compile-d212.ps1') -ExpectedHead $expected
    }catch{
        $code=$_.Exception.Message
        if($code -cnotmatch '^[A-Z][A-Z0-9_]{2,80}$'){$code='BOOTSTRAP_FAILED'}
        Write-Output ('LAP_D212_STOP '+$code)
    }
}
