$ErrorActionPreference = 'Stop'
$phoneIdentity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$phonePrincipal = [System.Security.Principal.WindowsPrincipal]::new($phoneIdentity)
if (-not $phonePrincipal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-NoExit', '-File', ('"{0}"' -f $PSCommandPath))
    exit
}

Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$phoneWifi = Get-NetIPConfiguration -InterfaceAlias 'Wi-Fi' -ErrorAction Stop
if (-not $phoneWifi.IPv4Address) { throw 'Chua co dia chi IPv4 tren Wi-Fi. Hay ket noi Wi-Fi truoc.' }
$phonePythonPath = (& python -c 'import sys; print(sys.executable)').Trim()
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $phonePythonPath)) { throw 'Khong tim thay Python dang chay dashboard.' }
$phoneRuleName = 'LiftSense-Phone-TCP-8765'
$phoneExistingRule = Get-NetFirewallRule -Name $phoneRuleName -ErrorAction SilentlyContinue
if ($phoneExistingRule) {
    if ($phoneExistingRule.DisplayName -ne 'LiftSense - Dien thoai cung Wi-Fi (8765)') { throw 'Trung ten quy tac tuong lua. Khong thay doi quy tac khac.' }
    Set-NetFirewallRule -Name $phoneRuleName -Enabled True -Direction Inbound -Action Allow -Profile Any -Program $phonePythonPath -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -InterfaceAlias 'Wi-Fi' -EdgeTraversalPolicy Block | Out-Null
} else {
    New-NetFirewallRule -Name $phoneRuleName -DisplayName 'LiftSense - Dien thoai cung Wi-Fi (8765)' -Description 'LiftSense dashboard: Python TCP 8765, Wi-Fi interface and local subnet only.' -Enabled True -Direction Inbound -Action Allow -Profile Any -Program $phonePythonPath -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -InterfaceAlias 'Wi-Fi' -EdgeTraversalPolicy Block | Out-Null
}
Write-Host 'Da cho phep dien thoai cung Wi-Fi truy cap LiftSense.' -ForegroundColor Green
foreach ($phoneAddress in $phoneWifi.IPv4Address.IPAddress) {
    Write-Host ('Mo Chrome/Safari tren dien thoai: http://{0}:8765/' -f $phoneAddress) -ForegroundColor Cyan
}
Write-Host 'Giu may tinh va MO-WEB.cmd dang chay.'
