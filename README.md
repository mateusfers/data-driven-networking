# Data-Driven Networking — laboratório de telemetria e tráfego não uniforme

Repositório do projeto PIBIC-IC UFC 2026-2027 **"Data-Driven Networking: An Architecture for
Infrastructure Self-Management"** (orientador: Prof. Dr. Wendley Souza da Silva — Engenharia de
Computação, Sobral). Discente: Mateus Fernandes Sousa.

O laboratório emula uma rede tradicional (não SDN) no **GNS3 + VMware Workstation Pro**, gera
**tráfego realista e não uniforme**, coleta **telemetria a 1 Hz** do roteador pela API REST de
gerência e produz um **dataset rotulado** (normal × anomalias) para os modelos de Aprendizado de
Máquina das próximas etapas.

| Mês | Entregável | Onde está |
|---|---|---|
| 2 | Topologia funcional, scripts/configurações, documentação de reprodução | `docker/`, `topologia/`, `pibic/mes2.py`, `docs/01-02`, `analise/analise_mes2.ipynb` |
| 3 | Coleta de telemetria, armazenamento, tráfego não uniforme, 1º dataset + análise exploratória | `pibic/`, `docs/03-05`, `analise/analise_exploratoria_mes3.ipynb` |

## Arquitetura

```mermaid
flowchart LR
  subgraph MGMT["Rede de gerência 192.168.122.0/24 (fora de banda)"]
    NAT[(NAT do GNS3<br/>Internet)] --- SWM[SW-MGMT]
  end
  SWM --- R1e1[R1 ether1]
  SWM --- COL[col<br/>coletor + orquestrador]
  SWM --- C1m[cli1 eth0] & C2m[cli2 eth0] & S1m[srv1 eth0] & S2m[srv2 eth0]
  subgraph DADOS["Plano de dados"]
    CLI1[cli1 10.0.1.11] & CLI2[cli2 10.0.1.12] --- SWC[SW-CLI] --- R1((R1 MikroTik CHR<br/>gargalo 50 Mbit/s))
    R1 --- SWS[SW-SRV] --- SRV1[srv1 10.0.2.21] & SRV2[srv2 10.0.2.22]
  end
  COL -. "REST 1 Hz: interfaces, fila, CPU" .-> R1e1
  COL -. "SSH: dispara iperf3, sondas, netem" .-> C1m
```

* **R1** — MikroTik CHR (RouterOS v7, licença *trial*) com uma fila `gargalo` (pfifo, 100 pacotes)
  limitando a LAN de servidores a 50 Mbit/s.
* **Hosts** — containers Alpine Linux (imagem `pibic-node`, mesma para todos) que se configuram
  sozinhos pelo nome do nó no GNS3.
* **col** — coleta a telemetria (API REST do RouterOS, 1 amostra/s), orquestra os experimentos e
  injeta anomalias reconfigurando a rede pela própria API de gerência (ou `tc netem` nos servidores).
* **Tráfego** — chegadas de Poisson não homogêneo com perfil diário comprimido, tamanhos de cauda
  pesada (mouse/elefante), streams UDP e 6 tipos de anomalia rotulados (ver `docs/05-modelo-de-trafego.md`).

## Começo rápido

1. **Windows** (uma vez): `windows\modo-laboratorio.ps1` como Administrador → reiniciar →
   `windows\verificar-virtualizacao.ps1`. Detalhes: [`docs/01-ambiente-vmware.md`](docs/01-ambiente-vmware.md)
2. **GNS3 VM**: construir a imagem dos nós
   ```bash
   git clone https://github.com/mateusfers/data-driven-networking.git ~/ddn
   cd ~/ddn && docker build --network host -t ghcr.io/mateusfers/pibic-node:latest -f docker/Dockerfile .
   ```
3. **GNS3**: montar a topologia e colar `topologia/r1.rsc` no R1; ativar a licença trial.
   Passo a passo: [`docs/02-topologia-gns3.md`](docs/02-topologia-gns3.md)
4. **No console do `col`**:
   ```bash
   pibic verificar                         # checklist automático
   pibic mes2                              # bateria do Mês 2 (~15 min)
   pibic experimento --perfil teste        # validação rápida (5 min)
   pibic experimento --perfil nao_uniforme # experimento principal (2 h)
   pibic experimento --perfil uniforme     # linha de base (30 min)
   ```
5. **Windows**: `windows\baixar-dados.ps1 -GNS3VM <ip>` → abrir os notebooks em `analise/`.
   Detalhes: [`docs/03-experimentos.md`](docs/03-experimentos.md)

## Estrutura

```
docker/        imagem dos hosts (Dockerfile, script de início, servidores iperf3)
topologia/     configuração do roteador (r1.rsc)
pibic/         código Python (coletor, cenário, executor, orquestrador, consolidação)
analise/       notebooks de análise (Mês 2 e Mês 3) + requirements.txt
windows/       scripts do host (modo laboratório, verificação, download dos dados)
ferramentas/   gerador de notebooks e gerador de dados SINTÉTICOS (só para testes)
testes/        RouterOS falso + testes de integração locais (sem GNS3)
docs/          guias de reprodução, dicionário de dados e modelo de tráfego
dados/         (ignorado pelo git) experimentos baixados do laboratório
datasets/      datasets finais versionados para os relatórios
```

## Testes sem o laboratório

```bash
python3 testes/teste_integracao_local.py   # orquestrador completo com RouterOS falso e iperf3 local
python3 testes/teste_mes2_local.py         # bateria do Mês 2 em loopback
python3 ferramentas/gerar_dados_sinteticos.py --saida dados_sinteticos   # dados SINTÉTICOS p/ testar notebooks
```

> Dados sintéticos servem apenas para validar o código. Resultados de relatório vêm sempre do laboratório.
