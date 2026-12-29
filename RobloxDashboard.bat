@echo off
setlocal

set "DASHBOARD_SCRIPT=%~dp0server.py"
set "DASHBOARD_URL=http://127.0.0.1:8765/"

if /i "%~1"=="stop" goto stop
if not "%~1"=="" if /i not "%~1"=="start" goto usage

if not exist "%DASHBOARD_SCRIPT%" (
    echo ERROR: Cannot find "%DASHBOARD_SCRIPT%".
    pause
    exit /b 1
)

title Roblox Player Dashboard - %DASHBOARD_URL%
cls
echo Roblox Player Dashboard
echo URL: %DASHBOARD_URL%
echo Debug output is shown below. Close this window to stop the dashboard.
echo.

where py >nul 2>&1
if not errorlevel 1 (
    py -u "%DASHBOARD_SCRIPT%"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python 3 was not found. Install Python and try again.
        pause
        exit /b 1
    )
    python -u "%DASHBOARD_SCRIPT%"
)

set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo.
    echo Dashboard exited with code %EXIT_CODE%.
)
exit /b %EXIT_CODE%

:stop
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$target = [IO.Path]::GetFullPath($env:DASHBOARD_SCRIPT); $listeners = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue; $stopped = $false; foreach ($listener in $listeners) { $process = Get-CimInstance Win32_Process -Filter ('ProcessId = ' + $listener.OwningProcess) -ErrorAction SilentlyContinue; if ($process -and $process.CommandLine -and $process.CommandLine.IndexOf($target, [StringComparison]::OrdinalIgnoreCase) -ge 0) { Stop-Process -Id $process.ProcessId -Force -ErrorAction Stop; Write-Host ('Stopped dashboard (PID ' + $process.ProcessId + ').'); $stopped = $true } }; if (-not $stopped) { Write-Host 'Dashboard is not running from this folder.' }"
exit /b %ERRORLEVEL%

:usage
echo Usage: %~nx0 [start^|stop]
exit /b 2
