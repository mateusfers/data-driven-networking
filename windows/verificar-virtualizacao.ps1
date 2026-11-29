# Confere se o Windows está pronto para a GNS3 VM usar KVM (só leitura, não altera nada).
#   powershell -ExecutionPolicy Bypass -File .\verificar-virtualizacao.ps1

function Item($nome, $ok, $detalhe) {
    $cor = if ($ok) { "Green" } else { "Red" }
    $txt = if ($ok) { "OK   " } else { "FALHA" }
    Write-Host ("  [{0}] {1} {2}" -f $txt, $nome, $detalhe) -ForegroundColor $cor
}

Write-Host "Verificação do host para o laboratório PIBIC" -ForegroundColor Cyan
$cs = Get-CimInstance Win32_ComputerSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
Write-Host ("  CPU: {0} | RAM: {1:N1} GB" -f $cpu.Name.Trim(), ($cs.TotalPhysicalMemory / 1GB))

Item "Virtualização habilitada na BIOS/UEFI" $cpu.VirtualizationFirmwareEnabled ""
Item "Nenhum hipervisor do Windows ativo" (-not $cs.HypervisorPresent) "(HypervisorPresent=$($cs.HypervisorPresent))"

$dg = Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard -ErrorAction SilentlyContinue
if ($dg) {
    Item "Segurança baseada em virtualização (VBS) desligada" ($dg.VirtualizationBasedSecurityStatus -eq 0) "(status=$($dg.VirtualizationBasedSecurityStatus); 0=desligada, 2=em execução)"
}

$bcd = (bcdedit /enum "{current}" | Select-String "hypervisorlaunchtype") -join ""
Item "bcdedit hypervisorlaunchtype = Off" ($bcd -match "Off") $bcd.Trim()

foreach ($f in "VirtualMachinePlatform", "HypervisorPlatform", "Microsoft-Windows-Subsystem-Linux") {
    $st = (Get-WindowsOptionalFeature -Online -FeatureName $f -ErrorAction SilentlyContinue).State
    if ($st) { Item "recurso $f desativado" ($st -ne "Enabled") "($st)" }
}

$vmrun = "C:\Program Files\VMware\VMware Workstation\vmrun.exe"
if (-not (Test-Path $vmrun)) { $vmrun = "C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe" }
Item "vmrun.exe encontrado" (Test-Path $vmrun) $vmrun

Write-Host ""
Write-Host "Se tudo estiver OK: ligue a GNS3 VM pelo GNS3 e, no shell dela, rode 'kvm-ok'." -ForegroundColor Cyan
