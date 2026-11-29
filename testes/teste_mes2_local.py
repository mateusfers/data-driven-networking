"""Roda a bateria do Mês 2 localmente (mock + iperf3 em loopback), testes de 4 s."""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teste_integracao_local as h  # noqa: E402  (configura mock, SSH local e IPs 127.0.0.x)
from pibic import config, mes2  # noqa: E402

mes2.DUR = 4
sys.argv = ["mes2"]
mock = subprocess.Popen([sys.executable, os.path.join(h.RAIZ, "testes", "mock_routeros.py"), str(h.PORTA_MOCK)])
procs = [subprocess.Popen(["iperf3", "-s", "-p", str(p), "-B", ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
         for ip in ("127.0.0.21", "127.0.0.22") for p in config.PORTAS_IPERF]
time.sleep(1.5)
try:
    mes2.main()
finally:
    for p in procs + [mock]:
        p.terminate()
print("RUNS:", os.listdir(os.path.join(config.DADOS_DIR, "runs")), config.DADOS_DIR)
