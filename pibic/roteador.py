"""Cliente mínimo da API REST do RouterOS v7 (MikroTik CHR).

Usado pelo coletor de telemetria (leitura) e pelo injetor de anomalias
(reconfiguração via API de gerência).
"""
import requests
import urllib3

from . import config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def _limite_para_bps(texto):
    """Converte '50M' / '1500k' / '0' (RouterOS) em bits/s (int)."""
    if texto is None:
        return None
    texto = str(texto).strip()
    if not texto:
        return None
    mult = {"k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}
    if texto[-1] in mult:
        return int(float(texto[:-1]) * mult[texto[-1]])
    return int(float(texto))


def separar_par(valor):
    """RouterOS devolve contadores da fila como 'upload/download'."""
    if valor is None:
        return None, None
    partes = str(valor).split("/")
    if len(partes) != 2:
        return None, None
    return partes[0], partes[1]


class RouterOS:
    def __init__(self, cfg=None):
        cfg = dict(config.ROTEADOR, **(cfg or {}))
        self.base = f"{cfg['esquema']}://{cfg['host']}:{cfg['porta']}/rest"
        self.timeout = cfg["timeout_s"]
        self.sessao = requests.Session()
        self.sessao.auth = (cfg["usuario"], cfg["senha"])
        self.sessao.verify = cfg["verificar_tls"]

    # ------------------------------------------------------------------ básico
    def get(self, caminho, params=None, timeout=None):
        r = self.sessao.get(f"{self.base}/{caminho}", params=params, timeout=timeout or self.timeout)
        r.raise_for_status()
        return r.json()

    def patch(self, caminho, dados, timeout=5):
        r = self.sessao.patch(f"{self.base}/{caminho}", json=dados, timeout=timeout)
        r.raise_for_status()
        return r.json() if r.content else {}

    def _id_por_nome(self, menu, nome):
        itens = self.get(menu, params={"name": nome, ".proplist": ".id,name"}, timeout=5)
        if not itens:
            raise RuntimeError(f"'{nome}' não encontrado em /{menu}")
        return itens[0][".id"]

    # --------------------------------------------------------------- telemetria
    def interfaces(self):
        props = ("name,running,disabled,rx-byte,tx-byte,rx-packet,tx-packet,"
                 "rx-drop,tx-drop,tx-queue-drop,rx-error,tx-error,link-downs")
        return self.get("interface", params={".proplist": props})

    def fila(self, nome=None):
        props = ("name,disabled,max-limit,bytes,packets,dropped,queued-bytes,"
                 "queued-packets,rate,packet-rate")
        return self.get("queue/simple", params={"name": nome or config.FILA_GARGALO, ".proplist": props})

    def recursos(self):
        return self.get("system/resource", params={".proplist": "cpu-load,free-memory,total-memory,uptime,version"})

    def licenca(self):
        return self.get("system/license", timeout=5)

    # ----------------------------------------------------------- reconfiguração
    def definir_gargalo(self, max_limit):
        """max_limit no formato RouterOS: '50M/50M'. '0/0' = sem limite."""
        qid = self._id_por_nome("queue/simple", config.FILA_GARGALO)
        return self.patch(f"queue/simple/{qid}", {"max-limit": max_limit})

    def interface_habilitada(self, nome, habilitada):
        iid = self._id_por_nome("interface", nome)
        return self.patch(f"interface/{iid}", {"disabled": "false" if habilitada else "true"})
