@echo off
setlocal
set "ROOT=%~dp0"
set "DEV=%ROOT%.runtime\development"
set "PROJECT=%ROOT%src\LaPioche.Recovery"
set "DOTNET=%ProgramFiles%\dotnet\dotnet.exe"
set "OLD_FEED=%LOCALAPPDATA%\LaPioche_D237_LocalCompile_01\feed"
set "DOTNET_CLI_TELEMETRY_OPTOUT=1"
set "DOTNET_GENERATE_ASPNET_CERTIFICATE=false"
set "DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true"
set "NUGET_PACKAGES=%DEV%\packages"
if not exist "%DOTNET%" (
    echo Installed .NET SDK not found. No installation attempted.
    exit /b 1
)
if not exist "%DEV%\feed\" mkdir "%DEV%\feed" || exit /b 1
rem Copy missing reviewed archives once; never alter the historical stage.
if exist "%OLD_FEED%\*.nupkg" (
    for %%F in ("%OLD_FEED%\*.nupkg") do (
        if not exist "%DEV%\feed\%%~nxF" copy /Y "%%~fF" "%DEV%\feed\%%~nxF" >nul || exit /b 1
    )
)
if not exist "%DEV%\feed\*.nupkg" (
    echo Reviewed package archives unavailable. No new acquisition attempted.
    exit /b 1
)
copy /Y "%PROJECT%\ci.NuGet.Config" "%DEV%\NuGet.Config" >nul || exit /b 1
pushd "%PROJECT%" || exit /b 1
echo Restoring locked packages and auditing dependencies...
"%DOTNET%" restore RecoveryProof.sln --configfile "%DEV%\NuGet.Config" --packages "%NUGET_PACKAGES%" --locked-mode --force --no-http-cache --disable-build-servers -p:ImportDirectoryBuildProps=false -p:ImportDirectoryBuildTargets=false -p:RestoreIgnoreFailedSources=false
if errorlevel 1 goto failed
echo Publishing application...
"%DOTNET%" publish RecoveryProof.csproj --no-restore --disable-build-servers -c Release -r win-x64 --self-contained false --output "%DEV%\publish" -p:ImportDirectoryBuildProps=false -p:ImportDirectoryBuildTargets=false
if errorlevel 1 goto failed
if not exist "%DEV%\publish\RecoveryProof.exe" goto failed
rem Approved optional map assets: failure leaves core application usable.
python -B "%ROOT%scripts\stage-map.py" "%DEV%\publish\web\map-vendor"
if errorlevel 1 (
    if exist "%DEV%\publish\web\map-vendor\ready.txt" del "%DEV%\publish\web\map-vendor\ready.txt"
    echo Map dependency unavailable. Local operations and coordinate grid remain available.
)
popd
echo BUILD SUCCEEDED
echo Open normally from File Explorer:
echo "%DEV%\publish\RecoveryProof.exe"
exit /b 0
:failed
popd
echo BUILD FAILED. Do not launch an earlier or partially published executable.
exit /b 1
