# D-195 source-only component, not a standalone execution handoff.
throw 'SOURCE_ONLY: D195 audit component not activated'
function Parse-NuGetEndpoint([string]$value) {
    $value = $value.Trim()
    $m = [regex]::Match($value,'^([0-9]+(?:\.[0-9]+){0,3})(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$')
    if (-not $m.Success) { throw 'UNSUPPORTED_VERSION_ENDPOINT' }
    $parts = @(0,0,0,0)
    $i = 0
    foreach ($x in $m.Groups[1].Value.Split('.')) {
        $n = 0
        if (-not [int]::TryParse($x,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$n)) { throw 'VERSION_COMPONENT' }
        $parts[$i] = $n; $i++
    }
    $pre = @()
    if ($m.Groups[2].Success) { $pre = @($m.Groups[2].Value.Split('.')) }
    return [pscustomobject]@{number=[Version]::new($parts[0],$parts[1],$parts[2],$parts[3]);pre=$pre}
}
function Compare-NuGetEndpoint($a,$b) {
    $n = $a.number.CompareTo($b.number)
    if ($n -ne 0) { return $n }
    if ($a.pre.Count -eq 0 -and $b.pre.Count -eq 0) { return 0 }
    if ($a.pre.Count -eq 0) { return 1 }
    if ($b.pre.Count -eq 0) { return -1 }
    for ($i=0; $i -lt [Math]::Min($a.pre.Count,$b.pre.Count); $i++) {
        $x = [string]$a.pre[$i]; $y = [string]$b.pre[$i]
        $xn = $x -match '^[0-9]+$'; $yn = $y -match '^[0-9]+$'
        if ($xn -and $yn) {
            # NuGet numeric prerelease components are compared numerically.
            $xi=0; $yi=0
            if (-not [int]::TryParse($x,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$xi) -or -not [int]::TryParse($y,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$yi)) { throw 'PRERELEASE_COMPONENT' }
            $n = $xi.CompareTo($yi)
        } elseif ($xn -ne $yn) {
            if ($xn) { return -1 }; return 1
        } else { $n = [StringComparer]::OrdinalIgnoreCase.Compare($x,$y) }
        if ($n -ne 0) { return $n }
    }
    return $a.pre.Count.CompareTo($b.pre.Count)
}
function Test-NuGetStableRange([string]$version,[string]$range) {
    $v = Parse-NuGetEndpoint $version
    if ($v.pre.Count -ne 0) { throw 'NON_STABLE_PIN' }
    $range=$range.Trim()
    if (-not $range -or $range.Length -gt 512) { throw 'RANGE_LENGTH' }
    if ($range -match '^\[([^,\[\]\(\)]+)\]$') {
        return ((Compare-NuGetEndpoint $v (Parse-NuGetEndpoint $Matches[1])) -eq 0)
    }
    if ($range -match '^([\[\(])([^,\[\]\(\)]*),([^,\[\]\(\)]*)([\]\)])$') {
        $left=$Matches[1]; $lower=$Matches[2].Trim(); $upper=$Matches[3].Trim(); $right=$Matches[4]
        if ((-not $lower -and $left -ne '(') -or (-not $upper -and $right -ne ')') -or (-not $lower -and -not $upper)) { throw 'RANGE_UNBOUNDED' }
        $l=$null; $u=$null
        if ($lower) { $l=Parse-NuGetEndpoint $lower }
        if ($upper) { $u=Parse-NuGetEndpoint $upper }
        if ($null -ne $l -and $null -ne $u) {
            $n=Compare-NuGetEndpoint $l $u
            if ($n -gt 0 -or ($n -eq 0 -and ($left -ne '[' -or $right -ne ']'))) { throw 'RANGE_EMPTY_OR_REVERSED' }
        }
        if ($null -ne $l) {
            $n=Compare-NuGetEndpoint $v $l
            if ($n -lt 0 -or ($n -eq 0 -and $left -eq '(')) { return $false }
        }
        if ($null -ne $u) {
            $n=Compare-NuGetEndpoint $v $u
            if ($n -gt 0 -or ($n -eq 0 -and $right -eq ')')) { return $false }
        }
        return $true
    }
    # A bare NuGet version is an inclusive lower bound. Floating ranges are held.
    return ((Compare-NuGetEndpoint $v (Parse-NuGetEndpoint $range)) -ge 0)
}
function Test-RangeFixtures {
    $cases = @(
        @('10.0.15','[10.0.15]',$true), @('10.0.15','[10.0.14]',$false),
        @('10.0.15','[10.0.0,10.0.15)',$false), @('10.0.15','[10.0.0,10.0.15]',$true),
        @('10.0.15','(10.0.15,11.0)',$false), @('10.0.15','[10.0.15,11.0)',$true),
        @('10.0.15','(,10.0.15]',$true), @('10.0.15','(,10.0.15)',$false),
        @('10.0.15','[10.0.15,)',$true), @('10.0.15','(10.0.15,)',$false),
        @('10.0.15','10.0.14',$true), @('10.0.15','10.0.16',$false),
        @('3.54.1','[3.54.01.0]',$true), @('3.0.5','[3.0.5+metadata]',$true),
        @('3.0.5','[3.0.5-rc.2,3.0.5)',$false), @('3.0.5','[3.0.5-rc.2,3.0.5]',$true),
        @('3.0.5','[3.0.5,3.0.6-rc.1)',$true), @('3.0.5','(,3.0.5-rc.1]',$false),
        @('3.0.5','[3.0.4-rc.10,3.0.5]',$true), @('3.0.5','[3.0.5.1,)',$false)
    )
    $passed=0
    foreach($c in $cases) {
        if ((Test-NuGetStableRange $c[0] $c[1]) -ne $c[2]) { throw 'RANGE_FIXTURE' }
        $passed++
    }
    foreach($bad in @('*','3.*','(3.0.5)','[3.0.6,3.0.5]','[3.0.5,3.0.5)','[3.0.5,,3.0.6]','[3.0.5,]','[,3.0.5]','(,)','[x]')) {
        $failed=$false
        try { [void](Test-NuGetStableRange '3.0.5' $bad) } catch { $failed=$true }
        if (-not $failed) { throw 'RANGE_REJECTION_FIXTURE' }
        $passed++
    }
    return $passed
}


    function Need-Time {
        if ($sw.Elapsed.TotalSeconds -ge 1440) { throw 'WORK_DEADLINE' }
    }
    function Remaining-Ms([int]$limitSeconds) {
        Need-Time
        return [int][Math]::Max(1,[Math]::Min($limitSeconds*1000,1440000-$sw.ElapsedMilliseconds))
    }
    function Hash-File([string]$p,[string]$algorithm) {
        Need-Time
        $stream=[IO.File]::Open($p,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        try {
            if ($algorithm -eq 'SHA512') { $h=[Security.Cryptography.SHA512]::Create() } else { $h=[Security.Cryptography.SHA256]::Create() }
            try {
                $buffer=[byte[]]::new(65536)
                while (($n=$stream.Read($buffer,0,$buffer.Length)) -gt 0) {
                    Need-Time
                    [void]$h.TransformBlock($buffer,0,$n,$buffer,0)
                }
                [void]$h.TransformFinalBlock([byte[]]::new(0),0,0)
                if ($algorithm -eq 'SHA512') { return [Convert]::ToBase64String($h.Hash) }
                return ([BitConverter]::ToString($h.Hash).Replace('-','').ToLowerInvariant())
            } finally { $h.Dispose() }
        } finally { $stream.Dispose() }
    }
    function Hash-Bytes([byte[]]$bytes) {
        $h=[Security.Cryptography.SHA256]::Create()
        try { return [BitConverter]::ToString($h.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() } finally { $h.Dispose() }
    }
    # Conservative strict JSON grammar, duplicate and case-collision guard.
    function Assert-StrictJson([string]$json,[bool]$checkAuditDeadline) {
        if (-not $json -or $json.Length -gt 32MB) { throw 'JSON_LENGTH' }
        $lexer=[regex]::new('\G(?:[ \t\r\n]+|"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|true|false|null|[\[\]{}:,])',[Text.RegularExpressions.RegexOptions]::CultureInvariant,[TimeSpan]::FromSeconds(2))
        $stack=[Collections.Generic.Stack[object]]::new()
        $stack.Push(@{kind='root';state='value';keys=$null})
        $offset=0;$tokens=0
        while($offset -lt $json.Length) {
            if (($tokens % 256) -eq 0) {
                Need-Time
                if ($checkAuditDeadline -and ($null -eq $auditDeadline -or $auditDeadline.IsCancellationRequested)) { throw 'AUDIT_JSON_DEADLINE' }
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
                if ($t[0] -ne '"' -or $t.Length -lt 3) { throw 'JSON_KEY' }
                $name=$t.Substring(1,$t.Length-2)
                if ($name -notmatch '^[A-Za-z0-9_@.$-]{1,512}$' -or -not $frame.keys.Add($name)) { throw 'JSON_DUPLICATE_OR_UNSUPPORTED_KEY' }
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
    function Test-JsonGuardFixtures {
        $valid=@('{}','[]','{"a":1,"b":[true,false,null,{"a":"escaped \" quote"}]}','{"a":1,"b":{"a":2}}','{"@name":"base","@updated":"2026-12-03T00:00:00Z"}','{"id":[{"severity":0,"url":"https://example.invalid/advisory","versions":"(, 2.0.0)"}]}','{"a":-1.25e+3}','{"a":"\u0061"}',' [ ] ','{"a":{"b":[]},"A2":{}}')
        $invalid=@('{"a":1,"a":2}','{"a":1,"A":2}','{"a":1,"\u0061":2}','{"x":{"a":1,"a":2}}','{"a":1,}','[1,]','{"a":01}','{"a":true false}','{"a" 1}','{"a":}','{"a":"\x41"}','{"a":1}[]','{"":1}','{"a":1 /*x*/}','{"a":[1,2}','[1 2]','{"a":+1}','{"a":1.}','{"a":NaN}','{"a":Infinity}')
        $n=0
        foreach($x in $valid) { Assert-StrictJson $x $false;$n++ }
        foreach($x in $invalid) {
            $rejected=$false
            try { Assert-StrictJson $x $false } catch { $rejected=$true }
            if (-not $rejected) { throw 'JSON_REJECTION_FIXTURE' }
            $n++
        }
        return $n
    }
    # Assignment first: WinPS 5.1 emits a top-level JSON array as one pipeline object.
    # Enumerate exactly its direct elements; never recursively flatten a nested row.
    function Read-AdvisoryIndex([string]$json) {
        if (-not $json.TrimStart().StartsWith('[')) { throw 'VULNERABILITY_INDEX_SHAPE' }
        $decoded = ConvertFrom-Json -InputObject $json
        if ($decoded -isnot [Array] -or $decoded.Count -lt 1 -or $decoded.Count -gt 16) { throw 'VULNERABILITY_PAGE_COUNT' }
        foreach($ad in $decoded) {
            if ($null -eq $ad -or $ad -isnot [pscustomobject] -or $ad.'@name' -isnot [string] -or $ad.'@id' -isnot [string] -or $ad.'@updated' -isnot [string]) { throw 'ADVISORY_INDEX_ROW_TYPE' }
            if ($ad.'@updated' -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$') { throw 'ADVISORY_INDEX_TIMESTAMP_FORMAT' }
            $ad
        }
    }
    function Test-AdvisoryIndexFixtures {
        $fixture=$pins.correction.array_recovery.fixture
        if ((Hash-Bytes ([Text.Encoding]::UTF8.GetBytes($fixture))) -cne $pins.correction.array_recovery.index_sha256) { throw 'INDEX_FIXTURE_HASH' }
        Assert-StrictJson $fixture $false
        $rows=@(Read-AdvisoryIndex $fixture)
        if ($rows.Count -ne 2 -or $rows[0].'@name' -cne 'base' -or $rows[1].'@name' -cne 'update') { throw 'INDEX_FIXTURE_TWO_ROWS' }
        $one='[{"@name":"base","@id":"https://data.nuget.org/v3-vulnerabilities/2026.11.30.23.39.07/vulnerability.base.json","@updated":"2026-11-30T23:39:07.7194407Z"}]'
        if (@(Read-AdvisoryIndex $one).Count -ne 1) { throw 'INDEX_FIXTURE_SINGLE_ROW' }
        $n=2
        foreach($bad in @('[]','{}','[[{"@name":"base","@id":"x","@updated":"2026-11-30T23:39:07Z"}]]','[{"@name":["base"],"@id":"x","@updated":"2026-11-30T23:39:07Z"}]','[{"@name":"base","@id":"x","@updated":"bad"}]','[null]','[{"@name":"base","@id":"x"}]')) {
            $rejected=$false
            try { $null=@(Read-AdvisoryIndex $bad) } catch { $rejected=$true }
            if (-not $rejected) { throw 'INDEX_FIXTURE_REJECTION' }
            $n++
        }
        return $n
    }
    function Get-OfficialPage([string]$url,[long]$limit,[string]$kind) {
        Need-Time
        if ($auditDeadline.IsCancellationRequested -or $r.requests -ge 18) { throw 'AUDIT_REQUEST_CAP' }
        $u=[Uri]$url
        if ($u.Scheme -cne 'https' -or $u.Host -notin @('data.nuget.org','api.nuget.org') -or -not $u.IsDefaultPort -or $u.UserInfo -or $u.Query -or $u.Fragment -or $u.OriginalString -cne $u.AbsoluteUri) { throw 'AUDIT_URL' }
        if ($kind -eq 'service') {
            if ($url -cne 'https://data.nuget.org/v3/index.json') { throw 'AUDIT_SERVICE_URL' }
        } elseif ($kind -eq 'index') {
            if ($u.AbsolutePath -cne '/v3/vulnerabilities/index.json') { throw 'AUDIT_INDEX_URL' }
        } elseif ($kind -eq 'page') {
            if ($u.AbsolutePath -notmatch '^/v3-vulnerabilities/[0-9.]+/(?:[0-9.]+/)?vulnerability\.(base|update)\.json$') { throw 'AUDIT_PAGE_URL' }
        } else { throw 'AUDIT_KIND' }
        $cts=[Threading.CancellationTokenSource]::CreateLinkedTokenSource($globalDeadline.Token,$auditDeadline.Token)
        $requestClock=[Diagnostics.Stopwatch]::StartNew()
        $requestLimit=Remaining-Ms 180
        $cts.CancelAfter($requestLimit)
        $response=$null;$stream=$null;$attempt=$null;$ms=[IO.MemoryStream]::new()
        try {
            $r.requests++
            $attempt=[ordered]@{kind=$kind;url=$url;status_code=$null;residual_encodings=@();elapsed_ms=$null;content_length=$null}
            $r.http_attempts+= $attempt
            $req=$client.GetAsync($u,[Net.Http.HttpCompletionOption]::ResponseHeadersRead,$cts.Token)
            if (-not $req.Wait($requestLimit) -or $cts.IsCancellationRequested) { $cts.Cancel();throw 'AUDIT_HEADER_TIMEOUT' }
            $response=$req.GetAwaiter().GetResult()
            $attempt.status_code=[int]$response.StatusCode
            $enc=@($response.Content.Headers.ContentEncoding)
            $attempt.residual_encodings=@($enc | Select-Object -First 8 | ForEach-Object { if ($_ -match '^[a-zA-Z0-9_-]{1,24}$') { [string]$_ } else { 'UNRECOGNISED' } })
            $attempt.content_length=$response.Content.Headers.ContentLength
            if ($attempt.status_code -ne 200) { throw 'AUDIT_HTTP_STATUS' }
            if ($enc.Count -ne 0) { throw 'AUDIT_UNSUPPORTED_RESIDUAL_ENCODING' }
            $len=$response.Content.Headers.ContentLength
            if ($null -ne $len -and ($len -gt $limit -or $len -gt (64MB-$r.body_bytes))) { throw 'AUDIT_LENGTH' }
            $get=$response.Content.ReadAsStreamAsync()
            $left=[int][Math]::Max(0,$requestLimit-$requestClock.ElapsedMilliseconds)
            if ($left -le 0 -or -not $get.Wait($left) -or $cts.IsCancellationRequested) { $cts.Cancel();throw 'AUDIT_STREAM_TIMEOUT' }
            $stream=$get.GetAwaiter().GetResult();$buf=[byte[]]::new(65536)
            while ($true) {
                Need-Time
                if ($cts.IsCancellationRequested) { throw 'AUDIT_DEADLINE' }
                $wanted=[int][Math]::Min($buf.Length,[Math]::Min(($limit-$ms.Length),(64MB-$r.body_bytes)))
                if ($wanted -le 0) { throw 'AUDIT_CAP_AT_BOUNDARY' }
                $read=$stream.ReadAsync($buf,0,$wanted,$cts.Token)
                $left=[int][Math]::Max(0,$requestLimit-$requestClock.ElapsedMilliseconds)
                if ($left -le 0 -or -not $read.Wait([Math]::Min(20000,$left)) -or $cts.IsCancellationRequested) { $cts.Cancel();throw 'AUDIT_READ_TIMEOUT' }
                $n=$read.GetAwaiter().GetResult()
                if ($n -eq 0) { break }
                $ms.Write($buf,0,$n);$r.body_bytes+=$n
            }
            if ($null -ne $len -and $ms.Length -ne $len) { throw 'AUDIT_TRUNCATED' }
            if ($requestClock.ElapsedMilliseconds -ge $requestLimit -or $cts.IsCancellationRequested) { throw 'AUDIT_REQUEST_DEADLINE' }
            $raw=$ms.ToArray();$text=[Text.UTF8Encoding]::new($false,$true).GetString($raw)
            $page=[ordered]@{kind=$kind;url=$url;bytes=$raw.Length;sha256=(Hash-Bytes $raw);updated=$null;elapsed_ms=$requestClock.ElapsedMilliseconds}
            $r.pages+= $page
            SaveNew (Join-Path $scratch ('advisory_'+$r.requests+'.json')) $text
            [void](Scratch-Check)
            return [pscustomobject]@{record=$page;text=$text}
        } finally {
            if ($null -ne $attempt) { $attempt.elapsed_ms=$requestClock.ElapsedMilliseconds }
            $ms.Dispose();if ($null -ne $stream) { $stream.Dispose() };if ($null -ne $response) { $response.Dispose() };$cts.Dispose()
        }
    }
function Invoke-D195MandatoryAudit {
    # Integrator owns $sw, $scratch, $owned, $pins, SaveNew and Scratch-Check.
    # Caller must preserve $auditResult on a hold; never restore unless gate is true.
    param([System.Collections.IDictionary]$auditResult)
    $r=$auditResult
    if ($r.gate -ne $false -or $r.requests -ne 0 -or $r.pages.Count -ne 0 -or $r.packages.Count -ne 0 -or $r.advisories.Count -ne 0 -or $pins.packages.Count -ne 13) { throw 'AUDIT_INITIAL_STATE' }
    foreach($p in $pins.packages) { $r.packages+= [ordered]@{id=$p.id;version=$p.version;advisory='NOT_RUN'} }
    $client=$null;$handler=$null;$auditDeadline=$null;$globalDeadline=$null
    try {
        $globalDeadline=[Threading.CancellationTokenSource]::new((Remaining-Ms 1500))
        if ((Test-RangeFixtures) -ne 30 -or (Test-JsonGuardFixtures) -ne 30 -or (Test-AdvisoryIndexFixtures) -ne 9) { throw 'AUDIT_FIXTURES' }
        Add-Type -AssemblyName System.Net.Http
        $handler=[Net.Http.HttpClientHandler]::new()
        $handler.AllowAutoRedirect=$false;$handler.UseProxy=$false;$handler.UseCookies=$false;$handler.UseDefaultCredentials=$false
        $handler.CheckCertificateRevocationList=$true
        if (-not $handler.SupportsAutomaticDecompression) { throw 'AUDIT_GZIP_UNSUPPORTED' }
        $handler.AutomaticDecompression=[Net.DecompressionMethods]::GZip
        $client=[Net.Http.HttpClient]::new($handler);$client.Timeout=[TimeSpan]::FromSeconds(180)
        $auditDeadline=[Threading.CancellationTokenSource]::new((Remaining-Ms 600))
        $service=Get-OfficialPage 'https://data.nuget.org/v3/index.json' 1MB 'service'
        Assert-StrictJson $service.text $true
        $index=ConvertFrom-Json -InputObject $service.text
        if ($index.version -isnot [string] -or $index.version -notmatch '^3\.[0-9]+\.[0-9]+$' -or $index.resources -isnot [Array]) { throw 'SERVICE_INDEX_SCHEMA' }
        $resources=@($index.resources | Where-Object { @($_.'@type') -contains 'VulnerabilityInfo/6.7.0' })
        if ($resources.Count -ne 1) { throw 'VULNERABILITY_RESOURCE' }
        $idx=Get-OfficialPage $resources[0].'@id' 1MB 'index'
        if (-not $idx.text.TrimStart().StartsWith('[')) { throw 'VULNERABILITY_INDEX_SHAPE' }
        Assert-StrictJson $idx.text $true
        $advertised=@(Read-AdvisoryIndex $idx.text)
        if ($advertised.Count -lt 1 -or $advertised.Count -gt 16) { throw 'VULNERABILITY_PAGE_COUNT' }
        $names=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        $urls=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        $latest=[DateTimeOffset]::MinValue;$now=[DateTimeOffset]::UtcNow
        foreach($ad in $advertised) {
            if ($ad.'@name' -notmatch '^[A-Za-z0-9_-]{1,32}$' -or -not $names.Add($ad.'@name') -or -not $urls.Add($ad.'@id')) { throw 'VULNERABILITY_INDEX_ID' }
            if ($ad.'@updated' -isnot [string] -or $ad.'@updated' -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$' -or $ad.'@id' -isnot [string] -or $ad.'@name' -isnot [string]) { throw 'ADVISORY_INDEX_FIELDS' }
            $stamp=[DateTimeOffset]::Parse($ad.'@updated',[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::None)
            if ($stamp -gt $now) { throw 'ADVISORY_FUTURE' };if ($stamp -gt $latest) { $latest=$stamp }
        }
        if (($now-$latest).TotalDays -gt 7) { throw 'ADVISORY_STALE' }
        foreach($ad in $advertised) {
            $page=Get-OfficialPage $ad.'@id' 32MB 'page'
            $page.record.updated=[string]$ad.'@updated'
            $body=$page.text.Trim()
            Assert-StrictJson $body $true
            if ($body -match '^\[\s*\]$') { continue }
            if (-not $body.StartsWith('{') -or -not $body.EndsWith('}')) { throw 'ADVISORY_PAGE_SHAPE' }
            $doc=ConvertFrom-Json -InputObject $body
            foreach($prop in $doc.PSObject.Properties) {
                Need-Time
                if ($auditDeadline.IsCancellationRequested) { throw 'AUDIT_DEADLINE' }
                if ($prop.Name -cne $prop.Name.ToLowerInvariant() -or $prop.Name -notmatch '^[a-z0-9._-]+$' -or $prop.Value -isnot [Array] -or $prop.Value.Count -lt 1) { throw 'ADVISORY_PACKAGE_SHAPE' }
                foreach($adv in $prop.Value) {
                    if ($null -eq $adv -or ($adv.severity -isnot [int] -and $adv.severity -isnot [long]) -or $adv.severity -notin @(0,1,2,3) -or $adv.url -isnot [string] -or $adv.versions -isnot [string] -or -not $adv.versions.Trim()) { throw 'ADVISORY_ROW_SHAPE' }
                    $uri=$null
                    if (-not [Uri]::TryCreate($adv.url,[UriKind]::Absolute,[ref]$uri) -or $uri.Scheme -cne 'https' -or $uri.UserInfo) { throw 'ADVISORY_REFERENCE' }
                }
                for($i=0;$i -lt 13;$i++) {
                    $p=$pins.packages[$i]
                    if ($prop.Name -cne $p.id) { continue }
                    foreach($adv in $prop.Value) {
                        if (Test-NuGetStableRange $p.version $adv.versions) {
                            $r.advisories+= [ordered]@{id=$p.id;version=$p.version;severity=[int]$adv.severity;url=$adv.url;range=$adv.versions;page_sha256=$page.record.sha256}
                        }
                    }
                }
            }
        }
        if ($r.pages.Count -ne ($advertised.Count+2) -or $r.requests -ne $r.pages.Count -or $auditDeadline.IsCancellationRequested) { throw 'ADVISORY_COVERAGE' }
        foreach($row in $r.packages) {
            if (@($r.advisories | Where-Object { $_.id -ceq $row.id -and $_.version -ceq $row.version }).Count) { $row.advisory='MATCH_REVIEW_REQUIRED' } else { $row.advisory='NO_MATCH_IN_RETRIEVED_FEED' }
        }
        if ($r.advisories.Count -ne 0) { throw 'AUDIT_MATCH_HOLD' }
        if ($r.packages.Count -ne 13 -or @($r.packages | Where-Object { $_.advisory -cne 'NO_MATCH_IN_RETRIEVED_FEED' }).Count -ne 0) { throw 'AUDIT_PACKAGE_COVERAGE' }
        $r.gate=$true
    } finally {
        if ($null -ne $client) { $client.Dispose() } elseif ($null -ne $handler) { $handler.Dispose() }
        if ($null -ne $auditDeadline) { $auditDeadline.Dispose() }
        if ($null -ne $globalDeadline) { $globalDeadline.Dispose() }
    }
}
