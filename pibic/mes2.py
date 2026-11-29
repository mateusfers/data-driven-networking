"""Bateria do Mês 2 refeita no novo ambiente (rodar no nó col):  pibic mes2

Reproduz o teste do relatório anterior (TCP 30 s com -J) e acrescenta
padrões diferentes de tráfego, com a telemetria do roteador coletada em
paralelo e sincronizada (corrige a ressalva do Mês 2 sobre coletas isoladas).

Fases: 'capacidade' (fila do gargalo sem limite) e 'gargalo' (50M/50M).
Cada teste grava o JSON completo do iperf3 e uma linha em testes.csv com os
horários de início/fim, para cruzar com a telemetria.
"""
import argparse
import csv
import json
import os
import re
import tarfile
import threading
import time

from . import config, remoto
from .coletor_telemetria import Coletor
from .executor_trafego import resumir
from .roteador import RouterOS

DUR = 30
TESTES = [
    # nome, descrição, [(cliente, servidor, opções extras)]
    ("tcp_30s", "TCP 1 fluxo, 30 s (mesmo teste do relatório anterior)", [("cli1", "srv1", [])]),
    ("tcp_paralelo_4", "TCP com 4 fluxos paralelos (-P 4)", [("cli1", "srv1", ["-P", "4"])]),
    ("tcp_reverso", "TCP servidor -> cliente (-R, download)", [("cli1", "srv1", ["-R"])]),
    ("udp_10M", "UDP a 10 Mbit/s (abaixo do gargalo)", [("cli1", "srv1", ["-u", "-b", "10M"])]),
    ("udp_80M", "UDP a 80 Mbit/s (acima do gargalo: perda esperada)", [("cli1", "srv1", ["-u", "-b", "80M"])]),
    ("tcp_concorrente", "2 TCP simultâneos (cli1->srv1 e cli2->srv2) disputando o gargalo",
     [("cli1", "srv1", []), ("cli2", "srv2", [])]),
]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ping(origem, destino_ip):
    r = remoto.executar(origem, f"ping -c 4 -W 1 {destino_ip}", timeout=20, verificar=False)
    m = re.search(r"(\d+) packets transmitted, (\d+) received", r.stdout)
    rtt = re.search(r"= ([\d.]+)/([\d.]+)/([\d.]+)", r.stdout)
    return {"origem": origem, "destino": destino_ip,
            "enviados": int(m.group(1)) if m else 4, "recebidos": int(m.group(2)) if m else 0,
            "rtt_min_ms": float(rtt.group(1)) if rtt else None,
            "rtt_medio_ms": float(rtt.group(2)) if rtt else None,
            "rtt_max_ms": float(rtt.group(3)) if rtt else None}


def rodar_iperf(cli, srv, extras, porta, saida_json):
    cmd = (f"iperf3 -c {config.ip_dados(srv)} -p {porta} -B {config.ip_dados(cli)} "
           f"-t {DUR} -J {' '.join(extras)}")
    r = remoto.executar(cli, cmd, timeout=DUR + 30, verificar=False)
    with open(saida_json, "w") as f:
        f.write(r.stdout)
    res, _ = resumir(r.stdout)
    return cmd, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--so-gargalo", action="store_true", help="pula a fase sem limite")
    a = ap.parse_args()

    run_id = f"{time.strftime('%Y%m%d_%H%M%S')}_mes2"
    saida = os.path.join(config.DADOS_DIR, "runs", run_id)
    os.makedirs(os.path.join(saida, "iperf3"), exist_ok=True)
    ros = RouterOS()
    rec = ros.recursos()

    for srv in config.nos_por_papel("servidor"):
        remoto.executar(srv, "/usr/local/bin/pibic-iperf-servidores iniciar", timeout=30)
        remoto.executar(srv, f"tc qdisc del dev {config.IF_DADOS} root 2>/dev/null; true")  # sem netem no Mês 2

    coletor = Coletor(saida)
    th = coletor.iniciar_thread()
    time.sleep(5)

    log("testes de conectividade (4 pacotes cada)")
    pings = [ping("cli1", config.NOS["cli1"]["gw"]), ping("srv1", config.NOS["srv1"]["gw"]),
             ping("cli1", config.ip_dados("srv1")), ping("cli2", config.ip_dados("srv2"))]
    for p in pings:
        log(f"  {p['origem']} -> {p['destino']}: {p['recebidos']}/{p['enviados']}  RTT médio {p['rtt_medio_ms']} ms")

    fases = [("gargalo", config.GARGALO_PADRAO)]
    if not a.so_gargalo:
        fases.insert(0, ("capacidade", "0/0"))

    linhas = []
    try:
        for fase, limite in fases:
            ros.definir_gargalo(limite)
            log(f"fase '{fase}' (max-limit {limite})")
            time.sleep(3)
            for nome, desc, fluxos in TESTES:
                ini = time.time()
                resultados = [None] * len(fluxos)

                def alvo(i, cli, srv, extras):
                    arq = os.path.join(saida, "iperf3", f"{fase}_{nome}_{cli}.json")
                    resultados[i] = rodar_iperf(cli, srv, extras, config.PORTAS_IPERF[i], arq)

                ths = [threading.Thread(target=alvo, args=(i, *fl)) for i, fl in enumerate(fluxos)]
                for t in ths:
                    t.start()
                for t in ths:
                    t.join()
                fim = time.time()
                for (cli, srv, _), (cmd, res) in zip(fluxos, resultados):
                    linha = {"fase": fase, "teste": nome, "descricao": desc, "cliente": cli, "servidor": srv,
                             "comando": cmd, "inicio_ts": round(ini, 3), "fim_ts": round(fim, 3), **res}
                    linhas.append(linha)
                    mbps = (res.get("bps_recebido") or res.get("bps_enviado") or 0) / 1e6
                    log(f"  {nome:<16} {cli}->{srv}: {res['status']}  {mbps:7.2f} Mbit/s  "
                        f"retx={res.get('retransmissoes')}  perda={res.get('perda_pct')}")
                time.sleep(5)
    finally:
        ros.definir_gargalo(config.GARGALO_PADRAO)
        time.sleep(5)
        coletor.parar()
        th.join(timeout=5)

    campos = list(dict.fromkeys(k for l in linhas for k in l))
    with open(os.path.join(saida, "testes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    with open(os.path.join(saida, "pings.json"), "w") as f:
        json.dump(pings, f, indent=2)
    with open(os.path.join(saida, "manifest.json"), "w") as f:
        json.dump({"run_id": run_id, "perfil": "mes2", "routeros": rec[0] if isinstance(rec, list) else rec,
                   "gargalo": config.GARGALO_PADRAO, "duracao_teste_s": DUR, "inventario": config.NOS,
                   "amostras_telemetria": coletor.amostras, "sintetico": False}, f, indent=2)
    pacote = f"{saida}.tar.gz"
    with tarfile.open(pacote, "w:gz") as tar:
        tar.add(saida, arcname=run_id)
    log(f"pronto: {pacote}")


if __name__ == "__main__":
    main()
