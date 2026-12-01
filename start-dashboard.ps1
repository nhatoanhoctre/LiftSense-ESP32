param([string]$Port = 'COM4', [int]$HttpPort = 8765, [string]$HttpHost = '0.0.0.0')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
try {
    $existingWeb = Invoke-RestMethod "http://127.0.0.1:$HttpPort/api/state" -TimeoutSec 2
    if ($existingWeb.token) {
        Write-Host "Web dang chay: http://localhost:$HttpPort" -ForegroundColor Green
        return
    }
} catch { }
python tools/prepare_elevator.py
if ($LASTEXITCODE -ne 0) { throw 'Model preparation failed.' }
python -c "import sys; sys.path.insert(0,'.tools/python'); import serial, numpy, PIL, onnxruntime, cv2"
if ($LASTEXITCODE -ne 0) {
    python -m pip install --target .tools/python -r requirements-elevator.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency install failed.' }
}
Write-Host "Elevator demo: http://localhost:$HttpPort" -ForegroundColor Cyan
python dashboard/elevator_server.py --port $Port --http-port $HttpPort --http-host $HttpHost
