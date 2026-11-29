"""Execução remota (SSH) entre os containers do laboratório.

Todos os nós usam a mesma imagem, que já traz uma chave SSH de laboratório
autorizada, então o coletor acessa os outros nós sem senha.
"""
import shlex
import subprocess

from . import config

SSH_OPTS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
            "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            "-o", "LogLevel=ERROR"]

PY = f"PYTHONPATH={config.APP_DIR} PYTHONUNBUFFERED=1 python3"


def executar(no, comando, timeout=60, verificar=True):
    """Roda `comando` no nó (via IP de gerência) e devolve o CompletedProcess."""
    alvo = f"root@{config.ip_mgmt(no)}"
    r = subprocess.run(["ssh", *SSH_OPTS, alvo, comando],
                       capture_output=True, text=True, timeout=timeout)
    if verificar and r.returncode != 0:
        raise RuntimeError(f"[{no}] falhou: {comando}\n{r.stderr.strip()}")
    return r


def em_segundo_plano(no, comando, log):
    """Dispara um processo no nó que continua rodando depois que o SSH fecha."""
    cmd = f"mkdir -p {shlex.quote(str(_dir(log)))} && nohup sh -c {shlex.quote(comando)} > {shlex.quote(log)} 2>&1 < /dev/null &"
    return executar(no, cmd, timeout=15)


def enviar_arquivo(no, local, remoto):
    with open(local, "rb") as f:
        r = subprocess.run(["ssh", *SSH_OPTS, f"root@{config.ip_mgmt(no)}",
                            f"mkdir -p {shlex.quote(str(_dir(remoto)))} && cat > {shlex.quote(remoto)}"],
                           stdin=f, capture_output=True, timeout=30)
    if r.returncode != 0:
        raise RuntimeError(f"[{no}] não consegui enviar {local}: {r.stderr.decode().strip()}")


def baixar_diretorio(no, remoto, local):
    r = subprocess.run(["scp", *SSH_OPTS, "-r", "-q",
                        f"root@{config.ip_mgmt(no)}:{remoto}/.", local],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"[{no}] não consegui copiar {remoto}: {r.stderr.strip()}")


def _dir(caminho):
    return caminho.rsplit("/", 1)[0] if "/" in caminho else "."
