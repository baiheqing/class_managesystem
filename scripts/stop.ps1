#Requires -Version 5.1
<#
.SYNOPSIS
    班级事务管理系统 - 本地一键停止（释放 8000 / 5173 端口）

.DESCRIPTION
    按端口定位本地服务进程并结束整棵进程树（uvicorn 的 python 进程、vite 的 node 进程，
    以及 npm.cmd 包装进程），随后确认端口确实释放。
    幂等：服务未运行时给出提示并以 0 退出，可直接重复执行。

.PARAMETER Force
    结束非 python/node 等常规解释器进程时也强制执行（默认跳过并告警，避免误杀其他程序）。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\stop.ps1

.EXAMPLE
    .\stop.bat
#>
[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$Targets = @(
    @{ Port = 8000; Label = "后端 uvicorn" },
    @{ Port = 5173; Label = "前端 vite" }
)
# 只允许结束这些解释器/包装器，防止端口被别的程序占用时误杀
$AllowedNames = @("python", "pythonw", "python3", "node", "npm", "cmd")

function OkLine  { param([string]$Text) Write-Host "    [ok]   $Text" -ForegroundColor Green }
function InfoLine{ param([string]$Text) Write-Host "    [..]   $Text" -ForegroundColor Gray }
function WarnLine{ param([string]$Text) Write-Host "    [warn] $Text" -ForegroundColor Yellow }
function FailLine{ param([string]$Text) Write-Host "    [fail] $Text" -ForegroundColor Red }

# Listen 与 Bound 都算占用；Bound 是僵死进程占着套接字却不监听，同样需要清理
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

function Wait-PortFree {
    param([int]$Port, [int]$Seconds = 8)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if ((Get-PortOwner -Port $Port).Count -eq 0) { return $true }
        Start-Sleep -Milliseconds 300
    }
    return ((Get-PortOwner -Port $Port).Count -eq 0)
}

Write-Host ""
Write-Host "  班级事务管理系统 · 停止本地服务" -ForegroundColor White

$allFree = $true
$killed = 0

foreach ($target in $Targets) {
    $port = [int]$target.Port
    $label = [string]$target.Label

    $owners = Get-PortOwner -Port $port
    if ($owners.Count -eq 0) {
        InfoLine "$label 未在运行（端口 $port 空闲）"
        continue
    }

    foreach ($procId in $owners) {
        $name = Get-ProcName -ProcId $procId
        if ($AllowedNames -notcontains $name.ToLower() -and -not $Force) {
            WarnLine "端口 $port 被 $name (PID $procId) 占用，不是前后端服务，已跳过；确认可结束请加 -Force"
            $allFree = $false
            continue
        }
        # /T 连带子进程一起结束，避免 npm 包装进程留下孤儿 node
        & taskkill.exe /PID $procId /T /F 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            OkLine "已停止 $label -> $name (PID $procId)"
            $killed++
        } else {
            FailLine "停止 $name (PID $procId) 失败，可能需要管理员权限"
            $allFree = $false
        }
    }

    if (Wait-PortFree -Port $port) {
        OkLine "端口 $port 已释放"
    } else {
        $left = (Get-PortOwner -Port $port) -join ", "
        FailLine "端口 $port 仍被占用: $left"
        $allFree = $false
    }
}

Write-Host ""
if ($allFree) {
    Write-Host "  本地服务已全部停止（本次结束 $killed 个进程）" -ForegroundColor Green
    Write-Host ""
    exit 0
}

Write-Host "  停止未完全成功，请查看上方提示" -ForegroundColor Red
Write-Host ""
exit 1
