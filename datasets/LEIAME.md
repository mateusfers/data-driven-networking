# Primeiro dataset de telemetria (Mês 3)

Origem: bateria `noite_20261211_230407` (11–12/12/2026), laboratório GNS3 no VMware
Workstation Pro, roteador MikroTik CHR 7.25.2 com gargalo de 50 Mbit/s.

| Arquivo | Conteúdo |
|---|---|
| `dataset_1s_nao_uniforme.csv` / `.parquet` | 7201 s (2 h) de tráfego não uniforme com 8 anomalias rotuladas |
| `fluxos_nao_uniforme.csv` | 6279 fluxos iperf3 do mesmo experimento |
| `dataset_1s_uniforme.csv` | 1801 s (30 min) da linha de base uniforme |
| `fluxos_uniforme.csv` | 24 fluxos da linha de base |
| `DICIONARIO.md` | descrição de cada coluna e de cada rótulo |

Antes de treinar modelos, descarte as linhas com `lacuna_relogio = 1` (≈ 4% dos segundos,
ver `docs/06-historico-do-projeto.md`). Os pacotes brutos e o catálogo completo estão em
`execucoes/noite_20261211_230407/`.
