# Build CSV Viewer as a single Windows executable.
# Output: dist\CSVViewer.exe
#
# Requires: venv with pip install -r requirements.txt -r requirements-build.txt

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root

$Python = Join-Path $Root "venv\Scripts\python.exe"
$PyInstaller = Join-Path $Root "venv\Scripts\pyinstaller.exe"

if (-not (Test-Path $Python)) {
    Write-Error "venv not found. Run: python -m venv venv ; .\venv\Scripts\pip install -r requirements.txt -r requirements-build.txt"
}

if (-not (Test-Path $PyInstaller)) {
    & $Python -m pip install -r requirements-build.txt
}

Write-Host "Building CSVViewer.exe (one-file)..." -ForegroundColor Cyan
& $PyInstaller --noconfirm --clean csv_viewer.spec

if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$Exe = Join-Path $Root "dist\CSVViewer.exe"
if (Test-Path $Exe) {
    $size = (Get-Item $Exe).Length / 1MB
    Write-Host ""
    Write-Host "Done: $Exe ($([math]::Round($size, 1)) MB)" -ForegroundColor Green
    Write-Host "DLLs are bundled inside the exe and extracted at runtime."
} else {
    Write-Error "Build finished but dist\CSVViewer.exe was not created."
}
