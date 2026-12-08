# 兼容旧入口：本地停止服务已统一到仓库根目录 scripts\stop.ps1
# 新用法：.\stop.bat   或   powershell -ExecutionPolicy Bypass -File scripts\stop.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$target = Join-Path $root "scripts\stop.ps1"
if (-not (Test-Path $target)) {
    Write-Host "[fail] 未找到 $target" -ForegroundColor Red
    exit 1
}
& $target @args
exit $LASTEXITCODE
