# Audit the existing disposable hosted core publish, not an owner or distribution folder.
param([Parameter(Mandatory=$true)][string]$Candidate,[Parameter(Mandatory=$true)][string]$Source,[Parameter(Mandatory=$true)][string]$PackageRoot)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or $env:RUNNER_OS -cne 'Windows' -or $env:GITHUB_RUN_ATTEMPT -cne '1'){throw 'BOM_SCOPE'}
$candidatePath=(Resolve-Path -LiteralPath $Candidate).Path
$expectedCandidate=Join-Path $env:RUNNER_TEMP 'fast-ci-build/publish-candidate'
if($candidatePath -cne (Resolve-Path -LiteralPath $expectedCandidate).Path){throw 'BOM_CANDIDATE_SCOPE'}
function SafeRelative([string]$name){
    if($name -cnotmatch '^[A-Za-z0-9_.+-]+(/[A-Za-z0-9_.+-]+)*$' -or ($name.Split('/') -contains '..') -or ($name.Split('/') -contains '.')){throw 'BOM_RELATIVE_PATH'}
    return $name
}
function Digest([string]$path){return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
$pins=Get-Content -LiteralPath (Join-Path $Source 'ci-pins.json') -Raw|ConvertFrom-Json
$locked=@{}
foreach($p in $pins.packages){$locked["$($p.id)/$($p.version)"]=$p}
$deps=Get-Content -LiteralPath (Join-Path $Candidate 'RecoveryProof.deps.json') -Raw|ConvertFrom-Json -AsHashtable
$targetName=$deps.runtimeTarget.name
if($targetName -cne '.NETCoreApp,Version=v10.0/win-x64' -or -not $deps.targets.Contains($targetName)){throw 'BOM_TARGET'}
$target=$deps.targets[$targetName]
$expected=@{}
function Add-File([string]$name,[string]$origin,[string]$sourceFile){
    $name=SafeRelative $name
    if($expected.ContainsKey($name)){throw 'BOM_FILE_COLLISION'}
    $file=Join-Path $Candidate $name
    if(-not (Test-Path -LiteralPath $file -PathType Leaf)){throw 'BOM_FILE_MISSING'}
    $hash=Digest $file
    if($sourceFile -and $hash -cne (Digest $sourceFile)){throw 'BOM_FILE_HASH'}
    $expected[$name]=@{origin=$origin;hash=$hash}
}
foreach($name in @('RecoveryProof.exe','RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json')){
    Add-File $name 'application' ''
}
# Debug symbols are local development output, not an approved distribution choice.
if(Test-Path -LiteralPath (Join-Path $Candidate 'RecoveryProof.pdb') -PathType Leaf){Add-File 'RecoveryProof.pdb' 'development-symbols' ''}
foreach($name in @('fixture.json','web/index.html','web/ui.css','web/ui.js','web/workspace-requests.js','web/workspace-projections.js','web/operational-map.mjs')){
    Add-File $name 'application-content' (Join-Path $Source $name)
}
$packageCounts=@{}
foreach($entry in $target.GetEnumerator()){
    $identity=[string]$entry.Key
    if(-not $deps.libraries.Contains($identity)){throw 'BOM_LIBRARY_METADATA'}
    $lib=$deps.libraries[$identity]
    if($lib.type -ceq 'project'){
        if($identity -cnotmatch '^RecoveryProof/[0-9.]+$'){throw 'BOM_PROJECT'}
        continue
    }
    if($lib.type -cne 'package' -or -not $locked.ContainsKey($identity)){throw 'BOM_UNPINNED_LIBRARY'}
    $pin=$locked[$identity]
    $pkg=Join-Path $PackageRoot "$($pin.id)/$($pin.version)"
    $packageCounts[$identity]=0
    foreach($kind in @('runtime','native','resources','runtimeTargets')){
        if(-not $entry.Value.Contains($kind)){continue}
        foreach($asset in $entry.Value[$kind].GetEnumerator()){
            $rel=SafeRelative ([string]$asset.Key)
            $leaf=[IO.Path]::GetFileName($rel)
            if($leaf -ceq '_._'){continue}
            if($kind -ceq 'runtimeTargets' -and $asset.Value.rid -cne 'win-x64'){throw 'BOM_RUNTIME_TARGET_REVIEW'}
            $names=@($leaf,$rel)|Select-Object -Unique
            if($kind -ceq 'resources'){$names=@("$($asset.Value.locale)/$leaf",$rel)|Select-Object -Unique}
            $matches=@($names|Where-Object{Test-Path -LiteralPath (Join-Path $Candidate $_) -PathType Leaf})
            if($matches.Count -ne 1){throw 'BOM_ASSET_LOCATION'}
            Add-File $matches[0] $identity (Join-Path $pkg $rel)
            $packageCounts[$identity]++
        }
    }
}
if(-not $expected.ContainsKey('e_sqlite3.dll')){throw 'BOM_NATIVE_MISSING'}
$all=@(Get-ChildItem -LiteralPath $Candidate -Recurse -Force)
if(@($all|Where-Object{($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0}).Count){throw 'BOM_REPARSE_POINT'}
$files=@($all|Where-Object{-not $_.PSIsContainer})
foreach($file in $files){
    $rel=SafeRelative ([IO.Path]::GetRelativePath($candidatePath,$file.FullName).Replace('\','/'))
    if(-not $expected.ContainsKey($rel)){throw 'BOM_UNCLASSIFIED_FILE'}
}
if($files.Count -ne $expected.Count){throw 'BOM_FILE_COUNT'}
# Relay only fixed package IDs, counts, and hashes of classified publish files.
# Licence declarations and notice-like file counts are metadata, not legal clearance.
foreach($key in @($locked.Keys|Sort-Object)){
    $pin=$locked[$key];$pkg=Join-Path $PackageRoot "$($pin.id)/$($pin.version)"
    $nuspec=Join-Path $pkg "$($pin.id).nuspec"
    [xml]$xml=Get-Content -LiteralPath $nuspec -Raw
    $node=$xml.SelectSingleNode("//*[local-name()='metadata']/*[local-name()='license']")
    $kind='none';$value='unresolved'
    if($null -ne $node){
        $kind=$node.GetAttribute('type');$value=$node.InnerText.Trim()
        if($kind -cnotmatch '^(expression|file)$' -or $value -cnotmatch '^[A-Za-z0-9_.+ /()-]{1,120}$'){throw 'BOM_LICENCE_METADATA_REVIEW'}
    }
    # Read original pinned archive entries, not only the extracted-cache filename subset.
    $archivePath=Join-Path $pkg "$($pin.id).$($pin.version).nupkg"
    $archive=[IO.Compression.ZipFile]::OpenRead($archivePath)
    $noticeCount=0
    $declaredFound=$false
    try{
        $declaredPath=if($kind -ceq 'file'){SafeRelative ($value.Replace('\','/'))}else{''}
        foreach($item in $archive.Entries){
            if(-not $item.Name){continue}
            $isDeclared=$declaredPath -and $item.FullName -ceq $declaredPath
            if(-not $isDeclared -and $item.Name -notmatch '^(licen[cs]e|notice|copying|copyright|third[._ -]?party[._ -]?notices?|third[._ -]?party[._ -]?licen[cs]es?)([._ -].*)?$'){continue}
            $rel=SafeRelative $item.FullName
            if($item.Length -le 0 -or $item.Length -gt 2097152){throw 'BOM_NOTICE_SIZE_REVIEW'}
            $stream=$item.Open()
            try{$hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($stream)).ToLowerInvariant()}finally{$stream.Dispose()}
            $cachePath=Join-Path $pkg $rel
            $cacheStatus='not-extracted'
            if(Test-Path -LiteralPath $cachePath -PathType Leaf){
                if((Digest $cachePath) -cne $hash){throw 'BOM_NOTICE_CACHE_MISMATCH'}
                $cacheStatus='matched'
            }
            if($isDeclared){$declaredFound=$true}
            $noticeCount++
            if($noticeCount -gt 32){throw 'BOM_NOTICE_COUNT_REVIEW'}
            Write-Output "P6_BOM_NOTICE $key path=$rel bytes=$($item.Length) sha256=$hash cache=$cacheStatus"
        }
        if($kind -ceq 'file' -and -not $declaredFound){throw 'BOM_DECLARED_NOTICE_MISSING'}
    }finally{$archive.Dispose()}
    $count=if($packageCounts.ContainsKey($key)){$packageCounts[$key]}else{0}
    Write-Output "P6_BOM_PACKAGE $key assets=$count licenceType=$kind licence=$value noticeCandidates=$noticeCount"
}
foreach($name in @($expected.Keys|Sort-Object)){
    $item=$expected[$name]
    Write-Output "P6_BOM_FILE $name origin=$($item.origin) sha256=$($item.hash)"
}
Write-Output "P6_BOM_PASS files=$($files.Count) pinnedPackages=$($locked.Count) distribution=NOT_APPROVED"
