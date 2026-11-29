# 5. Modelo de tráfego não uniforme

O professor pediu tráfego "real", não uniforme. A literatura de medição de redes aponta algumas
propriedades robustas do tráfego real, e o gerador (`pibic/gerar_cenario.py`) reproduz cada uma
delas de forma controlada e reprodutível (semente fixa):

| Propriedade do tráfego real | Como é reproduzida |
|---|---|
| Variação diária (madrugada vazia, picos no almoço e à noite) | intensidade de chegada λ(t) = λ_pico · p(fase) · r(t); p é uma soma de gaussianas sobre a fase do dia, comprimido em 30 min |
| Dias diferentes entre si | r(t): fator log-normal lento (processo AR(1) atualizado a cada minuto) |
| Chegadas aleatórias de sessões | Poisson não homogêneo: N(t) ~ Poisson(λ(t)) a cada segundo |
| Muitos fluxos pequenos, poucos grandes, que carregam a maior parte dos bytes | mice (80%): tamanho log-normal, mediana 200 kB; elefantes (8%): duração Pareto α = 1,5 (variância infinita) e taxa log-normal (mediana 6 Mbit/s) |
| Autossimilaridade / rajadas em várias escalas | consequência da superposição de fluxos com duração de cauda pesada (Pareto α < 2) |
| Mistura de aplicações | 12% de streams UDP (vídeo/voz) com taxa e duração log-normais; 60% dos fluxos no sentido servidor → cliente (download) |
| Congestionamento esporádico | picos noturnos ofertam ≈ 50–60 Mbit/s contra um gargalo de 50 Mbit/s |

Calibração padrão (`nao_uniforme`, 2 h): ≈ 6.300 fluxos; carga ofertada média ≈ 24 Mbit/s,
≈ 9 Mbit/s na "madrugada" e ≈ 48 Mbit/s no pico da "noite" (p95 ≈ 62 Mbit/s).

## Anomalias (ground truth)

Uma a cada ~15 min, posições sorteadas, com pelo menos 120 s "limpos" depois de cada uma:

| Tipo | Mecanismo | Assinatura esperada |
|---|---|---|
| `flash_crowd` | λ extra = 4·λ_pico de fluxos curtos por 90–150 s | ↑ novos fluxos, ↑ fluxos ativos, ↑ utilização |
| `ddos_udp` | 4 fluxos UDP somando 2× o gargalo, 60–90 s | utilização ≈ 1, ↑↑ descartes, ↑ RTT e perda |
| `gargalo_reduzido` | API REST: `max-limit` cai para 30% por 120–180 s | ↓ limite, ↑ utilização relativa, ↑ fila |
| `latencia_alta` | `tc netem delay 120ms 30ms` nos servidores, 100–140 s | ↑↑ RTT e jitter sem mudança de vazão |
| `perda_pacotes` | `tc netem loss 3%` nos servidores, 100–140 s | ↑ perda na sonda, ↑ retransmissões TCP |
| `falha_link` | API REST: `ether3` desabilitada por 15–30 s | vazão → 0, perda 100%, fluxos com erro |

As anomalias de infraestrutura são aplicadas pela **API de gerência do roteador**, o mesmo
mecanismo que um sistema de self-management usaria para reagir, o que fecha o ciclo
medição → decisão → ação proposto no projeto. Observação: uma anomalia sorteada na "madrugada"
tem efeito pequeno (a carga já é baixa), o que é realista e torna o problema de detecção mais
interessante.

## Linha de base uniforme

O perfil `uniforme` mantém 3 fluxos TCP de 10 Mbit/s e 1 UDP de 5 Mbit/s ininterruptos (≈ 70% do
gargalo), sem anomalias. A comparação usa CV, razão pico/média, assimetria e índice de dispersão
das chegadas.
