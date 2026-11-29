#!/bin/bash
# Prepara a GNS3 VM para o laboratório (rodar como usuário gns3, dentro da GNS3 VM):
#   1) constrói a imagem dos hosts (ghcr.io/mateusfers/pibic-node:latest, só local)
#   2) baixa a imagem do MikroTik CHR estável para /opt/gns3/images/QEMU
#   3) confere KVM e netem
# Uso (pelo PowerShell do Windows:  ssh gns3@<ip-da-gns3-vm>, senha gns3):
#   git clone https://github.com/mateusfers/data-driven-networking ~/ddn; bash ~/ddn/ferramentas/preparar_gns3vm.sh
set -eo pipefail
REPO="$HOME/ddn"
IMAGEM="ghcr.io/mateusfers/pibic-node:latest"
DIR_QEMU=/opt/gns3/images/QEMU

if [ -d "$REPO/.git" ]; then git -C "$REPO" pull -q; else git clone -q https://github.com/mateusfers/data-driven-networking "$REPO"; fi
cd "$REPO"

echo "== [1/3] construindo a imagem dos nós ($IMAGEM) — alguns minutos"
docker build --network host -t "$IMAGEM" -f docker/Dockerfile . | tail -5

echo "== [2/3] MikroTik CHR"
VER=$(curl -fsSL https://upgrade.mikrotik.com/routeros/NEWESTa7.stable | awk '{print $1}')
mkdir -p "$DIR_QEMU"
ALVO="$DIR_QEMU/chr-$VER.img"
if [ -f "$ALVO" ]; then
  echo "já existe: $ALVO"
else
  curl -fL --progress-bar -o /tmp/chr.zip "https://download.mikrotik.com/routeros/$VER/chr-$VER.img.zip"
  rm -rf /tmp/chr && python3 -m zipfile -e /tmp/chr.zip /tmp/chr/
  mv /tmp/chr/chr-"$VER".img "$ALVO"
  rm -rf /tmp/chr /tmp/chr.zip
fi
ls -lh "$ALVO"

echo "== [3/3] verificações"
(kvm-ok 2>/dev/null || ls -l /dev/kvm) | head -2
lsmod | grep -q sch_netem && echo "netem: carregado" || echo "netem: será carregado sob demanda"
docker images "$IMAGEM" --format '{{.Repository}}:{{.Tag}}  {{.Size}}'
echo
echo "PRONTO. Imagem dos nós: $IMAGEM  |  RouterOS: chr-$VER.img"
echo "Pode fechar esta janela e avisar o Claude."
