# Catálogo da bateria `noite_20261211_230407`

## Etapas

| Etapa | Código | Duração | Pacote |
|---|---|---|---|
| verificar | 0 | 0.3 min | – |
| mes2 | 0 | 7.8 min | 20261211_230424_mes2.tar.gz |
| teste | 0 | 5.9 min | 20261211_231209_teste.tar.gz |
| nao_uniforme | 0 | 120.9 min | 20261211_231803_nao_uniforme.tar.gz |
| uniforme | 0 | 31.1 min | 20261212_011858_uniforme.tar.gz |

## Experimentos

| Run | Perfil | Início | Duração | Fluxos ok / erro / timeout | Amostras telemetria | Segundos | Lacunas de relógio | Rótulos (s) |
|---|---|---|---|---|---|---|---|---|
| `20261211_230424_mes2` | mes2 | – | – | 14 / 0 / 0 | 454 | – | – | – |
| `20261211_231209_teste` | teste | 2026-12-11 23:12:27 | 5 min | 131 / 4 / 7 | 315 | 301 | 20 (6.6%) | normal 226; gargalo_reduzido 44; ddos_udp 31 |
| `20261211_231803_nao_uniforme` | nao_uniforme | 2026-12-11 23:18:21 | 120 min | 6189 / 45 / 45 | 6921 | 7201 | 276 (3.8%) | normal 6338; perda_pacotes 271; latencia_alta 236; gargalo_reduzido 126; flash_crowd 126; ddos_udp 75; falha_link 29 |
| `20261212_011858_uniforme` | uniforme | 2026-12-12 01:19:16 | 30 min | 24 / 0 / 0 | 1758 | 1801 | 73 (4.1%) | normal 1801 |

## Arquivos

| Arquivo | Tamanho | Descrição | SHA-256 |
|---|---|---|---|
| `geral.log` | 961 B | linha do tempo da bateria (início/fim de cada etapa) | `4fca4076a9743e42…` |
| `mes2.log` | 1.6 KB | saída da bateria do Mês 2 | `bba30e1ac71c0b4a…` |
| `nao_uniforme.log` | 2.6 KB | saída do experimento principal (2 h) | `c22a08a8aef7e146…` |
| `noite.json` | 1.1 KB | etapas, códigos de saída, durações e pacotes gerados | `6843f84059df6b9b…` |
| `teste.log` | 797 B | saída do experimento de validação (5 min) | `e72977647db0fe8b…` |
| `uniforme.log` | 949 B | saída da linha de base uniforme (30 min) | `94512bc726a6cb69…` |
| `verificar.log` | 1.6 KB | saída do `pibic verificar` (checklist do laboratório) | `e0aab2cbe988118d…` |
| `brutos/20261211_230424_mes2.tar.gz` | 80.8 KB | pacote bruto do run, como saiu do laboratório | `c74879984c042bc3…` |
| `brutos/20261211_231209_teste.tar.gz` | 158.2 KB | pacote bruto do run, como saiu do laboratório | `ec45b69d7a330e6e…` |
| `brutos/20261211_231803_nao_uniforme.tar.gz` | 5.3 MB | pacote bruto do run, como saiu do laboratório | `ff859c25ab8c4233…` |
| `brutos/20261212_011858_uniforme.tar.gz` | 639.1 KB | pacote bruto do run, como saiu do laboratório | `c11264795f48e703…` |
| `datasets/dataset_1s_nao_uniforme.csv` | 2.4 MB | dataset de 1 s (features + rótulo) – CSV | `085d08e90893b911…` |
| `datasets/dataset_1s_nao_uniforme.parquet` | 892.9 KB | mesmo dataset em Parquet | `4e656146a679d8ef…` |
| `datasets/dataset_1s_teste.csv` | 98.9 KB | dataset de 1 s (features + rótulo) – CSV | `6807ecf58a09caac…` |
| `datasets/dataset_1s_teste.parquet` | 66.4 KB | mesmo dataset em Parquet | `de84c766b146c617…` |
| `datasets/dataset_1s_uniforme.csv` | 545.1 KB | dataset de 1 s (features + rótulo) – CSV | `e852c2f163beb38b…` |
| `datasets/dataset_1s_uniforme.parquet` | 193.5 KB | mesmo dataset em Parquet | `f9b539758a0072c8…` |
| `datasets/fluxos_nao_uniforme.csv` | 1.4 MB | tabela de fluxos iperf3 | `6e40e9c7e28ed896…` |
| `datasets/fluxos_teste.csv` | 32.9 KB | tabela de fluxos iperf3 | `b09f80129264ac55…` |
| `datasets/fluxos_uniforme.csv` | 6.3 KB | tabela de fluxos iperf3 | `fa8314c113f4b74a…` |
| `figuras/mes2_telemetria.png` | 91.1 KB | figura gerada pelo notebook | `8d67d4426ff4d8b8…` |
| `figuras/mes2_vazao_por_teste.png` | 53.8 KB | figura gerada pelo notebook | `5d781ed1dbdd3d45…` |
| `figuras/mes3_correlacao.png` | 152.7 KB | figura gerada pelo notebook | `2b1cd30e3cbae893…` |
| `figuras/mes3_distribuicoes.png` | 112.1 KB | figura gerada pelo notebook | `0237ab9c853a62e3…` |
| `figuras/mes3_estrutura_temporal.png` | 158.6 KB | figura gerada pelo notebook | `90eeea5036c332de…` |
| `figuras/mes3_normal_vs_anomalia.png` | 82.4 KB | figura gerada pelo notebook | `fff3b0dc48d1c8a9…` |
| `figuras/mes3_perfil_diario.png` | 125.3 KB | figura gerada pelo notebook | `1bf61e27c49c0736…` |
| `figuras/mes3_series_temporais.png` | 451.4 KB | figura gerada pelo notebook | `378faccbc42e5262…` |
| `figuras/mes3_uniforme_vs_nao_uniforme.png` | 137.0 KB | figura gerada pelo notebook | `d0df522ffe2ef550…` |
| `runs/20261211_230424_mes2/manifest.json` | 1012 B | metadados do run (t0, duração, semente, RouterOS, inventário) | `cce4f7149a94438d…` |
| `runs/20261211_230424_mes2/pings.json` | 695 B | testes de conectividade do Mês 2 | `f8b7780667d3d7b6…` |
| `runs/20261211_230424_mes2/resumo_testes.csv` | 5.1 KB | testes do Mês 2 + deltas de contadores do R1 | `e653528cfd13ff36…` |
| `runs/20261211_230424_mes2/testes.csv` | 3.9 KB | resultado de cada teste iperf3 do Mês 2 | `da06bf5bdf3e3236…` |
| `runs/20261211_231209_teste/cenario.json` | 35.4 KB | cenário gerado (fluxos, anomalias, λ por segundo) | `281e377f72e31f0d…` |
| `runs/20261211_231209_teste/eventos.csv` | 301 B | anomalias aplicadas: horários planejados e reais | `cd6e1172d20ce163…` |
| `runs/20261211_231209_teste/manifest.json` | 1.4 KB | metadados do run (t0, duração, semente, RouterOS, inventário) | `5908193eb767b340…` |
| `runs/20261211_231209_teste/resumo.json` | 174 B | contagens finais (fluxos ok/erro/timeout, amostras) | `da8e372ea1208a43…` |
| `runs/20261211_231803_nao_uniforme/cenario.json` | 1.5 MB | cenário gerado (fluxos, anomalias, λ por segundo) | `a36affcbd4adbc0c…` |
| `runs/20261211_231803_nao_uniforme/eventos.csv` | 1.1 KB | anomalias aplicadas: horários planejados e reais | `ed23e8b745437afa…` |
| `runs/20261211_231803_nao_uniforme/manifest.json` | 1.4 KB | metadados do run (t0, duração, semente, RouterOS, inventário) | `49b59d5612610788…` |
| `runs/20261211_231803_nao_uniforme/resumo.json` | 180 B | contagens finais (fluxos ok/erro/timeout, amostras) | `1eac748f966fe7f4…` |
| `runs/20261212_011858_uniforme/cenario.json` | 16.5 KB | cenário gerado (fluxos, anomalias, λ por segundo) | `aeb06b42eaafdaab…` |
| `runs/20261212_011858_uniforme/eventos.csv` | 79 B | anomalias aplicadas: horários planejados e reais | `7e8f8a608cccd8d6…` |
| `runs/20261212_011858_uniforme/manifest.json` | 1.4 KB | metadados do run (t0, duração, semente, RouterOS, inventário) | `019adda29fa06717…` |
| `runs/20261212_011858_uniforme/resumo.json` | 141 B | contagens finais (fluxos ok/erro/timeout, amostras) | `c4ede6acc99931c8…` |

Dicionário das colunas: [`datasets/DICIONARIO.md`](../../datasets/DICIONARIO.md).
