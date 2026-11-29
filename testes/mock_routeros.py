"""RouterOS REST falso para testar o coletor/orquestrador sem o laboratório.

Simula ether1..3 e a fila 'gargalo' com contadores crescentes e aceita os
PATCH usados pelo injetor de anomalias.  Uso: python3 testes/mock_routeros.py 8728
"""
import json
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ESTADO = {
    "ifs": {n: {".id": f"*{i}", "name": n, "running": "true", "disabled": "false",
                "rx-byte": 0, "tx-byte": 0, "rx-packet": 0, "tx-packet": 0, "rx-drop": 0,
                "tx-drop": 0, "tx-queue-drop": 0, "rx-error": 0, "tx-error": 0, "link-downs": 0}
            for i, n in enumerate(["ether1", "ether2", "ether3"], 1)},
    "fila": {".id": "*A", "name": "gargalo", "disabled": "false", "max-limit": "50000000/50000000",
             "b": [0, 0], "p": [0, 0], "d": [0, 0]},
    "patches": [],
}
TRAVA = threading.Lock()


def avancar():
    while True:
        time.sleep(0.25)
        with TRAVA:
            lim = int(ESTADO["fila"]["max-limit"].split("/")[1]) or 10**9
            for n, it in ESTADO["ifs"].items():
                if it["disabled"] == "true":
                    continue
                taxa = random.uniform(0.2, 0.9) * min(lim, 50e6) / 8 * 0.25
                it["rx-byte"] += int(taxa); it["tx-byte"] += int(taxa * 0.97)
                it["rx-packet"] += int(taxa / 1200); it["tx-packet"] += int(taxa / 1250)
                if random.random() < 0.1:
                    it["tx-queue-drop"] += random.randint(1, 20)
            f = ESTADO["fila"]
            for k in (0, 1):
                inc = int(random.uniform(0.3, 1.0) * min(lim, 50e6) / 8 * 0.25)
                f["b"][k] += inc; f["p"][k] += inc // 1200
                if random.random() < 0.2:
                    f["d"][k] += random.randint(1, 30)


def formatar_fila():
    f = ESTADO["fila"]
    return {".id": f[".id"], "name": f["name"], "disabled": f["disabled"], "max-limit": f["max-limit"],
            "bytes": f"{f['b'][0]}/{f['b'][1]}", "packets": f"{f['p'][0]}/{f['p'][1]}",
            "dropped": f"{f['d'][0]}/{f['d'][1]}", "queued-bytes": "0/1500",
            "queued-packets": f"0/{random.randint(0, 100)}", "rate": "1000/2000", "packet-rate": "1/2"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        dados = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        nome = q.get("name", [None])[0]
        with TRAVA:
            if u.path == "/rest/interface":
                itens = [dict((k, str(v)) for k, v in it.items()) for it in ESTADO["ifs"].values()]
                return self._json([i for i in itens if not nome or i["name"] == nome])
            if u.path == "/rest/queue/simple":
                return self._json([formatar_fila()])
            if u.path == "/rest/system/resource":
                return self._json({"cpu-load": str(random.randint(1, 40)), "free-memory": "800000000",
                                   "total-memory": "1073741824", "uptime": "1h", "version": "7.20 (mock)"})
            if u.path == "/rest/system/license":
                return self._json({"level": "p-unlimited", "system-id": "mock"})
        self._json({"error": 404}, 404)

    def do_PATCH(self):
        corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        with TRAVA:
            ESTADO["patches"].append((time.time(), self.path, corpo))
            if self.path.startswith("/rest/queue/simple/"):
                m = corpo.get("max-limit", "")
                conv = lambda x: str(int(float(x[:-1]) * 1e6)) if x.endswith("M") else x
                ESTADO["fila"]["max-limit"] = "/".join(conv(x) for x in m.split("/"))
            elif self.path.startswith("/rest/interface/"):
                for it in ESTADO["ifs"].values():
                    if self.path.endswith(it[".id"]):
                        it.update(disabled=corpo["disabled"], running="false" if corpo["disabled"] == "true" else "true")
            print(f"[mock] PATCH {self.path} {corpo}", flush=True)
        self._json({})


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8728
    threading.Thread(target=avancar, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", porta), H).serve_forever()
