# D-198 native PowerShell build lane, SOURCE ONLY. Not an owner command.
# Uses existing D194 FixedLocal, Need-Time, Hash-File, Hash-Bytes,
# Get-D194GitBlob, Scratch-Check and parent/admission controls.
# Supervisor, parser/API compatibility and actual Windows tests remain required.
throw 'SOURCE_ONLY: D198 native build worker not activated'

$D198WorkerSourceOnly=$true
$D198ManifestBlob='a9668e1cdcd8e4b765cce6da930641b867853e9a'
$D198NativeSha='922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f'

function Read-D198Bytes([string]$path,[long]$cap) {
    Need-Time
    $p=FixedLocal $path
    $f=[IO.File]::Open($p,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    try {
        if ($f.Length -le 0 -or $f.Length -gt $cap) { throw 'D198_INPUT_SIZE' }
        $b=[byte[]]::new([int]$f.Length);$at=0
        while ($at -lt $b.Length) {
            Need-Time
            $n=$f.Read($b,$at,$b.Length-$at)
            if ($n -le 0) { throw 'D198_INPUT_SHORT' }
            $at+=$n
        }
        if ($f.ReadByte() -ne -1) { throw 'D198_INPUT_CHANGED' }
        return ,$b
    } finally { $f.Dispose() }
}

function Read-D198Json([string]$path,[long]$cap) {
    $text=[Text.UTF8Encoding]::new($false,$true).GetString((Read-D198Bytes $path $cap)).TrimStart([char]0xFEFF)
    Assert-D198BuildJson $text
    return ConvertFrom-Json -InputObject $text
}

function Assert-D198Set($actual,$expected,[string]$code) {
    $a=@($actual | Sort-Object -CaseSensitive)
    $b=@($expected | Sort-Object -CaseSensitive)
    if ($a.Count -ne $b.Count) { throw $code }
    for($i=0;$i -lt $a.Count;$i++) { if ($a[$i] -cne $b[$i]) { throw $code } }
}

function Get-D198Relative([string]$value) {
    if (-not $value -or $value.Length -gt 1024 -or $value -match '[\\:\x00-\x1f<>"|?*]') { throw 'D198_ASSET_PATH' }
    foreach($part in $value.Split('/')) {
        if (-not $part -or $part -in @('.','..') -or $part -ne $part.TrimEnd([char[]]@(' ','.')) -or $part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') { throw 'D198_ASSET_PATH' }
    }
    return $value.ToLowerInvariant()
}

function Read-D198Xml([byte[]]$bytes) {
    $text=[Text.UTF8Encoding]::new($false,$true).GetString($bytes).TrimStart([char]0xFEFF)
    $settings=[Xml.XmlReaderSettings]::new()
    $settings.DtdProcessing=[Xml.DtdProcessing]::Prohibit
    $settings.XmlResolver=$null;$settings.MaxCharactersInDocument=131072
    $reader=[Xml.XmlReader]::Create([IO.StringReader]::new($text),$settings)
    try {
        $doc=[Xml.XmlDocument]::new();$doc.XmlResolver=$null;$doc.Load($reader)
        return ,$doc
    } finally { $reader.Dispose() }
}

function Assert-D198FrozenSource([string]$source,$pins) {
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach($row in $pins.source_files) {
        Need-Time
        $prefix='proofs/m0/p019/'
        if (-not $row.path.StartsWith($prefix,[StringComparison]::Ordinal)) { throw 'D198_SOURCE_PREFIX' }
        $rel=$row.path.Substring($prefix.Length)
        [void](Get-D198Relative $rel)
        if (-not $seen.Add($rel)) { throw 'D198_SOURCE_DUPLICATE' }
        $b=Read-D198Bytes (Join-Path $source ($rel.Replace('/','\'))) 65536
        if ($b.Length -ne $row.bytes -or (Get-D194GitBlob $b) -cne $row.blob) { throw 'D198_SOURCE_BLOB' }
    }
    if ($seen.Count -ne 17) { throw 'D198_SOURCE_COUNT' }
    return @($seen)
}

function Get-D198StreamSha([IO.Stream]$stream,[long]$length) {
    $h=[Security.Cryptography.SHA256]::Create()
    try {
        $buf=[byte[]]::new(65536);$nTotal=0L
        while(($n=$stream.Read($buf,0,$buf.Length)) -gt 0) {
            Need-Time
            $nTotal+=$n
            if ($nTotal -gt $length) { throw 'D198_ENTRY_OVERFLOW' }
            [void]$h.TransformBlock($buf,0,$n,$buf,0)
        }
        [void]$h.TransformFinalBlock($buf,0,0)
        if ($nTotal -ne $length) { throw 'D198_ENTRY_SHORT' }
        return [BitConverter]::ToString($h.Hash).Replace('-','').ToLowerInvariant()
    } finally {$h.Dispose()}
}

# Bounded standard ZIP central/local header inspection. No extraction or
# custom decompressor. Pinned ordinary non-ZIP64 archives only.
function Assert-D198ZipHeaders([IO.Stream]$stream,[int]$cap) {
    Need-Time
    if(-not $stream.CanSeek -or $stream.Length -lt 22 -or $stream.Length -gt 32MB){throw 'D198_ZIP_ENVELOPE'}
    $reader=[IO.BinaryReader]::new($stream,[Text.Encoding]::UTF8,$true)
    try{
        $tailSize=[int][Math]::Min($stream.Length,65557L)
        $stream.Position=$stream.Length-$tailSize
        $tail=$reader.ReadBytes($tailSize)
        if($tail.Length -ne $tailSize){throw 'D198_ZIP_TAIL'}
        $eocd=-1
        for($i=$tail.Length-22;$i -ge 0;$i--){
            if([BitConverter]::ToUInt32($tail,$i) -eq 0x06054b50 -and $i+22+[BitConverter]::ToUInt16($tail,$i+20) -eq $tail.Length){$eocd=$i;break}
        }
        if($eocd -lt 0){throw 'D198_ZIP_END'}
        $endPos=$stream.Length-$tailSize+$eocd
        $count=[int][BitConverter]::ToUInt16($tail,$eocd+10)
        $size=[long][BitConverter]::ToUInt32($tail,$eocd+12)
        $start=[long][BitConverter]::ToUInt32($tail,$eocd+16)
        if([BitConverter]::ToUInt16($tail,$eocd+4) -ne 0 -or [BitConverter]::ToUInt16($tail,$eocd+6) -ne 0 -or
            [BitConverter]::ToUInt16($tail,$eocd+8) -ne $count -or $count -le 0 -or $count -gt $cap -or
            $size -lt 46L*$count -or $start+$size -ne $endPos){throw 'D198_ZIP_DIRECTORY_SCOPE'}
        $next=$start
        $localOffsets=[Collections.Generic.HashSet[long]]::new()
        for($i=0;$i -lt $count;$i++){
            Need-Time
            if($next+46 -gt $endPos){throw 'D198_ZIP_CENTRAL_BOUNDS'}
            $stream.Position=$next
            $h=$reader.ReadBytes(46)
            if($h.Length -ne 46 -or [BitConverter]::ToUInt32($h,0) -ne 0x02014b50){throw 'D198_ZIP_CENTRAL'}
            $flags=[BitConverter]::ToUInt16($h,8);$method=[BitConverter]::ToUInt16($h,10)
            $compressed=[long][BitConverter]::ToUInt32($h,20);$expanded=[long][BitConverter]::ToUInt32($h,24)
            $nameLen=[int][BitConverter]::ToUInt16($h,28);$extraLen=[int][BitConverter]::ToUInt16($h,30);$commentLen=[int][BitConverter]::ToUInt16($h,32)
            $local=[long][BitConverter]::ToUInt32($h,42)
            if($method -notin @(0,8) -or ($flags -band 0x2041) -or [BitConverter]::ToUInt16($h,34) -ne 0 -or
                $nameLen -le 0 -or $nameLen -gt 4096 -or $expanded -gt 64MB -or $compressed -gt $stream.Length -or
                $local+30 -gt $start -or -not $localOffsets.Add($local)){throw 'D198_ZIP_METHOD_OR_FLAGS'}
            $next+=46+$nameLen+$extraLen+$commentLen
            if($next -gt $endPos){throw 'D198_ZIP_CENTRAL_BOUNDS'}
            $name=$reader.ReadBytes($nameLen)
            if($name.Length -ne $nameLen){throw 'D198_ZIP_NAME'}
            $stream.Position=$local
            $lh=$reader.ReadBytes(30)
            if($lh.Length -ne 30 -or [BitConverter]::ToUInt32($lh,0) -ne 0x04034b50 -or
                [BitConverter]::ToUInt16($lh,6) -ne $flags -or [BitConverter]::ToUInt16($lh,8) -ne $method -or
                [BitConverter]::ToUInt16($lh,26) -ne $nameLen){throw 'D198_ZIP_LOCAL_HEADER'}
            $localExtra=[int][BitConverter]::ToUInt16($lh,28)
            if($local+30+$nameLen+$localExtra+$compressed -gt $start){throw 'D198_ZIP_LOCAL_BOUNDS'}
            $localName=$reader.ReadBytes($nameLen)
            if($localName.Length -ne $nameLen -or [Convert]::ToBase64String($localName) -cne [Convert]::ToBase64String($name)){throw 'D198_ZIP_LOCAL_NAME'}
            if(-not ($flags -band 8) -and ([BitConverter]::ToUInt32($lh,18) -ne $compressed -or [BitConverter]::ToUInt32($lh,22) -ne $expanded)){throw 'D198_ZIP_LOCAL_SIZE'}
        }
        if($next -ne $endPos){throw 'D198_ZIP_DIRECTORY_END'}
        return $count
    }finally{$reader.Dispose();$stream.Position=0}
}

# Exact local feed identity, headers and assets before locked restore.
function Get-D198ArchiveIndex([string]$feed,$pins) {
    Add-Type -AssemblyName System.IO.Compression
    $index=@{};$documents=@{};$exec=@();$entries=0;$declared=0L
    $buildSuffix='\.(props|targets|tasks|proj|ps1|cmd|bat|sh|csx|fsx)$'
    $execSuffix='\.(dll|exe|so|dylib|ps1|cmd|bat|sh|csx|fsx)$'
    $expected=@($pins.packages | ForEach-Object {$_.id+'.'+$_.version+'.nupkg'})
    Assert-D198Set @(Get-ChildItem -LiteralPath (FixedLocal $feed) -Force | ForEach-Object {$_.Name}) $expected 'D198_FEED_SET'
    foreach($p in $pins.packages) {
        Need-Time
        $key=$p.id+'/'+$p.version
        $path=FixedLocal (Join-Path $feed ($p.id+'.'+$p.version+'.nupkg'))
        if ((Get-Item -LiteralPath $path).Length -ne $p.bytes -or (Hash-File $path 'SHA512') -cne $p.raw_sha512) { throw 'D198_FEED_HASH' }
        $f=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        $zip=$null
        try {
            $headerCount=Assert-D198ZipHeaders $f $pins.limits.entry_max_per_archive
            $zip=[IO.Compression.ZipArchive]::new($f,[IO.Compression.ZipArchiveMode]::Read,$true)
            if ($zip.Entries.Count -ne $headerCount) { throw 'D198_ZIP_COUNT' }
            $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
            $files=@{}
            foreach($e in $zip.Entries) {
                Need-Time
                $name=$e.FullName;$rel=Get-D198Relative ($name.TrimEnd([char]'/'))
                if($name.EndsWith('//') -or $rel -in @($p.id+'.'+$p.version+'.nupkg',$p.id+'.'+$p.version+'.nupkg.sha512','.nupkg.metadata')){throw 'D198_ZIP_ALIAS'}
                if (-not $seen.Add($rel)) { throw 'D198_ZIP_ALIAS' }
                $entries++;$declared+=$e.Length
                if ($e.Length -lt 0 -or $e.Length -gt $pins.limits.entry_bytes_max -or $entries -gt $pins.limits.entry_max_total -or $declared -gt $pins.limits.uncompressed_max) { throw 'D198_ZIP_CAP' }
                if ($name.EndsWith('/')) { if ($e.Length -ne 0) { throw 'D198_ZIP_DIRECTORY' };continue }
                $asset=$key+'/'+$name
                $files[$rel]=[ordered]@{entry=$name;bytes=$e.Length}
                if ($rel -match $buildSuffix) {
                    $prop=$pins.reviewed_build_documents.PSObject.Properties[$asset]
                    if ($null -eq $prop -or $e.Length -gt 65536 -or $e.Length -le 0) { throw 'D198_BUILD_XML_SCOPE' }
                    $z=$e.Open()
                    try {
                        $buf=[byte[]]::new([int]$e.Length);$at=0
                        while($at -lt $buf.Length) { Need-Time;$n=$z.Read($buf,$at,$buf.Length-$at);if($n -le 0){throw 'D198_XML_SHORT'};$at+=$n }
                        if($z.ReadByte() -ne -1){throw 'D198_XML_EXTRA'}
                    } finally {$z.Dispose()}
                    $hash=Hash-Bytes $buf
                    if ($hash -cne $prop.Value) {throw 'D198_XML_HASH'}
                    $doc=Read-D198Xml $buf
                    if ($doc.DocumentElement.LocalName -cne 'Project' -or @($doc.SelectNodes("//*[local-name()='UsingTask' or local-name()='Exec' or local-name()='Import']")).Count) {throw 'D198_XML_LOGIC'}
                    $documents[$asset]=$hash
                }
                if ($rel.Split('/')[0] -in @('analyzers','tools','build','buildtransitive','buildmultitargeting','contentfiles') -and $rel -match $execSuffix) {$exec+=$asset}
            }
            if ($key -ceq $pins.native.package) {
                $e=$zip.GetEntry($pins.native.entry)
                if ($null -eq $e) {throw 'D198_NATIVE_ENTRY'}
                $z=$e.Open();try {if ((Get-D198StreamSha $z $e.Length) -cne $D198NativeSha){throw 'D198_NATIVE_ARCHIVE'}}finally{$z.Dispose()}
            }
            $index[$key]=$files
        } finally {if($null -ne $zip){$zip.Dispose()};$f.Dispose()}
    }
    Assert-D198Set @($documents.Keys) @($pins.reviewed_build_documents.PSObject.Properties.Name) 'D198_DOCUMENT_SET'
    Assert-D198Set $exec @($pins.excluded_analyzer) 'D198_EXEC_ASSET_SET'
    if ($index.Count -ne 13) {throw 'D198_FEED_COUNT'}
    return $index
}

function Get-D198TreeFiles([string]$root) {
    $base=(FixedLocal $root).TrimEnd('\')
    $queue=[Collections.Generic.Queue[string]]::new();$queue.Enqueue($base)
    $items=0
    while($queue.Count) {
        Need-Time
        foreach($item in @(Get-ChildItem -LiteralPath ($queue.Dequeue()) -Force)) {
            if (++$items -gt 32768 -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'D198_TREE_LIMIT_OR_LINK'}
            if($item.PSIsContainer){$queue.Enqueue($item.FullName)}else{
                $rel=$item.FullName.Substring($base.Length+1).Replace('\','/')
                [void](Get-D198Relative $rel)
                [pscustomobject]@{path=$rel;full=$item.FullName;bytes=$item.Length}
            }
        }
    }
}

function Test-D198Restore([string]$root,$pins,$index) {
    $source=FixedLocal (Join-Path $root 'source')
    $cache=FixedLocal (Join-Path $root 'packages')
    $feed=FixedLocal (Join-Path $root 'feed')
    if ((Get-D194GitBlob (Read-D198Bytes (Join-Path $source 'packages.lock.json') 65536)) -cne $pins.lock_blob) {throw 'D198_LOCK_CHANGED'}
    $rows=@{};foreach($p in $pins.packages){$rows[$p.id+'/'+$p.version]=$p}
    $lock=Read-D198Json (Join-Path $source 'packages.lock.json') 65536
    $lockSeen=@{}
    foreach($target in $lock.dependencies.PSObject.Properties){
        if ($target.Name -cnotin @('net10.0','net10.0/win-x64')){throw 'D198_LOCK_TARGET'}
        foreach($dep in $target.Value.PSObject.Properties){
            $key=$dep.Name.ToLowerInvariant()+'/'+$dep.Value.resolved
            if (-not $rows.ContainsKey($key) -or $dep.Value.contentHash -cne $rows[$key].content_sha512){throw 'D198_LOCK_IDENTITY'}
            $lockSeen[$key]=$true
        }
    }
    Assert-D198Set @($lockSeen.Keys) @($rows.Keys) 'D198_LOCK_SET'
    $assets=Read-D198Json (Join-Path $source 'obj\project.assets.json') 4MB
    Assert-D198Set @($assets.targets.PSObject.Properties.Name) @('net10.0','net10.0/win-x64') 'D198_TARGETS'
    $folders=@($assets.packageFolders.PSObject.Properties.Name)
    if ($folders.Count -ne 1 -or [IO.Path]::GetFullPath($folders[0]).TrimEnd('\') -ine $cache.TrimEnd('\')){throw 'D198_CACHE_ROOT'}
    Assert-D198Set @($assets.libraries.PSObject.Properties | ForEach-Object {$_.Name.ToLowerInvariant()}) @($rows.Keys) 'D198_LIBRARY_SET'
    $selected=@{};foreach($key in $rows.Keys){$selected[$key]=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)}
    foreach($lib in $assets.libraries.PSObject.Properties){
        $key=$lib.Name.ToLowerInvariant()
        if($lib.Value.type -cne 'package' -or $lib.Value.path.ToLowerInvariant() -cne $key -or $lib.Value.sha512 -cne $rows[$key].content_sha512){throw 'D198_LIBRARY_IDENTITY'}
    }
    $assetGroups=@('compile','runtime','native','resource','runtimeTargets','build','buildMultiTargeting','buildTransitive','contentFiles','analyzers')
    foreach($target in $assets.targets.PSObject.Properties){
        Assert-D198Set @($target.Value.PSObject.Properties | ForEach-Object {$_.Name.ToLowerInvariant()}) @($rows.Keys) 'D198_TARGET_GRAPH'
        foreach($lib in $target.Value.PSObject.Properties){
            $key=$lib.Name.ToLowerInvariant()
            if($lib.Value.type -cne 'package'){throw 'D198_TARGET_TYPE'}
            foreach($group in $lib.Value.PSObject.Properties){
                if($group.Name -cin @('type','dependencies','frameworkAssemblies','frameworkReferences')){continue}
                if($group.Name -cnotin $assetGroups -or $group.Value -isnot [pscustomobject]){throw 'D198_ASSET_GROUP'}
                foreach($asset in $group.Value.PSObject.Properties){
                    $rel=Get-D198Relative $asset.Name
                    if($group.Name.StartsWith('build',[StringComparison]::Ordinal) -and ($key+'/'+$rel) -notin $pins.expected_imports -and -not $rel.EndsWith('/_._')){throw 'D198_BUILD_SELECTION'}
                    if($group.Name -ceq 'analyzers' -and ($key+'/'+$rel) -ine $pins.excluded_analyzer){throw 'D198_ANALYZER_SELECTION'}
                    [void]$selected[$key].Add($rel)
                }
            }
        }
    }
    $observedKeys=@()
    foreach($id in @(Get-ChildItem -LiteralPath $cache -Force)){
        if(-not $id.PSIsContainer){throw 'D198_CACHE_DIRECTORY'}
        [void](FixedLocal $id.FullName)
        foreach($ver in @(Get-ChildItem -LiteralPath $id.FullName -Force)){
            if(-not $ver.PSIsContainer){throw 'D198_CACHE_DIRECTORY'}
            [void](FixedLocal $ver.FullName);$observedKeys+=($id.Name+'/'+$ver.Name)
        }
    }
    Assert-D198Set $observedKeys @($rows.Keys) 'D198_CACHE_SET'
    $count=0;$total=0L
    foreach($key in $rows.Keys){
        Need-Time
        $p=$rows[$key];$base=FixedLocal (Join-Path $cache ($key.Replace('/','\')))
        $name=$p.id+'.'+$p.version+'.nupkg'
        $archive=FixedLocal (Join-Path $feed $name)
        $generated=@($name,$name+'.sha512','.nupkg.metadata')
        if((Hash-File (Join-Path $base $name) 'SHA512') -cne $p.raw_sha512 -or
            [Text.UTF8Encoding]::new($false,$true).GetString((Read-D198Bytes (Join-Path $base ($name+'.sha512')) 256)).TrimStart([char]0xFEFF).Trim() -cne $p.raw_sha512){throw 'D198_CACHE_RAW'}
        $meta=Read-D198Json (Join-Path $base '.nupkg.metadata') 65536
        if($meta.contentHash -cne $p.content_sha512 -or [IO.Path]::GetFullPath($meta.source).TrimEnd('\') -ine $feed.TrimEnd('\')){throw 'D198_CACHE_CONTENT_SOURCE'}
        if((Hash-File $archive 'SHA512') -cne $p.raw_sha512){throw 'D198_ARCHIVE_CHANGED'}
        $f=[IO.File]::Open($archive,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        $zip=$null;$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        try {
            $zip=[IO.Compression.ZipArchive]::new($f,[IO.Compression.ZipArchiveMode]::Read,$true)
            foreach($file in @(Get-D198TreeFiles $base)){
                Need-Time;$rel=Get-D198Relative $file.path
                if(-not $seen.Add($rel)){throw 'D198_CACHE_ALIAS'}
                if($rel -in $generated){continue}
                if(-not $index[$key].ContainsKey($rel)){throw 'D198_EXTRA_FILE'}
                $expected=$index[$key][$rel]
                if($file.bytes -ne $expected.bytes -or $file.bytes -gt $pins.limits.entry_bytes_max){throw 'D198_EXTRACTED_SIZE'}
                $count++;$total+=$file.bytes
                if($count -gt $pins.limits.entry_max_total -or $total -gt $pins.limits.uncompressed_max){throw 'D198_COMPARE_CAP'}
                $entry=$zip.GetEntry($expected.entry)
                if($null -eq $entry){throw 'D198_ENTRY_CHANGED'}
                $z=$entry.Open();try{$hash=Get-D198StreamSha $z $entry.Length}finally{$z.Dispose()}
                if((Hash-File $file.full 'SHA256') -cne $hash){throw 'D198_EXTRACTED_HASH'}
            }
            foreach($rel in @($generated)+@($selected[$key])){if(-not $seen.Contains($rel)){throw 'D198_SELECTED_MISSING'}}
        }finally{if($null -ne $zip){$zip.Dispose()};$f.Dispose()}
    }
    $imports=@()
    foreach($suffix in @('props','targets')){
        $doc=Read-D198Xml (Read-D198Bytes (Join-Path $source ('obj\RecoveryProof.csproj.nuget.g.'+$suffix)) 128KB)
        if(@($doc.SelectNodes("//*[local-name()='UsingTask' or local-name()='Target' or local-name()='Exec' or local-name()='Choose']")).Count){throw 'D198_GENERATED_LOGIC'}
        foreach($node in $doc.SelectNodes("//*[local-name()='Import']")){
            $value=$node.GetAttribute('Project').Replace('\','/');$prefix='$(NuGetPackageRoot)'
            if(-not $value.StartsWith($prefix,[StringComparison]::Ordinal)){throw 'D198_IMPORT_ROOT'}
            $rel=$value.Substring($prefix.Length).TrimStart('/')
            if($rel -cnotin $pins.expected_imports -or $rel -cin $imports){throw 'D198_IMPORT_SELECTION'}
            if((Hash-File (Join-Path $cache ($rel.Replace('/','\'))) 'SHA256') -cne $pins.reviewed_build_documents.PSObject.Properties[$rel].Value){throw 'D198_IMPORT_HASH'}
            $imports+=$rel
        }
    }
    Assert-D198Set $imports @($pins.expected_imports) 'D198_IMPORT_SET'
    $native=Join-Path $cache (($pins.native.package+'/'+$pins.native.entry).Replace('/','\'))
    if((Hash-File $native 'SHA256') -cne $D198NativeSha){throw 'D198_NATIVE_CACHE'}
    return [ordered]@{packages=13;targets=@('net10.0','net10.0/win-x64');imports=$imports;extracted_files=$count;extracted_bytes=$total;native_sha256=$D198NativeSha}
}

function Get-D198BuildCommands([string]$root) {
    $proj=FixedLocal (Join-Path $root 'source\RecoveryProof.csproj')
    $common=@('-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false','-p:RestoreAdditionalProjectSources=','-p:RestoreFallbackFolders=','-p:RestoreAdditionalProjectFallbackFolders=','-p:RestoreIgnoreFailedSources=false','-p:TreatWarningsAsErrors=true','-p:UseSharedCompilation=false')
    return [ordered]@{
        version=@('--version')
        restore=@('restore',$proj,'--configfile',(Join-Path $root 'NuGet.Config'),'--packages',(Join-Path $root 'packages'),'--locked-mode','--no-http-cache','--disable-parallel','--disable-build-servers','--verbosity','normal','-p:ImportProjectExtensionProps=false','-p:ImportProjectExtensionTargets=false','-p:NuGetAudit=false')+$common
        build=@('build',$proj,'--no-restore','--disable-build-servers','-c','Release','--verbosity','normal','-m:1')+$common
    }
}

function Test-D198BuildOutput([string]$root) {
    $out=FixedLocal (Join-Path $root 'source\bin\Release\net10.0\win-x64')
    foreach($name in @('RecoveryProof.dll','RecoveryProof.deps.json','RecoveryProof.runtimeconfig.json','e_sqlite3.dll')){
        if(-not [IO.File]::Exists((FixedLocal (Join-Path $out $name)))){throw 'D198_OUTPUT_REQUIRED'}
    }
    if((Hash-File (Join-Path $out 'e_sqlite3.dll') 'SHA256') -cne $D198NativeSha){throw 'D198_OUTPUT_NATIVE'}
    $files=@();$bytes=0L
    foreach($file in @(Get-D198TreeFiles $out)){
        $bytes+=$file.bytes
        if($files.Count -ge 8192 -or $bytes -gt 480MB){throw 'D198_OUTPUT_CAP'}
        $files+=[ordered]@{path=$file.path;bytes=$file.bytes;sha256=(Hash-File $file.full 'SHA256')}
    }
    return [ordered]@{files=$files;bytes=$bytes;native_sha256=$D198NativeSha;host_started=$false}
}



function Write-D198New([string]$path,[byte[]]$data) {
    Need-Time
    if ($data.Length -le 0 -or $data.Length -gt 65536) {throw 'D198_CONFIG_SIZE'}
    $p=FixedLocal $path
    $f=[IO.File]::Open($p,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{$f.Write($data,0,$data.Length);$f.Flush($true)}finally{$f.Dispose()}
    if((Hash-File $p 'SHA256') -cne (Hash-Bytes $data)){throw 'D198_CONFIG_CHANGED'}
}

function New-D198BuildConfiguration([string]$root) {
    $feed=FixedLocal (Join-Path $root 'feed')
    $config=Join-Path $root 'NuGet.Config'
    $escaped=[Security.SecurityElement]::Escape($feed)
    $text=@"
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <config><add key="signatureValidationMode" value="require" /></config>
  <packageSources><clear /><add key="verified-local" value="$escaped" /></packageSources>
  <auditSources><clear /></auditSources>
  <fallbackPackageFolders><clear /></fallbackPackageFolders>
  <packageSourceMapping><packageSource key="verified-local"><package pattern="*" /></packageSource></packageSourceMapping>
  <trustedSigners><clear /><repository name="nuget.org" serviceIndex="https://api.nuget.org/v3/index.json">
    <certificate fingerprint="0E5F38F57DC1BCC806D8494F4F90FBCEDD988B46760709CBEEC6F4219AA6157D" hashAlgorithm="SHA256" allowUntrustedRoot="false" />
    <certificate fingerprint="5A2901D6ADA3D18260B9C6DFE2133C95D74B9EEF6AE0E5DC334C8454D1477DF4" hashAlgorithm="SHA256" allowUntrustedRoot="false" />
    <certificate fingerprint="1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D" hashAlgorithm="SHA256" allowUntrustedRoot="false" />
  </repository></trustedSigners>
</configuration>
"@
    $utf8=[Text.UTF8Encoding]::new($false,$true)
    Write-D198New $config ($utf8.GetBytes($text))
    Write-D198New (Join-Path $root 'source\global.json') ($utf8.GetBytes('{"sdk":{"version":"10.0.404","rollForward":"disable"}}'))
}

function Get-D198CleanEnvironment([string]$root,[string]$dotnet) {
    $system=FixedLocal ([Environment]::GetFolderPath([Environment+SpecialFolder]::Windows))
    $system32=FixedLocal (Join-Path $system 'System32')
    $dotnetRoot=[IO.Path]::GetDirectoryName((FixedLocal $dotnet))
    $envs=[ordered]@{
        SystemRoot=$system;WINDIR=$system;PATH=($dotnetRoot+';'+$system32);SystemDrive=([IO.Path]::GetPathRoot($system).TrimEnd('\'))
        COMSPEC=(Join-Path $system32 'cmd.exe');PATHEXT='.COM;.EXE;.BAT;.CMD';DOTNET_ROOT=$dotnetRoot
        DOTNET_MULTILEVEL_LOOKUP='0';DOTNET_ROLL_FORWARD='LatestPatch';DOTNET_CLI_TELEMETRY_OPTOUT='1';DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
        DOTNET_GENERATE_ASPNET_CERTIFICATE='false';DOTNET_CLI_UI_LANGUAGE='en-US';DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
        MSBUILDDISABLENODEREUSE='1';NUGET_CERT_REVOCATION_MODE='online'
    }
    $dirs=@{DOTNET_CLI_HOME='cli';USERPROFILE='home';HOME='home';APPDATA='appdata';LOCALAPPDATA='localappdata';TEMP='temp';TMP='temp';NUGET_PACKAGES='packages';NUGET_HTTP_CACHE_PATH='http';NUGET_PLUGINS_CACHE_PATH='plugins';NUGET_SCRATCH='scratch'}
    foreach($key in $dirs.Keys){$envs[$key]=FixedLocal (Join-Path $root $dirs[$key])}
    return $envs
}

function Invoke-D198BuildWorker([string]$root,[string]$dotnet,[byte[]]$manifestBytes,$admission,$audit,[System.Collections.IDictionary]$result) {
    if($D198WorkerSourceOnly){throw 'SOURCE_ONLY'}
    # Actual admission must be produced and held by the fixed native
    # coordinator. No supplied or owner-entered Booleans are accepted there.
    if($result.Count -ne 0 -or (Get-D194GitBlob $manifestBytes) -cne $D198ManifestBlob){throw 'D198_MANIFEST_BINDING'}
    $manifestText=[Text.UTF8Encoding]::new($false,$true).GetString($manifestBytes)
    Assert-D198BuildJson $manifestText
    $pins=ConvertFrom-Json -InputObject $manifestText
    if($pins.sdk -cne '10.0.404' -or $pins.runtime -cne '10.0.15' -or $pins.rid -cne 'win-x64' -or $pins.framework -cne 'net10.0' -or $pins.native.sha256 -cne $D198NativeSha -or $pins.packages.Count -ne 13 -or $pins.execution_enabled -or $pins.restore_enabled -or $pins.build_enabled -or $pins.host_enabled){throw 'D198_MANIFEST_SCOPE'}
    if($admission['lane'] -cne 'COMPILE_ONLY' -or $admission['runtime_tls_status'] -cne 'DEFERRED_NOT_RUN'){throw 'D201_COMPILE_SCOPE'}
    foreach($key in @('platform_admitted','medium_token_verified','source_staged','feed_staged','build_xml_semantics_reviewed','input_leases_held','operation_reserved')){
        if($admission[$key] -isnot [bool] -or -not $admission[$key]){throw 'D198_ADMISSION_HOLD'}
    }
    if($audit.gate -isnot [bool] -or -not $audit.gate -or $audit.advisories.Count -ne 0 -or $audit.requests -lt 3 -or $audit.requests -gt 18 -or $audit.pages.Count -ne $audit.requests -or $audit.body_bytes -le 0 -or $audit.body_bytes -gt 64MB -or $audit.packages.Count -ne 13){throw 'D198_AUDIT_HOLD'}
    foreach($p in $pins.packages){
        if(@($audit.packages|Where-Object {$_.id -ceq $p.id -and $_.version -ceq $p.version -and $_.advisory -ceq 'NO_MATCH_IN_RETRIEVED_FEED'}).Count -ne 1){throw 'D198_AUDIT_PINS'}
    }
    $source=FixedLocal (Join-Path $root 'source')
    $expected=@(Assert-D198FrozenSource $source $pins)
    Assert-D198Set @(Get-ChildItem -LiteralPath $source -Force|ForEach-Object {$_.Name}) @($expected|ForEach-Object {($_ -split '/')[0]}|Sort-Object -Unique) 'D198_SOURCE_ROOT_SET'
    $index=Get-D198ArchiveIndex (Join-Path $root 'feed') $pins
    New-D198BuildConfiguration $root
    $commands=Get-D198BuildCommands $root
    $environment=Get-D198CleanEnvironment $root $dotnet
    # The separately pinned fixed supervisor binds the actual executable,
    # environment, job, time/storage/exit/logs. Source-only here.
    $version=Invoke-D198FixedCommand 'sdk_version' $commands.version $environment 30
    if($version.Trim() -cne '10.0.404'){throw 'D198_SDK_VERSION'}
    [void](Invoke-D198FixedCommand 'locked_restore' $commands.restore $environment 180)
    $result.restore=Test-D198Restore $root $pins $index
    [void](Assert-D198FrozenSource $source $pins)
    [void](Invoke-D198FixedCommand 'compile' $commands.build $environment 120)
    $result.output=Test-D198BuildOutput $root
    $result.status='REVIEW_REQUIRED'
}

# No public invocation, no admitted flag, no arbitrary command callback.
# Final native coordinator must bind actual admission, read leases, exact
# configuration, clean environment and owned job, and run these fixed steps
# in order: frozen source/feed -> SDK -> restore -> restore review ->
# frozen source recheck -> compile -> output review. D195 before restore.

# Adapted exact D195 lexer, permitting decoded asset/Windows path keys;
# duplicate decoded keys remain rejected, including case aliases.
    function Assert-D198BuildJson([string]$json) {
        if (-not $json -or $json.Length -gt 32MB) { throw 'JSON_LENGTH' }
        $lexer=[regex]::new('\G(?:[ \t\r\n]+|"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null|[\[\]{}:,])',[Text.RegularExpressions.RegexOptions]::CultureInvariant,[TimeSpan]::FromSeconds(2))
        $stack=[Collections.Generic.Stack[object]]::new()
        $stack.Push(@{kind='root';state='value';keys=$null})
        $offset=0;$tokens=0
        while($offset -lt $json.Length) {
            if (($tokens % 256) -eq 0) {
                Need-Time
            }
            $m=$lexer.Match($json,$offset)
            if (-not $m.Success -or $m.Index -ne $offset -or $m.Length -le 0) { throw 'JSON_TOKEN' }
            $offset += $m.Length;$tokens++
            if ($tokens -gt 2000000) { throw 'JSON_TOKEN_CAP' }
            $t=$m.Value
            if ($t[0] -in @(' ',[char]9,[char]10,[char]13)) { continue }
            $frame=$stack.Peek()
            if ($frame.state -eq 'done') { throw 'JSON_TRAILING' }
            if ($frame.state -in @('key','keyOrEnd')) {
                if ($t -ceq '}' -and $frame.state -eq 'keyOrEnd') { [void]$stack.Pop();continue }
                if ($t[0] -ne '"' -or $t.Length -lt 2) { throw 'JSON_KEY' }
                $name=(ConvertFrom-Json -InputObject ('{"key":'+$t+'}')).key
                if ($name -isnot [string] -or $name.Length -gt 2048 -or -not $frame.keys.Add($name)) { throw 'JSON_DUPLICATE_OR_UNSUPPORTED_KEY' }
                $frame.state='colon';continue
            }
            if ($frame.state -eq 'colon') {
                if ($t -cne ':') { throw 'JSON_COLON' }
                $frame.state='value';continue
            }
            if ($frame.state -eq 'commaOrEnd') {
                if (($frame.kind -eq 'object' -and $t -ceq '}') -or ($frame.kind -eq 'array' -and $t -ceq ']')) { [void]$stack.Pop();continue }
                if ($t -cne ',') { throw 'JSON_COMMA_OR_END' }
                if ($frame.kind -eq 'object') { $frame.state='key' } else { $frame.state='value' }
                continue
            }
            if ($frame.state -eq 'valueOrEnd' -and $t -ceq ']') { [void]$stack.Pop();continue }
            if ($frame.state -notin @('value','valueOrEnd')) { throw 'JSON_STATE' }
            if ($frame.kind -eq 'root') { $frame.state='done' } else { $frame.state='commaOrEnd' }
            if ($t -ceq '{') {
                $stack.Push(@{kind='object';state='keyOrEnd';keys=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)})
            } elseif ($t -ceq '[') {
                $stack.Push(@{kind='array';state='valueOrEnd';keys=$null})
            } elseif ($t -in @('}',']',':',',')) { throw 'JSON_VALUE' }
            if ($stack.Count -gt 64) { throw 'JSON_DEPTH' }
        }
        if ($stack.Count -ne 1 -or $stack.Peek().state -ne 'done') { throw 'JSON_INCOMPLETE' }
    }
