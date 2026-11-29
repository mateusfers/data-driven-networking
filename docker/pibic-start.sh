#!/bin/bash
# Ponto de entrada dos containers. O GNS3 executa este script depois de criar
# as interfaces eth0/eth1. O papel do nó vem do nome dado a ele no GNS3.
export PYTHONPATH=/opt/pibic/app PYTHONUNBUFFERED=1
NO="${PIBIC_NO:-$(hostname)}"

python3 -m pibic.configurar_no "$NO"

# Chaves de host geradas aqui (não ficam na imagem pública)
ssh-keygen -A >/dev/null 2>&1

# Chave do laboratório: o col gera (uma vez, no diretório persistente) e publica
# só a chave pública na rede de gerência; os outros nós a autorizam.
CHAVES=/opt/pibic/data/ssh
COL_IP=$(python3 -c "from pibic import config; print(config.NOS['col']['mgmt'])")
if [ "$NO" = "col" ]; then
  mkdir -p "$CHAVES" && chmod 700 "$CHAVES"
  [ -f "$CHAVES/id_ed25519" ] || ssh-keygen -q -t ed25519 -N "" -C "pibic-lab-$(date +%s)" -f "$CHAVES/id_ed25519"
  cp "$CHAVES/id_ed25519" "$CHAVES/id_ed25519.pub" /root/.ssh/ && chmod 600 /root/.ssh/id_ed25519
  mkdir -p /run/pibic-pub && cp "$CHAVES/id_ed25519.pub" /run/pibic-pub/
  (cd /run/pibic-pub && nohup python3 -m http.server 8099 --bind "$COL_IP" >/dev/null 2>&1 &)
else
  (for i in $(seq 1 120); do
     if curl -fsS --max-time 2 "http://$COL_IP:8099/id_ed25519.pub" -o /tmp/col.pub; then
       cat /tmp/col.pub > /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys
       break
     fi
     sleep 5
   done) &
fi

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
