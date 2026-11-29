"""Checklist automático da topologia (rodar no nó col):  pibic verificar"""
import json
import re
import sys

from . import config, remoto
from .roteador import RouterOS

OK, FALHA, AVISO = "\033[32mOK\033[0m", "\033[31mFALHA\033[0m", "\033[33mAVISO\033[0m"
resultados = []


def item(nome, estado, detalhe=""):
    resultados.append((nome, estado))
    print(f"  [{estado}] {nome}" + (f" — {detalhe}" if detalhe else ""))


def verificar_roteador():
    print("\n1) Roteador R1 (API REST)")
    ros = RouterOS({"timeout_s": 3})
    try:
        rec = ros.recursos()
        rec = rec[0] if isinstance(rec, list) else rec
        item("API REST respondendo", OK, f"RouterOS {rec.get('version')}, CPU {rec.get('cpu-load')}%")
    except Exception as exc:
        item("API REST respondendo", FALHA, f"{exc}. Confira r1.rsc (usuário pibic, serviço www) e o cabo do ether1")
        return None
    try:
        lic = ros.licenca()
        lic = lic[0] if isinstance(lic, list) else lic
        nivel = lic.get("level", "?")
        if nivel == "free":
            item("licença do CHR", FALHA, "nível 'free' = 1 Mbit/s por interface! Ative o trial (docs/02)")
        else:
            item("licença do CHR", OK, f"nível {nivel}")
    except Exception as exc:
        item("licença do CHR", AVISO, str(exc))
    try:
        ifs = {i["name"]: i for i in ros.interfaces()}
        for nome in (config.IF_MGMT, config.IF_LAN_CLIENTES, config.IF_LAN_SERVIDORES):
            run = ifs.get(nome, {}).get("running") == "true"
            item(f"interface {nome} ativa", OK if run else FALHA, "" if run else "sem link: confira o cabo no GNS3")
        fila = ros.fila()
        item("fila 'gargalo'", OK if fila else FALHA, fila[0].get("max-limit") if fila else "não existe: rode r1.rsc")
    except Exception as exc:
        item("leitura de interfaces/fila", FALHA, str(exc))
    return ros


def verificar_nos():
    print("\n2) Nós (SSH pela rede de gerência)")
    vivos = []
    for no, d in config.NOS.items():
        if d["papel"] in ("roteador", "coletor"):
            continue
        try:
            r = remoto.executar(no, "hostname; ip -4 -o addr show dev eth1 | awk '{print $4}'", timeout=10)
            host, ip = (r.stdout.split() + ["", ""])[:2]
            esperado = f"{d['dados']}/{config.DADOS_PREFIXO}"
            item(f"{no}: SSH e IP de dados", OK if ip == esperado else FALHA,
                 f"hostname={host} eth1={ip or 'sem IP'} (esperado {esperado})")
            vivos.append(no)
        except Exception as exc:
            item(f"{no}: SSH", FALHA, f"{str(exc).splitlines()[-1]} — o nó está ligado e com o nome certo?")
    return vivos


def verificar_plano_dados(vivos):
    print("\n3) Plano de dados (ping através do R1)")
    for cli in [n for n in vivos if config.NOS[n]["papel"] == "cliente"]:
        for srv in [n for n in vivos if config.NOS[n]["papel"] == "servidor"]:
            r = remoto.executar(cli, f"ping -c 3 -W 1 -q {config.ip_dados(srv)}", timeout=15, verificar=False)
            m = re.search(r"(\d+)% packet loss", r.stdout)
            perda = int(m.group(1)) if m else 100
            rtt = re.search(r"= [\d.]+/([\d.]+)/", r.stdout)
            item(f"{cli} -> {srv}", OK if perda == 0 else FALHA,
                 f"perda {perda}%" + (f", RTT médio {rtt.group(1)} ms" if rtt else ""))


def verificar_servidores(vivos):
    print("\n4) Servidores iperf3 e netem")
    for srv in [n for n in vivos if config.NOS[n]["papel"] == "servidor"]:
        r = remoto.executar(srv, "pgrep -c -x iperf3", verificar=False)
        n = int(r.stdout.strip() or 0)
        if n < len(config.PORTAS_IPERF):
            remoto.executar(srv, "/usr/local/bin/pibic-iperf-servidores iniciar", timeout=30, verificar=False)
            n = int(remoto.executar(srv, "pgrep -c -x iperf3", verificar=False).stdout.strip() or 0)
        item(f"{srv}: instâncias iperf3", OK if n >= len(config.PORTAS_IPERF) else FALHA, f"{n} rodando")
        r = remoto.executar(srv, f"tc qdisc replace dev {config.IF_DADOS} root netem {config.NETEM_BASE} && "
                                 f"tc qdisc show dev {config.IF_DADOS}", verificar=False)
        item(f"{srv}: netem", OK if "netem" in r.stdout else FALHA,
             r.stdout.strip() or r.stderr.strip() + " (na GNS3 VM: sudo modprobe sch_netem)")


def verificar_vazao(vivos):
    print("\n5) Vazão rápida (iperf3 TCP 5 s, cli1 -> srv1, com gargalo)")
    if not {"cli1", "srv1"} <= set(vivos):
        item("vazão", AVISO, "cli1/srv1 indisponíveis")
        return
    r = remoto.executar("cli1", f"iperf3 -c {config.ip_dados('srv1')} -p {config.PORTAS_IPERF[-1]} "
                                f"-B {config.ip_dados('cli1')} -t 5 -J", timeout=30, verificar=False)
    try:
        bps = json.loads(r.stdout)["end"]["sum_received"]["bits_per_second"]
    except (ValueError, KeyError):
        item("vazão", FALHA, (r.stdout or r.stderr)[:200])
        return
    mbps = bps / 1e6
    if mbps < 2:
        item("vazão", FALHA, f"{mbps:.2f} Mbit/s — típico da licença free do CHR (1 Mbit/s)")
    elif mbps < 20:
        item("vazão", AVISO, f"{mbps:.1f} Mbit/s — abaixo do esperado (KVM ativo na GNS3 VM?)")
    else:
        item("vazão", OK, f"{mbps:.1f} Mbit/s (gargalo configurado: {config.GARGALO_PADRAO})")


def main():
    print("Verificação do laboratório PIBIC")
    verificar_roteador()
    vivos = verificar_nos()
    if vivos:
        verificar_plano_dados(vivos)
        verificar_servidores(vivos)
        verificar_vazao(vivos)
    falhas = [n for n, e in resultados if e == FALHA]
    print(f"\n{len(resultados) - len(falhas)}/{len(resultados)} itens OK")
    if falhas:
        print("Corrija as falhas acima antes de rodar experimentos.")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
