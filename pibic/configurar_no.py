"""Configura IPs e rotas do container de acordo com o nome do nó no GNS3.

Executado automaticamente pelo /usr/local/bin/pibic-start quando o nó liga.
Também pode ser rodado à mão:  python3 -m pibic.configurar_no cli1
"""
import os
import subprocess
import sys
import time

from . import config


def sh(cmd, ignorar_erro=False):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0 and not ignorar_erro:
        print(f"  [erro] {cmd}\n         {r.stderr.strip()}")
    return r


def esperar_interface(nome, timeout=30):
    fim = time.time() + timeout
    while time.time() < fim:
        if os.path.exists(f"/sys/class/net/{nome}"):
            return True
        time.sleep(0.5)
    return False


def configurar(no):
    if no not in config.NOS or config.NOS[no]["papel"] == "roteador":
        print(f"[pibic] nó '{no}' não está no inventário. Nomes válidos: "
              f"{', '.join(n for n in config.NOS if n != 'r1')}")
        print("[pibic] renomeie o nó no GNS3 (botão direito > Change hostname) e reinicie-o.")
        return False

    info = config.NOS[no]
    print(f"[pibic] configurando {no} ({info['papel']})")

    # eth0 = gerência (switch ligado ao nó NAT)
    if not esperar_interface("eth0"):
        print("[pibic] eth0 não apareceu: confira se o nó tem adaptadores e cabos.")
        return False
    sh("ip addr flush dev eth0", ignorar_erro=True)
    sh(f"ip addr add {info['mgmt']}/{config.MGMT_PREFIXO} dev eth0")
    sh("ip link set eth0 up")
    sh(f"ip route replace default via {config.MGMT_GATEWAY} dev eth0")

    # eth1 = dados (LAN de clientes ou de servidores)
    if info.get("dados"):
        if not esperar_interface(config.IF_DADOS):
            print(f"[pibic] {config.IF_DADOS} não apareceu: o template precisa de 2 adaptadores.")
            return False
        d = config.IF_DADOS
        sh(f"ip addr flush dev {d}", ignorar_erro=True)
        sh(f"ip addr add {info['dados']}/{config.DADOS_PREFIXO} dev {d}")
        sh(f"ip link set {d} up")
        sh(f"ip route replace {config.REDE_DADOS} via {info['gw']} dev {d}")
        # Sem offloads, o tc/netem e o shaping se comportam como num enlace real.
        sh(f"ethtool -K {d} tso off gso off gro off", ignorar_erro=True)

    with open("/etc/resolv.conf", "w") as f:
        f.writelines(f"nameserver {ip}\n" for ip in config.DNS)

    # /etc/hosts com os nomes de gerência e de dados de todos os nós
    linhas = [l for l in open("/etc/hosts").read().splitlines() if "# pibic" not in l]
    for nome, d in config.NOS.items():
        linhas.append(f"{d['mgmt']}\t{nome}\t# pibic")
        if d.get("dados"):
            linhas.append(f"{d['dados']}\t{nome}-dados\t# pibic")
    try:
        with open("/etc/hosts", "w") as f:
            f.write("\n".join(linhas) + "\n")
    except OSError:
        pass  # alguns runtimes montam /etc/hosts como somente leitura

    os.makedirs(config.TRABALHO_DIR, exist_ok=True)
    os.makedirs(config.DADOS_DIR, exist_ok=True)
    print(sh("ip -br addr", ignorar_erro=True).stdout)
    return True


if __name__ == "__main__":
    nome = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PIBIC_NO") or os.uname().nodename
    sys.exit(0 if configurar(nome) else 1)
