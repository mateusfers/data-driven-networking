"""Sonda ativa de RTT/perda: ping a cada 200 ms atravessando o gargalo.

Roda em um cliente (ex.: cli1 -> srv1) e grava rtt_<origem>.csv com:
  ts (epoch do envio/recebimento, do próprio ping -D), seq, rtt_ms, evento
evento = 'resposta' ou 'sem_resposta' (pacote sem resposta dentro de 1 s).
"""
import argparse
import csv
import os
import re
import signal
import subprocess
import sys
import threading
import time

from . import config

RE_RESP = re.compile(r"^\[(\d+\.\d+)\].*icmp_seq=(\d+).*time=([\d.]+)\s*ms")
RE_SEM = re.compile(r"^\[(\d+\.\d+)\].*no answer yet for icmp_seq=(\d+)")


def executar(origem, destino_ip, t_fim, saida, intervalo=0.2):
    os.makedirs(saida, exist_ok=True)
    caminho = os.path.join(saida, f"rtt_{origem}.csv")
    cmd = ["ping", "-D", "-O", "-n", "-i", str(intervalo), "-W", "1", destino_ip]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)

    def encerrar(*_):
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)

    signal.signal(signal.SIGTERM, encerrar)
    # o ping pode bufferizar a saída quando não está num terminal; por isso o
    # término é por timer (os timestamps vêm do próprio ping -D, então o
    # buffer não afeta a precisão).
    timer = threading.Timer(max(0.0, t_fim - time.time()), encerrar)
    timer.daemon = True
    timer.start()
    n = 0
    with open(caminho, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "origem", "destino", "seq", "rtt_ms", "evento"])
        for linha in proc.stdout:
            m = RE_RESP.search(linha)
            if m:
                w.writerow([m.group(1), origem, destino_ip, m.group(2), m.group(3), "resposta"])
                n += 1
            else:
                m = RE_SEM.search(linha)
                if m:
                    w.writerow([m.group(1), origem, destino_ip, m.group(2), "", "sem_resposta"])
    proc.wait()
    timer.cancel()
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origem", default=os.uname().nodename)
    ap.add_argument("--destino", required=True, help="nome do nó (ex.: srv1) ou IP")
    ap.add_argument("--fim", type=float, help="epoch de término")
    ap.add_argument("--duracao", type=float, default=60)
    ap.add_argument("--saida", default=config.TRABALHO_DIR)
    a = ap.parse_args()
    destino = config.ip_dados(a.destino) if a.destino in config.NOS else a.destino
    t_fim = a.fim or (time.time() + a.duracao)
    n = executar(a.origem, destino, t_fim, a.saida)
    print(f"[sonda] {n} respostas gravadas")
    sys.exit(0)


if __name__ == "__main__":
    main()
