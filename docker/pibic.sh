#!/bin/bash
# Atalho de linha de comando:  pibic <comando> [opções]
export PYTHONPATH=/opt/pibic/app PYTHONUNBUFFERED=1
cmd="$1"; shift || true
case "$cmd" in
  verificar)    exec python3 -m pibic.verificar "$@" ;;
  mes2)         exec python3 -m pibic.mes2 "$@" ;;
  experimento)  exec python3 -m pibic.orquestrador "$@" ;;
  noite)        exec python3 -m pibic.noite "$@" ;;
  cenario)      exec python3 -m pibic.gerar_cenario "$@" ;;
  coletor)      exec python3 -m pibic.coletor_telemetria "$@" ;;
  config)       exec python3 -m pibic.configurar_no "$@" ;;
  runs)         ls -lh /opt/pibic/data/runs 2>/dev/null || echo "nenhum experimento ainda" ;;
  ajuda|help|"")
    cat <<'EOF'
Comandos (rode no nó col, exceto 'config'):
  pibic verificar                         testa SSH, API REST, licença, iperf3, rotas e netem
  pibic mes2 [--sem-gargalo]              bateria do Mês 2 (ping, TCP, TCP paralelo, UDP, reverso)
  pibic experimento --perfil PERFIL       experimento completo do Mês 3
        perfis: teste (5 min), nao_uniforme (2 h), uniforme (30 min)
        opções: --duracao S  --semente N  --gargalo 50M/50M  --sem-anomalias
  pibic cenario --perfil PERFIL --saida x.json   só gera o cenário (sem executar)
  pibic coletor --duracao S --saida DIR   só coleta telemetria do roteador
  pibic noite [--pular-teste]             bateria completa sem intervenção (~3 h 10 min):
                                          verificar, mes2, teste, nao_uniforme, uniforme
  pibic runs                              lista os experimentos salvos
  pibic config [no]                       reaplica IP/rotas deste nó
EOF
    ;;
  *) echo "comando desconhecido: $cmd (use 'pibic ajuda')"; exit 1 ;;
esac
