param (
    [string]$PortName = "COM4",
    [int]$BaudRate = 115200,
    [int]$DurationSeconds = 3,
    [string]$LogFile = "D:\HAN\Semester 7 Minor\billiards-game-clips\IPO-2\logs\log-devtracker\serial_capture_default.txt"
)

$ErrorActionPreference = "Stop"
Write-Host "Opening $PortName at $BaudRate baud..." -ForegroundColor Cyan

try {
    $port = New-Object System.IO.Ports.SerialPort $PortName, $BaudRate, None, 8, one
    $port.Open()

    Write-Host "Capturing for $DurationSeconds seconds..." -ForegroundColor Cyan
    $end = (Get-Date).AddSeconds($DurationSeconds)
    $buf = New-Object System.Text.StringBuilder

    while ((Get-Date) -lt $end) {
        if ($port.BytesToRead -gt 0) {
            [void]$buf.Append($port.ReadExisting())
        }
        Start-Sleep -Milliseconds 50
    }

    $port.Close()
    Write-Host "Capture complete. Saving to log..." -ForegroundColor Green

    $buf.ToString() | Tee-Object -FilePath $LogFile
} catch {
    Write-Host "Error: Could not open $PortName. Check the USB cable." -ForegroundColor Red
    exit 1
}