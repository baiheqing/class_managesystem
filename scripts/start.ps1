#Requires -Version 5.1
<#
.SYNOPSIS
    班级事务管理系统 - 本地一键启动（后端 8000 + 前端 5173）

.DESCRIPTION
    启动前先做环境自检，缺什么补什么，最后拉起两个服务：
      1. 缺 backend\.venv        -> 用系统 python 创建虚拟环境并安装 requirements.txt
      2. 缺 classms.db           -> 执行 python -m app.seed 灌入演示数据
      3. 缺 frontend\node_modules -> 执行 npm install
    服务以隐藏窗口后台运行，输出写入 logs\ 目录；两端口都就绪后自动打开浏览器。
    脚本可重复执行：已在运行的服务会被识别并跳过。

.PARAMETER Force
    端口被其他进程占用且健康检查不通时，强制结束占用进程后重启（默认是跳过并告警）。

.PARAMETER NoBrowser
    启动完成后不自动打开浏览器。

.PARAMETER TimeoutSec
    单个服务等待就绪的秒数，默认 60。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start.ps1

.EXAMPLE
    .\start.bat

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start.ps1 -Force -NoBrowser
#>
[CmdletBinding()]
param(
    [switch]$Force,
    [switch]$NoBrowser,
    [int]$TimeoutSec = 60
)

$ErrorActionPreference = "Stop"

$RepoRoot     = Split-Path -Parent $PSScriptRoot
$BackendDir   = Join-Path $RepoRoot "backend"
$FrontendDir  = Join-Path $RepoRoot "frontend"
$LogDir       = Join-Path $RepoRoot "logs"
$PythonExe    = Join-Path $BackendDir ".venv\Scripts\python.exe"
$Requirements = Join-Path $BackendDir "requirements.txt"
$DbFile       = Join-Path $BackendDir "classms.db"
$BackendPort  = 8000
$FrontendPort = 5173
$HealthUrl    = "http://127.0.0.1:$BackendPort/api/health"
$FrontUrl     = "http://127.0.0.1:$FrontendPort/"

if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }

# ---------- 输出 ----------
function Step    { param([string]$Text) Write-Host ""; Write-Host "==> $Text" -ForegroundColor Cyan }
function OkLine  { param([string]$Text) Write-Host "    [ok]   $Text" -ForegroundColor Green }
function InfoLine{ param([string]$Text) Write-Host "    [..]   $Text" -ForegroundColor Gray }
function WarnLine{ param([string]$Text) Write-Host "    [warn] $Text" -ForegroundColor Yellow }
function FailLine{ param([string]$Text) Write-Host "    [fail] $Text" -ForegroundColor Red }

# ---------- 端口与进程 ----------
# Listen 与 Bound 都算占用：Bound 是僵死进程占着套接字却不监听，
# 漏判会让新进程绑定失败（WinError 10048）。TIME_WAIT 只是残留连接，不算占用。
function Get-PortOwner {
    param([int]$Port)
    $conns = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue |
        Where-Object { $_.State -in @("Listen", "Bound") }
    if (-not $conns) { return @() }
    return @($conns | Select-Object -ExpandProperty OwningProcess -Unique)
}

function Get-ProcName {
    param([int]$ProcId)
    $p = Get-Process -Id $ProcId -ErrorAction SilentlyContinue
    if ($p) { return $p.ProcessName }
    return "unknown"
}

function Stop-ProcTree {
    param([int]$ProcId)
    # /T 连同子进程一起结束，避免 npm 包装进程留下孤儿 node
    & taskkill.exe /PID $ProcId /T /F 2>&1 | Out-Null
}

# ---------- HTTP 探测 ----------
# 用 HttpWebRequest 并显式把 Proxy 置空：本机若配置了系统代理，
# 127.0.0.1 的请求会被转发出去（表现为 502），导致就绪判断永远失败。
function Get-HttpStatus {
    param([string]$Url)
    try {
        $request = [System.Net.HttpWebRequest]::Create($Url)
        $request.Proxy = $null
        $request.Timeout = 2000
        $request.ReadWriteTimeout = 2000
        $request.Method = "GET"
        $response = $request.GetResponse()
        $status = [int]$response.StatusCode
        $response.Close()
        return $status
    } catch {
        $ex = $_.Exception
        if ($ex.InnerException) { $ex = $ex.InnerException }
        if ($ex.Response) {
            $code = [int]$ex.Response.StatusCode
            $ex.Response.Close()
            return $code
        }
        return 0
    }
}

function Wait-HttpUp {
    param([string]$Url, [int]$Seconds)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        $code = Get-HttpStatus -Url $Url
        # 2xx~4xx 都说明服务已经能响应；404 也算起来了，只是路径不对
        if ($code -ge 200 -and $code -lt 500) { return $true }
        Start-Sleep -Milliseconds 600
    }
    return $false
}

function Get-NpmCmd {
    $cmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = "C:\Program Files\nodejs\npm.cmd"
    if (Test-Path $fallback) { return $fallback }
    throw "未找到 npm，请先安装 Node.js 18+ 并加入 PATH"
}

# ---------- 环境自检 ----------
function Initialize-Environment {
    Step "环境自检"

    if (-not (Test-Path $PythonExe)) {
        $sysPython = Get-Command python -ErrorAction SilentlyContinue
        if (-not $sysPython) { throw "未找到 python，请先安装 Python 3.10+ 并加入 PATH" }
        InfoLine "未发现 backend\.venv，正在创建虚拟环境…"
        & $sysPython.Source -m venv (Join-Path $BackendDir ".venv")
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path $PythonExe)) { throw "创建虚拟环境失败" }
    }
    OkLine "Python 虚拟环境就绪（$(& $PythonExe -V 2>&1)）"

    & $PythonExe -c "import fastapi, uvicorn, sqlalchemy, jwt" 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        InfoLine "后端依赖缺失，执行 pip install -r requirements.txt …"
        & $PythonExe -m pip install --disable-pip-version-check -q -r $Requirements
        if ($LASTEXITCODE -ne 0) { throw "后端依赖安装失败，请手动执行: $PythonExe -m pip install -r `"$Requirements`"" }
    }
    OkLine "后端依赖就绪"

    $viteBin = Join-Path $FrontendDir "node_modules\vite\bin\vite.js"
    if (-not (Test-Path $viteBin)) {
        $npmCmd = Get-NpmCmd
        InfoLine "未发现 frontend\node_modules，执行 npm install …"
        Push-Location $FrontendDir
        try { & $npmCmd install --no-audit --no-fund } finally { Pop-Location }
        if ($LASTEXITCODE -ne 0) { throw "前端依赖安装失败" }
    }
    OkLine "前端依赖就绪"

    if (-not (Test-Path $DbFile)) {
        InfoLine "未发现 classms.db，执行种子脚本 app.seed …"
        Push-Location $BackendDir
        try { & $PythonExe -m app.seed } finally { Pop-Location }
        if ($LASTEXITCODE -ne 0) { throw "数据库初始化失败" }
    }
    OkLine "数据库就绪 ($DbFile)"
}

# ---------- 服务启动 ----------
function Start-Backend {
    if ((Get-HttpStatus -Url $HealthUrl) -ge 200) {
        OkLine "后端已在运行，跳过启动  http://127.0.0.1:$BackendPort"
        return $true
    }

    $owners = Get-PortOwner -Port $BackendPort
    if ($owners.Count -gt 0) {
        $desc = ($owners | ForEach-Object { "$(Get-ProcName -ProcId $_)(PID $_)" }) -join ", "
        if (-not $Force) {
            WarnLine "端口 $BackendPort 被 $desc 占用，但健康检查不通；加 -Force 可强制结束"
            return $false
        }
        InfoLine "结束占用 $BackendPort 的进程: $desc"
        foreach ($procId in $owners) { Stop-ProcTree -ProcId $procId }
        Start-Sleep -Milliseconds 800
    }

    Step "启动后端 uvicorn :$BackendPort"
    Start-Process -FilePath $PythonExe `
        -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort" `
        -WorkingDirectory $BackendDir -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir "backend.out.log") `
        -RedirectStandardError (Join-Path $LogDir "backend.err.log") | Out-Null

    if (Wait-HttpUp -Url $HealthUrl -Seconds $TimeoutSec) {
        OkLine "健康检查通过  $HealthUrl"
        return $true
    }
    FailLine "后端 ${TimeoutSec}s 内未就绪，日志: $(Join-Path $LogDir 'backend.err.log')"
    return $false
}

function Start-Frontend {
    if ((Get-HttpStatus -Url $FrontUrl) -ge 200) {
        OkLine "前端已在运行，跳过启动  http://127.0.0.1:$FrontendPort"
        return $true
    }

    $owners = Get-PortOwner -Port $FrontendPort
    if ($owners.Count -gt 0) {
        $desc = ($owners | ForEach-Object { "$(Get-ProcName -ProcId $_)(PID $_)" }) -join ", "
        if (-not $Force) {
            WarnLine "端口 $FrontendPort 被 $desc 占用，但页面无响应；加 -Force 可强制结束"
            return $false
        }
        InfoLine "结束占用 $FrontendPort 的进程: $desc"
        foreach ($procId in $owners) { Stop-ProcTree -ProcId $procId }
        Start-Sleep -Milliseconds 800
    }

    Step "启动前端 vite :$FrontendPort"
    $npmCmd = Get-NpmCmd
    Start-Process -FilePath $npmCmd `
        -ArgumentList "run", "dev" `
        -WorkingDirectory $FrontendDir -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir "frontend.out.log") `
        -RedirectStandardError (Join-Path $LogDir "frontend.err.log") | Out-Null

    if (Wait-HttpUp -Url $FrontUrl -Seconds $TimeoutSec) {
        OkLine "页面可访问  $FrontUrl"
        return $true
    }
    FailLine "前端 ${TimeoutSec}s 内未就绪，日志: $(Join-Path $LogDir 'frontend.err.log')"
    return $false
}

# ---------- 主流程 ----------
Write-Host ""
Write-Host "  班级事务管理系统 · 本地一键启动" -ForegroundColor White
Write-Host "  仓库: $RepoRoot" -ForegroundColor DarkGray

$code = 0
try {
    Initialize-Environment
    $backendOk  = Start-Backend
    $frontendOk = Start-Frontend
} catch {
    FailLine $_.Exception.Message
    $backendOk = $false
    $frontendOk = $false
}

Write-Host ""
Write-Host "  ------------------------------ 运行状态 ------------------------------" -ForegroundColor DarkGray
if ($backendOk)  { Write-Host "  后端  http://127.0.0.1:$BackendPort        [运行中] 文档: /docs" -ForegroundColor Green }
else             { Write-Host "  后端  http://127.0.0.1:$BackendPort        [未就绪]" -ForegroundColor Red }
if ($frontendOk) { Write-Host "  前端  http://127.0.0.1:$FrontendPort        [运行中]" -ForegroundColor Green }
else             { Write-Host "  前端  http://127.0.0.1:$FrontendPort        [未就绪]" -ForegroundColor Red }
Write-Host "  日志  $LogDir" -ForegroundColor DarkGray
Write-Host "  账号  root / Root@123456   (管理员，另有 teacher/student 等演示账号)" -ForegroundColor DarkGray
Write-Host "  停止  .\stop.bat   或   powershell -ExecutionPolicy Bypass -File scripts\stop.ps1" -ForegroundColor DarkGray
Write-Host "  ---------------------------------------------------------------------" -ForegroundColor DarkGray

if ($backendOk -and $frontendOk) {
    if (-not $NoBrowser) {
        InfoLine "正在打开浏览器…"
        Start-Process $FrontUrl | Out-Null
    }
    Write-Host ""
    exit 0
}

$code = 1
Write-Host ""
exit $code
