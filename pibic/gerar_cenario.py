"""Gera o cenário de tráfego (lista de fluxos + anomalias) de forma determinística.

Perfis
------
nao_uniforme  Tráfego "realista": chegadas de Poisson não homogêneo com perfil
              diário comprimido (madrugada, pico do almoço, pico da noite),
              variabilidade dia a dia, tamanhos/durações de cauda pesada
              (muitos fluxos pequenos e poucos fluxos grandes), mistura TCP/UDP
              e anomalias rotuladas (ground truth para ML supervisionado).
uniforme      Linha de base: carga constante (mesmos fluxos o tempo todo), sem
              anomalias. Serve de comparação com o não uniforme.
teste         Versão curta do não uniforme (5 min) para validar o ambiente.

Modelos usados
--------------
* Intensidade de chegadas  λ(t) = λ_pico · p(fase(t)) · r(t)
    p(φ): perfil diário normalizado (soma de gaussianas sobre a fase do dia)
    r(t): fator lento log-normal (processo AR(1) por minuto) = dias diferentes
  Para cada segundo t sorteia-se N ~ Poisson(λ(t)) chegadas (Poisson não
  homogêneo com intensidade constante por partes).
* Tipos de fluxo (proporções configuráveis):
    mouse     TCP com tamanho log-normal (mediana 200 kB): web, APIs
    elefante  TCP com duração Pareto (α=1,5, x_m=10 s) e taxa log-normal:
              downloads/backup; é a cauda pesada que dá autossimilaridade
    stream    UDP com taxa e duração log-normais: vídeo/voz
  60% dos fluxos são "download" (servidor -> cliente, iperf3 -R).
* Anomalias (cada uma com início/fim e parâmetros, gravadas como rótulo):
    flash_crowd       rajada de fluxos curtos (λ extra = 4·λ_pico)
    ddos_udp          fluxos UDP que somam ~2x a capacidade do gargalo
    gargalo_reduzido  a capacidade do gargalo cai para 30% (via API REST)
    latencia_alta     netem: +120 ms ±30 ms nos servidores
    perda_pacotes     netem: 3% de perda nos servidores
    falha_link        a interface da LAN de servidores cai por alguns segundos
"""
import argparse
import json
import math
import random

from . import config

PERFIS = {
    "nao_uniforme": {"duracao_s": 7200, "periodo_dia_s": 1800, "lambda_pico": 1.7,
                     "anomalias_por_hora": 4, "aquecimento_s": 120},
    "teste":        {"duracao_s": 300, "periodo_dia_s": 150, "lambda_pico": 1.0,
                     "anomalias_por_hora": 0, "n_anomalias": 2, "aquecimento_s": 40,
                     "tipos_anomalia": ["gargalo_reduzido", "ddos_udp"], "recuperacao_s": 30,
                     "duracao_anomalias": {"gargalo_reduzido": (40, 50), "ddos_udp": (30, 40)}},
    "uniforme":     {"duracao_s": 1800},
}

MIX_TIPOS = {"mouse": 0.80, "elefante": 0.08, "stream": 0.12}
FRACAO_DOWNLOAD = 0.6
TIPOS_ANOMALIA = ["flash_crowd", "ddos_udp", "gargalo_reduzido",
                  "latencia_alta", "perda_pacotes", "falha_link"]
RECUPERACAO_S = 120    # intervalo mínimo "limpo" depois de cada anomalia
FOLGA_PORTA_S = 2.0    # intervalo entre dois fluxos na mesma porta iperf3


def perfil_diario(fase):
    """Perfil normalizado (0..1] em função da fase do dia (0 = meia-noite)."""
    def g(mu, sigma):
        d = min(abs(fase - mu), 1 - abs(fase - mu))   # distância circular
        return math.exp(-0.5 * (d / sigma) ** 2)
    bruto = 0.12 + 0.55 * g(0.40, 0.09) + 0.30 * g(0.58, 0.07) + 0.90 * g(0.85, 0.07)
    return min(1.0, bruto / 1.05)


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:   # aproximação normal para λ grande
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    l, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= l:
            return k
        k += 1


def lognormal_mediana(rng, mediana, sigma):
    return mediana * math.exp(rng.gauss(0, sigma))


def pareto(rng, xm, alfa):
    return xm / (rng.random() ** (1.0 / alfa))


class AlocadorPortas:
    """Garante que dois fluxos nunca usem a mesma instância iperf3 ao mesmo tempo."""

    def __init__(self, servidores):
        self.livre_em = {s: {p: 0.0 for p in config.PORTAS_IPERF} for s in servidores}

    def alocar(self, servidor, inicio, janela):
        portas = self.livre_em[servidor]
        for p in sorted(portas, key=lambda x: portas[x]):
            if portas[p] <= inicio:
                portas[p] = inicio + janela + FOLGA_PORTA_S
                return p
        return None


def _novo_fluxo(rng, tipo, inicio, restante, gargalo_bps):
    """Sorteia parâmetros do fluxo. 'janela_s' = tempo reservado na porta."""
    f = {"tipo": tipo, "inicio_s": round(inicio, 3), "reverso": rng.random() < FRACAO_DOWNLOAD}
    if tipo == "mouse":
        b = int(min(5e6, max(20e3, lognormal_mediana(rng, 200e3, 1.2))))
        f.update(proto="tcp", bytes=b, duracao_s=None, taxa_bps=None,
                 janela_s=round(min(20.0, max(3.0, b * 8 / 2e6 + 2)), 1))
    elif tipo == "elefante":
        d = min(180.0, pareto(rng, 10.0, 1.5), restante - 2)
        taxa = min(0.8 * gargalo_bps, lognormal_mediana(rng, 6e6, 0.6))
        f.update(proto="tcp", bytes=None, duracao_s=max(1, int(d)), taxa_bps=int(taxa))
        f["janela_s"] = f["duracao_s"] + 3
    elif tipo == "stream":
        d = min(150.0, lognormal_mediana(rng, 45.0, 0.5), restante - 2)
        taxa = min(8e6, lognormal_mediana(rng, 2e6, 0.5))
        f.update(proto="udp", bytes=None, duracao_s=max(1, int(d)), taxa_bps=int(taxa))
        f["janela_s"] = f["duracao_s"] + 3
    return f


def _planejar_anomalias(rng, p, duracao):
    n = p.get("n_anomalias") or max(1, round(duracao / 3600 * p.get("anomalias_por_hora", 0)))
    tipos = list(p.get("tipos_anomalia", TIPOS_ANOMALIA))
    sequencia = []
    while len(sequencia) < n:   # cada tipo aparece antes de algum se repetir
        rng.shuffle(tipos)
        sequencia += tipos
    sequencia = sequencia[:n]

    duracoes = {"flash_crowd": (90, 150), "ddos_udp": (60, 90), "gargalo_reduzido": (120, 180),
                "latencia_alta": (100, 140), "perda_pacotes": (100, 140), "falha_link": (15, 30)}
    duracoes.update(p.get("duracao_anomalias", {}))
    recuperacao = p.get("recuperacao_s", RECUPERACAO_S)
    inicio_util = p.get("aquecimento_s", 120)
    fim_util = duracao - 60
    fatia = (fim_util - inicio_util) / n
    anomalias = []
    for i, tipo in enumerate(sequencia):
        d = rng.randint(*duracoes[tipo])
        a0 = inicio_util + i * fatia
        a1 = a0 + fatia - d - recuperacao
        if a1 <= a0:
            continue  # cenário curto demais para essa anomalia
        ini = round(rng.uniform(a0, a1), 1)
        par = {}
        if tipo == "gargalo_reduzido":
            par = {"fator": 0.3}
        elif tipo == "latencia_alta":
            par = {"netem": "delay 120ms 30ms distribution normal"}
        elif tipo == "perda_pacotes":
            par = {"netem": config.NETEM_BASE + " loss 3%"}
        elif tipo == "falha_link":
            par = {"interface": config.IF_LAN_SERVIDORES}
        elif tipo == "flash_crowd":
            par = {"multiplicador_lambda": 4.0, "mediana_bytes": 500e3}
        elif tipo == "ddos_udp":
            par = {"fluxos": 4, "fator_capacidade": 2.0}
        anomalias.append({"id": f"a{i + 1:02d}", "tipo": tipo, "inicio_s": ini,
                          "fim_s": round(ini + d, 1), "parametros": par})
    return anomalias


def gerar_nao_uniforme(p, semente, gargalo_bps, com_anomalias=True):
    rng = random.Random(semente)
    duracao, periodo, lam_pico = p["duracao_s"], p["periodo_dia_s"], p["lambda_pico"]
    clientes, servidores = config.nos_por_papel("cliente"), config.nos_por_papel("servidor")
    portas = AlocadorPortas(servidores)
    fluxos, descartados = [], 0

    candidatos = []

    def adicionar(f, anomalia=None, servidor=None, cliente=None):
        f["cliente"] = cliente or rng.choice(clientes)
        f["servidor"] = servidor or rng.choice(servidores)
        f["anomalia"] = anomalia
        candidatos.append(f)

    anomalias = _planejar_anomalias(rng, p, duracao) if com_anomalias else []

    # Fluxos "normais": Poisson não homogêneo, 1 s por vez
    log_r, serie_lambda = 0.0, []
    for t in range(duracao):
        if t % 60 == 0:   # variabilidade lenta (AR(1) no log)
            log_r = 0.85 * log_r + rng.gauss(0, 0.12)
        fase = (t % periodo) / periodo
        lam = lam_pico * perfil_diario(fase) * math.exp(log_r)
        serie_lambda.append(round(lam, 4))
        restante = duracao - t
        for _ in range(poisson(rng, lam)):
            r = rng.random()
            tipo = "mouse" if r < MIX_TIPOS["mouse"] else (
                "elefante" if r < MIX_TIPOS["mouse"] + MIX_TIPOS["elefante"] else "stream")
            if tipo != "mouse" and restante < 5:
                continue
            adicionar(_novo_fluxo(rng, tipo, t + rng.random(), restante, gargalo_bps))

    # Fluxos das anomalias baseadas em tráfego
    for a in anomalias:
        dur = a["fim_s"] - a["inicio_s"]
        if a["tipo"] == "flash_crowd":
            lam_extra = lam_pico * a["parametros"]["multiplicador_lambda"]
            for t in range(int(a["inicio_s"]), int(a["fim_s"])):
                for _ in range(poisson(rng, lam_extra)):
                    f = _novo_fluxo(rng, "mouse", t + rng.random(), duracao - t, gargalo_bps)
                    b = int(min(5e6, lognormal_mediana(rng, a["parametros"]["mediana_bytes"], 0.8)))
                    f.update(bytes=b, janela_s=round(min(20.0, max(3.0, b * 8 / 2e6 + 2)), 1), reverso=True)
                    adicionar(f, anomalia=a["id"])
        elif a["tipo"] == "ddos_udp":
            k = a["parametros"]["fluxos"]
            taxa = int(gargalo_bps * a["parametros"]["fator_capacidade"] / k)
            for i in range(k):
                f = {"tipo": "ataque_udp", "inicio_s": round(a["inicio_s"] + i * 0.5, 3), "reverso": False,
                     "proto": "udp", "bytes": None, "duracao_s": int(dur - i * 0.5), "taxa_bps": taxa}
                f["janela_s"] = f["duracao_s"] + 3
                adicionar(f, anomalia=a["id"], servidor=servidores[0], cliente=clientes[i % len(clientes)])

    # Portas alocadas em ordem cronológica (normais e anômalos juntos).
    # Fluxos de ataque têm prioridade: se faltar porta, descarta-se um normal.
    candidatos.sort(key=lambda f: (f["inicio_s"], f["anomalia"] is None))
    for f in candidatos:
        porta = portas.alocar(f["servidor"], f["inicio_s"], f["janela_s"])
        if porta is None:
            descartados += 1
            continue
        f["porta"] = porta
        fluxos.append(f)
    for i, f in enumerate(fluxos):
        f["id"] = f"f{i + 1:05d}"
    return fluxos, anomalias, descartados, serie_lambda


def gerar_uniforme(p, gargalo_bps):
    """Carga constante: 3 TCP de 10 Mbit/s + 1 UDP de 5 Mbit/s, em blocos de 300 s."""
    clientes, servidores = config.nos_por_papel("cliente"), config.nos_por_papel("servidor")
    pares = [("tcp", clientes[0], servidores[0], 10e6), ("tcp", clientes[1 % len(clientes)], servidores[1 % len(servidores)], 10e6),
             ("tcp", clientes[0], servidores[1 % len(servidores)], 10e6), ("udp", clientes[1 % len(clientes)], servidores[0], 5e6)]
    portas = AlocadorPortas(servidores)
    fluxos, bloco = [], 300
    for proto, cli, srv, taxa in pares:
        t = 0
        while t < p["duracao_s"] - 5:
            d = int(min(bloco, p["duracao_s"] - t - 2))
            f = {"tipo": "constante", "inicio_s": float(t), "reverso": False, "proto": proto,
                 "bytes": None, "duracao_s": d, "taxa_bps": int(taxa), "janela_s": d + 3,
                 "cliente": cli, "servidor": srv, "anomalia": None}
            f["porta"] = portas.alocar(srv, f["inicio_s"], f["janela_s"])
            fluxos.append(f)
            t += d + 4   # pequena pausa entre blocos para a porta liberar
    fluxos.sort(key=lambda f: f["inicio_s"])
    for i, f in enumerate(fluxos):
        f["id"] = f"f{i + 1:05d}"
    return fluxos, [], 0, [None] * p["duracao_s"]


def gerar(perfil="nao_uniforme", semente=42, duracao=None, gargalo=None, com_anomalias=True):
    if perfil not in PERFIS:
        raise ValueError(f"perfil desconhecido: {perfil} (use {', '.join(PERFIS)})")
    p = dict(PERFIS[perfil])
    if duracao:
        escala = duracao / p["duracao_s"]
        p["duracao_s"] = int(duracao)
        if "periodo_dia_s" in p and perfil == "teste":
            p["periodo_dia_s"] = max(60, int(p["periodo_dia_s"] * escala))
    gargalo = gargalo or config.GARGALO_PADRAO
    from .roteador import _limite_para_bps
    gargalo_bps = _limite_para_bps(gargalo.split("/")[-1])

    if perfil == "uniforme":
        fluxos, anomalias, desc, serie = gerar_uniforme(p, gargalo_bps)
    else:
        fluxos, anomalias, desc, serie = gerar_nao_uniforme(p, semente, gargalo_bps, com_anomalias)

    por_tipo = {}
    for f in fluxos:
        por_tipo[f["tipo"]] = por_tipo.get(f["tipo"], 0) + 1
    oferta = sum((f["bytes"] or 0) * 8 + (f["taxa_bps"] or 0) * (f["duracao_s"] or 0) for f in fluxos)
    return {
        "versao": 1, "perfil": perfil, "semente": semente, "duracao_s": p["duracao_s"],
        "periodo_dia_s": p.get("periodo_dia_s"), "gargalo": gargalo, "gargalo_bps": gargalo_bps,
        "parametros": p, "mix_tipos": MIX_TIPOS, "fracao_download": FRACAO_DOWNLOAD,
        "fluxos": fluxos, "anomalias": anomalias, "lambda_por_segundo": serie,
        "resumo": {"fluxos": len(fluxos), "por_tipo": por_tipo, "descartados_sem_porta": desc,
                   "anomalias": len(anomalias),
                   "carga_media_ofertada_mbps": round(oferta / p["duracao_s"] / 1e6, 2)},
    }


def main():
    ap = argparse.ArgumentParser(description="Gera um cenário de tráfego (JSON)")
    ap.add_argument("--perfil", default="nao_uniforme", choices=list(PERFIS))
    ap.add_argument("--semente", type=int, default=42)
    ap.add_argument("--duracao", type=int)
    ap.add_argument("--gargalo")
    ap.add_argument("--sem-anomalias", action="store_true")
    ap.add_argument("--saida", default="cenario.json")
    a = ap.parse_args()
    c = gerar(a.perfil, a.semente, a.duracao, a.gargalo, not a.sem_anomalias)
    with open(a.saida, "w") as f:
        json.dump(c, f, indent=1)
    print(json.dumps(c["resumo"], indent=2, ensure_ascii=False))
    for an in c["anomalias"]:
        print(f"  {an['id']} {an['tipo']:<17} {an['inicio_s']:>7.1f}s -> {an['fim_s']:>7.1f}s")


if __name__ == "__main__":
    main()
