# Histórico do projeto

Registro cronológico de como o laboratório chegou à forma atual. Serve de base
para os relatórios e para quem for reproduzir o trabalho.

## Cronograma (ficha de acompanhamento, reunião de 22/09/2026)

| Mês | Objetivo | Entregável |
|---|---|---|
| 1 – Fundamentação | Data-Driven Networking, Self-Management, SDN, telemetria, ML em redes; levantamento bibliográfico | Relatório de estudo (5–8 páginas) + 5–10 artigos |
| 2 – Ambiente experimental | GNS3/EVE-NG, topologia inicial, padrões de tráfego com iPerf3 | Topologia funcional, scripts/configurações, documentação de reprodução |
| 3 – Telemetria e dados | Coleta de telemetria, armazenamento, primeira análise em Python/Pandas (principais métricas estatísticas), simulação de tráfego real (não uniforme) | Primeiro dataset de telemetria + notebook/script com análise exploratória e gráficos |

## Mês 1 – Fundamentação (concluído)

Relatório de estudo cobrindo: limites dos modelos fechados; SDN e suas
limitações (ação de baixo nível, falta de visão preditiva); redes autônomas
(Feamster & Rexford, 2017); Knowledge-Defined Networking e os quatro planos
(Mestres et al., 2017); telemetria e a transição de SNMP/polling para MDT por
streaming (RFC 9232); ML para detecção de anomalias (Wang et al., 2021) e ZSM
(Gallego-Madrid et al., 2022). Lacuna identificada para o projeto: aplicar a
filosofia do Plano de Conhecimento em redes tradicionais (não SDN), por APIs de
gerenciamento.

## Mês 2 – primeira versão (WSL2, novembro/2026) – substituída

- VMware Workstation e VirtualBox falharam no Windows 11 (VT-x/EPT bloqueado,
  sem KVM). A saída adotada foi o GNS3 sobre Ubuntu no WSL2.
- Topologia: Alpine cliente (192.168.1.10) – MikroTik CHR – Alpine servidor
  (192.168.20.10). IPs configurados à mão, sem persistência.
- iPerf3 3.22 estático levado aos Alpine por uma ISO montada como CD-ROM.
- Resultado: ping 4/4 sem perda; TCP de 30 s com **0,983 Mbit/s** no receptor,
  420 retransmissões, RTT médio 127,5 ms; 514 TX-queue-drops na ether1.
- Próximos passos apontados: persistir IPs, testes de anomalia (TCP paralelo,
  UDP), script Python lendo a API do MikroTik.

### O que se descobriu depois

- A vazão de ~1 Mbit/s não era limitação da topologia: é o teto da **licença
  Free do CHR (1 Mbit/s por interface)**. Os 420 retransmissões e os 514
  descartes de fila são consequência direta desse limitador.
- O bloqueio do VT-x no Windows 11 vinha da VBS mantida ativa pelo cenário
  `DeviceGuard\Scenarios\WindowsHello`; ver `01-ambiente-vmware.md`.

## Apontamentos do orientador para a continuação

1. Migrar o laboratório para o **VMware Workstation Pro**.
2. Gerar **tráfego realista, não uniforme**.

## Mês 2 refeito + Mês 3 (dezembro/2026)

- Windows em "modo laboratório" (VBS desligada) → GNS3 VM 2.2.61 no VMware Pro
  com KVM aninhado (8 GB, 6 vCPUs).
- CHR 7.25.2 com licença trial `p-unlimited` (sem o teto de 1 Mbit/s); gargalo
  controlado de 50 Mbit/s numa fila simples, alterável pela API REST.
- Hosts em containers Alpine 3.22 (imagem `pibic-node`), que se configuram
  sozinhos pelo nome do nó: IPs e rotas persistentes, iperf3 do repositório
  oficial, chaves SSH geradas no próprio laboratório.
- Rede de gerência fora de banda (192.168.122.0/24) separada do plano de dados
  (10.0.1.0/24 clientes, 10.0.2.0/24 servidores), para a telemetria não
  disputar banda com o tráfego medido.
- Telemetria por API REST do RouterOS a 1 Hz (interfaces, fila, CPU/memória) +
  sonda de RTT a 5 Hz; cenário de tráfego não uniforme com seis anomalias
  rotuladas; dataset de 1 s consolidado em pandas.
- Execução noturna sem intervenção: `pibic noite` (ver `03-experimentos.md`).

## Execuções registradas

Cada bateria executada fica em `execucoes/<id>/` com logs, `noite.json`,
manifestos e os datasets consolidados. A tabela abaixo é atualizada a cada
execução.

| Bateria | Data | Etapas | Situação |
|---|---|---|---|
| noite_20261211_230407 | 11/12/2026 23:04 – 12/12 01:50 | verificar → mes2 → teste → nao_uniforme → uniforme | concluída, todas as etapas com código 0 ([catálogo](../execucoes/noite_20261211_230407/CATALOGO.md)) |

### 11/12/2026 – primeira montagem real

- Licença do CHR ativada (`p-unlimited`, renovação em 10/01/2027).
- Descoberto que o nó NAT do GNS3 VM entrega 192.168.42.0/24 por DHCP; o R1
  passou a ser o gateway/NAT da rede de gerência (ver `02-topologia-gns3.md`).
- `pibic verificar`: 19/19 itens OK. API REST do RouterOS 7.25.2, quatro nós
  com SSH e IPs de dados configurados automaticamente, ping cliente→servidor
  com 0% de perda e RTT médio de 1,2–1,8 ms, 30 instâncias iperf3 por
  servidor, netem base ativo, **vazão TCP de 50,0 Mbit/s** com o gargalo de
  50M – contra 0,983 Mbit/s no Mês 2 original, limitado pela licença Free.


### 12/12/2026 – resultados da primeira bateria

- **Mês 2 refeito:** sem limite, TCP de 1 fluxo a 637 Mbit/s (4 paralelos: 702 Mbit/s); com
  o gargalo de 50 Mbit/s, TCP a 51,1 Mbit/s, UDP de 80 Mbit/s entregue a 49,2 Mbit/s com
  38% de perda, e dois TCP concorrentes dividindo o enlace (25,6 + 23,6 Mbit/s).
- **Mês 3 (não uniforme, 2 h):** 6279 fluxos (6189 ok; 73 dos 90 com erro/timeout ocorreram
  durante `ddos_udp`, `falha_link` ou `latencia_alta`), 6921 amostras de telemetria sem
  nenhuma falha de requisição, ~34,4 mil medições de RTT por sonda.
- **Salto de relógio da GNS3 VM.** A cada ~62–67 s, coletor e as duas sondas ficam *ao mesmo
  tempo* de 1 a 7 s sem registro (94 ocorrências em 2 h; durações em "dente de serra" que
  diminuem ~0,5 s a cada ocorrência). Os contadores do roteador mostram que nesses intervalos
  passa só ~1 s de tráfego, e entre os saltos o shaper do R1 e o iperf3 concordam (51,1 ×
  51,06 Mbit/s). Conclusão: é o relógio/agendamento da VM (salto do relógio ou pausa da VM
  inteira), não perda de telemetria nem efeito de rede. Tratamento adotado: a taxa da
  amostra seguinte usa o intervalo nominal de 1 s, os segundos sem observação ficam marcados
  em `lacuna_relogio` (3,8% do experimento principal) e não são interpolados. Diagnóstico
  pendente para a próxima bateria: registrar `chronyc tracking`/`timedatectl` na GNS3 VM e o
  log de NTP do R1, e testar com a sincronização de horário do VMware Tools desativada.
