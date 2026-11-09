$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    throw 'Python environment missing. Create .venv and install requirements.txt first.'
}
if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
}
docker compose up -d --wait db
if ($LASTEXITCODE -ne 0) {
    throw 'Database startup failed. Check that Docker Desktop is running.'
}
Write-Host 'Open http://127.0.0.1:8000 . Press Ctrl+C to stop the web server.'
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
exit $LASTEXITCODE
