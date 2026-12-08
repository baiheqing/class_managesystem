@echo off
rem One-click start: backend uvicorn :8000 + frontend vite :5173
rem Usage: double-click, or:  start.bat [-Force] [-NoBrowser]
rem Scripted use: set NO_PAUSE=1 to skip the final "Press any key"
chcp 65001 >nul 2>&1
setlocal

set "PS1=%~dp0scripts\start.ps1"
if not exist "%PS1%" (
    echo [fail] scripts\start.ps1 not found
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
