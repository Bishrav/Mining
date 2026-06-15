$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = "$Root\backend;$Root\agent"

Write-Host "PYTHONPATH=$env:PYTHONPATH"
Write-Host "Run backend with:"
Write-Host "  cd $Root\backend"
Write-Host "  uvicorn app.api:app --host 0.0.0.0 --port 8000"

