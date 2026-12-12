"""Gera os notebooks de análise em analise/ (edite aqui e rode de novo).

    python ferramentas/construir_notebooks.py
"""
import os

import nbformat as nbf

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

SETUP = r'''import os, sys, glob, json, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

RAIZ = os.path.abspath("..")
sys.path.insert(0, RAIZ)
from pibic import consolidar as cs, graficos as gr

gr.aplicar_estilo()
warnings.filterwarnings("ignore", category=FutureWarning)
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")
pd.set_option("display.max_columns", 60)

PASTA_DADOS = os.path.join(RAIZ, "dados")          # onde o baixar-dados.ps1 salva os .tar.gz
PASTA_FIGURAS = os.path.join(RAIZ, "relatorios", "figuras")


def mais_recente(sufixo):
    """Arquivo .tar.gz mais novo em dados/ cujo nome termina com _<sufixo>.tar.gz."""
    arqs = [a for a in glob.glob(os.path.join(PASTA_DADOS, "*.tar.gz"))
            if os.path.basename(a).endswith(f"_{sufixo}.tar.gz")
            and not (sufixo == "uniforme" and a.endswith("_nao_uniforme.tar.gz"))]
    return max(arqs, key=os.path.getmtime) if arqs else None
'''

# --------------------------------------------------------------------------- Mês 3
mes3 = [
    md("""# Mês 3 — Telemetria e dados: análise exploratória

**Projeto:** Data-Driven Networking: An Architecture for Infrastructure Self-Management (PIBIC UFC 2026-2027)

Este notebook lê um experimento gerado por `pibic experimento` (nó `col` do GNS3), monta o
**dataset de telemetria com resolução de 1 s** e faz a primeira análise exploratória:
estatísticas descritivas, séries temporais, distribuições, comparação normal × anomalia,
correlações, estrutura temporal e comparação entre tráfego uniforme e não uniforme.

**Como usar:** copie os `.tar.gz` para a pasta `dados/` (script `windows/baixar-dados.ps1`)
e rode tudo (*Run All*). Por padrão é usado o experimento `nao_uniforme` mais recente; para
escolher outro, preencha `CAMINHO_RUN` na célula abaixo."""),
    code(SETUP + r'''
# >>> AJUSTE AQUI SE QUISER UM EXPERIMENTO ESPECÍFICO <<<
CAMINHO_RUN = os.environ.get("PIBIC_RUN") or mais_recente("nao_uniforme") or mais_recente("teste")
CAMINHO_UNIFORME = os.environ.get("PIBIC_RUN_UNIFORME") or mais_recente("uniforme")   # opcional
print("experimento principal:", CAMINHO_RUN)
print("linha de base uniforme:", CAMINHO_UNIFORME)'''),
    md("## 1. Carregamento e visão geral"),
    code(r'''run = cs.carregar_run(CAMINHO_RUN)
man = run["manifest"]
if man.get("sintetico"):
    print("=" * 78)
    print("ATENÇÃO: DADOS SINTÉTICOS — servem só para testar o notebook.")
    print("Não use estes números no relatório. Rode o experimento no laboratório.")
    print("=" * 78)

ds = cs.montar_dataset(run)
ds["t_min"] = ds["t"] / 60
fl = cs.tabela_fluxos(run["fluxos"])
cen = run["cenario"]

print(f"run: {man['run_id']}  |  perfil: {man['perfil']}  |  semente: {man.get('semente')}")
print(f"duração: {man['duracao_s']/60:.0f} min  |  gargalo: {man.get('gargalo')}  |  "
      f"período do 'dia': {cen.get('periodo_dia_s') if cen else '-'} s")
print(f"RouterOS: {man.get('routeros', {}).get('version', '-')}")
print(f"dataset: {ds.shape[0]} linhas (segundos) x {ds.shape[1]} colunas")'''),
    code(r'''resumo_fluxos = (fl.groupby(["tipo", "proto"])
                   .agg(fluxos=("id", "count"), ok=("status", lambda s: (s == "ok").mean() * 100),
                        mediana_MB=("bytes_transferidos", lambda b: b.median() / 1e6),
                        total_GB=("bytes_transferidos", lambda b: b.sum() / 1e9),
                        vazao_media_mbps=("vazao_mbps", "mean"))
                   .rename(columns={"ok": "sucesso_%"}))
display(resumo_fluxos)

rot = ds["rotulo"].value_counts().rename("segundos").to_frame()
rot["%"] = rot["segundos"] / len(ds) * 100
display(rot)
if not run["eventos"].empty:
    ev = run["eventos"].copy()
    ev["inicio_min"] = (ev["inicio_real_ts"] - man["t0"]) / 60
    ev["duracao_s"] = ev["fim_real_ts"] - ev["inicio_real_ts"]
    display(ev[["id", "tipo", "inicio_min", "duracao_s", "parametros", "erro"]])'''),
    md("""## 2. Qualidade da coleta

Antes de analisar, confirma-se que a telemetria é confiável: proporção de segundos com
amostra válida, intervalo real entre amostras (o alvo é 1,000 s) e latência das consultas
à API REST.

**Saltos de relógio.** Na primeira bateria real observou-se que, a cada ~62–67 s, *todas* as
fontes (coletor no `col`, sondas de RTT no `cli1` e no `cli2`) ficam ao mesmo tempo de 1 a 7 s
sem registro, e que os contadores do roteador mostram só ~1 s de tráfego nesse intervalo.
É o relógio/agendamento da GNS3 VM, não a rede: esses segundos ficam marcados em
`lacuna_relogio` e **não são interpolados**; a taxa da amostra seguinte usa o intervalo
nominal de 1 s (ver `docs/06-historico-do-projeto.md`)."""),
    code(r'''sis = run["tel_sis"].sort_values("ts")
ok = sis[sis.ok == 1]
intervalos = ok["ts"].diff().dropna()
qualidade = pd.Series({
    "amostras": len(sis),
    "amostras com falha": int((sis.ok == 0).sum()),
    "segundos do experimento sem amostra (%)": (ds["coleta_ok"] == 0).mean() * 100,
    "saltos de relógio da GNS3 VM (intervalo > 1,5 s)": int((intervalos > 1.5).sum()),
    "segundos sem nenhuma observação — lacuna_relogio (%)": ds["lacuna_relogio"].mean() * 100,
    "intervalo médio entre amostras (s)": intervalos.mean(),
    "desvio do intervalo (ms)": intervalos.std() * 1000,
    "latência REST p50 (ms)": ok["latencia_ms"].median(),
    "latência REST p95 (ms)": ok["latencia_ms"].quantile(.95),
}).to_frame("valor")
display(qualidade)'''),
    md("""## 3. Estatísticas descritivas das métricas principais

Além de média, desvio e quantis, interessam o **coeficiente de variação (CV)**, a
**assimetria** e a **curtose**: tráfego real costuma ter CV alto, assimetria positiva (cauda
à direita) e curtose elevada (picos raros e intensos), ao contrário de uma carga uniforme."""),
    code(r'''METRICAS = ["fila_para_clientes_mbps", "fila_para_servidores_mbps", "utilizacao_gargalo",
            "fila_descartes_para_clientes_ps", "fila_descartes_para_servidores_ps", "fila_pacotes_enfileirados",
            "rtt_medio_ms", "rtt_p95_ms", "rtt_jitter_ms", "perda_sonda_pct", "fluxos_ativos",
            "novos_fluxos", "cpu_roteador_pct"]
METRICAS = [m for m in METRICAS if m in ds]
estat = cs.estatisticas(ds, METRICAS)
estat.index = [gr.nome(i) for i in estat.index]
display(estat)'''),
    md("""## 4. Séries temporais do experimento

Painéis com eixo de tempo comum e **um eixo y por painel** (sem eixo duplo). As faixas cinza
marcam as anomalias injetadas (ground truth)."""),
    code(r'''paineis = [
    (["fila_para_clientes_mbps", "fila_para_servidores_mbps"], "Vazão no gargalo (Mbit/s)"),
    (["utilizacao_gargalo"], "Utilização do gargalo"),
    (["fila_descartes_para_clientes_ps", "fila_descartes_para_servidores_ps"], "Descartes na fila (pacotes/s)"),
    (["rtt_medio_ms"], "RTT médio da sonda (ms)"),
    (["fluxos_ativos"], "Fluxos ativos"),
]
paineis = [(c, t) for c, t in paineis if all(x in ds for x in c)]
fig, eixos = plt.subplots(len(paineis), 1, figsize=(13, 2.1 * len(paineis)), sharex=True)
suav = ds.set_index("t_min")
for ax, (cols, titulo) in zip(eixos, paineis):
    for i, c in enumerate(cols):
        serie = suav[c].rolling(10, min_periods=1).mean()
        ax.plot(serie.index, serie.values, color=gr.SERIES[i], lw=1.2,
                label=gr.nome(c) if len(cols) > 1 else None)
    gr.faixas_anomalia(ax, ds, rotular=(ax is eixos[0]))
    ax.set_title(titulo, pad=14 if ax is eixos[0] else 4)
    if len(cols) > 1:
        ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1.0), fontsize=8)
    if "descartes" in titulo.lower():
        ax.set_yscale("symlog", linthresh=10)
        ax.set_title(titulo + " — escala symlog", pad=4)
eixos[-1].set_xlabel("tempo desde o início (min) — média móvel de 10 s")
fig.tight_layout()
gr.salvar(fig, PASTA_FIGURAS, "mes3_series_temporais.png")
plt.show()'''),
    md("""## 5. Não uniformidade: perfil "diário" comprimido

O gerador usa chegadas de Poisson **não homogêneo**, cuja intensidade segue um perfil diário
(madrugada, pico do almoço e pico da noite) comprimido em `periodo_dia_s`. Se a geração funcionou,
a vazão média por fase do dia deve reproduzir esse perfil, e o número de novos fluxos por segundo
deve acompanhar a intensidade planejada λ(t)."""),
    code(r'''if "fase_dia" in ds:
    d = ds[ds["anomalia"] == 0].copy()
    d["fase_bin"] = (d["fase_dia"] * 24).astype(int)          # 24 "horas"
    d["carga"] = d[["fila_para_clientes_mbps", "fila_para_servidores_mbps"]].sum(axis=1)
    g = d.groupby("fase_bin")["carga"]
    med, q1, q3 = g.mean(), g.quantile(.25), g.quantile(.75)
    lam = d.groupby("fase_bin")["lambda_planejado"].mean()
    novos = d.groupby("fase_bin")["novos_fluxos"].mean()

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.4))
    a1.fill_between(med.index, q1, q3, color=gr.SERIES[0], alpha=0.15, lw=0, label="intervalo interquartil")
    a1.plot(med.index, med.values, color=gr.SERIES[0], marker="o", ms=4, label="média")
    a1.set_title("Vazão total no gargalo por 'hora' do dia")
    a1.set_xlabel("hora do dia comprimido"); a1.set_ylabel("Mbit/s"); a1.legend(fontsize=8)
    a2.plot(lam.index, lam.values, color=gr.SERIES[0], marker="o", ms=4, label="λ planejado (fluxos/s)")
    a2.plot(novos.index, novos.values, color=gr.SERIES[1], marker="s", ms=4, label="novos fluxos observados/s")
    a2.set_title("Intensidade de chegadas: planejada × observada")
    a2.set_xlabel("hora do dia comprimido"); a2.legend(fontsize=8)
    fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes3_perfil_diario.png"); plt.show()
    print(f"razão pico/vale da vazão média por hora: {med.max() / max(med.min(), 1e-9):.1f}x")
    print(f"correlação λ planejado × novos fluxos observados: {np.corrcoef(lam, novos)[0, 1]:.3f}")
else:
    print("perfil sem ciclo diário (uniforme)")'''),
    md("""## 6. Distribuições

* **Histograma e CDF empírica** de utilização e RTT.
* **CCDF em escala log-log** dos bytes por fluxo: uma reta descendente na cauda indica
  distribuição de **cauda pesada**. O estimador de Hill dá o índice de cauda α; α < 2 implica
  variância infinita, propriedade associada à autossimilaridade do tráfego real."""),
    code(r'''fig, eixos = plt.subplots(1, 3, figsize=(13, 3.4))
u = ds["utilizacao_gargalo"].dropna()
eixos[0].hist(u, bins=50, color=gr.SERIES[0], alpha=0.85, edgecolor="white", linewidth=0.4)
eixos[0].set_title("Utilização do gargalo"); eixos[0].set_xlabel("fração da capacidade"); eixos[0].set_ylabel("segundos")
gr.cdf(eixos[1], ds["rtt_medio_ms"].values, "todos os segundos", gr.SERIES[0])
gr.cdf(eixos[1], ds.loc[ds.anomalia == 0, "rtt_medio_ms"].values, "só normais", gr.SERIES[1])
eixos[1].set_xscale("log"); eixos[1].set_title("CDF do RTT médio"); eixos[1].set_xlabel("ms (log)")
eixos[1].legend(fontsize=8)
for i, (tipo, sub) in enumerate(fl[fl.tipo.isin(["mouse", "elefante", "stream"])].groupby("tipo")):
    gr.ccdf_loglog(eixos[2], sub["bytes_transferidos"].values, tipo, gr.SERIES[i])
gr.ccdf_loglog(eixos[2], fl["bytes_transferidos"].values, "todos", "#191919")
eixos[2].set_title("CCDF dos bytes por fluxo (log-log)"); eixos[2].set_xlabel("bytes"); eixos[2].set_ylabel("P(X > x)")
eixos[2].legend(fontsize=8, markerscale=3)
fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes3_distribuicoes.png"); plt.show()

alfa = gr.estimador_hill(fl["bytes_transferidos"].dropna().values)
print(f"índice de cauda (Hill, 10% maiores fluxos): α = {alfa:.2f}")
print(f"os 10% maiores fluxos carregam {fl['bytes_transferidos'].nlargest(max(1, len(fl)//10)).sum() / fl['bytes_transferidos'].sum() * 100:.1f}% dos bytes")'''),
    md("""## 7. Normal × anomalia

Média de cada métrica por rótulo e boxplots. É uma primeira indicação de quais variáveis
separam cada tipo de anomalia (features candidatas para o modelo de ML do próximo mês)."""),
    code(r'''cols_rot = [c for c in ["utilizacao_gargalo", "fila_descartes_para_clientes_ps", "fila_descartes_para_servidores_ps",
                        "rtt_medio_ms", "rtt_jitter_ms", "perda_sonda_pct", "fluxos_ativos", "fila_pacotes_enfileirados"] if c in ds]
por_rotulo = ds.groupby("rotulo")[cols_rot].mean()
por_rotulo.columns = [gr.nome(c) for c in por_rotulo.columns]
display(por_rotulo)

ordem = ["normal"] + sorted(r for r in ds["rotulo"].unique() if r != "normal")
fig, eixos = plt.subplots(1, 4, figsize=(14, 3.6))
for ax, c in zip(eixos, ["utilizacao_gargalo", "rtt_medio_ms", "perda_sonda_pct", "fluxos_ativos"]):
    if c not in ds:
        continue
    dados = [ds.loc[ds.rotulo == r, c].dropna().values for r in ordem]
    ax.boxplot(dados, orientation="vertical", widths=0.55, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#cce3fd", edgecolor=gr.SERIES[0]), medianprops=dict(color="#0e3d7e", lw=1.6),
               whiskerprops=dict(color=gr.TEXTO_2), capprops=dict(color=gr.TEXTO_2))
    ax.set_xticks(range(1, len(ordem) + 1), [o.replace("_", "\n") for o in ordem], fontsize=7)
    ax.set_title(gr.nome(c), fontsize=10)
fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes3_normal_vs_anomalia.png"); plt.show()'''),
    md("""## 8. Correlação entre métricas

Correlação de **Spearman** (robusta a relações monotônicas não lineares e a outliers).
Útil para identificar redundância entre features e relações esperadas, como
utilização ↑ → fila ↑ → RTT ↑."""),
    code(r'''cols_corr = [c for c in ["fila_para_clientes_mbps", "fila_para_servidores_mbps", "utilizacao_gargalo",
                         "fila_pacotes_enfileirados", "fila_descartes_para_clientes_ps", "fila_descartes_para_servidores_ps",
                         "rtt_medio_ms", "rtt_jitter_ms", "perda_sonda_pct", "fluxos_ativos", "novos_fluxos",
                         "cpu_roteador_pct", "anomalia"] if c in ds and ds[c].nunique() > 1]
corr = ds[cols_corr].corr(method="spearman")
fig, ax = plt.subplots(figsize=(8.5, 7))
im = ax.imshow(corr.values, cmap=gr.DIVERGENTE, vmin=-1, vmax=1)
rotulos_c = [gr.nome(c) for c in cols_corr]
ax.set_xticks(range(len(cols_corr)), rotulos_c, rotation=60, ha="right", fontsize=8)
ax.set_yticks(range(len(cols_corr)), rotulos_c, fontsize=8)
ax.grid(False)
for i in range(len(cols_corr)):
    for j in range(len(cols_corr)):
        v = corr.values[i, j]
        if abs(v) >= 0.4 and i != j:
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                    color="white" if abs(v) > 0.75 else gr.TEXTO)
fig.colorbar(im, ax=ax, shrink=0.75, label="ρ de Spearman")
ax.set_title("Correlação entre métricas (valores |ρ| ≥ 0,4 anotados)")
fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes3_correlacao.png"); plt.show()'''),
    md("""## 9. Estrutura temporal

* **Autocorrelação (ACF)** da vazão: picos em múltiplos de `periodo_dia_s` confirmam a sazonalidade
  do perfil diário; decaimento lento indica dependência de longo prazo.
* **Média e desvio móveis (60 s)**: mostram que média e variância mudam ao longo do tempo.
* **Teste ADF (Dickey-Fuller aumentado)**: p-valor alto = não se rejeita raiz unitária
  (série não estacionária). Isso importa para a escolha dos modelos de séries temporais (LSTM etc.)."""),
    code(r'''from statsmodels.tsa.stattools import acf, adfuller

serie = ds[["fila_para_clientes_mbps", "fila_para_servidores_mbps"]].sum(axis=1).interpolate().bfill()
periodo = (cen or {}).get("periodo_dia_s") or 600
nlags = int(min(len(serie) - 2, 2.2 * periodo))
r = acf(serie, nlags=nlags, fft=True)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 3.4))
a1.plot(np.arange(len(r)) / 60, r, color=gr.SERIES[0])
for k in range(1, int(nlags / periodo) + 1):
    a1.axvline(k * periodo / 60, color=gr.FAIXA, lw=0.8, ls="--")
a1.axhline(0, color=gr.TEXTO_2, lw=0.6)
a1.set_title("Autocorrelação da vazão total"); a1.set_xlabel("defasagem (min) — tracejado = 1 'dia'")
m, s = serie.rolling(60).mean(), serie.rolling(60).std()
a2.plot(ds["t_min"], m, color=gr.SERIES[0], label="média móvel 60 s")
a2.plot(ds["t_min"], s, color=gr.SERIES[1], label="desvio móvel 60 s")
a2.set_title("Média e desvio móveis da vazão total"); a2.set_xlabel("min"); a2.set_ylabel("Mbit/s"); a2.legend(fontsize=8)
fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes3_estrutura_temporal.png"); plt.show()

adf = adfuller(serie.values[::5], autolag="AIC")
print(f"ADF: estatística={adf[0]:.3f}  p-valor={adf[1]:.4f}  ->",
      "não estacionária (não rejeita H0)" if adf[1] > 0.05 else "estacionária ao nível de 5%")'''),
    md("""## 10. Tráfego uniforme × não uniforme

Comparação com a linha de base (`pibic experimento --perfil uniforme`). Indicadores:
**CV** (desvio/média), **razão pico/média** (p99/média) e **índice de dispersão**
(variância/média das chegadas de fluxos por segundo; Poisson homogêneo ≈ 1, rajadas > 1).

Observação: na linha de base uniforme há só 24 fluxos, iniciados em blocos de 5 min; o índice
de dispersão das chegadas não é comparável ali (as chegadas são concentradas de propósito)."""),
    code(r'''def indicadores(d, f):
    carga = d[["fila_para_clientes_mbps", "fila_para_servidores_mbps"]].sum(axis=1).dropna()
    chegadas = d["novos_fluxos"].dropna()
    return pd.Series({
        "vazão média (Mbit/s)": carga.mean(),
        "CV da vazão": carga.std() / carga.mean(),
        "pico/média (p99/média)": carga.quantile(.99) / carga.mean(),
        "assimetria da vazão": carga.skew(),
        "índice de dispersão das chegadas": chegadas.var() / chegadas.mean() if chegadas.mean() else np.nan,
        "RTT p95 (ms)": d["rtt_medio_ms"].quantile(.95),
        "fluxos": len(f),
    })

if CAMINHO_UNIFORME:
    run_u = cs.carregar_run(CAMINHO_UNIFORME)
    ds_u = cs.montar_dataset(run_u)
    comp = pd.DataFrame({"uniforme": indicadores(ds_u, run_u["fluxos"]),
                         "não uniforme": indicadores(ds, fl)})
    display(comp)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.4))
    for i, (nome_, d) in enumerate([("uniforme", ds_u), ("não uniforme", ds)]):
        carga = d[["fila_para_clientes_mbps", "fila_para_servidores_mbps"]].sum(axis=1).dropna()
        a1.hist(carga.clip(upper=100), bins=np.linspace(0, 100, 61), density=True, alpha=0.55, color=gr.SERIES[i], label=nome_)
        janela = carga.iloc[:min(len(carga), 1800)]
        a2.plot(np.arange(len(janela)) / 60, janela.rolling(5, min_periods=1).mean(), color=gr.SERIES[i], lw=1, label=nome_)
    a1.set_title("Distribuição da vazão total"); a1.set_xlabel("Mbit/s (valores > 100 agrupados em 100)"); a1.set_ylabel("densidade"); a1.legend(fontsize=8)
    a2.set_title("Primeiros 30 min (média móvel 5 s)"); a2.set_xlabel("min"); a2.set_ylabel("Mbit/s"); a2.legend(fontsize=8)
    fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes3_uniforme_vs_nao_uniforme.png"); plt.show()
else:
    print("Sem run uniforme em dados/. Rode no col:  pibic experimento --perfil uniforme")'''),
    md("## 11. Exportação do dataset"),
    code(r'''saida = run["pasta"]
ds.drop(columns=["t_min"]).to_csv(os.path.join(saida, "dataset_1s.csv"), index=False)
try:
    ds.drop(columns=["t_min"]).to_parquet(os.path.join(saida, "dataset_1s.parquet"), index=False)
except Exception as exc:
    print("parquet não gerado:", exc)
fl.to_csv(os.path.join(saida, "fluxos.csv"), index=False)
print("dataset salvo em", saida)
print("figuras em", PASTA_FIGURAS)'''),
    md("""## 12. Roteiro de interpretação (preencher com os resultados reais)

1. **Qualidade da coleta:** a telemetria a 1 Hz foi estável? (falhas, desvio do intervalo)
2. **Não uniformidade:** o perfil diário aparece na vazão? Qual a razão pico/vale? O CV e o
   índice de dispersão são maiores que na linha de base uniforme?
3. **Cauda pesada:** a CCDF é aproximadamente linear em log-log? Qual o α de Hill? Que fração dos bytes vem dos 10% maiores fluxos?
4. **Anomalias:** quais métricas mudam em cada tipo? Há anomalias pouco visíveis (ex.: gargalo
   reduzido de madrugada, quando a carga já é baixa)?
5. **Correlações:** quais features são redundantes e quais trazem informação nova?
6. **Estrutura temporal:** a série é estacionária? A ACF mostra sazonalidade no período do "dia"?
7. **Próximo passo (Mês 4):** features candidatas e modelos (Random Forest para classificação
   dos rótulos; LSTM para previsão de utilização/RTT)."""),
]

# --------------------------------------------------------------------------- Mês 2
mes2 = [
    md("""# Mês 2 (refeito no VMware Pro) — validação da topologia e padrões de tráfego

Lê o experimento gerado por `pibic mes2` no nó `col`: testes de conectividade e seis padrões
de tráfego iperf3 (TCP, TCP paralelo, TCP reverso, UDP abaixo e acima do gargalo, dois TCP
concorrentes), executados **sem limite** (capacidade da topologia) e **com o gargalo de 50 Mbit/s**,
com a telemetria do roteador coletada em paralelo."""),
    code(SETUP + r'''
CAMINHO_RUN = os.environ.get("PIBIC_RUN_MES2") or mais_recente("mes2")
print("experimento:", CAMINHO_RUN)'''),
    code(r'''run = cs.carregar_run(CAMINHO_RUN)
man = run["manifest"]
if man.get("sintetico"):
    print("ATENÇÃO: DADOS DE TESTE — não use no relatório.")
print(f"RouterOS: {man.get('routeros', {}).get('version', '-')}   gargalo: {man.get('gargalo')}")
pings = pd.read_json(os.path.join(run["pasta"], "pings.json"))
pings["perda_%"] = (1 - pings.recebidos / pings.enviados) * 100
display(pings[["origem", "destino", "enviados", "recebidos", "perda_%", "rtt_min_ms", "rtt_medio_ms", "rtt_max_ms"]])'''),
    code(r'''t = cs.resumo_mes2(run)
cols = ["fase", "teste", "cliente", "servidor", "status", "vazao_mbps", "retransmissoes", "rtt_medio_ms",
        "jitter_ms", "perda_pct", "ether3_delta_tx_byte", "ether3_delta_tx_queue_drop", "fila_delta_dropped_down"]
display(t[[c for c in cols if c in t]])'''),
    code(r'''agg = t.groupby(["teste", "fase"])["vazao_mbps"].sum().unstack("fase")
ordem = [n for n in ["tcp_30s", "tcp_paralelo_4", "tcp_reverso", "udp_10M", "udp_80M", "tcp_concorrente"] if n in agg.index]
agg = agg.loc[ordem]
fases = [f for f in ["capacidade", "gargalo"] if f in agg.columns]
fig, ax = plt.subplots(figsize=(10, 3.6))
x = np.arange(len(agg)); w = 0.38
for i, f in enumerate(fases):
    barras = ax.bar(x + (i - (len(fases) - 1) / 2) * w, agg[f], width=w - 0.03, color=gr.SERIES[i],
                    label="sem limite (capacidade)" if f == "capacidade" else "com gargalo de 50 Mbit/s")
    ax.bar_label(barras, fmt="%.1f", fontsize=7, padding=2, color=gr.TEXTO_2)
ax.set_xticks(x, [o.replace("_", " ") for o in agg.index])
ax.set_ylabel("Mbit/s (recebido)"); ax.set_title("Vazão por padrão de tráfego", pad=26)
ax.legend(fontsize=8, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False)
fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes2_vazao_por_teste.png"); plt.show()'''),
    code(r'''tif = cs.taxas_interfaces(run["tel_if"])
t0 = run["tel_if"]["ts"].min()
fig, ax = plt.subplots(figsize=(12, 3.2))
for i, nome in enumerate(["ether3", "ether2"]):
    g = tif[tif.interface == nome]
    ax.plot((g.ts - t0) / 60, g.tx_mbps, color=gr.SERIES[i], lw=1, label=f"{nome} TX")
for _, l in t.drop_duplicates(["fase", "teste"]).iterrows():
    ax.axvspan((l.inicio_ts - t0) / 60, (l.fim_ts - t0) / 60, color=gr.FAIXA, alpha=0.12, lw=0)
    ax.text(((l.inicio_ts + l.fim_ts) / 2 - t0) / 60, 1.0, l.teste.replace("_", " "), rotation=90, fontsize=6,
            transform=ax.get_xaxis_transform(), ha="center", va="top", color=gr.TEXTO_2)
ax.set_title("Telemetria do R1 durante a bateria (1 amostra/s)"); ax.set_xlabel("min"); ax.set_ylabel("Mbit/s"); ax.legend(fontsize=8)
fig.tight_layout(); gr.salvar(fig, PASTA_FIGURAS, "mes2_telemetria.png"); plt.show()'''),
    md("""## Comparação com o relatório anterior (VirtualBox/WSL2, CHR com licença free)

| Métrica (TCP 30 s) | Relatório anterior | Novo ambiente |
|---|---|---|
| Vazão do receptor | 0,983 Mbit/s | ver tabela acima (`tcp_30s`, fase capacidade) |
| Retransmissões | 420 | idem |
| RTT médio | 127,5 ms | idem |

A vazão de ~1 Mbit/s do relatório anterior coincide com o limite de 1 Mbit/s por interface da
licença *free* do MikroTik CHR; com a licença *trial* e o KVM habilitado, a capacidade
passa a ser limitada pela CPU emulada e pelo gargalo configurado."""),
]


def salvar(celulas, nome):
    nb = nbf.v4.new_notebook()
    nb["cells"] = celulas
    nb["metadata"] = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                      "language_info": {"name": "python"}}
    caminho = os.path.join(RAIZ, "analise", nome)
    nbf.write(nb, caminho)
    print("gerado", caminho)


if __name__ == "__main__":
    salvar(mes3, "analise_exploratoria_mes3.ipynb")
    salvar(mes2, "analise_mes2.ipynb")
