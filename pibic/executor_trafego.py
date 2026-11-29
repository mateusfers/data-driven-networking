"""Executa, em um cliente, os fluxos do cenário que pertencem a ele.

Cada fluxo vira um processo iperf3 disparado no instante t0 + inicio_s.
Ao terminar, grava uma linha em fluxos_<no>.jsonl com o planejado, os horários
reais e o resumo do iperf3 (bytes, vazão, retransmissões, RTT, jitter, perda).
O JSON completo de cada fluxo vai comprimido para fluxos_brutos_<no>.jsonl.gz.
"""
import argparse
import gzip
import json
import os
import subprocess
import threading
import time

from . import config


def montar_comando(f, ip_cliente, ip_servidor):
    cmd = ["iperf3", "-c", ip_servidor, "-p", str(f["porta"]), "-B", ip_cliente,
           "-J", "--connect-timeout", "3000"]
    if f["proto"] == "udp":
        cmd += ["-u", "-b", str(f["taxa_bps"]), "-t", str(f["duracao_s"])]
    elif f.get("bytes"):
        cmd += ["-n", str(f["bytes"]), "-l", "16K"]   # bloco menor = tamanho mais fiel
    else:
        cmd += ["-t", str(f["duracao_s"]), "-b", str(f["taxa_bps"])]
    if f.get("reverso"):
        cmd.append("-R")
    return cmd


def resumir(saida_json):
    """Extrai as métricas principais do JSON do iperf3 (TCP ou UDP)."""
    try:
        j = json.loads(saida_json)
    except ValueError:
        return {"status": "erro", "erro": "saída não é JSON"}, None
    if j.get("error"):
        return {"status": "erro", "erro": j["error"][:200]}, j
    fim = j.get("end", {})
    proto = j.get("start", {}).get("test_start", {}).get("protocol", "TCP").upper()
    r = {"status": "ok"}
    env = fim.get("sum_sent") or fim.get("sum") or {}
    rec = fim.get("sum_received") or fim.get("sum") or {}
    r.update(bytes_enviados=env.get("bytes"), bytes_recebidos=rec.get("bytes"),
             bps_enviado=env.get("bits_per_second"), bps_recebido=rec.get("bits_per_second"),
             duracao_real_s=rec.get("seconds") or env.get("seconds"))
    if proto == "UDP":
        r.update(jitter_ms=rec.get("jitter_ms"), pacotes_perdidos=rec.get("lost_packets"),
                 pacotes=rec.get("packets") or env.get("packets"), perda_pct=rec.get("lost_percent"))
    else:
        r["retransmissoes"] = env.get("retransmits")
        streams = fim.get("streams") or [{}]
        snd = streams[0].get("sender", {})
        if snd.get("mean_rtt") is not None:
            r.update(rtt_medio_ms=snd["mean_rtt"] / 1000, rtt_min_ms=snd.get("min_rtt", 0) / 1000,
                     rtt_max_ms=snd.get("max_rtt", 0) / 1000)
    return r, j


class Executor:
    def __init__(self, cenario, no, t0, saida):
        self.no, self.t0, self.saida = no, t0, saida
        self.fluxos = [f for f in cenario["fluxos"] if f["cliente"] == no]
        self.ip = config.ip_dados(no)
        self.trava = threading.Lock()
        os.makedirs(saida, exist_ok=True)
        self.f_res = open(os.path.join(saida, f"fluxos_{no}.jsonl"), "a", buffering=1)
        self.f_bruto = gzip.open(os.path.join(saida, f"fluxos_brutos_{no}.jsonl.gz"), "at")
        self.ativos = []
        self.cont = {"ok": 0, "erro": 0, "timeout": 0}

    def _rodar(self, f):
        cmd = montar_comando(f, self.ip, config.ip_dados(f["servidor"]))
        limite = f["janela_s"] + 8
        ini = time.time()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=limite)
            res, bruto = resumir(p.stdout)
        except subprocess.TimeoutExpired:
            res, bruto = {"status": "timeout", "erro": f"excedeu {limite}s"}, None
        fim = time.time()
        reg = {k: f.get(k) for k in ("id", "tipo", "proto", "cliente", "servidor", "porta", "reverso",
                                      "bytes", "duracao_s", "taxa_bps", "anomalia", "inicio_s")}
        reg.update(inicio_plan_ts=round(self.t0 + f["inicio_s"], 3), inicio_real_ts=round(ini, 3),
                   fim_real_ts=round(fim, 3), atraso_inicio_ms=round((ini - self.t0 - f["inicio_s"]) * 1000, 1))
        reg.update(res)
        with self.trava:
            self.cont[res["status"]] = self.cont.get(res["status"], 0) + 1
            self.f_res.write(json.dumps(reg) + "\n")
            if bruto is not None:
                self.f_bruto.write(json.dumps({"id": f["id"], "iperf3": bruto}) + "\n")

    def executar(self):
        print(f"[executor] {self.no}: {len(self.fluxos)} fluxos, início em "
              f"{max(0, self.t0 - time.time()):.1f}s", flush=True)
        for i, f in enumerate(self.fluxos):
            espera = self.t0 + f["inicio_s"] - time.time()
            if espera > 0:
                time.sleep(espera)
            th = threading.Thread(target=self._rodar, args=(f,), daemon=True)
            th.start()
            self.ativos.append(th)
            if i % 200 == 0:
                self.ativos = [t for t in self.ativos if t.is_alive()]
                print(f"[executor] {i}/{len(self.fluxos)} disparados, {len(self.ativos)} ativos, {self.cont}", flush=True)
        for th in self.ativos:
            th.join()
        self.f_res.close()
        self.f_bruto.close()
        print(f"[executor] fim: {self.cont}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cenario", required=True)
    ap.add_argument("--t0", type=float, required=True, help="epoch de início do cenário")
    ap.add_argument("--no", default=os.uname().nodename)
    ap.add_argument("--saida", required=True)
    a = ap.parse_args()
    with open(a.cenario) as f:
        cenario = json.load(f)
    Executor(cenario, a.no, a.t0, a.saida).executar()


if __name__ == "__main__":
    main()
