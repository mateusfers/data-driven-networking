"""Bateria noturna completa, sem intervenção (rodar no nó col).

    pibic noite                 # verificar -> mes2 -> teste -> nao_uniforme -> uniforme
    pibic noite --pular-teste   # sem o experimento de validação de 5 min

Duração total aproximada: 3 h 10 min. Cada etapa grava seu próprio log em
/opt/pibic/data/noite/<id>/ e, no fim, tudo (logs + pacotes de cada run) vai
para /opt/pibic/data/noite/<id>.tar.gz, pronto para ser baixado e versionado.

Se o 'verificar' falhar, a bateria para: rodar experimentos com o laboratório
quebrado só gera dados inválidos.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tarfile
import time

from . import config, remoto

ETAPAS = [
    ("verificar", ["-m", "pibic.verificar"], True),
    ("mes2", ["-m", "pibic.mes2"], False),
    ("teste", ["-m", "pibic.orquestrador", "--perfil", "teste"], False),
    ("nao_uniforme", ["-m", "pibic.orquestrador", "--perfil", "nao_uniforme"], False),
    ("uniforme", ["-m", "pibic.orquestrador", "--perfil", "uniforme"], False),
]


def log(msg, arq):
    linha = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(linha, flush=True)
    arq.write(linha + "\n")
    arq.flush()


def rodar_etapa(nome, args, pasta, geral):
    runs_antes = set(glob.glob(os.path.join(config.DADOS_DIR, "runs", "*.tar.gz")))
    caminho_log = os.path.join(pasta, f"{nome}.log")
    inicio = time.time()
    log(f"== {nome}: início", geral)
    with open(caminho_log, "w") as f:
        proc = subprocess.Popen([sys.executable, "-u", *args], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                env={**os.environ, "PYTHONPATH": config.APP_DIR,
                                     "PYTHONUNBUFFERED": "1"})
        for linha in proc.stdout:
            sys.stdout.write(linha)
            f.write(linha)
            f.flush()
        rc = proc.wait()
    novos = sorted(set(glob.glob(os.path.join(config.DADOS_DIR, "runs", "*.tar.gz"))) - runs_antes)
    dur = time.time() - inicio
    log(f"== {nome}: fim (código {rc}, {dur/60:.1f} min, pacotes: "
        f"{', '.join(os.path.basename(n) for n in novos) or 'nenhum'})", geral)
    return {"etapa": nome, "codigo": rc, "inicio_ts": inicio, "duracao_s": round(dur, 1),
            "log": os.path.basename(caminho_log), "pacotes": novos}


def sincronizar_codigo(geral):
    """Copia o pacote pibic deste nó (col) para os demais, para que todos rodem
    a mesma versão do código, mesmo que o col tenha sido atualizado do GitHub."""
    import io
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(os.path.join(config.APP_DIR, "pibic"), arcname="pibic",
                filter=lambda t: None if "__pycache__" in t.name else t)
    local = "/tmp/pibic_app.tar.gz"
    with open(local, "wb") as f:
        f.write(buf.getvalue())
    for no in config.NOS:
        if no in ("r1", "col"):
            continue
        try:
            remoto.enviar_arquivo(no, local, "/tmp/pibic_app.tar.gz")
            remoto.executar(no, f"tar xzf /tmp/pibic_app.tar.gz -C {config.APP_DIR}", timeout=30)
            log(f"código sincronizado em {no}", geral)
        except Exception as e:  # o verificar vai acusar o nó inacessível
            log(f"não foi possível sincronizar {no}: {e}", geral)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pular-teste", action="store_true")
    ap.add_argument("--so", nargs="+", choices=[e[0] for e in ETAPAS],
                    help="roda só as etapas indicadas (o verificar roda sempre)")
    a = ap.parse_args()

    noite_id = time.strftime("noite_%Y%m%d_%H%M%S")
    pasta = os.path.join(config.DADOS_DIR, "noite", noite_id)
    os.makedirs(pasta, exist_ok=True)
    resultados = []
    with open(os.path.join(pasta, "geral.log"), "w") as geral:
        log(f"bateria {noite_id} iniciada", geral)
        sincronizar_codigo(geral)
        for nome, args, critica in ETAPAS:
            if nome == "teste" and a.pular_teste:
                continue
            if a.so and nome != "verificar" and nome not in a.so:
                continue
            r = rodar_etapa(nome, args, pasta, geral)
            resultados.append(r)
            if critica and r["codigo"] != 0:
                log("verificação falhou: bateria interrompida (veja verificar.log)", geral)
                break
        with open(os.path.join(pasta, "noite.json"), "w") as f:
            json.dump({"id": noite_id, "etapas": [{**r, "pacotes": [os.path.basename(p) for p in r["pacotes"]]}
                                                  for r in resultados]}, f, indent=2)
        pacote = os.path.join(config.DADOS_DIR, "noite", f"{noite_id}.tar.gz")
        with tarfile.open(pacote, "w:gz") as tar:
            tar.add(pasta, arcname=noite_id)
            for r in resultados:
                for p in r["pacotes"]:
                    tar.add(p, arcname=f"{noite_id}/runs/{os.path.basename(p)}")
        log(f"pacote final: {pacote}", geral)
    ok = all(r["codigo"] == 0 for r in resultados)
    print("\n" + ("BATERIA CONCLUÍDA SEM ERROS" if ok else "BATERIA CONCLUÍDA COM ERROS (veja os logs)"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
