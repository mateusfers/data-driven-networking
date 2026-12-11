# 3. Experimentos, coleta e análise

Todos os comandos `pibic` rodam no console do nó **col**. Cada experimento gera uma pasta e um
pacote `.tar.gz` em `/opt/pibic/data/runs/` com nome `AAAAMMDD_HHMMSS_<perfil>`.

## 3.0 Bateria noturna (tudo de uma vez)

No console do `col`:

```
curl -fsSL https://raw.githubusercontent.com/mateusfers/data-driven-networking/main/ferramentas/atualizar_col.sh | sh
pibic noite
```

A primeira linha traz a versão mais recente do código do GitHub para o `col`
(sem reconstruir a imagem); a bateria copia essa versão para os outros nós.

Roda, em sequência e sem intervenção: `verificar` → `mes2` (~15 min) →
`experimento --perfil teste` (5 min) → `--perfil nao_uniforme` (2 h) →
`--perfil uniforme` (30 min). Total aproximado: 3 h 10 min. Se o `verificar`
falhar, a bateria para. Logs e pacotes ficam em
`/opt/pibic/data/noite/<id>/` e no arquivo único `/opt/pibic/data/noite/<id>.tar.gz`.

Antes de começar: Windows em modo laboratório, suspensão desativada,
VMware e GNS3 abertos, projeto `pibic-lab` com todos os nós ligados e o R1 com
a licença `p-unlimited`.

## 3.1 Mês 2 — validação da topologia e padrões de tráfego

```bash
pibic mes2            # ~15 min: fase sem limite + fase com gargalo
pibic mes2 --so-gargalo
```

Testes (30 s cada, JSON completo do iperf3 salvo): `tcp_30s` (mesmo teste do relatório anterior),
`tcp_paralelo_4`, `tcp_reverso`, `udp_10M`, `udp_80M` (acima do gargalo), `tcp_concorrente`
(cli1→srv1 e cli2→srv2 ao mesmo tempo). Os pings de conectividade e a **telemetria do R1 coletada
em paralelo** permitem cruzar cada teste com os contadores das interfaces no mesmo intervalo.

## 3.2 Mês 3 — telemetria e tráfego não uniforme

```bash
pibic experimento --perfil teste            # 5 min, 2 anomalias: valida tudo
pibic experimento --perfil nao_uniforme     # 2 h = 4 "dias" de 30 min, 8 anomalias
pibic experimento --perfil uniforme         # 30 min de carga constante (linha de base)
```

Opções: `--duracao S`, `--semente N` (mesma semente = mesmo cenário), `--gargalo 50M/50M`,
`--sem-anomalias`. Ctrl+C interrompe com segurança (o laboratório volta ao estado padrão e os dados
coletados até ali são salvos).

O que acontece:

1. o cenário (todos os fluxos e anomalias) é gerado e salvo em `cenario.json`;
2. o laboratório é padronizado (gargalo 50M, `ether3` ativa, netem base de 10 ms ±2 ms nos
   servidores, servidores iperf3 reiniciados);
3. o coletor começa 10 s antes do tráfego (linha de base) e roda até 30 s depois;
4. cada cliente executa os seus fluxos com iperf3 nos instantes planejados; cli1→srv1 e cli2→srv2
   fazem ping a cada 200 ms (sonda de RTT/perda);
5. o injetor aplica e reverte as anomalias nos horários planejados e registra os horários reais em `eventos.csv`;
6. os arquivos dos clientes são recolhidos e tudo é empacotado.

Acompanhe pelo próprio console (progresso a cada 5 min e início/fim de cada anomalia). Rodar duas
vezes com sementes diferentes dá dois "datasets" independentes para treino e teste.

## 3.3 Levar os dados para o Windows

```powershell
cd <repositório>\windows
.\baixar-dados.ps1 -GNS3VM 192.168.x.y            # senha: gns3
.\baixar-dados.ps1 -GNS3VM 192.168.x.y -Consolidar   # já gera dataset_1s.csv de cada run
```

## 3.4 Ambiente de análise (Windows)

```powershell
cd <repositório>
python -m venv .venv
.venv\Scripts\activate
pip install -r analise\requirements.txt
jupyter lab analise
```

* `analise_mes2.ipynb` — tabela dos testes, vazão por padrão (sem limite × com gargalo),
  telemetria do R1 durante a bateria e comparação com o relatório anterior.
* `analise_exploratoria_mes3.ipynb` — qualidade da coleta, estatísticas descritivas, séries
  temporais com anomalias, perfil diário, distribuições e cauda pesada, normal × anomalia,
  correlação, ACF/ADF e uniforme × não uniforme. As figuras vão para `relatorios/figuras/`.

Para o entregável, copie o `dataset_1s.csv` final para `datasets/` e faça commit.
