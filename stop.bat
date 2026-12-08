@echo off
rem One-click stop: release ports 8000 and 5173
rem Usage: double-click, or:  stop.bat [-Force]
rem Scripted use: set NO_PAUSE=1 to skip the final "Press any key"
chcp 65001 >nul 2>&1
setlocal

set "PS1=%~dp0scripts\stop.ps1"
if not exist "%PS1%" (
    echo [fail] scripts\stop.ps1 not found
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
set "CODE=%ERRORLEVEL%"

if not defined NO_PAUSE (
    echo.
    pause
)
exit /b %CODE%
