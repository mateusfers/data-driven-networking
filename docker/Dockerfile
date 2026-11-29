# Imagem única para todos os hosts do laboratório (cli1, cli2, srv1, srv2, col).
# Base Alpine Linux, como nos meses anteriores, já com iperf3, Python e ferramentas.
#
# Construir dentro da GNS3 VM (a partir da raiz do repositório):
#   docker build -t pibic-node:latest -f docker/Dockerfile .
FROM alpine:3.22

RUN apk add --no-cache \
        bash coreutils procps tzdata curl ca-certificates \
        python3 py3-requests \
        iperf3 iproute2 iputils ethtool tcpdump \
        openssh-server openssh-client \
    && (apk add --no-cache iproute2-tc || true) \
    && command -v tc >/dev/null && command -v iperf3 >/dev/null && command -v ping >/dev/null

ENV TZ=America/Fortaleza

# SSH de laboratório: a mesma chave é autorizada em todos os nós, então o
# coletor/orquestrador acessa cli/srv sem senha. Uso restrito ao laboratório.
RUN ssh-keygen -A \
    && mkdir -p /root/.ssh && chmod 700 /root/.ssh \
    && ssh-keygen -q -t ed25519 -N "" -C pibic-lab -f /root/.ssh/id_ed25519 \
    && cp /root/.ssh/id_ed25519.pub /root/.ssh/authorized_keys \
    && chmod 600 /root/.ssh/authorized_keys \
    && printf 'Host *\n  StrictHostKeyChecking no\n  UserKnownHostsFile /dev/null\n  LogLevel ERROR\n' > /root/.ssh/config \
    && sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config \
    && echo 'root:pibic' | chpasswd

COPY pibic /opt/pibic/app/pibic
COPY docker/pibic-start.sh /usr/local/bin/pibic-start
COPY docker/pibic-iperf-servidores.sh /usr/local/bin/pibic-iperf-servidores
COPY docker/pibic.sh /usr/local/bin/pibic
RUN chmod +x /usr/local/bin/pibic-start /usr/local/bin/pibic-iperf-servidores /usr/local/bin/pibic \
    && mkdir -p /opt/pibic/data /opt/pibic/work \
    && echo 'export PYTHONPATH=/opt/pibic/app PYTHONUNBUFFERED=1' > /etc/profile.d/pibic.sh

ENV PYTHONPATH=/opt/pibic/app PYTHONUNBUFFERED=1
WORKDIR /opt/pibic
CMD ["/usr/local/bin/pibic-start"]
