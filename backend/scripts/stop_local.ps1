# 停止本地开发服务：杀掉占用 :8000 / :5173 的进程
# 用法：powershell -ExecutionPolicy Bypass -File backend\scripts\stop_local.ps1

$ErrorActionPreference = "SilentlyContinue"

foreach ($port in 8000, 5173) {
  $conns = Get-NetTCPConnection -LocalPort $port -State Listen
  $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique
  foreach ($procId in $pids) {
    $name = (Get-Process -Id $procId).ProcessName
    Stop-Process -Id $procId -Force
    Write-Host "[ok] 已停止 $name (pid $procId, port $port)"
  }
}

Write-Host "本地服务已全部停止"
