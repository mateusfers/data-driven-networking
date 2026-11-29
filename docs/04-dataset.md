# 4. Dicionário de dados

## 4.1 Arquivos brutos de um experimento (`runs/<run_id>/`)

| Arquivo | Origem | Conteúdo |
|---|---|---|
| `manifest.json` | orquestrador | perfil, semente, t0/t_fim (epoch), gargalo, versão do RouterOS, inventário |
| `cenario.json` | gerador | todos os fluxos planejados, anomalias, λ(t) por segundo, resumo |
| `tel_interfaces.csv` | coletor (REST, 1 Hz) | por interface: `rx_byte`, `tx_byte`, `rx_packet`, `tx_packet`, `rx_drop`, `tx_drop`, `tx_queue_drop`, `rx_error`, `tx_error`, `link_downs`, `running` (contadores acumulados) |
| `tel_fila.csv` | coletor | fila `gargalo`: `bytes_*`, `pkts_*`, `dropped_*`, `queued_pkts_*`, `queued_bytes_*`, `max_limit_*_bps`, `rate_*_bps` (sufixo `up` = vindo dos servidores; `down` = indo para os servidores) |
| `tel_sistema.csv` | coletor | `ok` (1 = amostra válida), `latencia_ms` da consulta REST, `cpu_load`, memória |
| `rtt_<cli>.csv` | sonda (ping 5/s) | `ts`, `seq`, `rtt_ms`, `evento` (`resposta`/`sem_resposta`) |
| `fluxos_<cli>.jsonl` | executor | um fluxo por linha: planejado + `inicio_real_ts`, `fim_real_ts`, `status`, bytes, bps, `retransmissoes`, `rtt_medio_ms` (TCP), `jitter_ms`, `perda_pct` (UDP) |
| `fluxos_brutos_<cli>.jsonl.gz` | executor | JSON completo do iperf3 de cada fluxo (inclui intervalos de 1 s) |
| `eventos.csv` | injetor | anomalias com horários planejados e **reais** (`inicio_real_ts`, `fim_real_ts`) |

Todos os timestamps são epoch Unix (s) do relógio da GNS3 VM, compartilhado por todos os
containers, de modo que as fontes já estão sincronizadas entre si.

## 4.2 `dataset_1s.csv` (uma linha por segundo, `t` = segundos desde t0)

| Coluna | Unidade | Descrição |
|---|---|---|
| `t`, `ts` | s | índice relativo e epoch |
| `fase_dia` | 0–1 | fase do "dia" comprimido (0 = meia-noite) |
| `lambda_planejado` | fluxos/s | intensidade de chegada planejada pelo gerador |
| `ether{2,3}_{rx,tx}_mbps` | Mbit/s | vazão por interface do R1 (ether2 = LAN clientes, ether3 = LAN servidores) |
| `ether{2,3}_{rx,tx}_pps` | pacotes/s | taxa de pacotes |
| `ether{2,3}_tx_queue_drop_ps` | /s | descartes na fila de transmissão da interface |
| `fila_para_servidores_mbps` | Mbit/s | vazão na fila do gargalo rumo aos servidores (uploads) |
| `fila_para_clientes_mbps` | Mbit/s | vazão na fila do gargalo rumo aos clientes (downloads) |
| `fila_descartes_para_{servidores,clientes}_ps` | pacotes/s | descartes da fila do gargalo |
| `fila_pacotes_enfileirados` | pacotes | ocupação instantânea da fila (soma dos dois sentidos) |
| `fila_limite_mbps` | Mbit/s | `max-limit` vigente (muda na anomalia `gargalo_reduzido`) |
| `utilizacao_gargalo` | fração | max(vazões da fila) / limite |
| `coleta_ok`, `latencia_coleta_ms` | — / ms | qualidade da amostra de telemetria |
| `cpu_roteador_pct` | % | CPU do R1 |
| `rtt_medio_ms`, `rtt_p95_ms`, `rtt_jitter_ms` | ms | estatísticas da sonda no segundo (jitter = desvio-padrão) |
| `perda_sonda_pct` | % | pacotes da sonda sem resposta |
| `fluxos_ativos`, `fluxos_ativos_tcp`, `fluxos_ativos_udp` | — | fluxos iperf3 em andamento |
| `novos_fluxos`, `fluxos_com_erro` | /s | fluxos iniciados / terminados com erro |
| `rotulo` | texto | `normal` ou tipo da anomalia ativa |
| `anomalia_id`, `anomalia` | — / 0-1 | id do evento e indicador binário |

Valores ausentes (NaN) indicam segundo sem amostra (ver `coleta_ok`) ou sem resposta da sonda.

## 4.3 `fluxos.csv`

Uma linha por fluxo iperf3, com as colunas de `fluxos_*.jsonl` mais `duracao_real_s`,
`bytes_transferidos` e `vazao_mbps`. Use para analisar a distribuição de tamanhos (cauda pesada)
e o desempenho por tipo de fluxo.
