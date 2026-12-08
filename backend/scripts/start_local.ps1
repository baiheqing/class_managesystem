# 兼容旧入口：本地一键启动已统一到仓库根目录 scripts\start.ps1
# 新用法：.\start.bat   或   powershell -ExecutionPolicy Bypass -File scripts\start.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$target = Join-Path $root "scripts\start.ps1"
if (-not (Test-Path $target)) {
    Write-Host "[fail] 未找到 $target" -ForegroundColor Red
    exit 1
}
& $target @args
exit $LASTEXITCODE
