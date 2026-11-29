#!/bin/bash
# Ponto de entrada dos containers. O GNS3 executa este script depois de criar
# as interfaces eth0/eth1. O papel do nó vem do nome dado a ele no GNS3.
export PYTHONPATH=/opt/pibic/app PYTHONUNBUFFERED=1
NO="${PIBIC_NO:-$(hostname)}"

python3 -m pibic.configurar_no "$NO"

/usr/sbin/sshd -e 2>/dev/null || echo "[pibic] aviso: sshd não iniciou"

case "$NO" in
  srv*) pibic-iperf-servidores iniciar ;;
esac

cat <<EOF

=====================================================================
 PIBIC Data-Driven Networking  |  nó: $NO
   pibic verificar            -> testa a topologia inteira (rode no col)
   pibic mes2                 -> bateria de testes básicos (Mês 2)
   pibic experimento --perfil nao_uniforme   -> experimento do Mês 3
   pibic ajuda                -> todos os comandos
=====================================================================
EOF

cd /opt/pibic || exit 1
exec /bin/bash -l
