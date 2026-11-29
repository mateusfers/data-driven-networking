"""Gera um experimento SINTÉTICO no mesmo formato de um experimento real.

SERVE APENAS PARA TESTAR o pipeline de consolidação e o notebook antes de ter
dados do laboratório. Os números vêm de um modelo de fluidos simplificado
(gargalo com partilha justa entre TCP, UDP sem controle de congestionamento,
fila pfifo, RTT = base + netem + atraso de fila) e NÃO podem ser usados em
relatórios como resultado experimental. O manifest leva "sintetico": true e o
notebook mostra um aviso quando lê um run assim.

    python ferramentas/gerar_dados_sinteticos.py --perfil nao_uniforme --saida dados_sinteticos
"""
import argparse
import csv
import json
import os
import random
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pibic import config, gerar_cenario  # noqa: E402

MSS = 1448 * 8  # bits


def alocar(demandas, capacidade):
    """Partilha max-min justa: devolve a vazão de cada fluxo (bits/s)."""
    servido = {k: 0.0 for k in demandas}
    restantes = {k: v for k, v in demandas.items() if v > 0}
    cap = capacidade
    while restantes and cap > 1e-6:
        quota = cap / len(restantes)
        satisfeitos = {k: v for k, v in restantes.items() if v <= quota}
        if not satisfeitos:
            for k in restantes:
                servido[k] += quota
            break
        for k, v in satisfeitos.items():
            servido[k] += v
            cap -= v
            del restantes[k]
    return servido


def simular(cenario, t0, rng):
    dur = cenario["duracao_s"]
    C0 = cenario["gargalo_bps"]
    anom = cenario["anomalias"]

    def anomalia_em(t):
        for a in anom:
            if a["inicio_s"] <= t < a["fim_s"]:
                return a
        return None

    fluxos = [dict(f, restante=(f["bytes"] or 0) * 8, enviado=0.0, perdido=0.0, fim=None, rtts=[], erro=False)
              for f in cenario["fluxos"]]
    cont = {n: dict(rx_byte=0, tx_byte=0, rx_packet=0, tx_packet=0, tx_queue_drop=0) for n in ("ether1", "ether2", "ether3")}
    fila = dict(bytes_down=0, bytes_up=0, pkts_down=0, pkts_up=0, dropped_down=0, dropped_up=0)
    linhas_if, linhas_fila, linhas_sis, linhas_rtt = [], [], [], []
    ativos, prox = [], 0
    seq = 0
    fila_ocup = {"down": 0.0, "up": 0.0}

    for t in range(-10, dur + 30):
        a = anomalia_em(t) if 0 <= t < dur else None
        cap = C0 * (a["parametros"]["fator"] if a and a["tipo"] == "gargalo_reduzido" else 1.0)
        link_ok = not (a and a["tipo"] == "falha_link")
        extra_rtt = (rng.gauss(120, 30) if a and a["tipo"] == "latencia_alta" else 0.0)
        perda_netem = 0.03 if a and a["tipo"] == "perda_pacotes" else 0.0

        while prox < len(fluxos) and fluxos[prox]["inicio_s"] < t + 1:
            ativos.append(fluxos[prox])
            prox += 1

        servido_dir = {}
        for direcao in ("down", "up"):     # down = para servidores; up = para clientes
            grupo = [f for f in ativos if (f["reverso"] if direcao == "up" else not f["reverso"])]
            dem_tcp, dem_udp = {}, {}
            for f in grupo:
                if f["proto"] == "udp":
                    dem_udp[f["id"]] = f["taxa_bps"]
                elif f["bytes"]:
                    dem_tcp[f["id"]] = min(f["restante"], 40e6)
                else:
                    dem_tcp[f["id"]] = f["taxa_bps"]
            c = cap if link_ok else 0.0
            tot_udp = sum(dem_udp.values())
            udp_serv = {k: (v * min(1.0, c * 0.95 / tot_udp) if tot_udp else 0) for k, v in dem_udp.items()}
            tcp_serv = alocar(dem_tcp, max(0.0, c - sum(udp_serv.values())) * 0.97)
            serv = {**udp_serv, **tcp_serv}
            ofertado = tot_udp + sum(dem_tcp.values())
            util = sum(serv.values()) / c if c else 1.0
            descarte_bits = (tot_udp - sum(udp_serv.values())) + 0.02 * max(0.0, sum(dem_tcp.values()) - sum(tcp_serv.values()))
            if not link_ok:
                descarte_bits = 0
            alvo = 100 * max(0.0, (util - 0.85) / 0.15) if c else 0
            fila_ocup[direcao] = 0.6 * fila_ocup[direcao] + 0.4 * min(100, alvo + rng.uniform(0, 4))
            servido_dir[direcao] = (sum(serv.values()), ofertado if link_ok else 0, descarte_bits, util)
            for f in grupo:
                s = serv.get(f["id"], 0)
                perda = s * perda_netem
                f["enviado"] += s - perda
                f["perdido"] += (f["taxa_bps"] - s if f["proto"] == "udp" else 0) + perda
                if f["bytes"]:
                    f["restante"] -= s - perda
                if not link_ok:
                    f["erro"] = True

        q_delay_ms = max(fila_ocup.values()) * 1500 * 8 / max(cap, 1e6) * 1000
        rtt_base = 0.6 + 10 + rng.gauss(0, 2) + q_delay_ms + extra_rtt
        for f in ativos:
            f["rtts"].append(max(0.3, rtt_base))

        # término dos fluxos
        for f in list(ativos):
            fim_t = (f["restante"] <= 0) if f["bytes"] else (t + 1 >= f["inicio_s"] + f["duracao_s"])
            if fim_t or t >= dur + 25:
                f["fim"] = t + 1 + rng.uniform(0, 0.3)
                ativos.remove(f)

        # contadores
        sd, od, dd, ud = servido_dir["down"]
        su, ou, du, uu = servido_dir["up"]
        def add(n, rx, tx, qd=0):
            c = cont[n]
            c["rx_byte"] += int(rx / 8); c["tx_byte"] += int(tx / 8)
            c["rx_packet"] += int(rx / MSS); c["tx_packet"] += int(tx / MSS); c["tx_queue_drop"] += int(qd)
        acks_d, acks_u = su * 0.03, sd * 0.03
        add("ether2", od + acks_u, su + acks_d)
        add("ether3", ou + acks_d, sd + acks_u)
        add("ether1", 3e3, 9e3)
        fila["bytes_down"] += int(sd / 8); fila["bytes_up"] += int(su / 8)
        fila["pkts_down"] += int(sd / MSS); fila["pkts_up"] += int(su / MSS)
        fila["dropped_down"] += int(dd / MSS); fila["dropped_up"] += int(du / MSS)

        ts = t0 + t + 0.5 + rng.gauss(0, 0.01)
        if rng.random() < 0.002:   # coleta perdida ocasional
            linhas_sis.append({"ts": f"{ts:.3f}", "ok": 0, "latencia_ms": "800.0", "erro": "timeout"})
        else:
            for n, c in cont.items():
                running = 0 if (n == "ether3" and not link_ok) else 1
                linhas_if.append({"ts": f"{ts:.3f}", "interface": n, "running": running, "disabled": 1 - running,
                                  **c, "rx_drop": 0, "tx_drop": 0, "rx_error": 0, "tx_error": 0, "link_downs": 0})
            lim = int(cap)
            linhas_fila.append({"ts": f"{ts:.3f}", "fila": "gargalo", "disabled": 0,
                                "max_limit_up_bps": lim, "max_limit_down_bps": lim, **fila,
                                "queued_bytes_up": int(fila_ocup["up"] * 1500), "queued_bytes_down": int(fila_ocup["down"] * 1500),
                                "queued_pkts_up": int(fila_ocup["up"]), "queued_pkts_down": int(fila_ocup["down"]),
                                "rate_up_bps": int(su), "rate_down_bps": int(sd)})
            pps = (sd + su) / MSS
            linhas_sis.append({"ts": f"{ts:.3f}", "ok": 1, "latencia_ms": f"{rng.uniform(2, 6):.1f}",
                               "cpu_load": int(min(100, 3 + pps / 900 + rng.uniform(0, 3))),
                               "free_memory": 900000000, "total_memory": 1073741824, "erro": ""})
        # sonda de RTT (5/s)
        if 0 <= t < dur:
            for k in range(5):
                seq += 1
                tsp = t0 + t + k * 0.2 + rng.uniform(0, 0.01)
                perdido = (not link_ok) or rng.random() < perda_netem + (0.02 if max(uu, ud) > 0.98 else 0)
                r = max(0.3, rtt_base + rng.gauss(0, 1.5))
                linhas_rtt.append([f"{tsp:.6f}", "cli1", config.ip_dados("srv1"), seq,
                                   "" if perdido else f"{r:.3f}", "sem_resposta" if perdido else "resposta"])
    return fluxos, linhas_if, linhas_fila, linhas_sis, linhas_rtt


def escrever(pasta, nome, linhas, campos):
    with open(os.path.join(pasta, nome), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--perfil", default="nao_uniforme")
    ap.add_argument("--duracao", type=int)
    ap.add_argument("--semente", type=int, default=42)
    ap.add_argument("--saida", default="dados_sinteticos")
    a = ap.parse_args()
    rng = random.Random(a.semente + 1000)
    cen = gerar_cenario.gerar(a.perfil, a.semente, a.duracao)
    t0 = 1795900000.0
    run_id = f"SINTETICO_{a.perfil}_{a.semente}"
    pasta = os.path.join(a.saida, run_id)
    os.makedirs(pasta, exist_ok=True)
    fluxos, l_if, l_fila, l_sis, l_rtt = simular(cen, t0, rng)

    from pibic.coletor_telemetria import CAMPOS_FILA, CAMPOS_IF, CAMPOS_SIS
    escrever(pasta, "tel_interfaces.csv", l_if, CAMPOS_IF)
    escrever(pasta, "tel_fila.csv", l_fila, CAMPOS_FILA)
    escrever(pasta, "tel_sistema.csv", l_sis, CAMPOS_SIS)
    with open(os.path.join(pasta, "rtt_cli1.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "origem", "destino", "seq", "rtt_ms", "evento"])
        w.writerows(l_rtt)
    with open(os.path.join(pasta, "eventos.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "tipo", "inicio_plan_ts", "fim_plan_ts", "inicio_real_ts", "fim_real_ts", "parametros", "erro"])
        for an in cen["anomalias"]:
            w.writerow([an["id"], an["tipo"], t0 + an["inicio_s"], t0 + an["fim_s"],
                        t0 + an["inicio_s"] + 0.01, t0 + an["fim_s"] + 0.02, json.dumps(an["parametros"]), ""])
    por_cli = {}
    for fl in fluxos:
        dur_real = (fl["fim"] or fl["inicio_s"]) - fl["inicio_s"]
        reg = {k: fl.get(k) for k in ("id", "tipo", "proto", "cliente", "servidor", "porta", "reverso",
                                       "bytes", "duracao_s", "taxa_bps", "anomalia", "inicio_s")}
        b = fl["enviado"] / 8
        reg.update(inicio_plan_ts=t0 + fl["inicio_s"], inicio_real_ts=t0 + fl["inicio_s"] + 0.002,
                   fim_real_ts=t0 + (fl["fim"] or fl["inicio_s"] + 1), atraso_inicio_ms=2.0,
                   status="erro" if fl["erro"] and rng.random() < 0.7 else "ok",
                   bytes_enviados=int(b + fl["perdido"] / 8), bytes_recebidos=int(b),
                   bps_enviado=(b + fl["perdido"] / 8) * 8 / max(dur_real, 0.05), bps_recebido=b * 8 / max(dur_real, 0.05),
                   duracao_real_s=dur_real)
        if fl["proto"] == "udp":
            tot = (fl["enviado"] + fl["perdido"]) or 1
            reg.update(jitter_ms=abs(rng.gauss(0.4, 0.3)), perda_pct=100 * fl["perdido"] / tot)
        else:
            rt = fl["rtts"] or [11.0]
            reg.update(retransmissoes=int(sum(1 for r in rt if r > 20) * rng.uniform(1, 8)),
                       rtt_medio_ms=sum(rt) / len(rt), rtt_min_ms=min(rt), rtt_max_ms=max(rt))
        por_cli.setdefault(fl["cliente"], []).append(reg)
    for cli, regs in por_cli.items():
        with open(os.path.join(pasta, f"fluxos_{cli}.jsonl"), "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in regs)
    with open(os.path.join(pasta, "cenario.json"), "w") as f:
        json.dump(cen, f)
    with open(os.path.join(pasta, "manifest.json"), "w") as f:
        json.dump({"run_id": run_id, "perfil": a.perfil, "semente": a.semente, "gargalo": cen["gargalo"],
                   "duracao_s": cen["duracao_s"], "t0": t0, "t_fim": t0 + cen["duracao_s"],
                   "sintetico": True, "aviso": "DADOS SINTÉTICOS - apenas para testar o pipeline",
                   "inventario": config.NOS, "sondas": [["cli1", "srv1"]]}, f, indent=2)
    with tarfile.open(pasta + ".tar.gz", "w:gz") as tar:
        tar.add(pasta, arcname=run_id)
    print(f"gerado {pasta}.tar.gz ({len(fluxos)} fluxos, {len(cen['anomalias'])} anomalias)")


if __name__ == "__main__":
    main()
