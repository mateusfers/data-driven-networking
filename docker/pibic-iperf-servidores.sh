#!/bin/bash
# Gerencia os servidores iperf3 de um nó servidor (uma instância por porta,
# porque cada instância do iperf3 atende um teste por vez).
#   pibic-iperf-servidores iniciar | parar | status
PRIMEIRA=${PIBIC_PORTA_INICIAL:-5201}
ULTIMA=${PIBIC_PORTA_FINAL:-5230}
LOGDIR=/opt/pibic/work/iperf-servidor
IP_DADOS=$(ip -4 -o addr show dev eth1 2>/dev/null | awk '{print $4}' | cut -d/ -f1)

iniciar() {
  parar >/dev/null 2>&1
  mkdir -p "$LOGDIR"
  if [ -z "$IP_DADOS" ]; then
    echo "[iperf] eth1 sem IP; servidores não iniciados"; return 1
  fi
  for p in $(seq "$PRIMEIRA" "$ULTIMA"); do
    # --idle-timeout reinicia instâncias que travem após um cliente abortar
    iperf3 -s -D -p "$p" -B "$IP_DADOS" --idle-timeout 20 --logfile "$LOGDIR/porta_$p.log"
  done
  sleep 1
  echo "[iperf] $(pgrep -c iperf3) servidores iperf3 em $IP_DADOS:$PRIMEIRA-$ULTIMA"
}

parar() {
  pkill -x iperf3 && echo "[iperf] servidores parados"
}

status() {
  echo "[iperf] instâncias ativas: $(pgrep -c -x iperf3 || echo 0)"
  ss -ltn 2>/dev/null | awk 'NR==1 || /:52[0-9][0-9] /'
}

case "$1" in
  iniciar|start) iniciar ;;
  parar|stop) parar ;;
  status|"") status ;;
  *) echo "uso: $0 iniciar|parar|status"; exit 1 ;;
esac
