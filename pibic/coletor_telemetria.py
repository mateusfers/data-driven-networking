"""Coletor de telemetria do roteador (API REST do RouterOS), 1 amostra/s.

Grava três séries temporais (formato longo, um timestamp por amostra):
  tel_interfaces.csv  contadores acumulados de cada interface
  tel_fila.csv        contadores da fila do gargalo (upload/download)
  tel_sistema.csv     CPU/memória do roteador + latência e sucesso da coleta

As taxas (bits/s, pacotes/s, descartes/s) são calculadas depois, na
consolidação, a partir da diferença entre amostras consecutivas.

Uso isolado:  pibic coletor --duracao 600 --saida /opt/pibic/data/coleta_x
"""
import argparse
import csv
import os
import threading
import time

from . import config
from .roteador import RouterOS, separar_par, _limite_para_bps

CAMPOS_IF = ["ts", "interface", "running", "disabled", "rx_byte", "tx_byte", "rx_packet",
             "tx_packet", "rx_drop", "tx_drop", "tx_queue_drop", "rx_error", "tx_error",
             "link_downs"]
CAMPOS_FILA = ["ts", "fila", "disabled", "max_limit_up_bps", "max_limit_down_bps",
               "bytes_up", "bytes_down", "pkts_up", "pkts_down", "dropped_up", "dropped_down",
               "queued_bytes_up", "queued_bytes_down", "queued_pkts_up", "queued_pkts_down",
               "rate_up_bps", "rate_down_bps"]
CAMPOS_SIS = ["ts", "ok", "latencia_ms", "cpu_load", "free_memory", "total_memory", "erro"]


def _bool(v):
    return 1 if str(v).lower() == "true" else 0


class Coletor:
    def __init__(self, saida, intervalo=1.0, roteador=None):
        self.saida = saida
        self.intervalo = intervalo
        self.ros = roteador or RouterOS()
        self.parar_evento = threading.Event()
        self.amostras = 0
        self.falhas = 0
        os.makedirs(saida, exist_ok=True)

    def _abrir(self, nome, campos):
        caminho = os.path.join(self.saida, nome)
        novo = not os.path.exists(caminho)
        f = open(caminho, "a", newline="", buffering=1)
        w = csv.DictWriter(f, fieldnames=campos)
        if novo:
            w.writeheader()
        return f, w

    def amostrar(self, w_if, w_fila, w_sis):
        t0 = time.time()
        try:
            ifs = self.ros.interfaces()
            filas = self.ros.fila()
            rec = self.ros.recursos()
        except Exception as exc:  # rede/roteador indisponível: registra a falha
            t1 = time.time()
            self.falhas += 1
            w_sis.writerow({"ts": f"{(t0 + t1) / 2:.3f}", "ok": 0,
                            "latencia_ms": f"{(t1 - t0) * 1000:.1f}", "erro": str(exc)[:200]})
            return
        t1 = time.time()
        ts = f"{(t0 + t1) / 2:.3f}"   # ponto médio da requisição

        for it in ifs:
            w_if.writerow({
                "ts": ts, "interface": it.get("name"),
                "running": _bool(it.get("running")), "disabled": _bool(it.get("disabled")),
                "rx_byte": it.get("rx-byte"), "tx_byte": it.get("tx-byte"),
                "rx_packet": it.get("rx-packet"), "tx_packet": it.get("tx-packet"),
                "rx_drop": it.get("rx-drop"), "tx_drop": it.get("tx-drop"),
                "tx_queue_drop": it.get("tx-queue-drop"),
                "rx_error": it.get("rx-error"), "tx_error": it.get("tx-error"),
                "link_downs": it.get("link-downs"),
            })
        for q in filas:
            ml_up, ml_dn = separar_par(q.get("max-limit"))
            b_up, b_dn = separar_par(q.get("bytes"))
            p_up, p_dn = separar_par(q.get("packets"))
            d_up, d_dn = separar_par(q.get("dropped"))
            qb_up, qb_dn = separar_par(q.get("queued-bytes"))
            qp_up, qp_dn = separar_par(q.get("queued-packets"))
            r_up, r_dn = separar_par(q.get("rate"))
            w_fila.writerow({
                "ts": ts, "fila": q.get("name"), "disabled": _bool(q.get("disabled")),
                "max_limit_up_bps": _limite_para_bps(ml_up), "max_limit_down_bps": _limite_para_bps(ml_dn),
                "bytes_up": b_up, "bytes_down": b_dn, "pkts_up": p_up, "pkts_down": p_dn,
                "dropped_up": d_up, "dropped_down": d_dn,
                "queued_bytes_up": qb_up, "queued_bytes_down": qb_dn,
                "queued_pkts_up": qp_up, "queued_pkts_down": qp_dn,
                "rate_up_bps": r_up, "rate_down_bps": r_dn,
            })
        r0 = rec if isinstance(rec, dict) else (rec[0] if rec else {})
        w_sis.writerow({"ts": ts, "ok": 1, "latencia_ms": f"{(t1 - t0) * 1000:.1f}",
                        "cpu_load": r0.get("cpu-load"), "free_memory": r0.get("free-memory"),
                        "total_memory": r0.get("total-memory"), "erro": ""})
        self.amostras += 1

    def executar(self, t_fim=None):
        """Coleta até t_fim (epoch) ou até parar() ser chamado."""
        f_if, w_if = self._abrir("tel_interfaces.csv", CAMPOS_IF)
        f_q, w_q = self._abrir("tel_fila.csv", CAMPOS_FILA)
        f_s, w_s = self._abrir("tel_sistema.csv", CAMPOS_SIS)
        inicio = time.time()
        k = 0
        try:
            while not self.parar_evento.is_set():
                agora = time.time()
                if t_fim and agora >= t_fim:
                    break
                self.amostrar(w_if, w_q, w_s)
                k += 1
                # agenda fixa (inicio + k*intervalo) para não acumular deriva
                espera = inicio + k * self.intervalo - time.time()
                if espera < 0:  # atrasou (coleta lenta): pula para o próximo slot
                    k += int(-espera // self.intervalo) + 1
                    espera = inicio + k * self.intervalo - time.time()
                self.parar_evento.wait(max(0.0, espera))
        finally:
            for f in (f_if, f_q, f_s):
                f.close()

    def iniciar_thread(self, t_fim=None):
        th = threading.Thread(target=self.executar, args=(t_fim,), daemon=True, name="coletor")
        th.start()
        return th

    def parar(self):
        self.parar_evento.set()


def main():
    ap = argparse.ArgumentParser(description="Coletor de telemetria REST do RouterOS")
    ap.add_argument("--duracao", type=float, default=60, help="segundos de coleta")
    ap.add_argument("--intervalo", type=float, default=1.0)
    ap.add_argument("--saida", default=os.path.join(config.DADOS_DIR, f"coleta_{time.strftime('%Y%m%d_%H%M%S')}"))
    a = ap.parse_args()
    c = Coletor(a.saida, a.intervalo)
    print(f"[coletor] {a.duracao:.0f}s a cada {a.intervalo}s -> {a.saida}")
    try:
        c.executar(time.time() + a.duracao)
    except KeyboardInterrupt:
        pass
    print(f"[coletor] {c.amostras} amostras, {c.falhas} falhas")


if __name__ == "__main__":
    main()
