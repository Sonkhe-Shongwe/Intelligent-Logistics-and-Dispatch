using System.Diagnostics;
using System.Text.Json;

internal static class CiShellBrowser
{
    // Only reconstruct known synthetic metrics. Never forward raw child JSON or arbitrary text.
    private static void RelayE1Baseline(string[] lines,bool multi)
    {
        const string prefix="E1_BASELINE ";
        var expected=multi
            ? new (string Task,string Segment,int Controls,int Fields)[]{("resolve_incident","repair_rescreen_resume",6,1)}
            : new (string Task,string Segment,int Controls,int Fields)[]{
                ("export","scoped_order_csv",1,0),("inspect_demand","navigate_select_drill",3,0),
                ("prepare_publish","horizon_and_preview",1,2),("prepare_publish","approved_publish_to_oracle",1,0),
                ("inspect_journey","select_to_rendered_position",1,0),("inspect_journey","context_to_exact_journey_desk",1,0)};
        var records=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).ToArray();
        if(records.Length!=expected.Length)throw new InvalidOperationException("E1_METRIC_COUNT");
        var safe=new List<string>();
        var names=new[]{"task","segment","elapsedMs","scriptedControls","scriptedFields","method","scope"};
        for(var i=0;i<expected.Length;i++){
            var e=expected[i];
            try{
                if(records[i].Length>400)throw new InvalidOperationException("E1_METRIC_SIZE");
                using var json=JsonDocument.Parse(records[i][prefix.Length..]);
                var v=json.RootElement;
                if(v.ValueKind!=JsonValueKind.Object||!v.EnumerateObject().Select(x=>x.Name).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(names.OrderBy(x=>x,StringComparer.Ordinal))||
                   v.GetProperty("task").GetString()!=e.Task||v.GetProperty("segment").GetString()!=e.Segment||
                   v.GetProperty("method").GetString()!="existing_dom_test_path"||v.GetProperty("scope").GetString()!="synthetic_segment_including_assertions"||
                   !v.GetProperty("elapsedMs").TryGetInt32(out var elapsed)||elapsed<0||elapsed>180000||
                   !v.GetProperty("scriptedControls").TryGetInt32(out var controls)||controls!=e.Controls||
                   !v.GetProperty("scriptedFields").TryGetInt32(out var fields)||fields!=e.Fields)
                    throw new InvalidOperationException("E1_METRIC_SCHEMA");
                safe.Add(prefix+JsonSerializer.Serialize(new{task=e.Task,segment=e.Segment,elapsedMs=elapsed,scriptedControls=e.Controls,scriptedFields=e.Fields,method="existing_dom_test_path",scope="synthetic_segment_including_assertions"}));
            }catch(JsonException){throw new InvalidOperationException("E1_METRIC_JSON");}
        }
        foreach(var record in safe)Console.WriteLine(record);
        Console.WriteLine("E1_BASELINE_RELAY_PASS count="+safe.Count);
    }

    // Fixed full-task evidence only. No identifiers, text fields, CSV or credentials.
    private static void RelayFullTasks(string[] lines,bool multi)
    {
        const string prefix="E1_FULL_TASK ";
        var expected=multi?new[]{"T3_INCIDENT"}:new[]{"T5_EXPORT","T4_DEMAND","T2_DIRECT_PREVIEW","T2_PREPARE_PUBLISH","T1_TOWER","T1_JOURNEY"};
        var records=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).ToArray();
        if(records.Length!=expected.Length)throw new InvalidOperationException("FULL_TASK_COUNT");
        for(var i=0;i<records.Length;i++){
            var p=records[i][prefix.Length..].Split(' ');
            if(p.Length!=10||p[0]!=expected[i]||p[9]!="PASS")throw new InvalidOperationException("FULL_TASK_SCHEMA");
            var n=new int[8];
            for(var k=0;k<n.Length;k++)
                if(!int.TryParse(p[k+1],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out n[k])||n[k]<0||n[k]>(k<6?32:180000))
                    throw new InvalidOperationException("FULL_TASK_VALUE");
            var fixedCounts=p[0] switch {
                "T5_EXPORT"=>new[]{1,0,0,0,0,0},
                "T4_DEMAND"=>new[]{2,0,0,0,0,0},
                "T2_DIRECT_PREVIEW"=>new[]{1,0,0,0,0,0},
                "T2_PREPARE_PUBLISH"=>new[]{3,4,4,0,0,1},
                "T1_TOWER"=>new[]{1,0,0,0,0,0},
                "T1_JOURNEY"=>new[]{2,0,0,n[3],1,0},
                "T3_INCIDENT"=>new[]{6,1,4,0,0,2},
                _=>throw new InvalidOperationException("FULL_TASK_ID")
            };
            if(!n.Take(6).SequenceEqual(fixedCounts)||(p[0]=="T1_JOURNEY"&&(n[3]<1||n[3]>4)))throw new InvalidOperationException("FULL_TASK_COUNTS");
            Console.WriteLine(prefix+string.Join(" ",p));
        }
        Console.WriteLine("E1_FULL_TASK_RELAY_PASS count="+records.Length);
    }

    // Reconstruct one fixed synthetic pointer metric; never relay arbitrary child text.
    private static void RelayTrustedResourceInput(string[] lines)
    {
        const string prefix="E1_TRUSTED_INPUT ";
        var records=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).ToArray();
        if(records.Length!=1||records[0].Length>400)throw new InvalidOperationException("E1_TRUSTED_INPUT_COUNT_OR_SIZE");
        try{
            using var json=JsonDocument.Parse(records[0][prefix.Length..]);
            var v=json.RootElement;
            var names=new[]{"task","variant","deliberatePointerActions","manualFields","elapsedMs","scope"};
            if(v.ValueKind!=JsonValueKind.Object||!v.EnumerateObject().Select(x=>x.Name).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(names.OrderBy(x=>x,StringComparer.Ordinal))||
               v.GetProperty("task").GetString()!="open_resources"||v.GetProperty("variant").GetString()!="slice_59"||
               v.GetProperty("scope").GetString()!="automated_current_variant_only"||
               !v.GetProperty("deliberatePointerActions").TryGetInt32(out var actions)||actions!=1||
               !v.GetProperty("manualFields").TryGetInt32(out var fields)||fields!=0||
               !v.GetProperty("elapsedMs").TryGetInt32(out var elapsed)||elapsed<0||elapsed>180000)
                throw new InvalidOperationException("E1_TRUSTED_INPUT_SCHEMA");
            Console.WriteLine(prefix+JsonSerializer.Serialize(new{task="open_resources",variant="slice_59",deliberatePointerActions=1,manualFields=0,elapsedMs=elapsed,scope="automated_current_variant_only"}));
            Console.WriteLine("E1_TRUSTED_INPUT_RELAY_PASS count=1");
        }catch(JsonException){throw new InvalidOperationException("E1_TRUSTED_INPUT_JSON");}
    }

    // Fixed numeric samples only. The host is in this process; GC allocation is cumulative,
    // and neither working set nor private bytes is a whole-device or whole-browser measure.
    private static long SampleHostMemory(string label)
    {
        using var process=Process.GetCurrentProcess();
        process.Refresh();
        var allocated=GC.GetTotalAllocatedBytes(false);
        Console.WriteLine($"MX_MEMORY_HOST {label} {process.PrivateMemorySize64} {process.WorkingSet64} {GC.GetTotalMemory(false)} {allocated}");
        return allocated;
    }

    private static void RelayScaleMemory(string[] lines)
    {
        const string prefix="MX_MEMORY_RENDERER ";
        var labels=new[]{"anonymous","authenticated","directory","fleet","map","pace-1","pace-10","pace-60","analytics","logout"};
        var records=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).ToArray();
        if(records.Length!=labels.Length)throw new InvalidOperationException("SCALE_MEMORY_COUNT");
        for(var i=0;i<labels.Length;i++){
            var parts=records[i][prefix.Length..].Split(' ');
            if(parts.Length!=6||parts[0]!=labels[i])throw new InvalidOperationException("SCALE_MEMORY_LABEL");
            var values=new long[5];
            for(var k=0;k<values.Length;k++)
                if(!long.TryParse(parts[k+1],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out values[k])||values[k]<0)
                    throw new InvalidOperationException("SCALE_MEMORY_VALUE");
            if(values[0]>values[1])throw new InvalidOperationException("SCALE_MEMORY_HEAP");
            Console.WriteLine(prefix+labels[i]+" "+string.Join(" ",values));
        }
        Console.WriteLine("MX_MEMORY_RENDERER_PASS count="+labels.Length);
    }

    internal static async Task Run(string source,string scratch,string password,string spki,bool operational=false,bool scale=false,bool multi=false,bool nativePageZoom=false)
    {
        var node=Environment.GetEnvironmentVariable("LAP_D203_NODE")??throw new InvalidOperationException("NODE_MISSING");
        var chrome=Environment.GetEnvironmentVariable("LAP_D203_CHROME")??throw new InvalidOperationException("CHROME_MISSING");
        if(!Path.IsPathFullyQualified(node)||!File.Exists(node)||!Path.GetFileName(node).Equals("node.exe",StringComparison.OrdinalIgnoreCase)||
           !Path.IsPathFullyQualified(chrome)||!File.Exists(chrome)||!Path.GetFileName(chrome).Equals("chrome.exe",StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("BROWSER_EXECUTABLE_PATH");
        var expected=Environment.GetEnvironmentVariable("LAP_D203_NODE_VERSION")??throw new InvalidOperationException("NODE_VERSION_MISSING");
        var probeStart=new ProcessStartInfo(node){UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true,CreateNoWindow=true};
        probeStart.ArgumentList.Add("--version");
        using(var probe=Process.Start(probeStart)??throw new InvalidOperationException("NODE_PREFLIGHT_START")){
            var output=probe.StandardOutput.ReadToEndAsync();
            var errors=probe.StandardError.ReadToEndAsync();
            try{
                using var deadline=new CancellationTokenSource(TimeSpan.FromSeconds(10));
                await probe.WaitForExitAsync(deadline.Token);
                if(probe.ExitCode!=0||(await output).Trim()!=expected||!string.IsNullOrWhiteSpace(await errors))
                    throw new InvalidOperationException("NODE_PREFLIGHT_VERSION");
            }finally{if(!probe.HasExited){probe.Kill(entireProcessTree:true);await probe.WaitForExitAsync();}}
        }
        Console.WriteLine("D203_BROWSER_PROCESS_PREFLIGHT verified");
        var start=new ProcessStartInfo(node){UseShellExecute=false,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,CreateNoWindow=true};
        start.ArgumentList.Add(Path.Combine(source,"ci-shell-browser.mjs"));
        start.ArgumentList.Add(chrome);
        start.ArgumentList.Add(Path.Combine(scratch,nativePageZoom?"chrome-zoom-profile":multi?"chrome-multi-profile":scale?"chrome-scale-profile":operational?"chrome-operational-profile":"chrome-profile"));
        if(nativePageZoom)start.ArgumentList.Add("zoom");else if(multi)start.ArgumentList.Add("multi");else if(operational)start.ArgumentList.Add(scale?"scale":"operational");
        var allocationStart=scale?SampleHostMemory("before-scale-browser"):0L;
        using var child=Process.Start(start)??throw new InvalidOperationException("BROWSER_CONTROLLER_START");
        var stdout=child.StandardOutput.ReadToEndAsync();
        var stderr=child.StandardError.ReadToEndAsync();
        try {
            await child.StandardInput.WriteLineAsync(JsonSerializer.Serialize(new{password,spki}));
            child.StandardInput.Close();
            using var deadline=new CancellationTokenSource(TimeSpan.FromSeconds(operational?180:120));
            await child.WaitForExitAsync(deadline.Token);
            var lines=(await stdout).Split('\n',StringSplitOptions.TrimEntries|StringSplitOptions.RemoveEmptyEntries);
            foreach(var line in lines.Where(x=>x.StartsWith("D203_CHROME_START_DIAGNOSTIC ",StringComparison.Ordinal)||x.StartsWith("D203_CHROME_TARGET_DIAGNOSTIC ",StringComparison.Ordinal)))Console.WriteLine(line);
            if(nativePageZoom){
                foreach(var line in lines.Where(x=>x.StartsWith("D203_SHELL_HELD MX_PAGE_ZOOM ",StringComparison.Ordinal)))Console.WriteLine(line);
                _=await stderr;
                // Relay only bounded, schema-checked numeric evidence and explicit visual tags.
                const string geometryPrefix="MX_PAGE_ZOOM_GEOMETRY ",resultPrefix="MX_PAGE_ZOOM_RESULT ";
                var geometry=lines.Where(x=>x.StartsWith(geometryPrefix,StringComparison.Ordinal)).ToArray();
                if(geometry.Length==1&&geometry[0].Length<=180){
                    using var doc=JsonDocument.Parse(geometry[0][geometryPrefix.Length..]);
                    var v=doc.RootElement;
                    if(v.ValueKind==JsonValueKind.Object&&v.EnumerateObject().Count()==4&&v.GetProperty("ratio").TryGetDouble(out var ratio)&&double.IsFinite(ratio)&&ratio>0&&ratio<=10&&
                       v.GetProperty("width").TryGetInt32(out var width)&&width>0&&width<=4096&&v.GetProperty("outer").TryGetInt32(out var outer)&&outer>0&&outer<=4096&&
                       v.GetProperty("scale").TryGetDouble(out var pageScale)&&double.IsFinite(pageScale)&&pageScale>0&&pageScale<=10)
                        Console.WriteLine(geometryPrefix+JsonSerializer.Serialize(new{ratio,width,outer,scale=pageScale}));
                }
                const string closePrefix="MX_ZOOM_ROUTE_CLOSE ";
                var closeRoutes=new[]{"intelligence","planning","resources","analytics","recovery"};
                var closeRecords=lines.Where(x=>x.StartsWith(closePrefix,StringComparison.Ordinal)).ToArray();
                if(closeRecords.Length>closeRoutes.Length)throw new InvalidOperationException("ZOOM_CLOSE_DIAGNOSTIC_COUNT");
                for(var i=0;i<closeRecords.Length;i++){
                    var parts=closeRecords[i][closePrefix.Length..].Split(' ');
                    if(parts.Length!=7||parts[0]!=closeRoutes[i]||parts.Skip(1).Any(x=>x is not ("0" or "1")))throw new InvalidOperationException("ZOOM_CLOSE_DIAGNOSTIC_SCHEMA");
                    Console.WriteLine(closePrefix+string.Join(" ",parts));
                }
                const string auditPrefix="MX_VISUAL_AUDIT ";
                var auditExpected=new[]{"intelligence","nav-intelligence","planning","nav-planning","resources","nav-resources","analytics","nav-analytics","recovery","nav-recovery","preview","drivers","demand","diagnostics"};
                var auditLines=lines.Where(x=>x.StartsWith(auditPrefix,StringComparison.Ordinal)).ToArray();
                if(auditLines.Length>auditExpected.Length)throw new InvalidOperationException("VISUAL_AUDIT_COUNT");
                for(var i=0;i<auditLines.Length;i++){
                    var parts=auditLines[i][auditPrefix.Length..].Split(' ');
                    if(parts.Length!=20||parts[0]!=auditExpected[i])throw new InvalidOperationException("VISUAL_AUDIT_STAGE");
                    var values=new int[19];
                    for(var k=0;k<values.Length;k++)
                        if(!int.TryParse(parts[k+1],System.Globalization.NumberStyles.None,System.Globalization.CultureInfo.InvariantCulture,out values[k])||values[k]<0||values[k]>10000)
                            throw new InvalidOperationException("VISUAL_AUDIT_NUMBER");
                    for(var k=0;k<16;k+=4)
                        if(values[k+1]>values[k]||(values[k]==0?values[k+3]!=0:values[k+3]<100||values[k+3]>2100))
                            throw new InvalidOperationException("VISUAL_AUDIT_RANGE");
                    if(values[0]==0||(parts[0].StartsWith("nav-",StringComparison.Ordinal)&&values[12]+values[14]!=1))
                        throw new InvalidOperationException("VISUAL_AUDIT_COVERAGE");
                    Console.WriteLine(auditPrefix+string.Join(" ",parts));
                }
                if(child.ExitCode!=0||lines.Count(x=>x=="MX_PAGE_ZOOM_PASS")!=1)throw new InvalidOperationException("NATIVE_ZOOM_ASSERTIONS");
                if(auditLines.Length!=auditExpected.Length)throw new InvalidOperationException("VISUAL_AUDIT_EVIDENCE");
                if(closeRecords.Length!=5||closeRecords.Any(x=>!x.EndsWith(" 1 1 1 1 1 1",StringComparison.Ordinal)))throw new InvalidOperationException("ZOOM_CLOSE_EVIDENCE");
                var tourExpected=new[]{"MX_ZOOM_TOUR_PASS TOWER_PLANNING_PREVIEW","MX_ZOOM_TOUR_PASS RESOURCE_INSPECTION","MX_ZOOM_TOUR_PASS ANALYTICS_DEMAND","MX_ZOOM_TOUR_PASS SETTINGS_READ_ONLY"};
                var tourActual=lines.Where(x=>x.StartsWith("MX_ZOOM_TOUR_PASS ",StringComparison.Ordinal)).ToArray();
                if(!tourActual.SequenceEqual(tourExpected))throw new InvalidOperationException("ZOOM_TOUR_EVIDENCE");
                foreach(var marker in tourExpected)Console.WriteLine(marker);
                var result=lines.Single(x=>x.StartsWith(resultPrefix,StringComparison.Ordinal));
                if(result.Length>220)throw new InvalidOperationException("ZOOM_RESULT_SIZE");
                using(var doc=JsonDocument.Parse(result[resultPrefix.Length..])){
                    var v=doc.RootElement;
                    if(v.ValueKind!=JsonValueKind.Object||v.EnumerateObject().Count()!=6||v.GetProperty("reflow").GetInt32()!=5||v.GetProperty("keyboard").GetInt32()!=5||
                       !v.GetProperty("controls").TryGetInt32(out var controls)||controls<5||controls>10||!v.GetProperty("minText").TryGetDouble(out var minText)||!double.IsFinite(minText)||minText<4.5||minText>21||
                       v.GetProperty("reducedMotion").ValueKind!=JsonValueKind.True||v.GetProperty("readOnly").ValueKind!=JsonValueKind.True)
                        throw new InvalidOperationException("ZOOM_RESULT_SCHEMA");
                    Console.WriteLine(resultPrefix+JsonSerializer.Serialize(new{reflow=5,keyboard=5,controls,minText,reducedMotion=true,readOnly=true}));
                }
                var tags=new[]{"zoom200-intelligence-1366","zoom200-analytics-1366"};var count=0;
                foreach(var tag in tags){
                    var prefix="D243_VISUAL_CHUNK "+tag+" ";
                    var chunks=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).Take(33).ToArray();
                    var complete=lines.SingleOrDefault(x=>x.StartsWith("D243_VISUAL_CAPTURE "+tag+" ",StringComparison.Ordinal));
                    var valid=complete!=null&&chunks.Length is >0 and <=32&&complete=="D243_VISUAL_CAPTURE "+tag+" jpeg_base64_chars="+chunks.Sum(x=>x.Length-x.LastIndexOf(' ')-1)+" chunks="+chunks.Length;
                    for(var i=0;i<chunks.Length&&valid;i++){
                        var header=prefix+(i+1)+"/"+chunks.Length+" ";
                        valid=chunks[i].StartsWith(header,StringComparison.Ordinal)&&chunks[i].Length<=header.Length+6000&&chunks[i].Skip(header.Length).All(c=>char.IsAsciiLetterOrDigit(c)||c=='+'||c=='/'||c=='=');
                    }
                    if(valid){foreach(var chunk in chunks)Console.WriteLine(chunk);Console.WriteLine(complete);count++;}
                    else Console.WriteLine("D243_VISUAL_HELD "+tag+" NO_VALID_COMPLETE_CAPTURE");
                }
                Console.WriteLine("MX_PAGE_ZOOM_VISUAL_SUMMARY captured="+count+" expected=2");
                if(lines.Count(x=>x=="MX_ZOOM_COMPACT_NAV_PASS")!=1)throw new InvalidOperationException("ZOOM_COMPACT_NAV_MARKER");
                Console.WriteLine("MX_ZOOM_COMPACT_NAV_PASS");
                Console.WriteLine("MX_PAGE_ZOOM_PASS");
                return;
            }
            if(multi){
                foreach(var line in lines.Where(x=>x.StartsWith("P5_BROWSER_MULTI_PASS ",StringComparison.Ordinal)||x.StartsWith("MULTI_GEO_DIAGNOSTIC ",StringComparison.Ordinal)||x.StartsWith("D203_SHELL_HELD ",StringComparison.Ordinal)))Console.WriteLine(line);
                _=await stderr;
                var groups=new[]{"P5_BROWSER_MULTI_PASS M01_PUBLICATION","P5_BROWSER_MULTI_PASS M02_DELAY_RELOAD_RESUME","P5_BROWSER_MULTI_PASS M04_BREAKDOWN_REPAIR_RESUME","P5_BROWSER_MULTI_PASS M05_REPLACEMENT_RELOAD_CUSTODY","P5_BROWSER_MULTI_PASS M06_GEOGRAPHIC_MOVEMENT","P5_BROWSER_MULTI_PASS M07_UNIFIED_JOURNEY_BI","P5_BROWSER_MULTI_PASS M08_UNIFIED_COST_HISTORY","P5_BROWSER_MULTI_PASS M03_CUSTODY_CLOSURE_LOGOUT"};
                if(child.ExitCode!=0||!lines.Where(x=>x.StartsWith("P5_BROWSER_MULTI_PASS ",StringComparison.Ordinal)).SequenceEqual(groups))throw new InvalidOperationException("MULTI_BROWSER_ASSERTIONS");
                // Bounded, explicit synthetic-only visual evidence; never relay arbitrary browser output.
                var visualTags=new[]{"mx05-cost-1366x768","mx05-cost-760x768","mx05-recovery-1366x768","mx05-custody-1366x768"};
                foreach(var line in lines.Where(x=>x.StartsWith("D243_VISUAL_LAYOUT ",StringComparison.Ordinal)).Take(2))
                    if(line.Length<=400&&line.All(c=>c>=32&&c<=126))Console.WriteLine(line);
                var visualCount=0;
                foreach(var tag in visualTags){
                    var prefix="D243_VISUAL_CHUNK "+tag+" ";
                    var chunks=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).Take(33).ToArray();
                    var complete=lines.SingleOrDefault(x=>x.StartsWith("D243_VISUAL_CAPTURE "+tag+" ",StringComparison.Ordinal));
                    var valid=complete!=null&&chunks.Length is >0 and <=32&&complete=="D243_VISUAL_CAPTURE "+tag+" jpeg_base64_chars="+chunks.Sum(x=>x.Length-x.LastIndexOf(' ')-1)+" chunks="+chunks.Length;
                    for(var i=0;i<chunks.Length&&valid;i++){
                        var header=prefix+(i+1)+"/"+chunks.Length+" ";
                        valid=chunks[i].StartsWith(header,StringComparison.Ordinal)&&chunks[i].Length<=header.Length+6000&&chunks[i].Skip(header.Length).All(c=>char.IsAsciiLetterOrDigit(c)||c=='+'||c=='/'||c=='=');
                    }
                    if(valid){foreach(var chunk in chunks)Console.WriteLine(chunk);Console.WriteLine(complete);visualCount++;}
                    else Console.WriteLine("D243_VISUAL_HELD "+tag+" NO_VALID_COMPLETE_CAPTURE");
                }
                Console.WriteLine("MX05_VISUAL_SUMMARY captured="+visualCount+" expected="+visualTags.Length);
                if(lines.Count(x=>x=="MX05_PAIRED_WORKFLOW_PASS")!=1)throw new InvalidOperationException("MX05_PAIRED_MARKER_COUNT");
                Console.WriteLine("MX05_PAIRED_WORKFLOW_PASS");
                RelayE1Baseline(lines,true);
                RelayFullTasks(lines,true);
                return;
            }
            if(scale){
                foreach(var line in lines.Where(x=>x.StartsWith("P5_BROWSER_SCALE_PASS ",StringComparison.Ordinal)||x.StartsWith("P5_BROWSER_SCALE_METRIC ",StringComparison.Ordinal)||x.StartsWith("D203_SHELL_HELD ",StringComparison.Ordinal)))Console.WriteLine(line);
                _=await stderr;
                var groups=new[]{"P5_BROWSER_SCALE_PASS S01_BOARD_FILTER_PAGE","P5_BROWSER_SCALE_PASS S02_PACING_SELECTION_PARITY","P5_BROWSER_SCALE_PASS S04_LINKED_SIMULATION_SCHEMATIC","P5_BROWSER_SCALE_PASS S05_GEOGRAPHIC_JOURNEY_OVERLAY","P5_BROWSER_SCALE_PASS S03_DRAFT_AND_LOGOUT_CLEAR"};
                if(child.ExitCode!=0||!lines.Where(x=>x.StartsWith("P5_BROWSER_SCALE_PASS ",StringComparison.Ordinal)).SequenceEqual(groups))throw new InvalidOperationException("SCALE_BROWSER_ASSERTIONS");
                if(lines.Count(x=>x=="MX05_SCALE_ORACLE_PASS")!=1)throw new InvalidOperationException("MX05_SCALE_ORACLE_COUNT");
                Console.WriteLine("MX05_SCALE_ORACLE_PASS");
                RelayScaleMemory(lines);
                if(lines.Count(x=>x=="MX_MEMORY_LAZY_REFERENCE_PASS")!=1)throw new InvalidOperationException("SCALE_LAZY_REFERENCE_MARKER");
                Console.WriteLine("MX_MEMORY_LAZY_REFERENCE_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_LAZY_DETAIL_PASS")!=1)throw new InvalidOperationException("SCALE_LAZY_DETAIL_MARKER");
                Console.WriteLine("MX_MEMORY_LAZY_DETAIL_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_MAP_STABLE_LINE_PASS")!=1)throw new InvalidOperationException("SCALE_MAP_STABLE_LINE_MARKER");
                Console.WriteLine("MX_MEMORY_MAP_STABLE_LINE_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_LAZY_REPLAY_PASS")!=1)throw new InvalidOperationException("SCALE_LAZY_REPLAY_MARKER");
                Console.WriteLine("MX_MEMORY_LAZY_REPLAY_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_STABLE_JOURNEY_OPTIONS_PASS")!=1)throw new InvalidOperationException("SCALE_STABLE_JOURNEY_OPTIONS_MARKER");
                Console.WriteLine("MX_MEMORY_STABLE_JOURNEY_OPTIONS_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_BOUNDED_LEDGER_API_PASS")!=1)throw new InvalidOperationException("SCALE_BOUNDED_LEDGER_MARKER");
                Console.WriteLine("MX_MEMORY_BOUNDED_LEDGER_API_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_BOUNDED_LEDGER_UI_PASS")!=1)throw new InvalidOperationException("SCALE_BOUNDED_LEDGER_UI_MARKER");
                Console.WriteLine("MX_MEMORY_BOUNDED_LEDGER_UI_PASS");
                if(lines.Count(x=>x=="MX_LEDGER_FAULT_RECOVERY_PASS")!=1)throw new InvalidOperationException("SCALE_LEDGER_FAULT_RECOVERY_MARKER");
                Console.WriteLine("MX_LEDGER_FAULT_RECOVERY_PASS");
                var allocationEnd=SampleHostMemory("after-scale-browser");
                if(allocationEnd<allocationStart)throw new InvalidOperationException("SCALE_MEMORY_ALLOCATION");
                Console.WriteLine("MX_MEMORY_HOST_ALLOCATION_DELTA "+(allocationEnd-allocationStart));
                return;
            }
            if(operational){
                foreach(var line in lines.Where(x=>x.StartsWith("P5_BROWSER_PASS ",StringComparison.Ordinal)||x.StartsWith("P5_BROWSER_MAP_DIAGNOSTIC ",StringComparison.Ordinal)||x.StartsWith("D203_SHELL_HELD ",StringComparison.Ordinal)))Console.WriteLine(line);
                // Bounded, explicit synthetic-only visual evidence; never relay arbitrary browser output.
                var visualTags=new[]{"tower-1366x600","tower-1024x600","planning-comparison-1366x768","journey-single-1366x768","resources-1366x768","analytics-1366x768","planning-decision-1366x768","tower-active-1366x768","analytics-demand-1366x768","tower-location-1366x768","settings-1366x768","settings-760x768","resources-760x768","resources-drivers-1366x768","analytics-760x768","planning-comparison-760x768","journey-single-760x768"};
                foreach(var line in lines.Where(x=>x.StartsWith("D243_VISUAL_LAYOUT ",StringComparison.Ordinal)).Take(2))
                    if(line.Length<=400&&line.All(c=>c>=32&&c<=126))Console.WriteLine(line);
                var visualCount=0;
                foreach(var tag in visualTags){
                    var prefix="D243_VISUAL_CHUNK "+tag+" ";
                    var chunks=lines.Where(x=>x.StartsWith(prefix,StringComparison.Ordinal)).Take(33).ToArray();
                    var complete=lines.SingleOrDefault(x=>x.StartsWith("D243_VISUAL_CAPTURE "+tag+" ",StringComparison.Ordinal));
                    var valid=complete!=null&&chunks.Length is >0 and <=32&&complete=="D243_VISUAL_CAPTURE "+tag+" jpeg_base64_chars="+chunks.Sum(x=>x.Length-x.LastIndexOf(' ')-1)+" chunks="+chunks.Length;
                    for(var i=0;i<chunks.Length&&valid;i++){
                        var header=prefix+(i+1)+"/"+chunks.Length+" ";
                        valid=chunks[i].StartsWith(header,StringComparison.Ordinal)&&chunks[i].Length<=header.Length+6000&&chunks[i].Skip(header.Length).All(c=>char.IsAsciiLetterOrDigit(c)||c=='+'||c=='/'||c=='=');
                    }
                    if(valid){foreach(var chunk in chunks)Console.WriteLine(chunk);Console.WriteLine(complete);visualCount++;}
                    else Console.WriteLine("D243_VISUAL_HELD "+tag+" NO_VALID_COMPLETE_CAPTURE");
                }
                Console.WriteLine("D243_VISUAL_SUMMARY captured="+visualCount+" expected="+visualTags.Length);
                _=await stderr;
                var expectedGroups=new[]{"P5_BROWSER_PASS O01_OPERATIONAL_NAVIGATION_REFLOW","P5_BROWSER_PASS O02_FILTERED_KPI_EXPORT","P5_BROWSER_PASS O06_COORDINATE_NETWORK","P5_BROWSER_PASS O07_MAP_RENDERER","P5_BROWSER_PASS O03_OPTIMISATION_COMPARISON_EXPORT","P5_BROWSER_PASS O04_PACING_1X_10X_60X","P5_BROWSER_PASS O05_COST_VERSION_AND_LOGOUT_CLEAR"};
                // Relay the fixed new marker even if an unrelated later regression fails.
                var assistedMarkers=lines.Count(x=>x=="MX03_ASSISTED_PREPARATION_PASS");
                var integratedMarkers=lines.Count(x=>x=="MX03_INTEGRATED_ASSISTED_PASS");
                var profileMarkers=lines.Count(x=>x=="MX04_CONNECTED_PROFILES_PASS");
                if(profileMarkers==1)Console.WriteLine("MX04_CONNECTED_PROFILES_PASS");
                var inventoryMarkers=lines.Count(x=>x=="MX04_INVENTORY_CONTEXT_PASS");
                if(inventoryMarkers==1)Console.WriteLine("MX04_INVENTORY_CONTEXT_PASS");
                var identityMarkers=lines.Count(x=>x=="MX04_IDENTITY_PARITY_PASS");
                var adminMarkers=lines.Count(x=>x=="MX04_ADMIN_CONTEXT_PASS");
                if(identityMarkers==1)Console.WriteLine("MX04_IDENTITY_PARITY_PASS");
                if(adminMarkers==1)Console.WriteLine("MX04_ADMIN_CONTEXT_PASS");
                var resourceScopeMarkers=lines.Count(x=>x=="MX04_RESOURCE_SCOPE_EXPORT_PASS");
                if(resourceScopeMarkers==1)Console.WriteLine("MX04_RESOURCE_SCOPE_EXPORT_PASS");
                if(integratedMarkers==1)Console.WriteLine("MX03_INTEGRATED_ASSISTED_PASS");
                if(assistedMarkers==1)Console.WriteLine("MX03_ASSISTED_PREPARATION_PASS");
                const string comparisonPrefix="MX03_COMPARISON_LAYOUT ";
                var comparisonRecords=lines.Where(x=>x.StartsWith(comparisonPrefix,StringComparison.Ordinal)).ToArray();
                if(comparisonRecords.Length==1&&comparisonRecords[0].Length<=300){
                    using var comparisonJson=JsonDocument.Parse(comparisonRecords[0][comparisonPrefix.Length..]);
                    var v=comparisonJson.RootElement;
                    var keys=new[]{"configClosed","toolbarCorrect","cardsTop","viewportHeight","assistedVisible","resultsVisible"};
                    if(v.ValueKind==JsonValueKind.Object&&v.EnumerateObject().Select(x=>x.Name).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(keys.OrderBy(x=>x,StringComparer.Ordinal))&&
                       v.GetProperty("cardsTop").TryGetDouble(out var top)&&double.IsFinite(top)&&Math.Abs(top)<=100000&&
                       v.GetProperty("viewportHeight").TryGetInt32(out var height)&&height is >0 and <=4096&&
                       new[]{"configClosed","toolbarCorrect","assistedVisible","resultsVisible"}.All(k=>v.GetProperty(k).ValueKind is JsonValueKind.True or JsonValueKind.False))
                        Console.WriteLine(comparisonPrefix+JsonSerializer.Serialize(new{configClosed=v.GetProperty("configClosed").GetBoolean(),toolbarCorrect=v.GetProperty("toolbarCorrect").GetBoolean(),cardsTop=top,viewportHeight=height,assistedVisible=v.GetProperty("assistedVisible").GetBoolean(),resultsVisible=v.GetProperty("resultsVisible").GetBoolean()}));
                }
                if(child.ExitCode!=0||!lines.Where(x=>x.StartsWith("P5_BROWSER_PASS ",StringComparison.Ordinal)).SequenceEqual(expectedGroups))throw new InvalidOperationException("OPERATIONAL_BROWSER_ASSERTIONS");
                RelayE1Baseline(lines,false);
                RelayFullTasks(lines,false);
                RelayTrustedResourceInput(lines);
                foreach(var marker in new[]{"MX01_SHARED_SHELL_PASS","MX01_CONTEXT_CONTINUITY_PASS","MX01_DEEP_LINK_PASS","MX02_REQUEST_ISOLATION_PASS","MX02_UI_ROLLBACK_PASS"}){
                    if(lines.Count(x=>x==marker)!=1)throw new InvalidOperationException("MX01_FIXED_MARKER");
                    Console.WriteLine(marker);
                }
                if(assistedMarkers!=1||integratedMarkers!=1)throw new InvalidOperationException("MX03_ASSISTED_MARKER_COUNT");
                if(profileMarkers!=1)throw new InvalidOperationException("MX04_PROFILE_MARKER_COUNT");
                if(inventoryMarkers!=1)throw new InvalidOperationException("MX04_INVENTORY_MARKER_COUNT");
                if(identityMarkers!=1||adminMarkers!=1)throw new InvalidOperationException("MX04_IDENTITY_ADMIN_MARKER_COUNT");
                if(resourceScopeMarkers!=1)throw new InvalidOperationException("MX04_RESOURCE_SCOPE_MARKER_COUNT");
                if(lines.Count(x=>x=="MX05_NORMAL_STALE_ORACLE_PASS")!=1)throw new InvalidOperationException("MX05_NORMAL_STALE_ORACLE_COUNT");
                Console.WriteLine("MX05_NORMAL_STALE_ORACLE_PASS");
                if(lines.Count(x=>x=="MX_MEMORY_MAP_NOOP_PASS")!=1)throw new InvalidOperationException("NORMAL_MAP_NOOP_MARKER");
                Console.WriteLine("MX_MEMORY_MAP_NOOP_PASS");
                const string privatePreviewMarker="MX06_PRIVATE_PREVIEW_BROWSER_PASS groups=9 response=synthetic";
                if(lines.Count(x=>x==privatePreviewMarker)!=1)throw new InvalidOperationException("PRIVATE_PREVIEW_BROWSER_MARKER_COUNT");
                Console.WriteLine(privatePreviewMarker);
                const string stopJoinMarker="MX06_PRIVATE_PREVIEW_STOP_JOIN_PASS cases=1 response=synthetic";
                if(lines.Count(x=>x==stopJoinMarker)!=1)throw new InvalidOperationException("PRIVATE_PREVIEW_STOP_JOIN_MARKER_COUNT");
                Console.WriteLine(stopJoinMarker);
                if(lines.Count(x=>x=="MX07_KEYBOARD_WORKFLOW_PASS")!=1)throw new InvalidOperationException("MX07_KEYBOARD_WORKFLOW_COUNT");
                Console.WriteLine("MX07_KEYBOARD_WORKFLOW_PASS");
                foreach(var marker in new[]{"MX_DEMO_NAV_ICON_PASS","MX_DEMO_CONTEXT_KEYBOARD_PASS","MX_DEMO_PLAN_FIRST_VIEW_PASS","MX_DEMO_LOCATION_KEYBOARD_PASS"}){
                    if(lines.Count(x=>x==marker)!=1)throw new InvalidOperationException("DEMO_MARKER_MISSING "+marker);
                    Console.WriteLine(marker);
                }
                const string mxPrefix="MX01_ACCESSIBILITY ";
                var mxRecords=lines.Where(x=>x.StartsWith(mxPrefix,StringComparison.Ordinal)).ToArray();
                if(mxRecords.Length!=1||mxRecords[0].Length>300)throw new InvalidOperationException("MX01_ACCESSIBILITY_COUNT");
                using(var mxJson=JsonDocument.Parse(mxRecords[0][mxPrefix.Length..])){
                    var v=mxJson.RootElement;
                    var keys=new[]{"coreContrast","keyboard","reducedMotion","reflow320","zoomEquivalent683","checked"};
                    if(v.ValueKind!=JsonValueKind.Object||!v.EnumerateObject().Select(x=>x.Name).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(keys.OrderBy(x=>x,StringComparer.Ordinal))||
                       !v.GetProperty("coreContrast").TryGetDouble(out var contrast)||!double.IsFinite(contrast)||contrast<4.5||contrast>21||
                       v.GetProperty("keyboard").ValueKind!=JsonValueKind.True||v.GetProperty("reducedMotion").ValueKind!=JsonValueKind.True||
                       !v.GetProperty("reflow320").TryGetInt32(out var reflow)||reflow<0||reflow>5||
                       !v.GetProperty("zoomEquivalent683").TryGetInt32(out var equivalentViewportCount)||equivalentViewportCount<0||equivalentViewportCount>5||v.GetProperty("checked").GetInt32()!=5)
                       throw new InvalidOperationException("MX01_ACCESSIBILITY_SCHEMA");
                    Console.WriteLine(mxPrefix+JsonSerializer.Serialize(new{coreContrast=contrast,keyboard=true,reducedMotion=true,reflow320=reflow,zoomEquivalent683=equivalentViewportCount,@checked=5}));
                }
                return;
            }
            foreach(var line in lines.Where(x=>x.StartsWith("D203_SHELL_PASS B",StringComparison.Ordinal)||x.StartsWith("D203_SHELL_HELD ",StringComparison.Ordinal)||x.StartsWith("D221_DIRECTORY_PASS ",StringComparison.Ordinal)||x.StartsWith("D222_FLEET_PASS ",StringComparison.Ordinal)||x.StartsWith("D223_OVERVIEW_PASS ",StringComparison.Ordinal)||x.StartsWith("D224_NAVIGATION_PASS ",StringComparison.Ordinal)||x.StartsWith("D225_CUSTOMER_PASS ",StringComparison.Ordinal)))Console.WriteLine(line);
            _=await stderr; // never publish browser command lines, passwords, tokens or arbitrary console text.
            if(child.ExitCode!=0||lines.Count(x=>x.StartsWith("D203_SHELL_PASS B",StringComparison.Ordinal))!=10||
               !lines.Where(x=>x.StartsWith("D221_DIRECTORY_PASS ",StringComparison.Ordinal)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(new[]{"D221_DIRECTORY_PASS D06_BROWSER_RENDER_FILTER","D221_DIRECTORY_PASS D07_BROWSER_LOADING_ERROR_RECOVERY","D221_DIRECTORY_PASS D08_BROWSER_LOGOUT_CLEAR"})||
               !lines.Where(x=>x.StartsWith("D222_FLEET_PASS ",StringComparison.Ordinal)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(new[]{"D222_FLEET_PASS V06_BROWSER_RENDER_FILTER","D222_FLEET_PASS V07_BROWSER_LOADING_ERROR_RECOVERY","D222_FLEET_PASS V08_BROWSER_LOGOUT_CLEAR"})||
               !lines.Where(x=>x.StartsWith("D223_OVERVIEW_PASS ",StringComparison.Ordinal)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(new[]{"D223_OVERVIEW_PASS O01_COUNT_PARITY_FILTER_INDEPENDENCE","D223_OVERVIEW_PASS O02_LOADING_ERROR_RECOVERY","D223_OVERVIEW_PASS O03_EMPTY_AND_DENIED_RESPONSE","D223_OVERVIEW_PASS O04_SESSION_LOGOUT_CLEAR"})||
               !lines.Where(x=>x.StartsWith("D224_NAVIGATION_PASS ",StringComparison.Ordinal)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(new[]{"D224_NAVIGATION_PASS N01_SCREEN_KEYBOARD_NAVIGATION","D224_NAVIGATION_PASS N02_HISTORY_DEEP_LINK_FALLBACK","D224_NAVIGATION_PASS N03_ALL_SCREEN_REFLOW","D224_NAVIGATION_PASS N04_ACCESS_RESET_CLEAR"})||
               !lines.Where(x=>x.StartsWith("D225_CUSTOMER_PASS ",StringComparison.Ordinal)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(new[]{"D225_CUSTOMER_PASS C06_BROWSER_RENDER_FILTER","D225_CUSTOMER_PASS C07_BROWSER_LOADING_ERROR_RECOVERY","D225_CUSTOMER_PASS C08_BROWSER_LOGOUT_CLEAR"}))throw new InvalidOperationException("BROWSER_ASSERTIONS");
        } finally {
            if(!child.HasExited){child.Kill(entireProcessTree:true);await child.WaitForExitAsync();}
        }
    }
}
