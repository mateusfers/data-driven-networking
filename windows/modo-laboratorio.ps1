# Prepara o Windows 11 para o VMware expor VT-x/EPT à GNS3 VM (virtualização aninhada).
# Rode como Administrador:  powershell -ExecutionPolicy Bypass -File .\modo-laboratorio.ps1
# Depois REINICIE o computador. Para desfazer: modo-normal.ps1
#Requires -RunAsAdministrator

Write-Host "Desativando recursos que ativam o hipervisor do Windows..." -ForegroundColor Cyan
foreach ($f in "VirtualMachinePlatform", "HypervisorPlatform", "Microsoft-Windows-Subsystem-Linux",
               "Microsoft-Hyper-V-All", "Containers-DisposableClientVM") {
    $estado = (Get-WindowsOptionalFeature -Online -FeatureName $f -ErrorAction SilentlyContinue).State
    if ($estado -eq "Enabled") {
        dism /online /disable-feature /featurename:$f /norestart | Out-Null
        Write-Host "  $f desativado"
    } elseif ($estado) {
        Write-Host "  $f já estava desativado"
    }
}

bcdedit /set hypervisorlaunchtype off | Out-Null
Write-Host "  hypervisorlaunchtype = off"

Write-Host ""
Write-Host "Integridade da memória (HVCI) também usa o hipervisor e precisa ficar DESLIGADA." -ForegroundColor Yellow
Write-Host "Isso reduz a proteção do kernel contra drivers maliciosos (pode religar com modo-normal.ps1)."
$r = Read-Host "Desligar a Integridade da memória agora? (s/n)"
if ($r -eq "s") {
    $chave = "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity"
    New-Item -Path $chave -Force | Out-Null
    Set-ItemProperty -Path $chave -Name "Enabled" -Value 0 -Type DWord
    Write-Host "  Integridade da memória: desligada"
} else {
    Write-Host "  Desligue manualmente: Segurança do Windows > Segurança do dispositivo > Isolamento de núcleo"
}

Write-Host ""
Write-Host "Pronto. REINICIE o computador e depois rode verificar-virtualizacao.ps1" -ForegroundColor Green
