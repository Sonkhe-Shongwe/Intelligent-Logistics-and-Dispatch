using System.Net;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using Microsoft.AspNetCore.Http;

internal sealed class OperationalBasemap : IDisposable
{
    const string Host="https://tiles.openfreemap.org";
    const string Attribution="OpenFreeMap © OpenMapTiles Data from OpenStreetMap";
    internal static readonly Dictionary<string,(string hash,string mime)> Assets=new(StringComparer.Ordinal){
        ["LICENSE.txt"]=("ee5fc05a0677eaf69601d2c7db0d9ecd6cc27c3abc1d0733bc9ed34707cf8ef2","text/plain"),
        ["maplibre-gl-shared.mjs"]=("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","application/javascript"),
        ["maplibre-gl-worker.mjs"]=("03106a5a6e0cff7d459d36f6ca0c3fdea15cfcacec85b5ad19370a49512de598","application/javascript"),
        ["maplibre-gl.css"]=("a90798a1953017790e590f7e1bd35ff103a8a4263972cb47290b78adf86f8c20","text/css"),
        ["maplibre-gl.mjs"]=("3e7652abcc851c11130c2cf8420466a6406fa21005b7dead60c3cbd822daf5f9","application/javascript")
    };
    internal static bool Available(string web)
    {
        try{
            var dir=Path.Combine(web,"map-vendor");
            if(!File.Exists(Path.Combine(dir,"ready.txt"))||(File.GetAttributes(dir)&FileAttributes.ReparsePoint)!=0)return false;
            return Assets.All(a=>{
                var p=Path.Combine(dir,a.Key);
                if(!File.Exists(p)||(File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)return false;
                using var stream=File.OpenRead(p);
                return Convert.ToHexString(SHA256.HashData(stream)).Equals(a.Value.hash,StringComparison.OrdinalIgnoreCase);
            });
        }catch(IOException){return false;}catch(UnauthorizedAccessException){return false;}
    }
    readonly HttpClient client=new(new HttpClientHandler{AllowAutoRedirect=false,UseCookies=false,AutomaticDecompression=DecompressionMethods.GZip|DecompressionMethods.Deflate}){Timeout=TimeSpan.FromSeconds(15)};
    readonly SemaphoreSlim slots=new(4);
    readonly object sync=new();
    readonly bool enabled;
    DateTimeOffset window=DateTimeOffset.UtcNow;
    int requests;long bytes;
    string? version;
    internal OperationalBasemap(bool enabled){this.enabled=enabled;client.DefaultRequestHeaders.UserAgent.ParseAdd("LaPioche-Logistique/1.0");}
    static readonly Regex Template=new(@"\Ahttps://tiles\.openfreemap\.org/planet/(\d{8}_\d{6}_pt)/\{z\}/\{x\}/\{y\}\.pbf\z",RegexOptions.CultureInvariant);
    static readonly Regex Tile=new(@"\Aplanet/(\d{8}_\d{6}_pt)/(\d{1,2})/(\d{1,5})/(\d{1,5})\.pbf\z",RegexOptions.CultureInvariant);
    static readonly Regex Font=new(@"\Afonts/Noto Sans Regular/(\d{1,5})-(\d{1,5})\.pbf\z",RegexOptions.CultureInvariant);
    internal async Task<IResult> Read(string? path,HttpContext ctx)
    {
        if(!enabled)return Results.StatusCode(503);
        if(path is null||ctx.Request.QueryString.HasValue||ctx.Request.Headers["Sec-Fetch-Site"]!="same-origin")return Results.StatusCode(400);
        string remote;
        var metadata=path=="planet";
        var tile=Tile.Match(path);var font=Font.Match(path);
        if(metadata)remote="/planet";
        else if(tile.Success){
            var z=int.Parse(tile.Groups[2].Value);var x=int.Parse(tile.Groups[3].Value);var y=int.Parse(tile.Groups[4].Value);
            lock(sync){if(version!=tile.Groups[1].Value)return Results.StatusCode(400);}
            if(z>14||x>=(1<<z)||y>=(1<<z))return Results.StatusCode(400);
            remote="/"+path;
        }else if(font.Success){
            var first=int.Parse(font.Groups[1].Value);var last=int.Parse(font.Groups[2].Value);
            if(first%256!=0||last!=first+255||last>65535)return Results.StatusCode(400);
            remote="/fonts/Noto%20Sans%20Regular/"+first+"-"+last+".pbf";
        }else return Results.StatusCode(400);
        using var deadline=CancellationTokenSource.CreateLinkedTokenSource(ctx.RequestAborted);
        deadline.CancelAfter(TimeSpan.FromSeconds(20));
        bool entered=false;
        try{
            await slots.WaitAsync(deadline.Token);entered=true;
            lock(sync){
                if(DateTimeOffset.UtcNow-window>=TimeSpan.FromMinutes(10)){window=DateTimeOffset.UtcNow;requests=0;bytes=0;}
                if(requests>=256||bytes>=64L*1024*1024)return Results.StatusCode(429);
                requests++;
            }
            using var response=await client.GetAsync(Host+remote,HttpCompletionOption.ResponseHeadersRead,deadline.Token);
            if(response.StatusCode!=HttpStatusCode.OK)return Results.StatusCode(503);
            var mime=response.Content.Headers.ContentType?.MediaType;
            if(metadata?mime!="application/json":mime is not ("application/x-protobuf" or "application/vnd.mapbox-vector-tile" or "application/octet-stream"))return Results.StatusCode(503);
            const int cap=4*1024*1024;
            if(response.Content.Headers.ContentLength>cap)return Results.StatusCode(503);
            using var body=new MemoryStream();
            await using var input=await response.Content.ReadAsStreamAsync(deadline.Token);
            var buffer=new byte[16384];
            int n;
            while((n=await input.ReadAsync(buffer,deadline.Token))>0){
                if(body.Length+n>cap)return Results.StatusCode(503);
                lock(sync){bytes+=n;if(bytes>64L*1024*1024)return Results.StatusCode(429);}
                body.Write(buffer,0,n);
            }
            if(!metadata)return Results.Bytes(body.ToArray(),"application/x-protobuf");
            using var json=JsonDocument.Parse(body.ToArray());
            var d=json.RootElement;
            var tiles=d.GetProperty("tiles");
            if(d.GetProperty("tilejson").GetString()!="3.0.0"||tiles.GetArrayLength()!=1)return Results.StatusCode(503);
            var match=Template.Match(tiles[0].GetString()??"");
            var min=d.GetProperty("minzoom").GetInt32();var max=d.GetProperty("maxzoom").GetInt32();
            if(!match.Success||min<0||max<min||max>14)return Results.StatusCode(503);
            var attr=d.GetProperty("attribution").GetString()??"";
            if(!attr.Contains("OpenFreeMap",StringComparison.Ordinal)||!attr.Contains("OpenMapTiles",StringComparison.Ordinal)||!attr.Contains("OpenStreetMap",StringComparison.Ordinal))return Results.StatusCode(503);
            lock(sync)version=match.Groups[1].Value;
            // Never pass untrusted provider HTML or URLs into the browser.
            return Results.Json(new{tilejson="3.0.0",tiles=new[]{"/map-provider/planet/"+match.Groups[1].Value+"/{z}/{x}/{y}.pbf"},minzoom=min,maxzoom=max,attribution=Attribution});
        }catch(Exception e) when(e is HttpRequestException or IOException or OperationCanceledException or JsonException or InvalidOperationException or KeyNotFoundException or FormatException){return Results.StatusCode(503);}
        finally{if(entered)slots.Release();}
    }
    public void Dispose(){client.Dispose();}
}
