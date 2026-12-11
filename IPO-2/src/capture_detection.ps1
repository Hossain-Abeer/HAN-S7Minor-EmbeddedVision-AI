param (
    [string]$PortName = "COM4",
    [int]$BaudRate = 115200,
    [string]$LogFile = "D:\HAN\Semester 7 Minor\billiards-game-clips\IPO-2\logs\log-devtracker\log-devtracker-4.4-detection.txt"
)

$ErrorActionPreference = "Stop"
Write-Host "Opening $PortName for LIVE detection logging (Press Ctrl+C to stop)..." -ForegroundColor Cyan
$port = New-Object System.IO.Ports.SerialPort $PortName, $BaudRate, None, 8, one
$port.Open()

# Clear the file at the start of the session
Set-Content -Path $LogFile -Value "--- LIVE DETECTION LOG STARTED ---`r`n"

try {
    while ($true) {
        if ($port.BytesToRead -gt 0) {
            $data = $port.ReadExisting()
            Write-Host $data -NoNewline
            Add-Content -Path $LogFile -Value $data -NoNewline
        }
        Start-Sleep -Milliseconds 20
    }
} finally {
    $port.Close()
    Write-Host "`nLogging stopped." -ForegroundColor Yellow
}