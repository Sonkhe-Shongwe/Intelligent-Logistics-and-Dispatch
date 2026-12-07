@echo off
setlocal
rem Read-only core package check shared by local Build.bat and Integration CI.
if "%~1"=="" exit /b 2
set "CANDIDATE=%~f1"
set "SOURCE=%~dp0..\src\LaPioche.Recovery"
for %%F in (RecoveryProof.exe RecoveryProof.dll RecoveryProof.deps.json RecoveryProof.runtimeconfig.json e_sqlite3.dll) do (
    if not exist "%CANDIDATE%\%%F" (
        echo PUBLISH_HELD missing %%F
        exit /b 1
    )
    if exist "%CANDIDATE%\%%F\" exit /b 1
    for %%S in ("%CANDIDATE%\%%F") do if %%~zS LEQ 0 exit /b 1
)
for %%F in (fixture.json web\index.html web\ui.css web\ui.js web\operational-map.mjs) do (
    if not exist "%CANDIDATE%\%%F" (
        echo PUBLISH_HELD missing %%F
        exit /b 1
    )
    fc /b "%SOURCE%\%%F" "%CANDIDATE%\%%F" >nul
    if errorlevel 1 (
        echo PUBLISH_HELD content mismatch %%F
        exit /b 1
    )
)
echo PUBLISH_LAYOUT_PASS core=5 content=5
exit /b 0
