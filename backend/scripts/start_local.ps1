# 本地一键启动：FastAPI 后端 (uvicorn :8000) + Vue 前端 (vite :5173)
# 用法：powershell -ExecutionPolicy Bypass -File backend\scripts\start_local.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"

# Bound 状态也算占用：僵死的 uvicorn 会持有套接字但不监听，导致新进程绑定失败
function Test-Port([int]$port) {
  $conn = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
  return [bool]$conn
}

if (Test-Port 8000) {
  Write-Host "[skip] 后端已在运行 :8000"
} else {
  Start-Process -FilePath "$backend\.venv\Scripts\python.exe" `
    -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000" `
    -WorkingDirectory $backend -WindowStyle Hidden `
    -RedirectStandardOutput "$backend\uvicorn.out.log" `
    -RedirectStandardError "$backend\uvicorn.err.log"
  Start-Sleep -Seconds 3
  Write-Host "[ok] 后端已启动 http://127.0.0.1:8000"
}

if (Test-Port 5173) {
  Write-Host "[skip] 前端已在运行 :5173"
} else {
  $npm = "C:\Program Files\nodejs\npm.cmd"
  Start-Process -FilePath $npm -ArgumentList "run","dev" `
    -WorkingDirectory $frontend -WindowStyle Hidden `
    -RedirectStandardOutput "$frontend\vite.out.log" `
    -RedirectStandardError "$frontend\vite.err.log"
  Start-Sleep -Seconds 3
  Write-Host "[ok] 前端已启动 http://127.0.0.1:5173"
}

Write-Host ""
Write-Host "前端入口     : http://127.0.0.1:5173"
Write-Host "接口文档     : http://127.0.0.1:8000/docs"
Write-Host "停止服务     : powershell -File backend\scripts\stop_local.ps1"
