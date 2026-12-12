"""Gera o CATALOGO.md de uma bateria registrada em execucoes/<id>/.

    python ferramentas/catalogar.py execucoes/noite_20261211_230407

Lista cada arquivo com tamanho e SHA-256 e resume cada experimento (duração,
fluxos, amostras, rótulos, lacunas), lendo os manifestos e datasets da pasta.
"""
import hashlib
import json
import os
import sys

import pandas as pd


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def tamanho(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


DESCRICOES = {
    "geral.log": "linha do tempo da bateria (início/fim de cada etapa)",
    "noite.json": "etapas, códigos de saída, durações e pacotes gerados",
    "verificar.log": "saída do `pibic verificar` (checklist do laboratório)",
    "mes2.log": "saída da bateria do Mês 2",
    "teste.log": "saída do experimento de validação (5 min)",
    "nao_uniforme.log": "saída do experimento principal (2 h)",
    "uniforme.log": "saída da linha de base uniforme (30 min)",
    "manifest.json": "metadados do run (t0, duração, semente, RouterOS, inventário)",
    "resumo.json": "contagens finais (fluxos ok/erro/timeout, amostras)",
    "eventos.csv": "anomalias aplicadas: horários planejados e reais",
    "cenario.json": "cenário gerado (fluxos, anomalias, λ por segundo)",
    "testes.csv": "resultado de cada teste iperf3 do Mês 2",
    "resumo_testes.csv": "testes do Mês 2 + deltas de contadores do R1",
    "pings.json": "testes de conectividade do Mês 2",
}


def descrever(nome):
    if nome in DESCRICOES:
        return DESCRICOES[nome]
    if nome.startswith("dataset_1s_") and nome.endswith(".csv"):
        return "dataset de 1 s (features + rótulo) – CSV"
    if nome.startswith("dataset_1s_") and nome.endswith(".parquet"):
        return "mesmo dataset em Parquet"
    if nome.startswith("fluxos_"):
        return "tabela de fluxos iperf3"
    if nome.endswith(".tar.gz"):
        return "pacote bruto do run, como saiu do laboratório"
    if nome.endswith(".png"):
        return "figura gerada pelo notebook"
    return ""


def main():
    pasta = sys.argv[1].rstrip("/")
    bid = os.path.basename(pasta)
    noite = json.load(open(os.path.join(pasta, "noite.json"), encoding="utf-8"))
    L = [f"# Catálogo da bateria `{bid}`", ""]
    L += ["## Etapas", "", "| Etapa | Código | Duração | Pacote |", "|---|---|---|---|"]
    for e in noite["etapas"]:
        L.append(f"| {e['etapa']} | {e['codigo']} | {e['duracao_s']/60:.1f} min | "
                 f"{', '.join(e['pacotes']) or '–'} |")
    L += ["", "## Experimentos", ""]
    L += ["| Run | Perfil | Início | Duração | Fluxos ok / erro / timeout | Amostras telemetria | "
          "Segundos | Lacunas de relógio | Rótulos (s) |", "|---|---|---|---|---|---|---|---|---|"]
    runs = os.path.join(pasta, "runs")
    for r in sorted(os.listdir(runs)):
        man = json.load(open(os.path.join(runs, r, "manifest.json"), encoding="utf-8"))
        res_p = os.path.join(runs, r, "resumo.json")
        res = json.load(open(res_p, encoding="utf-8")) if os.path.exists(res_p) else {}
        fx = res.get("fluxos", {})
        tp = os.path.join(runs, r, "testes.csv")
        if not fx and os.path.exists(tp):   # Mês 2: um "fluxo" por teste iperf3
            st = pd.read_csv(tp)["status"]
            fx = {"ok": int((st == "ok").sum()), "erro": int((st == "erro").sum()),
                  "timeout": int((st == "timeout").sum())}
        perfil = man.get("perfil", "mes2")
        ds_p = os.path.join(pasta, "datasets", f"dataset_1s_{perfil}.csv")
        if os.path.exists(ds_p):
            ds = pd.read_csv(ds_p)
            rot = "; ".join(f"{k} {v}" for k, v in ds["rotulo"].value_counts().items())
            seg, lac = len(ds), f"{int(ds['lacuna_relogio'].sum())} ({ds['lacuna_relogio'].mean()*100:.1f}%)"
        else:
            rot, seg, lac = "–", "–", "–"
        dur = man.get("duracao_s")
        L.append(f"| `{r}` | {perfil} | {man.get('inicio_local', '–')} | "
                 f"{dur/60:.0f} min | " if dur else f"| `{r}` | {perfil} | {man.get('inicio_local', '–')} | – | ")
        L[-1] += (f"{fx.get('ok', '–')} / {fx.get('erro', 0)} / {fx.get('timeout', 0)} | "
                  f"{man.get('amostras_telemetria', res.get('telemetria_amostras', '–'))} | {seg} | {lac} | {rot} |")
    L += ["", "## Arquivos", "", "| Arquivo | Tamanho | Descrição | SHA-256 |", "|---|---|---|---|"]
    for raiz, _, arqs in sorted(os.walk(pasta)):
        for a in sorted(arqs):
            if a == "CATALOGO.md":
                continue
            p = os.path.join(raiz, a)
            rel = os.path.relpath(p, pasta).replace(os.sep, "/")
            L.append(f"| `{rel}` | {tamanho(os.path.getsize(p))} | {descrever(a)} | `{sha256(p)[:16]}…` |")
    L += ["", "Dicionário das colunas: [`datasets/DICIONARIO.md`](../../datasets/DICIONARIO.md).", ""]
    with open(os.path.join(pasta, "CATALOGO.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
