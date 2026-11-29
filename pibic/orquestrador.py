"""Orquestra um experimento completo a partir do nó col.

    pibic experimento --perfil nao_uniforme      (2 h, padrão)
    pibic experimento --perfil teste             (5 min, para validar)
    pibic experimento --perfil uniforme          (30 min, linha de base)

Etapas:
 1. gera o cenário (fluxos + anomalias) com semente fixa -> reprodutível
 2. prepara o laboratório: gargalo padrão, interfaces ativas, netem base,
    servidores iperf3 reiniciados
 3. agenda o início (t0) e dispara: executores nos clientes, sondas de RTT,
    coletor de telemetria (aqui no col) e injetor de anomalias
 4. ao final recolhe os arquivos dos clientes, grava manifest.json e
    empacota tudo em /opt/pibic/data/runs/<run_id>.tar.gz
"""
import argparse
import csv
import json
import os
import shutil
import signal
import tarfile
import threading
import time

from . import config, gerar_cenario, remoto
from .coletor_telemetria import Coletor
from .roteador import RouterOS, _limite_para_bps

PY = remoto.PY


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


class InjetorAnomalias:
    """Aplica/reverte as anomalias de infraestrutura nos instantes planejados."""

    def __init__(self, cenario, t0, ros, saida):
        self.anomalias = cenario["anomalias"]
        self.t0, self.ros = t0, ros
        self.gargalo = cenario["gargalo"]
        self.gargalo_bps = cenario["gargalo_bps"]
        self.parar_evento = threading.Event()
        self.caminho = os.path.join(saida, "eventos.csv")
        with open(self.caminho, "w", newline="") as f:
            csv.writer(f).writerow(["id", "tipo", "inicio_plan_ts", "fim_plan_ts",
                                    "inicio_real_ts", "fim_real_ts", "parametros", "erro"])

    def _netem_servidores(self, regra):
        for srv in config.nos_por_papel("servidor"):
            remoto.executar(srv, f"tc qdisc replace dev {config.IF_DADOS} root netem {regra}", timeout=10)

    def aplicar(self, a):
        tipo, par = a["tipo"], a["parametros"]
        if tipo == "gargalo_reduzido":
            novo = max(1, int(self.gargalo_bps * par["fator"] / 1e6))
            self.ros.definir_gargalo(f"{novo}M/{novo}M")
        elif tipo in ("latencia_alta", "perda_pacotes"):
            self._netem_servidores(par["netem"])
        elif tipo == "falha_link":
            self.ros.interface_habilitada(par["interface"], False)
        # flash_crowd e ddos_udp são fluxos do cenário: nada a aplicar aqui

    def reverter(self, a):
        tipo, par = a["tipo"], a["parametros"]
        if tipo == "gargalo_reduzido":
            self.ros.definir_gargalo(self.gargalo)
        elif tipo in ("latencia_alta", "perda_pacotes"):
            self._netem_servidores(config.NETEM_BASE)
        elif tipo == "falha_link":
            self.ros.interface_habilitada(par["interface"], True)

    def _esperar(self, ts):
        while not self.parar_evento.is_set():
            falta = ts - time.time()
            if falta <= 0:
                return True
            self.parar_evento.wait(min(falta, 1.0))
        return False

    def executar(self):
        for a in sorted(self.anomalias, key=lambda x: x["inicio_s"]):
            ini_plan, fim_plan = self.t0 + a["inicio_s"], self.t0 + a["fim_s"]
            if not self._esperar(ini_plan):
                return
            erro = ""
            ini_real = time.time()
            try:
                self.aplicar(a)
                log(f"anomalia {a['id']} {a['tipo']} INÍCIO")
            except Exception as exc:
                erro = f"aplicar: {exc}"
                log(f"[erro] anomalia {a['id']}: {exc}")
            self._esperar(fim_plan)
            try:
                self.reverter(a)
                log(f"anomalia {a['id']} {a['tipo']} FIM")
            except Exception as exc:
                erro += f" reverter: {exc}"
                log(f"[erro] revertendo {a['id']}: {exc}")
            fim_real = time.time()
            with open(self.caminho, "a", newline="") as f:
                csv.writer(f).writerow([a["id"], a["tipo"], f"{ini_plan:.3f}", f"{fim_plan:.3f}",
                                        f"{ini_real:.3f}", f"{fim_real:.3f}",
                                        json.dumps(a["parametros"]), erro.strip()])


def preparar_laboratorio(ros, gargalo):
    log("preparando o laboratório (gargalo, interfaces, netem, iperf3)")
    ros.definir_gargalo(gargalo)
    ros.interface_habilitada(config.IF_LAN_SERVIDORES, True)
    for srv in config.nos_por_papel("servidor"):
        remoto.executar(srv, f"tc qdisc replace dev {config.IF_DADOS} root netem {config.NETEM_BASE}")
        remoto.executar(srv, "/usr/local/bin/pibic-iperf-servidores iniciar", timeout=30)
    for cli in config.nos_por_papel("cliente"):
        remoto.executar(cli, "pkill -f 'pibic[.]executor_trafego'; pkill -x ping; pkill -x iperf3; true")


def limpar(ros, gargalo):
    """Volta o laboratório ao estado padrão mesmo se o experimento for interrompido."""
    for passo in (lambda: ros.definir_gargalo(gargalo),
                  lambda: ros.interface_habilitada(config.IF_LAN_SERVIDORES, True)):
        try:
            passo()
        except Exception as exc:
            log(f"[aviso] limpeza do roteador: {exc}")
    for srv in config.nos_por_papel("servidor"):
        remoto.executar(srv, f"tc qdisc replace dev {config.IF_DADOS} root netem {config.NETEM_BASE}", verificar=False)


def executar_experimento(perfil, duracao=None, semente=42, gargalo=None, com_anomalias=True,
                         sondas=(("cli1", "srv1"), ("cli2", "srv2"))):
    gargalo = gargalo or config.GARGALO_PADRAO
    run_id = f"{time.strftime('%Y%m%d_%H%M%S')}_{perfil}"
    saida = os.path.join(config.DADOS_DIR, "runs", run_id)
    trabalho = f"{config.TRABALHO_DIR}/{run_id}"
    os.makedirs(saida, exist_ok=True)

    cenario = gerar_cenario.gerar(perfil, semente, duracao, gargalo, com_anomalias)
    caminho_cenario = os.path.join(saida, "cenario.json")
    with open(caminho_cenario, "w") as f:
        json.dump(cenario, f)
    dur = cenario["duracao_s"]
    log(f"run {run_id}: {cenario['resumo']['fluxos']} fluxos, {len(cenario['anomalias'])} anomalias, "
        f"{dur / 60:.0f} min, carga média ofertada {cenario['resumo']['carga_media_ofertada_mbps']} Mbit/s")

    ros = RouterOS()
    rec = ros.recursos()
    preparar_laboratorio(ros, gargalo)

    clientes = config.nos_por_papel("cliente")
    for cli in clientes:
        remoto.enviar_arquivo(cli, caminho_cenario, f"{trabalho}/cenario.json")

    t0 = time.time() + 15
    t_fim = t0 + dur
    manifest = {
        "run_id": run_id, "perfil": perfil, "semente": semente, "gargalo": gargalo,
        "duracao_s": dur, "t0": t0, "t_fim": t_fim, "sintetico": False,
        "inicio_local": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t0)),
        "routeros": rec[0] if isinstance(rec, list) else rec,
        "inventario": config.NOS, "netem_base": config.NETEM_BASE,
        "sondas": [list(s) for s in sondas], "versao_codigo": __import__("pibic").__version__,
    }
    with open(os.path.join(saida, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    for cli in clientes:
        remoto.em_segundo_plano(
            cli, f"{PY} -m pibic.executor_trafego --cenario {trabalho}/cenario.json --t0 {t0} "
                 f"--no {cli} --saida {trabalho}", f"{trabalho}/executor.log")
    for origem, destino in sondas:
        remoto.em_segundo_plano(
            origem, f"{PY} -m pibic.sonda_rtt --origem {origem} --destino {destino} --fim {t_fim} "
                    f"--saida {trabalho}", f"{trabalho}/sonda.log")

    coletor = Coletor(saida)
    injetor = InjetorAnomalias(cenario, t0, ros, saida)
    th_inj = threading.Thread(target=injetor.executar, daemon=True)

    interrompido = False

    def ao_interromper(*_):
        nonlocal interrompido
        interrompido = True
        coletor.parar()
        injetor.parar_evento.set()

    signal.signal(signal.SIGINT, ao_interromper)
    signal.signal(signal.SIGTERM, ao_interromper)

    # coletor começa 10 s antes de t0 para ter linha de base
    time.sleep(max(0, t0 - 10 - time.time()))
    th_col = coletor.iniciar_thread(t_fim + 30)
    th_inj.start()
    log(f"coleta iniciada; tráfego começa às {time.strftime('%H:%M:%S', time.localtime(t0))} "
        f"e termina às {time.strftime('%H:%M:%S', time.localtime(t_fim))}. Ctrl+C interrompe.")

    try:
        while time.time() < t_fim + 30 and not interrompido:
            time.sleep(5)
            decorrido = time.time() - t0
            if decorrido > 0 and int(decorrido) % 300 < 5:
                log(f"progresso {min(100, decorrido / dur * 100):5.1f}%  amostras={coletor.amostras} "
                    f"falhas_coleta={coletor.falhas}")
    finally:
        coletor.parar()
        injetor.parar_evento.set()
        th_col.join(timeout=10)
        limpar(ros, gargalo)
        if interrompido:
            log("interrompido: parando processos nos clientes")
            for cli in clientes:
                remoto.executar(cli, "pkill -f 'pibic[.]executor_trafego'; pkill -INT -x ping; pkill -x iperf3; true",
                                verificar=False)

    # espera os executores terminarem os últimos fluxos
    for _ in range(36):
        vivos = [c for c in clientes
                 if remoto.executar(c, "pgrep -f 'pibic[.]executor_trafego'", verificar=False).returncode == 0]
        if not vivos:
            break
        time.sleep(5)
    for cli in clientes:
        remoto.executar(cli, "pkill -INT -x ping; true", verificar=False)
    time.sleep(2)

    log("recolhendo arquivos dos clientes")
    for cli in clientes:
        destino = os.path.join(saida, "clientes", cli)
        os.makedirs(destino, exist_ok=True)
        try:
            remoto.baixar_diretorio(cli, trabalho, destino)
        except RuntimeError as exc:
            log(f"[aviso] {exc}")
        for nome in os.listdir(destino):
            if nome.startswith(("fluxos_", "rtt_")):
                shutil.move(os.path.join(destino, nome), os.path.join(saida, nome))

    manifest.update(interrompido=interrompido, amostras_telemetria=coletor.amostras,
                    falhas_telemetria=coletor.falhas, fim_local=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(os.path.join(saida, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    resumo = resumir_run(saida)
    with open(os.path.join(saida, "resumo.json"), "w") as f:
        json.dump(resumo, f, indent=2)

    pacote = f"{saida}.tar.gz"
    with tarfile.open(pacote, "w:gz") as tar:
        tar.add(saida, arcname=run_id)
    log(f"pronto: {pacote}")
    print(json.dumps(resumo, indent=2, ensure_ascii=False))
    return pacote


def resumir_run(saida):
    """Resumo rápido (sem pandas) para conferir se o experimento rodou bem."""
    r = {"fluxos": {}, "telemetria_amostras": 0, "rtt_amostras": {}}
    for nome in os.listdir(saida):
        caminho = os.path.join(saida, nome)
        if nome.startswith("fluxos_") and nome.endswith(".jsonl"):
            for linha in open(caminho):
                st = json.loads(linha).get("status", "?")
                r["fluxos"][st] = r["fluxos"].get(st, 0) + 1
        elif nome.startswith("rtt_"):
            r["rtt_amostras"][nome] = sum(1 for _ in open(caminho)) - 1
    p = os.path.join(saida, "tel_sistema.csv")
    if os.path.exists(p):
        r["telemetria_amostras"] = sum(1 for _ in open(p)) - 1
    return r


def main():
    ap = argparse.ArgumentParser(description="Executa um experimento completo (rodar no nó col)")
    ap.add_argument("--perfil", default="nao_uniforme", choices=list(gerar_cenario.PERFIS))
    ap.add_argument("--duracao", type=int, help="sobrescreve a duração do perfil (s)")
    ap.add_argument("--semente", type=int, default=42)
    ap.add_argument("--gargalo", help="ex.: 50M/50M")
    ap.add_argument("--sem-anomalias", action="store_true")
    a = ap.parse_args()
    if a.gargalo:
        _limite_para_bps(a.gargalo.split("/")[0])  # valida o formato
    executar_experimento(a.perfil, a.duracao, a.semente, a.gargalo, not a.sem_anomalias)


if __name__ == "__main__":
    main()
