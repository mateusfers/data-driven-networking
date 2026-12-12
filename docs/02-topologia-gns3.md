# 2. Topologia no GNS3 (refazendo o Mês 2)

## 2.1 Imagem dos hosts (uma vez, dentro da GNS3 VM)

No *Shell* da GNS3 VM (ou `ssh gns3@<ip-da-gns3-vm>` pelo PowerShell do Windows):

```bash
git clone https://github.com/mateusfers/data-driven-networking.git ~/ddn
cd ~/ddn
docker build --network host -t ghcr.io/mateusfers/pibic-node:latest -f docker/Dockerfile .
docker images | grep pibic-node
```

A imagem parte de `alpine:3.22` e já inclui iperf3, Python 3, iproute2/tc (netem), iputils,
tcpdump, OpenSSH e o código do laboratório. Para atualizar depois de um `git pull`, rode o
`docker build` de novo e recrie os nós (botão direito → *Delete* e arraste o template outra vez).

## 2.2 Templates no GNS3

**Hosts (Docker):** *Edit → Preferences → Docker containers → New*
* Server: **Run this Docker container on the GNS3 VM**
* Image: *Existing image* → `pibic-node:latest`; Name: `pibic-node`
* Network adapters: **2**; Start command: (vazio); Console type: telnet
* Depois de criado, *Edit* → aba *Advanced* → **Additional directories to make persistent**:
  `/opt/pibic/data`

**Roteador (QEMU):** template *MikroTik CHR* do marketplace (*File → New template → Install an
appliance from the GNS3 server → MikroTik Cloud Hosted Router*), com imagem **RouterOS 7.x
estável** (a API REST por HTTP requer 7.9 ou superior). Em *Edit*: RAM 256–512 MB, adapters ≥ 3,
*Run on GNS3 VM*, aceleração KVM (padrão).

## 2.3 Montagem

Crie um projeto novo (ex.: `pibic-lab`) e arraste, **sempre no servidor da GNS3 VM**:

| Nó | Tipo | Nome no GNS3 (obrigatório) |
|---|---|---|
| NAT | *End devices → NAT* | NAT1 |
| 3 switches | *Switches → Ethernet switch* | SW-MGMT, SW-CLI, SW-SRV |
| Roteador | MikroTik CHR | R1 |
| 5 hosts | pibic-node | **col, cli1, cli2, srv1, srv2** |

> O nome do nó define o papel e os IPs do container (o script de início lê o hostname). Se você
> esquecer de renomear, o console mostra os nomes válidos; renomeie (*Change hostname*) e reinicie o nó.

Cabos:

| De | Para |
|---|---|
| NAT1 nat0 | SW-MGMT e0 |
| R1 **ether1** | SW-MGMT |
| col eth0, cli1 eth0, cli2 eth0, srv1 eth0, srv2 eth0 | SW-MGMT |
| R1 **ether2** | SW-CLI |
| cli1 eth1, cli2 eth1 | SW-CLI |
| R1 **ether3** | SW-SRV |
| srv1 eth1, srv2 eth1 | SW-SRV |

Endereçamento (definido em `pibic/config.py`):

| Nó | eth0 / ether1 (gerência) | eth1 / ether2-3 (dados) | Gateway de dados |
|---|---|---|---|
| R1 | 192.168.122.10 | ether2 10.0.1.1/24, ether3 10.0.2.1/24 | — |
| col | 192.168.122.20 | — | — |
| cli1 / cli2 | 192.168.122.31 / .32 | 10.0.1.11 / 10.0.1.12 | 10.0.1.1 |
| srv1 / srv2 | 192.168.122.41 / .42 | 10.0.2.21 / 10.0.2.22 | 10.0.2.1 |

A rede 192.168.122.0/24 é uma **rede de gerência
fora de banda**: a telemetria e o controle não disputam banda com o tráfego do experimento, e os
nós têm Internet para atualizações. O tráfego de dados entre 10.0.1.0/24 e 10.0.2.0/24 passa
obrigatoriamente pelo R1.

> **Saída para a Internet.** O nó NAT do GNS3 VM 2.2.61 entrega por DHCP endereços de outra
> sub-rede (no laboratório, 192.168.42.0/24) na mesma rede física. O R1 recebe um desses endereços
> na ether1, assume também 192.168.122.1 e faz NAT da rede de gerência para fora. Os containers,
> portanto, usam o R1 (192.168.122.1) como gateway e DNS de gerência. Constatado na primeira
> montagem: com a rota default apontando para 192.168.122.1 sem esse endereço existir, o
> `/system license renew` falhava com "no internet connection".

## 2.4 Configurar o R1

1. Ligue tudo (▶). Abra o console do R1, faça login (`admin`, senha vazia) e defina a senha nova pedida.
2. Copie todo o conteúdo de [`topologia/r1.rsc`](../topologia/r1.rsc) e cole no console.
3. **Licença trial (obrigatória):** a licença *free* do CHR limita cada interface a **1 Mbit/s**,
   o que explicava a vazão de ~0,98 Mbit/s do relatório anterior. Com uma conta gratuita em
   mikrotik.com, rode no R1 (você digita usuário e senha da sua conta):
   ```
   /system license generate-new-id
   /system license renew account=SEU_USUARIO password=SUA_SENHA level=p-unlimited
   /system license print
   ```
   O trial vale 60 dias; depois disso só as atualizações do RouterOS são bloqueadas e o roteador
   continua sem limite de velocidade.

## 2.5 Verificar

No console do **col**:

```bash
pibic verificar
```

Checa API REST, licença, links do R1, fila do gargalo, SSH e IPs dos 4 hosts, ping de cada cliente
para cada servidor através do R1, 30 instâncias iperf3 por servidor, `tc netem` e uma vazão rápida
de 5 s (deve ficar perto de 50 Mbit/s). Corrija qualquer FALHA antes dos experimentos.

Persistência: a configuração do R1 fica no disco do CHR; os IPs dos hosts são reaplicados a cada
inicialização pelo próprio container; os resultados ficam em `/opt/pibic/data` do `col`
(diretório persistente do projeto GNS3).
