# Dicionário de dados

## `dataset_1s_*` – uma linha por segundo do experimento

`t` é o segundo desde o início do tráfego (t0 do `manifest.json`); `ts` é o horário Unix
correspondente. Taxas (`*_mbps`, `*_pps`, `*_ps`) vêm da diferença entre contadores
cumulativos do RouterOS em amostras consecutivas (polling da API REST a 1 Hz).

| Coluna | Unidade | Origem | Descrição |
|---|---|---|---|
| `t` | s | – | segundo desde o início do tráfego |
| `ts` | s (Unix) | – | horário do segundo |
| `fase_dia` | 0–1 | cenário | posição no "dia" comprimido (período de 1800 s) |
| `lambda_planejado` | fluxos/s | cenário | intensidade de chegadas planejada λ(t) |
| `ether2_*` | – | R1 REST `/interface` | LAN de clientes (10.0.1.0/24) |
| `ether3_*` | – | R1 REST `/interface` | LAN de servidores (10.0.2.0/24) |
| `etherN_running` | 0/1 | R1 | interface operacional (0 durante `falha_link` na ether3) |
| `etherN_rx_mbps`, `etherN_tx_mbps` | Mbit/s | R1 | bytes recebidos/transmitidos pela interface do roteador |
| `etherN_rx_pps`, `etherN_tx_pps` | pacotes/s | R1 | pacotes recebidos/transmitidos |
| `etherN_tx_queue_drop_ps`, `etherN_rx_drop_ps`, `etherN_tx_drop_ps` | pacotes/s | R1 | descartes na interface |
| `etherN_rx_error_ps`, `etherN_tx_error_ps` | pacotes/s | R1 | erros na interface |
| `fila_para_servidores_mbps` | Mbit/s | R1 REST `/queue/simple` | tráfego que atravessa o gargalo rumo aos servidores (uploads) |
| `fila_para_clientes_mbps` | Mbit/s | R1 | tráfego do gargalo rumo aos clientes (downloads) |
| `fila_descartes_para_servidores_ps`, `fila_descartes_para_clientes_ps` | pacotes/s | R1 | descartes de cauda da fila pfifo-100 |
| `fila_pacotes_enfileirados` | pacotes | R1 | ocupação instantânea da fila (soma dos dois sentidos; máx. 100 por sentido) |
| `fila_limite_mbps` | Mbit/s | R1 | `max-limit` vigente (50; cai para 15 durante `gargalo_reduzido`) |
| `utilizacao_gargalo` | fração | derivada | max(vazão nos dois sentidos) / limite, truncada em 1,5 |
| `coleta_ok` | 0/1 | coletor | houve amostra de telemetria naquele segundo |
| `latencia_coleta_ms` | ms | coletor | tempo de resposta das consultas à API REST |
| `cpu_roteador_pct` | % | R1 REST `/system/resource` | carga de CPU do CHR |
| `rtt_medio_ms`, `rtt_p95_ms`, `rtt_jitter_ms` | ms | sondas `ping -i 0.2` cli1→srv1, cli2→srv2 | RTT médio, percentil 95 e desvio padrão no segundo |
| `perda_sonda_pct` | % | sondas | pings sem resposta no segundo |
| `fluxos_ativos`, `fluxos_ativos_tcp`, `fluxos_ativos_udp` | fluxos | executores iperf3 | fluxos em andamento |
| `novos_fluxos` | fluxos | executores | fluxos iniciados no segundo |
| `fluxos_com_erro` | fluxos | executores | fluxos que terminaram em erro/timeout no segundo |
| `rotulo` | texto | `eventos.csv` | `normal` ou o tipo da anomalia ativa (ground truth) |
| `anomalia_id` | texto | `eventos.csv` | identificador da anomalia (a01…a08) |
| `anomalia` | 0/1 | derivada | 1 se `rotulo` ≠ `normal` |
| `lacuna_relogio` | 0/1 | derivada | segundo sem nenhuma observação (nem telemetria nem RTT) por salto/pausa do relógio da GNS3 VM; **excluir das análises** |

Valores ausentes (`NaN`) nas colunas de telemetria/RTT ocorrem nos segundos com
`lacuna_relogio = 1` e em alguns segundos isolados de borda. Não há interpolação.

## Rótulos (anomalias injetadas)

| Rótulo | Como é produzida | Assinatura esperada |
|---|---|---|
| `latencia_alta` | `tc netem delay 120ms 30ms` nas interfaces de dados dos servidores | RTT e jitter ↑, vazão TCP ↓ |
| `perda_pacotes` | `tc netem … loss 3%` | perda na sonda ↑, retransmissões ↑ |
| `gargalo_reduzido` | `max-limit` da fila cai para 30% (15 Mbit/s) via PATCH REST | utilização relativa ↑, fila ↑ |
| `falha_link` | ether3 desabilitada via REST | sonda ~100% perda, vazão → 0, fluxos com erro |
| `ddos_udp` | 4 fluxos UDP somando 2× a capacidade | utilização > 1, descartes ↑↑, RTT ↑ |
| `flash_crowd` | λ multiplicado por 4, fluxos de ~0,5 MB | novos fluxos ↑↑, utilização ↑ |

## `fluxos_*` – uma linha por fluxo iperf3

| Coluna | Descrição |
|---|---|
| `id`, `tipo`, `proto` | identificador; `mouse`, `elefante`, `stream` ou `ataque_udp`; `tcp`/`udp` |
| `cliente`, `servidor`, `porta`, `reverso` | origem, destino, porta iperf3; `reverso` = download (`-R`) |
| `bytes`, `duracao_s`, `taxa_bps` | parâmetros planejados (mice por bytes; elefantes/streams por duração e taxa) |
| `anomalia` | id da anomalia, se o fluxo faz parte de uma (`ddos_udp`, `flash_crowd`) |
| `inicio_s`, `inicio_plan_ts`, `inicio_real_ts`, `fim_real_ts`, `atraso_inicio_ms` | agenda planejada × real |
| `status`, `erro` | `ok`, `erro` ou `timeout`, com a mensagem do iperf3 |
| `bytes_enviados`, `bytes_recebidos`, `bps_enviado`, `bps_recebido`, `duracao_real_s` | resultado do iperf3 |
| `retransmissoes`, `rtt_medio_ms`, `rtt_min_ms`, `rtt_max_ms` | TCP (lado emissor) |
| `jitter_ms`, `pacotes_perdidos`, `pacotes`, `perda_pct` | UDP |
| `bytes_transferidos`, `vazao_mbps` | derivados: bytes recebidos e vazão efetiva |
