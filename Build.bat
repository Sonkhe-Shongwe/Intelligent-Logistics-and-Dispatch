@echo off
setlocal
set "ROOT=%~dp0"
set "DEV=%ROOT%.runtime\development"
set "PROJECT=%ROOT%src\LaPioche.Recovery"
set "CANDIDATE=%DEV%\publish-next"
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
if exist "%CANDIDATE%" (
    echo An earlier candidate remains. Inspect and move only the generated publish-next folder before another build.
    echo Existing publish and private application data have not been replaced.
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
echo Publishing new candidate application...
"%DOTNET%" publish RecoveryProof.csproj --no-restore --disable-build-servers -c Release -r win-x64 --self-contained false --output "%CANDIDATE%" -p:ImportDirectoryBuildProps=false -p:ImportDirectoryBuildTargets=false
if errorlevel 1 goto failed
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -File "%ROOT%scripts\validate-development-publish.ps1" -Candidate "%CANDIDATE%"
if errorlevel 1 goto failed
rem Approved optional map assets: failure leaves core application usable.
python -B "%ROOT%scripts\stage-map.py" "%CANDIDATE%\web\map-vendor"
if errorlevel 1 (
    if exist "%CANDIDATE%\web\map-vendor\ready.txt" del "%CANDIDATE%\web\map-vendor\ready.txt"
    if exist "%CANDIDATE%\web\map-vendor\ready.txt" goto failed
    echo Map dependency unavailable. Local operations and coordinate grid remain available.
)
rem Promote only the verified new candidate. Retain the previous generated build.
set "ARCHIVE=publish-retained-%RANDOM%-%RANDOM%"
if exist "%DEV%\%ARCHIVE%" goto failed
if exist "%DEV%\publish" (
    if not exist "%DEV%\publish\" goto failed
    ren "%DEV%\publish" "%ARCHIVE%" || goto failed
)
ren "%CANDIDATE%" "publish"
if errorlevel 1 (
    if exist "%DEV%\%ARCHIVE%\" ren "%DEV%\%ARCHIVE%" "publish"
    goto failed
)
popd
echo BUILD SUCCEEDED
if exist "%DEV%\%ARCHIVE%\" echo Prior generated build retained: "%DEV%\%ARCHIVE%"
echo Open normally from File Explorer:
echo "%DEV%\publish\RecoveryProof.exe"
exit /b 0
:failed
popd
echo BUILD FAILED. Do not launch an earlier or partially published executable.
echo Inspect any retained candidate or archive. Private application data was not targeted.
exit /b 1
