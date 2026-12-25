<#
.SYNOPSIS
  Stop only the TabulaRasa web UI (python scripts\web_ui.py). local endpoint / llama-server
  is left alone - stop it with your own local endpoint script.
.EXAMPLE
  .\scripts\stop.ps1
  .\scripts\stop.ps1 -Port 9000
#>
param([int]$Port = 8000)

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root
function Log($msg) { Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $msg" }

$stopped = $false
foreach ($proc in Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction SilentlyContinue) {
    if ($proc.CommandLine -match "web_ui\.py") {
        Log "Stopping UI pid $($proc.ProcessId): $($proc.CommandLine)"
        Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
        $stopped = $true
    }
}
# Fallback: whatever is listening on the UI port.
foreach ($conn in Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    if ($conn.OwningProcess) {
        $p = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
        if ($p -and $p.ProcessName -like "python*") {
            Log "Stopping UI pid $($p.Id) listening on $Port"
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
            $stopped = $true
        }
    }
}
if ($stopped) { Log "UI stopped. local endpoint untouched." } else { Log "No UI running on port $Port." }
