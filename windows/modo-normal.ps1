# Desfaz o modo-laboratorio.ps1 (religa o hipervisor do Windows, WSL2 e a Integridade da memória).
# Rode como Administrador e reinicie. Com isso o VMware volta a NÃO expor VT-x à GNS3 VM.
#Requires -RunAsAdministrator

foreach ($f in "VirtualMachinePlatform", "HypervisorPlatform") {
    dism /online /enable-feature /featurename:$f /all /norestart | Out-Null
    Write-Host "  $f ativado"
}
bcdedit /set "{current}" hypervisorlaunchtype auto | Out-Null
bcdedit /deletevalue "{current}" vsmlaunchtype | Out-Null
$dg = "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard"
New-Item -Path "$dg\Scenarios\WindowsHello" -Force | Out-Null
Set-ItemProperty -Path "$dg\Scenarios\WindowsHello" -Name "Enabled" -Value 1 -Type DWord
$chave = "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity"
New-Item -Path $chave -Force | Out-Null
Set-ItemProperty -Path $chave -Name "Enabled" -Value 1 -Type DWord
Write-Host "Pronto. Reinicie o computador." -ForegroundColor Green
