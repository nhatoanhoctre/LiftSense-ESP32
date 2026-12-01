param([switch]$Upload, [string]$Port = 'COM4')
& "$PSScriptRoot\build-elevator.ps1" @PSBoundParameters
