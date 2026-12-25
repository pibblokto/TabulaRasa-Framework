<#
.SYNOPSIS
  Start the whole TabulaRasa stack: venv -> local endpoint server -> web UI.

.EXAMPLE
  .\scripts\start.ps1
  .\scripts\start.ps1 -Port 9000
  .\scripts\start.ps1 -Nolocal endpoint        # UI only (demo preset works offline)

  Then open http://127.0.0.1:8000  (or -Port). Ctrl+C stops everything.
#>
param(
    [int]$Port = 8000,
    [int]$local endpointPort = 8080,
    [switch]$Nolocal endpoint
)

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

function Log($msg) { Write-Host "[$(Get-Date -Format 'HH:mm:ss')] $msg" }

$llamaPid = $null
try {
    Log "TabulaRasa starting in $Root"

    # 1. Python venv ------------------------------------------------------------
    $Python = Join-Path $Root ".venv\Scripts\python.exe"
    if (-not (Test-Path $Python)) {
        Log "No .venv found - creating it..."
        python -m venv .venv
        Log "Installing package (editable, dev extras)..."
        & $Python -m pip install -e ".[dev]" -q
    }
    Log "Python: $((& $Python --version) 2>&1)"

    # 2. local endpoint server (llama.cpp) ---------------------------------------------
    if ($Nolocal endpoint) {
        Log "Skipping local endpoint server (-Nolocal endpoint). Demo preset works offline."
    } else {
        $healthy = $false
        & curl.exe -fsS --max-time 3 "http://127.0.0.1:$local endpointPort/health" | Out-Null
        $healthy = $LASTEXITCODE -eq 0
        if ($healthy) {
            Log "local endpoint server already up at http://127.0.0.1:$local endpointPort/health"
        } else {
            $server = Get-ChildItem (Join-Path $Root "tools\llama.cpp") -Recurse -Filter "llama-server.exe" |
                      Select-Object -First 1
            $model = Get-ChildItem (Join-Path $env:USERPROFILE "llm\models") -Filter "*local endpoint*.gguf" |
                     Select-Object -First 1
            if (-not $server -or -not $model) {
                Log "WARNING: llama-server or local endpoint .gguf not found - UI will start, local endpoint preset will fail."
                Log "  server: $($server.FullName)   model: $($model.FullName)"
            } else {
                Log "Starting local endpoint server: $($server.FullName)"
                Log "  model: $($model.FullName)"
                $llamaPid = (Start-Process $server.FullName -PassThru -WindowStyle Hidden -ArgumentList @(
                    "-m", $model.FullName,
                    "--host", "127.0.0.1", "--port", "$local endpointPort",
                    "--alias", "local"
                )).Id
                Log "Waiting for http://127.0.0.1:$local endpointPort/health ..."
                for ($i = 0; $i -lt 60; $i++) {
                    Start-Sleep -Seconds 2
                    & curl.exe -fsS --max-time 3 "http://127.0.0.1:$local endpointPort/health" | Out-Null
                    if ($LASTEXITCODE -eq 0) {
                        Log "local endpoint server ready."
                        break
                    }
                }
                Log "local endpoint server did not report healthy after 120s - check GPU/VRAM."
            }
        }
    }

    # 3. Claude Code victim channel --------------------------------------------
    if (Get-Command claude -ErrorAction SilentlyContinue) {
        Log "Claude Code: $((claude --version) 2>&1) (victim presets need a one-time 'claude /login')"
    } else {
        Log "WARNING: 'claude' CLI not on PATH - Claude Code victim presets unavailable."
    }

    # 4. Web UI (foreground - Ctrl+C stops it) ---------------------------------
    Write-Host ""
    Write-Host "============================================================"
    Write-Host "  GO TO:  http://127.0.0.1:$Port"
    Write-Host "  local endpoint: http://127.0.0.1:$local endpointPort/v1"
    Write-Host "  Stop:   Ctrl+C, or .\scripts\stop.ps1 (UI only, local endpoint stays up)"
    Write-Host "============================================================"
    Write-Host ""
    & $Python (Join-Path $Root "scripts\web_ui.py") $Port
}
finally {
    if ($llamaPid) {
        Log "Stopping local endpoint server (pid $llamaPid)..."
        Stop-Process -Id $llamaPid -ErrorAction SilentlyContinue
    }
}
