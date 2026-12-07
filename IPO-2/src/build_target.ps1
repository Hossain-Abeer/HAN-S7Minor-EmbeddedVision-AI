$ErrorActionPreference = "Stop"
Write-Host "Setting up build environment..." -ForegroundColor Cyan

$env:PATH = "C:\msys64\ucrt64\bin;" + $env:PATH
$env:MCUXSDK_ROOT = "C:\mcuxsdk"

# Check if the junction exists, throw clear error if missing
if (-not (Test-Path "D:\HAN\IPO-2")) {
    Write-Host "ERROR: Junction D:\HAN\IPO-2 is missing. Run mklink /J first." -ForegroundColor Red
    exit 1
}

Write-Host "Navigating to target build directory..." -ForegroundColor Cyan
cd "D:\HAN\IPO-2\evdk_workspace_targets\frdmmcxn947_evdk6"

Write-Host "Starting CMake Build (Debug)..." -ForegroundColor Cyan
cmake --build debug

if ($LASTEXITCODE -eq 0) {
    Write-Host "BUILD SUCCESSFUL" -ForegroundColor Green
} else {
    Write-Host "BUILD FAILED. Check output above." -ForegroundColor Red
}
