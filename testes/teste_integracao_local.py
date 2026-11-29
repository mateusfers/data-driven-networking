"""Teste de integração local do orquestrador (sem GNS3).

Troca o SSH por execução local, o roteador por testes/mock_routeros.py e os
IPs de dados por 127.0.0.x. Roda o perfil 'teste' encurtado e confere os
arquivos gerados.  Uso:  python3 testes/teste_integracao_local.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
TMP = tempfile.mkdtemp(prefix="pibic_teste_")
PORTA_MOCK = 18728

os.environ["PIBIC_CONFIG"] = os.path.join(TMP, "config.json")
with open(os.environ["PIBIC_CONFIG"], "w") as f:
    json.dump({
        "ROTEADOR": {"host": "127.0.0.1", "porta": PORTA_MOCK},
        "NOS": {
            "r1": {"papel": "roteador", "mgmt": "127.0.0.1"},
            "col": {"papel": "coletor", "mgmt": "127.0.0.1"},
            "cli1": {"papel": "cliente", "mgmt": "127.0.0.1", "dados": "127.0.0.11", "gw": "x"},
            "cli2": {"papel": "cliente", "mgmt": "127.0.0.1", "dados": "127.0.0.12", "gw": "x"},
            "srv1": {"papel": "servidor", "mgmt": "127.0.0.1", "dados": "127.0.0.21", "gw": "x"},
            "srv2": {"papel": "servidor", "mgmt": "127.0.0.1", "dados": "127.0.0.22", "gw": "x"},
        },
        "DADOS_DIR": os.path.join(TMP, "data"), "TRABALHO_DIR": os.path.join(TMP, "work"),
        "APP_DIR": RAIZ, "PORTAS_IPERF": list(range(15201, 15216)),
    }, f)

from pibic import config, remoto, orquestrador  # noqa: E402

PY = f"PYTHONPATH={RAIZ} PIBIC_CONFIG={os.environ['PIBIC_CONFIG']} PYTHONUNBUFFERED=1 {sys.executable}"
remoto.PY = orquestrador.PY = PY
servidores_iperf = []


def executar_local(no, comando, timeout=60, verificar=True):
    # traduz os comandos de infraestrutura que não existem fora do container
    if "pibic-iperf-servidores" in comando or comando.startswith("tc "):
        return subprocess.CompletedProcess(comando, 0, "", "")
    comando = comando.replace("pkill -x iperf3;", "")
    r = subprocess.run(comando, shell=True, capture_output=True, text=True, timeout=timeout)
    if verificar and r.returncode != 0:
        raise RuntimeError(f"[{no}] {comando}: {r.stderr}")
    return r


def segundo_plano_local(no, comando, log):
    os.makedirs(os.path.dirname(log), exist_ok=True)
    comando = comando.replace("python3", "").replace(f"{PY}", PY) if False else comando
    subprocess.Popen(f"{comando} > {log} 2>&1", shell=True)


def enviar_local(no, local, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    shutil.copy(local, destino)


def baixar_local(no, origem, destino):
    # os dois "clientes" compartilham o mesmo diretório de trabalho aqui
    for nome in os.listdir(origem):
        if no in nome:
            shutil.copy(os.path.join(origem, nome), destino)


remoto.executar, remoto.em_segundo_plano = executar_local, segundo_plano_local
remoto.enviar_arquivo, remoto.baixar_diretorio = enviar_local, baixar_local


def main():
    mock = subprocess.Popen([sys.executable, os.path.join(RAIZ, "testes", "mock_routeros.py"), str(PORTA_MOCK)])
    for ip in ("127.0.0.21", "127.0.0.22"):
        for p in config.PORTAS_IPERF:
            servidores_iperf.append(subprocess.Popen(["iperf3", "-s", "-p", str(p), "-B", ip],
                                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    time.sleep(1.5)
    try:
        pacote = orquestrador.executar_experimento("teste", duracao=None, semente=7,
                                                   sondas=(("cli1", "srv1"),))
    finally:
        for p in servidores_iperf + [mock]:
            p.terminate()
    pasta = pacote[:-7]
    arquivos = sorted(os.listdir(pasta))
    print("arquivos:", arquivos)
    esperados = ["cenario.json", "eventos.csv", "manifest.json", "resumo.json", "tel_fila.csv",
                 "tel_interfaces.csv", "tel_sistema.csv", "fluxos_cli1.jsonl", "fluxos_cli2.jsonl", "rtt_cli1.csv"]
    faltando = [a for a in esperados if a not in arquivos]
    resumo = json.load(open(os.path.join(pasta, "resumo.json")))
    print("faltando:", faltando)
    print("pasta:", pasta)
    assert not faltando, faltando
    assert resumo["fluxos"].get("ok", 0) > 0, resumo
    assert resumo["telemetria_amostras"] > 80, resumo
    print("TESTE DE INTEGRAÇÃO OK")
    return pasta


if __name__ == "__main__":
    main()
