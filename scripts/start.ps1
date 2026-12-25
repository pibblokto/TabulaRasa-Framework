<#
.SYNOPSIS
  Start TabulaRasa: venv -> web UI only. No local model server is started.
  Connect attacker / judge / victim endpoints later in the UI, or in
  config/default.yaml (OpenRouter, GLM, local llama.cpp, Claude Code, ...).

.EXAMPLE
  .\scripts\start.ps1
  .\scripts\start.ps1 -Port 9000

  Then open http://127.0.0.1:8000  (or -Port). Ctrl+C stops the UI.
#>
param([int]$Port = 8000)

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

function Log($msg) { Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $msg" }

Log "TabulaRasa starting in $Root"

# Python venv -------------------------------------------------------------
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Log "No .venv found - creating it..."
    python -m venv .venv
    Log "Installing package (editable, dev extras)..."
    & $Python -m pip install -e ".[dev]" -q
}
Log "Python: $((& $Python --version) 2>&1)"

# Web UI (foreground - Ctrl+C stops it) ----------------------------------
Write-Host ""
Write-Host "============================================================"
Write-Host "  GO TO:  http://127.0.0.1:$Port"
Write-Host "  Connect endpoints in the UI (or config/default.yaml)."
Write-Host "  Stop:   Ctrl+C, or .\scripts\stop.ps1"
Write-Host "============================================================"
Write-Host ""
& $Python (Join-Path $Root "scripts\web_ui.py") $Port
