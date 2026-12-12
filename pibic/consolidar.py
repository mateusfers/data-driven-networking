"""Consolidação de um experimento em um dataset tabular de 1 segundo.

Roda no Windows (ou em qualquer máquina com pandas), não nos containers:

    python -m pibic.consolidar dados/20261129_101500_nao_uniforme.tar.gz

Gera, dentro da pasta do experimento:
    dataset_1s.csv / dataset_1s.parquet   uma linha por segundo (features + rótulo)
    fluxos.csv                            uma linha por fluxo iperf3
O notebook de análise usa as mesmas funções.
"""
import argparse
import json
import os
import tarfile

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- leitura


def extrair(caminho):
    """Aceita a pasta do experimento ou o .tar.gz; devolve a pasta."""
    if os.path.isdir(caminho):
        return caminho
    if caminho.endswith(".tar.gz"):
        base = os.path.dirname(os.path.abspath(caminho))
        with tarfile.open(caminho) as tar:
            membros = [m for m in tar.getmembers()
                       if not (m.name.startswith("/") or ".." in m.name.split("/"))]
            topo = membros[0].name.split("/")[0]   # pasta interna (= run_id)
            destino = os.path.join(base, topo)
            if not os.path.isfile(os.path.join(destino, "manifest.json")):
                tar.extractall(base, members=membros)
        return destino
    raise FileNotFoundError(caminho)


def _ler_csv(pasta, nome):
    p = os.path.join(pasta, nome)
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()


def carregar_run(caminho):
    pasta = extrair(caminho)
    run = {"pasta": pasta}
    with open(os.path.join(pasta, "manifest.json"), encoding="utf-8") as f:
        run["manifest"] = json.load(f)
    p = os.path.join(pasta, "cenario.json")
    run["cenario"] = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
    run["tel_if"] = _ler_csv(pasta, "tel_interfaces.csv")
    run["tel_fila"] = _ler_csv(pasta, "tel_fila.csv")
    run["tel_sis"] = _ler_csv(pasta, "tel_sistema.csv")
    run["eventos"] = _ler_csv(pasta, "eventos.csv")
    run["testes"] = _ler_csv(pasta, "testes.csv")   # só no run do Mês 2
    rtts = [pd.read_csv(os.path.join(pasta, n)) for n in sorted(os.listdir(pasta))
            if n.startswith("rtt_") and n.endswith(".csv")]
    run["rtt"] = pd.concat(rtts, ignore_index=True) if rtts else pd.DataFrame()
    linhas = []
    for n in sorted(os.listdir(pasta)):
        if n.startswith("fluxos_") and n.endswith(".jsonl"):
            with open(os.path.join(pasta, n), encoding="utf-8") as f:
                linhas += [json.loads(l) for l in f if l.strip()]
    run["fluxos"] = pd.DataFrame(linhas)
    return run


# ---------------------------------------------------------------- taxas


SALTO_RELOGIO_S = 1.5   # intervalo entre amostras de 1 Hz acima disto = salto/pausa da VM


def _taxa(df, coluna, fator=1.0):
    """Diferença entre amostras consecutivas / intervalo; zera resets de contador.

    Nos saltos de relógio da GNS3 VM (ver docs/06) o intervalo medido é de 2 a 8 s,
    mas os contadores do roteador mostram que passou só ~1 s de tráfego: nesse caso
    a taxa usa o intervalo nominal de 1 s em vez do intervalo do relógio."""
    dv = df[coluna].astype(float).diff()
    dt = df["ts"].diff()
    dt = dt.where(dt <= SALTO_RELOGIO_S, 1.0)
    taxa = dv / dt * fator
    return taxa.where(dv >= 0)


def taxas_interfaces(tel_if):
    if tel_if.empty:
        return pd.DataFrame()
    partes = []
    for nome, g in tel_if.sort_values("ts").groupby("interface"):
        g = g.copy()
        out = pd.DataFrame({"ts": g["ts"], "interface": nome, "running": g["running"]})
        out["rx_mbps"] = _taxa(g, "rx_byte", 8 / 1e6)
        out["tx_mbps"] = _taxa(g, "tx_byte", 8 / 1e6)
        out["rx_pps"] = _taxa(g, "rx_packet")
        out["tx_pps"] = _taxa(g, "tx_packet")
        for c in ("tx_queue_drop", "rx_drop", "tx_drop", "rx_error", "tx_error"):
            if c in g and g[c].notna().any():
                out[f"{c}_ps"] = _taxa(g, c)
        partes.append(out)
    return pd.concat(partes, ignore_index=True)


def taxas_fila(tel_fila):
    """Na fila simples do RouterOS com target=LAN de servidores:
    'down' = tráfego PARA os servidores (uploads dos clientes);
    'up'   = tráfego VINDO dos servidores (downloads dos clientes)."""
    if tel_fila.empty:
        return pd.DataFrame()
    g = tel_fila.sort_values("ts")
    out = pd.DataFrame({"ts": g["ts"]})
    out["fila_para_servidores_mbps"] = _taxa(g, "bytes_down", 8 / 1e6)
    out["fila_para_clientes_mbps"] = _taxa(g, "bytes_up", 8 / 1e6)
    out["fila_descartes_para_servidores_ps"] = _taxa(g, "dropped_down")
    out["fila_descartes_para_clientes_ps"] = _taxa(g, "dropped_up")
    out["fila_pacotes_enfileirados"] = g[["queued_pkts_down", "queued_pkts_up"]].astype(float).sum(axis=1)
    out["fila_limite_mbps"] = g["max_limit_down_bps"].astype(float) / 1e6
    return out


# ---------------------------------------------------------------- dataset 1 s

INTERFACES_DADOS = ("ether2", "ether3")   # LAN de clientes e LAN de servidores


def _por_segundo(df, t0, agg="mean"):
    df = df.copy()
    df["t"] = np.floor(df["ts"] - t0).astype(int)
    return df.drop(columns=["ts"]).groupby("t").agg(agg)


def rtt_por_segundo(rtt, t0):
    if rtt.empty:
        return pd.DataFrame()
    r = rtt.copy()
    # um seq "sem_resposta" que depois recebeu resposta não é perda
    respondidos = set(zip(r.loc[r.evento == "resposta", "origem"], r.loc[r.evento == "resposta", "seq"]))
    r["perdido"] = (r.evento == "sem_resposta") & ~pd.Series(list(zip(r.origem, r.seq))).isin(respondidos).values
    r = r[(r.evento == "resposta") | r.perdido]
    r["t"] = np.floor(r["ts"] - t0).astype(int)
    g = r.groupby("t")
    out = pd.DataFrame({
        "rtt_medio_ms": g["rtt_ms"].mean(),
        "rtt_p95_ms": g["rtt_ms"].quantile(0.95),
        "rtt_jitter_ms": g["rtt_ms"].std(),
        "perda_sonda_pct": g["perdido"].mean() * 100,
    })
    return out


def fluxos_por_segundo(fluxos, t0, duracao):
    idx = pd.RangeIndex(0, int(duracao) + 1, name="t")
    if fluxos.empty:
        return pd.DataFrame(index=idx)
    f = fluxos.dropna(subset=["inicio_real_ts", "fim_real_ts"])
    ini = np.clip(np.floor(f.inicio_real_ts - t0).astype(int), 0, len(idx) - 1)
    fim = np.clip(np.floor(f.fim_real_ts - t0).astype(int), 0, len(idx) - 1)
    out = pd.DataFrame(index=idx)
    for nome, filtro in (("fluxos_ativos", slice(None)), ("fluxos_ativos_tcp", f.proto == "tcp"),
                         ("fluxos_ativos_udp", f.proto == "udp")):
        delta = np.zeros(len(idx) + 1)
        np.add.at(delta, ini[filtro].values, 1)
        np.add.at(delta, fim[filtro].values + 1, -1)
        out[nome] = np.cumsum(delta)[:-1]
    out["novos_fluxos"] = np.bincount(ini, minlength=len(idx))[:len(idx)]
    erro = f.status != "ok"
    out["fluxos_com_erro"] = np.bincount(fim[erro], minlength=len(idx))[:len(idx)]
    return out


def rotulos(eventos, cenario, t0, idx):
    rot = pd.DataFrame(index=idx)
    rot["rotulo"] = "normal"
    rot["anomalia_id"] = ""
    linhas = []
    if eventos is not None and not eventos.empty:
        for _, e in eventos.iterrows():
            ini = e.get("inicio_real_ts", e.get("inicio_plan_ts"))
            fim = e.get("fim_real_ts", e.get("fim_plan_ts"))
            linhas.append((e["id"], e["tipo"], ini - t0, fim - t0))
    elif cenario:
        linhas = [(a["id"], a["tipo"], a["inicio_s"], a["fim_s"]) for a in cenario["anomalias"]]
    for aid, tipo, a, b in linhas:
        m = (rot.index >= np.floor(a)) & (rot.index < np.ceil(b))
        rot.loc[m, "rotulo"] = tipo
        rot.loc[m, "anomalia_id"] = aid
    rot["anomalia"] = (rot["rotulo"] != "normal").astype(int)
    return rot


def montar_dataset(run):
    man = run["manifest"]
    t0, dur = man["t0"], man["duracao_s"]
    idx = pd.RangeIndex(0, int(dur) + 1, name="t")
    ds = pd.DataFrame(index=idx)
    ds["ts"] = t0 + ds.index
    cen = run["cenario"]
    if cen and cen.get("periodo_dia_s"):
        ds["fase_dia"] = (ds.index % cen["periodo_dia_s"]) / cen["periodo_dia_s"]
        lam = cen.get("lambda_por_segundo") or []
        ds["lambda_planejado"] = pd.Series(lam[:len(idx)], index=idx[:len(lam)])

    tif = taxas_interfaces(run["tel_if"])
    for nome in sorted(tif["interface"].unique()) if not tif.empty else []:
        if nome not in INTERFACES_DADOS:   # gerência, porta sem cabo, loopback
            continue
        sub = _por_segundo(tif[tif.interface == nome].drop(columns=["interface"]), t0)
        sub.columns = [f"{nome}_{c}" for c in sub.columns]
        ds = ds.join(sub, how="left")

    tq = taxas_fila(run["tel_fila"])
    if not tq.empty:
        ds = ds.join(_por_segundo(tq, t0), how="left")
        carga = ds[["fila_para_servidores_mbps", "fila_para_clientes_mbps"]].max(axis=1)
        ds["utilizacao_gargalo"] = (carga / ds["fila_limite_mbps"]).clip(upper=1.5)

    sis = run["tel_sis"]
    if not sis.empty:
        s = sis[["ts", "ok", "latencia_ms", "cpu_load"]].copy()
        s = _por_segundo(s, t0)
        ds = ds.join(s.rename(columns={"ok": "coleta_ok", "latencia_ms": "latencia_coleta_ms",
                                       "cpu_load": "cpu_roteador_pct"}), how="left")
        ds["coleta_ok"] = ds["coleta_ok"].fillna(0)

    ds = ds.join(rtt_por_segundo(run["rtt"], t0), how="left")
    ds = ds.join(fluxos_por_segundo(run["fluxos"], t0, dur), how="left")
    ds = ds.join(rotulos(run["eventos"], cen, t0, idx), how="left")
    # Segundos sem nenhuma observação (nem telemetria nem sonda de RTT): o relógio
    # da GNS3 VM saltou ou a VM inteira ficou pausada. Não são interpolados.
    tel = "cpu_roteador_pct" if "cpu_roteador_pct" in ds else None
    sem_tel = ds[tel].isna() if tel else True
    sem_rtt = ds["rtt_medio_ms"].isna() if "rtt_medio_ms" in ds else True
    ds["lacuna_relogio"] = (sem_tel & sem_rtt).astype(int)
    return ds.reset_index()


def tabela_fluxos(fluxos):
    if fluxos.empty:
        return fluxos
    f = fluxos.copy()
    f["duracao_real_s"] = f["fim_real_ts"] - f["inicio_real_ts"]
    f["bytes_transferidos"] = f.get("bytes_recebidos").fillna(f.get("bytes_enviados"))
    f["vazao_mbps"] = f.get("bps_recebido").fillna(f.get("bps_enviado")) / 1e6
    f["anomalia"] = f["anomalia"].fillna("")
    return f


# ---------------------------------------------------------------- estatística


def estatisticas(df, colunas=None):
    """Estatísticas descritivas usuais + CV, assimetria e curtose."""
    colunas = colunas or [c for c in df.columns if df[c].dtype.kind in "fi"]
    linhas = {}
    for c in colunas:
        x = df[c].dropna().astype(float)
        if x.empty:
            continue
        media = x.mean()
        linhas[c] = {
            "n": len(x), "media": media, "desvio": x.std(), "min": x.min(),
            "p25": x.quantile(.25), "mediana": x.median(), "p75": x.quantile(.75),
            "p95": x.quantile(.95), "p99": x.quantile(.99), "max": x.max(),
            "cv": x.std() / media if media else np.nan,
            "assimetria": x.skew(), "curtose": x.kurt(),
        }
    return pd.DataFrame(linhas).T


def resumo_mes2(run):
    """Uma linha por teste do Mês 2 com o iperf3 + deltas das interfaces no intervalo."""
    t = run["testes"].copy()
    tif = run["tel_if"]
    if t.empty:
        return t
    for nome in ("ether2", "ether3"):
        g = tif[tif.interface == nome].sort_values("ts")
        for col in ("rx_byte", "tx_byte", "tx_queue_drop"):
            ini = np.interp(t.inicio_ts, g.ts, g[col].astype(float))
            fim = np.interp(t.fim_ts, g.ts, g[col].astype(float))
            t[f"{nome}_delta_{col}"] = (fim - ini).round()
    q = run["tel_fila"].sort_values("ts")
    if not q.empty:
        for col in ("dropped_down", "dropped_up"):
            t[f"fila_delta_{col}"] = (np.interp(t.fim_ts, q.ts, q[col].astype(float)) -
                                      np.interp(t.inicio_ts, q.ts, q[col].astype(float))).round()
    t["vazao_mbps"] = t.get("bps_recebido").fillna(t.get("bps_enviado")) / 1e6
    return t


def main():
    ap = argparse.ArgumentParser(description="Consolida um experimento em dataset de 1 s")
    ap.add_argument("caminho", help="pasta ou .tar.gz do experimento")
    a = ap.parse_args()
    run = carregar_run(a.caminho)
    if run["manifest"].get("perfil") == "mes2":
        r = resumo_mes2(run)
        r.to_csv(os.path.join(run["pasta"], "resumo_testes.csv"), index=False)
        print(r[["fase", "teste", "cliente", "status", "vazao_mbps"]].to_string(index=False))
        return
    ds = montar_dataset(run)
    ds.to_csv(os.path.join(run["pasta"], "dataset_1s.csv"), index=False)
    try:
        ds.to_parquet(os.path.join(run["pasta"], "dataset_1s.parquet"), index=False)
    except (ImportError, ValueError):
        pass
    tabela_fluxos(run["fluxos"]).to_csv(os.path.join(run["pasta"], "fluxos.csv"), index=False)
    print(f"dataset_1s: {len(ds)} linhas x {ds.shape[1]} colunas")
    print(ds["rotulo"].value_counts().to_string())


if __name__ == "__main__":
    main()
