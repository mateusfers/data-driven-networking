import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "black",
    "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black", "axes.spines.top": False,
    "axes.spines.right": False, "savefig.dpi": 200, "savefig.bbox": "tight"})
R = "/home/claude/data-driven-networking/"
# 1) Mês 2
t = pd.read_csv(R + "dados/20261211_230424_mes2/testes.csv")
nomes = {"tcp_30s": "TCP\n1 conexão", "tcp_paralelo_4": "TCP\n4 conexões", "tcp_reverso": "TCP\ndownload",
         "udp_10M": "UDP\n10 Mbit/s", "udp_80M": "UDP\n80 Mbit/s", "tcp_concorrente": "2 clientes\nTCP"}
v = t.groupby(["fase", "teste"]).bps_recebido.sum().div(1e6).unstack(0).reindex(list(nomes))
x = np.arange(len(nomes)); w = 0.38
fig, ax = plt.subplots(figsize=(9, 3.6))
ax.bar(x - w/2, v["capacidade"], w, color="black", label="sem limite")
ax.bar(x + w/2, v["gargalo"], w, color="white", edgecolor="black", hatch="///", label="com gargalo de 50 Mbit/s")
ax.set_xticks(x, nomes.values()); ax.set_ylabel("Mbit/s recebidos"); ax.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.15))
ax.yaxis.grid(True, color="#cccccc", lw=0.6); ax.set_axisbelow(True)
fig.savefig("pb/fig_mes2.png")
# 2) ciclo diário
d = pd.read_csv(R + "datasets/dataset_1s_nao_uniforme.csv"); d = d[d.lacuna_relogio == 0].copy()
d["hora"] = np.floor(d.fase_dia * 24).astype(int)
d["vazao"] = d.fila_para_clientes_mbps + d.fila_para_servidores_mbps
g = d.groupby("hora").agg(vazao=("vazao", "mean"))
n = d[d.rotulo == "normal"].groupby("hora").agg(plan=("lambda_planejado", "mean"), obs=("novos_fluxos", "mean"))
g = g.join(n)
print("corr", g.plan.corr(g.obs).round(3))
fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.4))
a.plot(g.index, g.vazao, color="black", marker="o", ms=4); a.set_title("Vazão média por hora do \"dia\"", fontsize=11)
a.set_xlabel("hora do dia"); a.set_ylabel("Mbit/s")
b.plot(g.index, g.plan, color="black", lw=2, label="planejado"); b.plot(g.index, g.obs, color="black", ls="--", marker="s", ms=3.5, label="observado")
b.set_title("Conexões novas por segundo", fontsize=11); b.set_xlabel("hora do dia"); b.legend(frameon=False)
for ax_ in (a, b): ax_.set_xticks(range(0, 24, 4)); ax_.yaxis.grid(True, color="#cccccc", lw=0.6); ax_.set_axisbelow(True)
fig.tight_layout(); fig.savefig("pb/fig_ciclo.png")
# 3) séries com anomalias
full = pd.read_csv(R + "datasets/dataset_1s_nao_uniforme.csv")
full["vazao"] = full.fila_para_clientes_mbps + full.fila_para_servidores_mbps
m = full.set_index(full.t / 60)
nome = {"latencia_alta": "latência", "ddos_udp": "DDoS", "gargalo_reduzido": "gargalo", "perda_pacotes": "perda",
        "flash_crowd": "pico", "falha_link": "queda"}
seg = []
an = full[full.anomalia == 1]
for aid, gq in an.groupby("anomalia_id"):
    seg.append((gq.t.min()/60, gq.t.max()/60, nome.get(gq.rotulo.iloc[0], gq.rotulo.iloc[0])))
fig, axs = plt.subplots(3, 1, figsize=(10, 6.2), sharex=True)
series = [("vazao", "Vazão (Mbit/s)"), ("rtt_medio_ms", "Tempo de resposta (ms)"), ("perda_sonda_pct", "Perda no ping (%)")]
for ax_, (c, lab) in zip(axs, series):
    for i0, i1, nm in seg:
        ax_.axvspan(i0, i1, color="#d9d9d9", lw=0)
    ax_.plot(m.index, m[c].rolling(15, min_periods=5).median(), color="black", lw=0.9)
    ax_.set_ylabel(lab, fontsize=10)
axs[1].set_yscale("log")
for i0, i1, nm in seg:
    axs[0].text((i0+i1)/2, axs[0].get_ylim()[1]*1.02, nm, ha="center", va="bottom", fontsize=8.5)
axs[-1].set_xlabel("minutos desde o início")
fig.tight_layout(); fig.savefig("pb/fig_anomalias.png")
print("ok", g.vazao.max()/g.vazao.min())
