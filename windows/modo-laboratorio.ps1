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

bcdedit /set "{current}" hypervisorlaunchtype off | Out-Null
bcdedit /set "{current}" vsmlaunchtype off | Out-Null
Write-Host "  hypervisorlaunchtype = off, vsmlaunchtype = off"
$dg = "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard"
Set-ItemProperty -Path $dg -Name "EnableVirtualizationBasedSecurity" -Value 0 -Type DWord

# No Windows 11 24H2/25H2 (build 26xxx) o Windows Hello mantém a VBS ligada mesmo
# com tudo acima desligado. ATENÇÃO: com isto em 0, o login por PIN/biometria de
# contas Microsoft para de funcionar. Tenha uma conta local de administrador com
# senha conhecida ANTES (ex.: "suporte") e use-a no modo laboratório.
$r0 = Read-Host "Desligar a dependência do Windows Hello (necessário no build 26xxx)? (s/n)"
if ($r0 -eq "s") {
    New-Item -Path "$dg\Scenarios\WindowsHello" -Force | Out-Null
    Set-ItemProperty -Path "$dg\Scenarios\WindowsHello" -Name "Enabled" -Value 0 -Type DWord
    Write-Host "  WindowsHello (DeviceGuard) = 0  -> entre com a conta local no modo laboratório"
}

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
