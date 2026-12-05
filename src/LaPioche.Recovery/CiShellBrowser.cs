using System.Diagnostics;
using System.Text.Json;

internal static class CiShellBrowser
{
    internal static async Task Run(string source,string scratch,string password,string spki)
    {
        var node=Environment.GetEnvironmentVariable("LAP_D203_NODE")??throw new InvalidOperationException("NODE_MISSING");
        var chrome=Environment.GetEnvironmentVariable("LAP_D203_CHROME")??throw new InvalidOperationException("CHROME_MISSING");
        var start=new ProcessStartInfo(node){UseShellExecute=false,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,CreateNoWindow=true};
        start.ArgumentList.Add(Path.Combine(source,"ci-shell-browser.mjs"));
        start.ArgumentList.Add(chrome);
        start.ArgumentList.Add(Path.Combine(scratch,"chrome-profile"));
        using var child=Process.Start(start)??throw new InvalidOperationException("BROWSER_CONTROLLER_START");
        var stdout=child.StandardOutput.ReadToEndAsync();
        var stderr=child.StandardError.ReadToEndAsync();
        try {
            await child.StandardInput.WriteLineAsync(JsonSerializer.Serialize(new{password,spki}));
            child.StandardInput.Close();
            using var deadline=new CancellationTokenSource(TimeSpan.FromSeconds(120));
            await child.WaitForExitAsync(deadline.Token);
            var lines=(await stdout).Split('\n',StringSplitOptions.TrimEntries|StringSplitOptions.RemoveEmptyEntries);
            foreach(var line in lines.Where(x=>x.StartsWith("D203_SHELL_PASS B",StringComparison.Ordinal)||x.StartsWith("D203_SHELL_HELD ",StringComparison.Ordinal)))Console.WriteLine(line);
            _=await stderr; // never publish browser command lines, passwords, tokens or arbitrary console text.
            if(child.ExitCode!=0||lines.Count(x=>x.StartsWith("D203_SHELL_PASS B",StringComparison.Ordinal))!=7)throw new InvalidOperationException("BROWSER_ASSERTIONS");
        } finally {
            if(!child.HasExited){child.Kill(entireProcessTree:true);await child.WaitForExitAsync();}
        }
    }
}
