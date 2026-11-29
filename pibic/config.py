"""Inventário do laboratório e parâmetros padrão.

Todos os módulos importam daqui. Para mudar algo sem editar o código, crie
/opt/pibic/data/config.json (ou aponte PIBIC_CONFIG para outro arquivo) com as
chaves que quiser sobrescrever, por exemplo:

    {"ROTEADOR": {"senha": "outra"}, "GARGALO_PADRAO": "100M/100M"}
"""
import json
import os

# --------------------------------------------------------------------------
# Rede de gerência (fora de banda) = nó NAT do GNS3 (virbr0 da GNS3 VM)
# --------------------------------------------------------------------------
MGMT_PREFIXO = 24
MGMT_GATEWAY = "192.168.122.1"   # nó NAT do GNS3 (também é DNS)
DNS = ["192.168.122.1", "8.8.8.8"]

# Rede de dados (plano de dados do experimento)
REDE_DADOS = "10.0.0.0/16"
DADOS_PREFIXO = 24

# Papel, IP de gerência (eth0) e IP de dados (eth1) de cada nó.
# O nome do nó no GNS3 TEM que ser igual à chave (cli1, srv1, ...).
NOS = {
    "r1":   {"papel": "roteador", "mgmt": "192.168.122.10"},
    "col":  {"papel": "coletor",  "mgmt": "192.168.122.20"},
    "cli1": {"papel": "cliente",  "mgmt": "192.168.122.31", "dados": "10.0.1.11", "gw": "10.0.1.1"},
    "cli2": {"papel": "cliente",  "mgmt": "192.168.122.32", "dados": "10.0.1.12", "gw": "10.0.1.1"},
    "srv1": {"papel": "servidor", "mgmt": "192.168.122.41", "dados": "10.0.2.21", "gw": "10.0.2.1"},
    "srv2": {"papel": "servidor", "mgmt": "192.168.122.42", "dados": "10.0.2.22", "gw": "10.0.2.1"},
}

# --------------------------------------------------------------------------
# Roteador MikroTik CHR (API REST do RouterOS v7)
# --------------------------------------------------------------------------
ROTEADOR = {
    "host": "192.168.122.10",
    "esquema": "http",           # REST via serviço www (porta 80), só na rede de gerência
    "porta": 80,
    "usuario": "pibic",
    "senha": "pibic2026",        # senha de laboratório (ver topologia/r1.rsc)
    "verificar_tls": False,
    "timeout_s": 0.8,
}
FILA_GARGALO = "gargalo"         # nome da fila simples que limita a LAN de servidores
GARGALO_PADRAO = "50M/50M"       # upload/download da fila (formato RouterOS)
IF_MGMT = "ether1"
IF_LAN_CLIENTES = "ether2"
IF_LAN_SERVIDORES = "ether3"

# --------------------------------------------------------------------------
# Tráfego
# --------------------------------------------------------------------------
PORTAS_IPERF = list(range(5201, 5231))   # 30 servidores iperf3 por nó servidor
NETEM_BASE = "delay 10ms 2ms distribution normal"  # emula um enlace WAN nos servidores
IF_DADOS = "eth1"

# --------------------------------------------------------------------------
# Diretórios dentro dos containers
# --------------------------------------------------------------------------
DADOS_DIR = "/opt/pibic/data"     # diretório persistente (configurado no template do GNS3)
TRABALHO_DIR = "/opt/pibic/work"  # rascunho local de cada nó
APP_DIR = "/opt/pibic/app"


def _carregar_sobrescritas():
    caminho = os.environ.get("PIBIC_CONFIG", os.path.join(DADOS_DIR, "config.json"))
    if not os.path.isfile(caminho):
        return
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError) as exc:
        print(f"[config] aviso: não consegui ler {caminho}: {exc}")
        return
    g = globals()
    for chave, valor in dados.items():
        if chave in g and isinstance(g[chave], dict) and isinstance(valor, dict):
            g[chave].update(valor)
        else:
            g[chave] = valor


_carregar_sobrescritas()


def nos_por_papel(papel):
    return [n for n, d in NOS.items() if d["papel"] == papel]


def ip_mgmt(no):
    return NOS[no]["mgmt"]


def ip_dados(no):
    return NOS[no].get("dados")
