param([switch]$Upload, [string]$Port = 'COM4')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$stageRoot = Join-Path $env:LOCALAPPDATA 'IoTDeviceCheck\elevator'
$stageSketch = Join-Path $stageRoot 'ElevatorDemo'
$stageBuild = Join-Path $stageRoot 'build'
New-Item -ItemType Directory -Path $stageSketch -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot 'firmware\ElevatorDemo\*') -Destination $stageSketch -Force
$cli = Join-Path $env:LOCALAPPDATA 'Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe'
$fqbn = 'esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=default,FlashSize=16M,PSRAM=opi,FlashMode=qio,PartitionScheme=custom,UploadSpeed=921600'
& $cli compile --jobs 4 --config-file arduino-cli.yaml --fqbn $fqbn --build-property 'upload.maximum_size=6291456' --build-path $stageBuild $stageSketch
if ($LASTEXITCODE -ne 0) { throw 'Elevator firmware compile failed.' }
New-Item -ItemType Directory -Path '.build\elevator-firmware' -Force | Out-Null
Get-ChildItem -LiteralPath $stageBuild -File | Where-Object { $_.Extension -in '.bin','.elf','.map','.csv','.json' } | Copy-Item -Destination '.build\elevator-firmware' -Force
if ($Upload) {
  try {
    $state = Invoke-RestMethod 'http://127.0.0.1:8765/api/state' -TimeoutSec 2
    Invoke-RestMethod 'http://127.0.0.1:8765/api/disconnect' -Method Post -ContentType 'application/json' -Headers @{'X-Device-Token'=$state.token} -Body '{}' | Out-Null
  } catch { Write-Host 'Release the USB serial monitor before upload.' }
  & $cli upload --config-file arduino-cli.yaml --fqbn $fqbn --port $Port --input-dir $stageBuild $stageSketch
  if ($LASTEXITCODE -ne 0) { throw 'Elevator firmware upload failed.' }
}
