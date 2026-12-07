$ErrorActionPreference = "Stop"
Write-Host "Preparing to flash..." -ForegroundColor Cyan

$jlinkPath = "C:\dev\SEGGER\JLink_V1010\JLink.exe"
$jlinkScript = "D:\HAN\IPO-2\flash.jlink"
$elfPath = "D:\HAN\IPO-2\evdk_workspace_targets\frdmmcxn947_evdk6\debug\primary\frdmmcxn947_evdk6_primary_cm33_core0.elf"

# Verify ELF exists
if (-not (Test-Path $elfPath)) {
    Write-Host "ERROR: ELF not found. Did you build first?" -ForegroundColor Red
    exit 1
}

# Automatically generate the .jlink script if it's missing
$jlinkContent = @"
reset
loadfile $elfPath
exit
"@
Set-Content -Path $jlinkScript -Value $jlinkContent -Encoding ASCII

Write-Host "Invoking J-Link..." -ForegroundColor Cyan
& $jlinkPath -autoconnect 1 -device MCXN947 -if swd -speed 10000 -commandfile $jlinkScript

if ($LASTEXITCODE -eq 0) {
    Write-Host "FLASH SUCCESSFUL" -ForegroundColor Green
} else {
    Write-Host "FLASH FAILED. Check J-Link connection." -ForegroundColor Red
}