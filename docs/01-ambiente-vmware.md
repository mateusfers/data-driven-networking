# 1. Ambiente: Windows 11 + VMware Workstation Pro + GNS3 VM

Configuração usada: notebook Lenovo LOQ 15IRH8, Intel Core i5-12450H (8 núcleos / 12 threads),
16 GB de RAM, Windows 11 Home, VMware Workstation Pro, GNS3 2.2.x.

## Por que sair do VirtualBox/WSL2

Os dispositivos do GNS3 (MikroTik CHR, QEMU) precisam de **KVM dentro da GNS3 VM**, o que exige
que o VMware repasse as extensões **VT-x/EPT** para ela (virtualização aninhada). No Windows 11, o
hipervisor da Microsoft (usado pelo WSL2, pela Plataforma de Máquina Virtual e pela Segurança
Baseada em Virtualização/Integridade da memória) toma posse do VT-x; o VMware passa a rodar
sobre ele e **não consegue** expor VT-x à VM convidada. Sintoma no VMware:

> *Virtualized Intel VT-x/EPT is not supported on this platform. Continue without virtualized Intel VT-x/EPT?*

Sem KVM, o QEMU emula a CPU por software (TCG): tudo fica lento e instável.

## 1.1 Preparar o Windows (uma vez)

PowerShell **como Administrador**, na pasta `windows/` do repositório:

```powershell
powershell -ExecutionPolicy Bypass -File .\modo-laboratorio.ps1
```

O script desativa `VirtualMachinePlatform`, `HypervisorPlatform` e o WSL, define
`bcdedit /set hypervisorlaunchtype off` e (com confirmação) desliga a **Integridade da memória**.
Se preferir pela interface: *Segurança do Windows → Segurança do dispositivo → Isolamento de
núcleo → Integridade da memória: Desativado*. **Reinicie** e confira:

```powershell
powershell -ExecutionPolicy Bypass -File .\verificar-virtualizacao.ps1
```

Tudo deve aparecer como OK (em especial *Nenhum hipervisor do Windows ativo* e *VBS desligada*).
Para desfazer: `modo-normal.ps1` + reiniciar.

> Efeito colateral: WSL2 e Docker Desktop deixam de funcionar enquanto o modo laboratório estiver ativo.

**Windows 11 24H2/25H2 (build 26xxx):** mesmo com tudo acima, a VBS continua "Em Execução"
porque o **Windows Hello** passou a depender dela (`HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\WindowsHello`,
`Enabled=1`). Com o valor em 0 a VBS desliga, mas o login por PIN de contas Microsoft para de
funcionar. Solução adotada neste laboratório:

* uma conta **local** de administrador com senha conhecida (`suporte`) dedicada ao laboratório;
* a GNS3 VM em `C:\VMs\GNS3 VM (3)` (fora do OneDrive, acessível por qualquer conta);
* dois atalhos que trocam o modo e reiniciam (botão direito → Executar como administrador):
  `modo-laboratorio.bat` (`WindowsHello Enabled=0`, para o GNS3) e `modo-normal.bat` (`=1`, para o perfil com PIN).

Para saber o modo atual: *Informações do sistema → Segurança baseada em virtualização*:
**Não habilitado** = modo laboratório; **Em Execução** = modo normal.

## 1.2 GNS3 VM no VMware

Importe o `GNS3 VM.ova` **da mesma versão do GNS3 instalado** (ex.: GNS3 2.2.61 ↔ GNS3 VM 2.2.61).
Em *VM → Settings*:

| Item | Valor | Motivo |
|---|---|---|
| Memory | 8192 MB | metade da RAM do host; sobra para o Windows |
| Processors | 2 × 3 núcleos (6 vCPUs) | CHR + 5 containers + iperf3 |
| Virtualize Intel VT-x/EPT or AMD-V/RVI | **marcado** | KVM dentro da VM |
| Virtualize IOMMU | desmarcado | desnecessário |
| Network Adapter 1 | **Host-only** | GNS3 GUI ↔ GNS3 VM (IP estável) |
| Network Adapter 2 | NAT | Internet para a VM (docker build, nó NAT) |

## 1.3 GNS3 (GUI no Windows)

1. *Edit → Preferences → VMware → Path to vmrun*:
   `C:\Program Files\VMware\VMware Workstation\vmrun.exe`
   (o VMware Pro recente instala em `Program Files`, não em `Program Files (x86)`, e o GNS3 2.2
   não encontra o `vmrun` sozinho). **Reinicie o GNS3** depois de salvar.
2. *Edit → Preferences → GNS3 VM*: marcar **Enable the GNS3 VM**, engine *VMware Workstation*,
   VM name `GNS3 VM (3)` (o nome que aparece no VMware), vCPUs 6, RAM 8192 MB.
3. Ao reabrir o GNS3, a VM liga sozinha. No painel *Servers Summary* deve aparecer a GNS3 VM em verde.

## 1.4 Conferir o KVM

Na janela da GNS3 VM (VMware), escolha **Shell** no menu azul e rode:

```bash
kvm-ok            # esperado: "KVM acceleration can be used"
ls -l /dev/kvm
ip -4 addr show eth0   # IP host-only, usado pelo baixar-dados.ps1
```

Login padrão da GNS3 VM: `gns3` / `gns3`.
