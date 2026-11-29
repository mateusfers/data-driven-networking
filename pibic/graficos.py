"""Estilo e utilitários de gráficos (matplotlib) usados nos notebooks.

Paleta categórica validada (ordem fixa; não reordenar): azul, laranja, verde-água.
Anomalias são marcadas com faixas cinza neutras + rótulo em texto (a
identidade vem do texto, não da cor).
"""
import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXTO = "#191919"
TEXTO_2 = "#666666"
GRADE = "#e6e6e6"
FAIXA = "#9a9a9a"
DIVERGENTE = LinearSegmentedColormap.from_list("azul_cinza_vermelho", ["#1757ac", "#84b9f3", "#efefef", "#f29a9b", "#c02e30"])
SEQUENCIAL = LinearSegmentedColormap.from_list("azul", ["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])

NOMES = {
    "fila_para_clientes_mbps": "Vazão p/ clientes (Mbit/s)",
    "fila_para_servidores_mbps": "Vazão p/ servidores (Mbit/s)",
    "utilizacao_gargalo": "Utilização do gargalo",
    "fila_descartes_para_clientes_ps": "Descartes na fila p/ clientes (pct/s)",
    "fila_descartes_para_servidores_ps": "Descartes na fila p/ servidores (pct/s)",
    "fila_pacotes_enfileirados": "Pacotes na fila",
    "rtt_medio_ms": "RTT médio (ms)",
    "rtt_p95_ms": "RTT p95 (ms)",
    "rtt_jitter_ms": "Jitter do RTT (ms)",
    "perda_sonda_pct": "Perda na sonda (%)",
    "fluxos_ativos": "Fluxos ativos",
    "novos_fluxos": "Novos fluxos/s",
    "cpu_roteador_pct": "CPU do roteador (%)",
    "ether2_tx_mbps": "ether2 TX (Mbit/s)",
    "ether3_tx_mbps": "ether3 TX (Mbit/s)",
    "ether3_tx_queue_drop_ps": "ether3 tx-queue-drop/s",
}


def nome(col):
    return NOMES.get(col, col)


def aplicar_estilo():
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
        "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelcolor": TEXTO_2, "axes.edgecolor": GRADE, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRADE, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "xtick.color": TEXTO_2, "ytick.color": TEXTO_2, "xtick.major.size": 0, "ytick.major.size": 0,
        "lines.linewidth": 1.4, "legend.frameon": False, "text.color": TEXTO,
        "axes.prop_cycle": mpl.cycler(color=SERIES),
    })


def faixas_anomalia(ax, ds, eixo_x="t_min", rotular=True):
    """Sombreia os intervalos rotulados como anomalia (cinza neutro + texto)."""
    if "anomalia" not in ds:
        return
    x = ds[eixo_x].values
    a = ds["anomalia"].fillna(0).values.astype(int)
    rot = ds["rotulo"].values
    ini = None
    for i in range(len(a) + 1):
        ativo = i < len(a) and a[i] == 1
        if ativo and ini is None:
            ini = i
        elif not ativo and ini is not None:
            ax.axvspan(x[ini], x[i - 1], color=FAIXA, alpha=0.18, lw=0)
            if rotular:
                ax.text((x[ini] + x[i - 1]) / 2, 1.0, rot[ini].replace("_", " "), transform=ax.get_xaxis_transform(),
                        ha="center", va="bottom", fontsize=7, color=TEXTO_2, rotation=0, clip_on=False)
            ini = None


def cdf(ax, valores, rotulo=None, cor=None):
    v = np.sort(np.asarray(valores, dtype=float)[~np.isnan(valores)])
    if len(v) == 0:
        return
    y = np.arange(1, len(v) + 1) / len(v)
    ax.plot(v, y, label=rotulo, color=cor, lw=1.6)
    ax.set_ylim(0, 1.01)


def ccdf_loglog(ax, valores, rotulo=None, cor=None):
    v = np.sort(np.asarray(valores, dtype=float))
    v = v[v > 0]
    if len(v) == 0:
        return
    y = 1 - np.arange(len(v)) / len(v)
    ax.loglog(v, y, ".", ms=3, label=rotulo, color=cor, alpha=0.7)


def estimador_hill(valores, fracao_cauda=0.1):
    """Índice de cauda α (Hill) usando os k maiores valores. α < 2 = variância infinita."""
    v = np.sort(np.asarray(valores, dtype=float))[::-1]
    v = v[v > 0]
    k = max(5, int(len(v) * fracao_cauda))
    if len(v) <= k:
        return np.nan
    return 1.0 / np.mean(np.log(v[:k] / v[k]))


def salvar(fig, pasta, nome_arquivo):
    import os
    os.makedirs(pasta, exist_ok=True)
    fig.savefig(os.path.join(pasta, nome_arquivo))
