param(
    [switch]$Mirror
)

$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot

function Find-Tool([string]$name) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $root = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"
    if (Test-Path $root) {
        $dirs = Get-ChildItem -Path $root -Directory -Filter "Genymobile.scrcpy*" -ErrorAction SilentlyContinue
        foreach ($d in $dirs) {
            $hit = Get-ChildItem -Path $d.FullName -Recurse -Filter "$name.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($hit) { return $hit.FullName }
        }
    }
    return $null
}

Write-Host "Takmeel Assist - phone chalao, bas bol ke" -ForegroundColor White

$adb = Find-Tool "adb"
if (-not $adb) {
    Write-Host "adb not found. Install with: winget install Genymobile.scrcpy" -ForegroundColor Red
    exit 1
}
Write-Host "Using adb: $adb" -ForegroundColor DarkGray

# make adb discoverable for server.py / phone.py
$env:PATH = (Split-Path $adb) + ";" + $env:PATH

Write-Host "`n== adb devices ==" -ForegroundColor Cyan
& $adb devices

Write-Host "`n== adb reverse tcp:8000 tcp:8000 ==" -ForegroundColor Cyan
& $adb reverse tcp:8000 tcp:8000

Write-Host ""
Write-Host "Phone (Chrome):  http://localhost:8000" -ForegroundColor Green
Write-Host "Dashboard:       http://localhost:8000/dashboard" -ForegroundColor Green
Write-Host ""

if ($Mirror) {
    $scrcpy = Find-Tool "scrcpy"
    if ($scrcpy) {
        Write-Host "Starting scrcpy mirror..." -ForegroundColor Cyan
        Start-Process -FilePath $scrcpy -WindowStyle Normal
    } else {
        Write-Host "scrcpy not found; skipping mirror." -ForegroundColor Yellow
    }
}

$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "venv missing. Run: python -m venv .venv ; .\.venv\Scripts\pip install -r requirements.txt" -ForegroundColor Red
    exit 1
}

& $py (Join-Path $PSScriptRoot "server.py")
