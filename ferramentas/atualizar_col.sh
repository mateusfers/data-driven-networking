#!/bin/sh
# Atualiza o código pibic do nó col direto do GitHub (sem reconstruir a imagem).
# Uso no console do col:
#   curl -fsSL https://raw.githubusercontent.com/mateusfers/data-driven-networking/main/ferramentas/atualizar_col.sh | sh
set -e
URL=https://github.com/mateusfers/data-driven-networking/archive/refs/heads/main.tar.gz
TMP=$(mktemp -d)
curl -fsSL "$URL" | tar xz -C "$TMP"
rm -rf /opt/pibic/app/pibic
cp -r "$TMP"/data-driven-networking-main/pibic /opt/pibic/app/pibic
cp "$TMP"/data-driven-networking-main/docker/pibic.sh /usr/local/bin/pibic && chmod +x /usr/local/bin/pibic
rm -rf "$TMP"
echo "código atualizado; a bateria noturna copia esta versão para os outros nós"
