const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, WidthType, ShadingType, BorderStyle, LevelFormat, PageBreak, Footer, PageNumber,
  ExternalHyperlink, Tab, TabStopType, TabStopPosition,
} = require("docx");
const TITULOS = [];
const PAGINAS = fs.existsSync("/home/claude/entrega/paginas.json") ? JSON.parse(fs.readFileSync("/home/claude/entrega/paginas.json")) : {};

const FIG = "/home/claude/data-driven-networking/relatorios/figuras/";
const FONT = "Arial";
const W = 9072; // largura útil (A4, margens de 2,5 cm)

// ------------------------------------------------------------------ helpers
const p = (texto, opts = {}) => new Paragraph({
  spacing: { after: 120, line: 300 }, alignment: AlignmentType.JUSTIFIED, ...opts,
  children: Array.isArray(texto) ? texto : [new TextRun(texto)],
});
const r = (t, o = {}) => new TextRun({ text: t, ...o });
const b = (t) => new TextRun({ text: t, bold: true });
const code = (t) => new TextRun({ text: t, font: "Courier New", size: 19 });
const h1 = (t) => (TITULOS.push([1, t]), new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] }));
const h2 = (t) => (TITULOS.push([2, t]), new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] }));
const bullet = (children) => new Paragraph({
  numbering: { reference: "bullets", level: 0 }, spacing: { after: 60, line: 290 },
  children: Array.isArray(children) ? children : [new TextRun(children)],
});
const codeblock = (linhas) => linhas.map((l, i) => new Paragraph({
  spacing: { after: i === linhas.length - 1 ? 160 : 0, line: 250 },
  shading: { type: ShadingType.CLEAR, fill: "F3F4F6", color: "auto" },
  indent: { left: 200 },
  children: [code(l || " ")],
}));

let nFig = 0, nTab = 0;
function figura(arquivo, legenda, largura = 600) {
  const buf = fs.readFileSync(arquivo);
  const { width, height } = require("child_process")
    .execSync(`python3 -c "from PIL import Image;im=Image.open('${arquivo}');print(im.size[0],im.size[1])"`)
    .toString().trim().split(" ").reduce((a, v, i) => (i ? { ...a, height: +v } : { width: +v }), {});
  nFig += 1;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: largura, height: Math.round(largura * height / width) } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
      children: [new TextRun({ text: `Figura ${nFig} – ${legenda}`, size: 19, italics: true })] }),
  ];
}

const borda = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const bordas = { top: borda, bottom: borda, left: borda, right: borda };
function tabela(legenda, cab, linhas, larguras, opts = {}) {
  nTab += 1;
  const total = larguras.reduce((a, v) => a + v, 0);
  const ultima = linhas.length;
  const cel = (t, i, head, k) => new TableCell({
    borders: bordas, width: { size: larguras[i], type: WidthType.DXA },
    shading: head ? { type: ShadingType.CLEAR, fill: "DCE9FA", color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ keepNext: head || k < ultima - 1,
      alignment: (i === 0 || opts.esquerda?.includes(i)) ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: [new TextRun({ text: String(t), bold: head, size: opts.tam || 18 })] })],
  });
  return [
    new Paragraph({ keepNext: true, spacing: { before: 160, after: 80 }, alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: `Tabela ${nTab} – ${legenda}`, size: 19, italics: true })] }),
    new Table({
      width: { size: total, type: WidthType.DXA }, columnWidths: larguras,
      rows: [new TableRow({ tableHeader: true, cantSplit: true, children: cab.map((c, i) => cel(c, i, true, -1)) }),
        ...linhas.map((l, k) => new TableRow({ cantSplit: true, children: l.map((c, i) => cel(c, i, false, k)) }))],
    }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}

// ------------------------------------------------------------------ conteúdo
const capa = () => [
  new Paragraph({ spacing: { before: 2400, after: 240 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Entregáveis dos Meses 2 e 3: Ambiente Experimental no VMware Workstation Pro, Telemetria e Primeiro Dataset de Tráfego Não Uniforme", bold: true, size: 36 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Relatório Técnico – Iniciação Científica (PIBIC)", size: 26 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1800 }, children: [new TextRun({ text: "Dezembro de 2026", size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "MATEUS FERNANDES SOUSA", bold: true, size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Orientador: Prof. Dr. Wendley Souza da Silva", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Projeto: Data-Driven Networking: An Architecture for Infrastructure Self-Management", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Universidade Federal do Ceará – Engenharia de Computação, Campus Sobral", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [
    new ExternalHyperlink({ link: "https://github.com/mateusfers/data-driven-networking",
      children: [new TextRun({ text: "github.com/mateusfers/data-driven-networking", style: "Hyperlink", size: 22 })] })] }),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: "Sumário", bold: true, size: 30 })] }),
  ...TITULOS.map(([nv, t]) => new Paragraph({ spacing: { after: nv === 1 ? 60 : 30, before: nv === 1 ? 80 : 0 },
    indent: { left: nv === 1 ? 0 : 400 },
    tabStops: [{ type: TabStopType.RIGHT, position: W, leader: "dot" }],
    children: [new TextRun({ text: t, bold: nv === 1, size: nv === 1 ? 22 : 21 }),
      new TextRun({ children: [new Tab(), String(PAGINAS[t] || "00")], size: 21 })] })),
  new Paragraph({ children: [new PageBreak()] }),
];

const corpo = [
  h1("1 Introdução"),
  p("Este relatório reúne as atividades do segundo e do terceiro mês do projeto. Na reunião de acompanhamento, o orientador apontou duas mudanças em relação à primeira versão do Mês 2: migrar o laboratório para o VMware Workstation Pro e gerar tráfego realista, não uniforme. Por isso o Mês 2 foi refeito do zero no novo ambiente e o Mês 3 foi construído sobre ele."),
  p("Conforme a ficha de acompanhamento, os objetivos dos dois meses são:"),
  bullet([b("Mês 2 – Ambiente experimental: "), r("configurar o ambiente GNS3, criar uma topologia funcional e gerar diferentes padrões de tráfego com iPerf3, com scripts e documentação que permitam reproduzir os experimentos.")]),
  bullet([b("Mês 3 – Telemetria e dados: "), r("implementar a coleta de telemetria, organizar o armazenamento, fazer uma primeira análise em Python/Pandas com as principais métricas estatísticas e simular tráfego real (não uniforme). Entregável: primeiro dataset de telemetria e notebook com análise exploratória e gráficos.")]),
  p("Todos os resultados apresentados vêm de uma única bateria de experimentos executada sem intervenção na noite de 11 para 12 de dezembro de 2026 (identificador noite_20261211_230407). Os scripts, os dados brutos, os datasets e os notebooks estão publicados no repositório do projeto."),

  h1("2 Ambiente de virtualização"),
  h2("2.1 Do WSL2 ao VMware Workstation Pro"),
  p("Na primeira versão do Mês 2, o VMware e o VirtualBox não conseguiam usar a virtualização por hardware (VT-x/EPT), e o laboratório foi montado sobre o WSL2. A investigação desta etapa mostrou a causa: no Windows 11 (build 26300), a Segurança Baseada em Virtualização (VBS) permanecia ativa porque o cenário DeviceGuard\\Scenarios\\WindowsHello a mantinha ligada, mesmo com o Hyper-V desativado. Com a VBS ativa, o Windows ocupa o hipervisor e o VMware não consegue expor VT-x/EPT à máquina virtual."),
  p("A solução adotada foi um \"modo laboratório\", em scripts PowerShell no repositório (pasta windows/): desliga o hipervisor do Windows (hypervisorlaunchtype off), a VBS e o cenário do Windows Hello e reinicia o computador. Um script de \"modo normal\" reverte tudo. Como efeito colateral, o PIN da conta Microsoft deixa de funcionar enquanto o modo laboratório está ativo; os experimentos são executados numa conta local de administrador."),
  h2("2.2 Configuração adotada"),
  ...tabela("Configuração do ambiente de virtualização", ["Componente", "Configuração"], [
    ["Hipervisor", "VMware Workstation Pro, com Windows 11 em modo laboratório (VBS desligada)"],
    ["GNS3 VM", "versão 2.2.61; 8 GB de RAM; 6 vCPUs (2 × 3); VT-x/EPT exposto; KVM disponível"],
    ["Rede da GNS3 VM", "adaptador 1 host-only (192.168.25.128); adaptador 2 NAT (Internet)"],
    ["Roteador", "MikroTik CHR 7.25.2 (QEMU/KVM, 512 MB, 2 vCPUs, 4 interfaces virtio)"],
    ["Hosts", "containers Docker Alpine 3.22 (imagem pibic-node construída na própria GNS3 VM)"],
    ["Energia do host", "modo Desempenho Máximo na tomada; economia de energia desligada; sem suspensão"],
  ], [2400, 6672], { esquerda: [1] }),
  p("Os hosts deixaram de ser VMs Alpine configuradas à mão e passaram a ser containers. A imagem traz iperf3, ping, tc/netem, Python e os scripts do projeto, e cada container se configura sozinho pelo nome do nó (endereços, rotas, chaves SSH, servidores iperf3). Isso resolve as duas pendências da versão anterior: os endereços agora persistem após reinício, e o iperf3 vem do repositório oficial do Alpine, sem a imagem ISO."),

  h2("2.3 A causa da vazão de 0,98 Mbit/s no Mês 2 anterior"),
  p("Na primeira versão, o teste TCP de 30 s obteve 0,983 Mbit/s no receptor, com 420 retransmissões e 514 descartes na fila de transmissão. Esses números não refletiam a topologia: o MikroTik CHR com licença Free limita cada interface a 1 Mbit/s. Nesta etapa foi ativada a licença de avaliação p-unlimited (sem limite de velocidade), e a vazão passou a ser determinada pela fila de gargalo configurada no experimento (Seção 3)."),

  h1("3 Topologia experimental"),
  ...figura("/home/claude/entrega/topologia.png", "Topologia no GNS3. Linhas contínuas: plano de dados; tracejadas: rede de gerência fora de banda, à qual todos os nós estão ligados (só parte das ligações está desenhada).", 600),
  p("A topologia separa dois planos. O plano de dados tem duas sub-redes ligadas pelo roteador R1: clientes (10.0.1.0/24) e servidores (10.0.2.0/24); todo o tráfego entre elas atravessa o R1. A rede de gerência (192.168.122.0/24) é fora de banda: por ela o coletor consulta a API do roteador e comanda os outros nós via SSH, sem disputar banda com o tráfego medido."),
  ...tabela("Endereçamento", ["Nó", "Gerência (eth0/ether1)", "Dados (eth1/ether2-3)", "Gateway de dados", "Função"], [
    ["R1", "192.168.122.10", "10.0.1.1 e 10.0.2.1", "–", "roteador, gargalo, API REST"],
    ["col", "192.168.122.20", "–", "–", "coletor e orquestrador"],
    ["cli1 / cli2", "192.168.122.31 / .32", "10.0.1.11 / .12", "10.0.1.1", "clientes iperf3 e sondas RTT"],
    ["srv1 / srv2", "192.168.122.41 / .42", "10.0.2.21 / .22", "10.0.2.1", "30 servidores iperf3 cada"],
  ], [1300, 2100, 2000, 1500, 2172], { esquerda: [4] }),
  p([r("O "), b("gargalo controlado"), r(" é uma fila simples do RouterOS com destino na LAN de servidores, limite de 50 Mbit/s em cada sentido e disciplina pfifo de 100 pacotes, de modo que congestionamento e descarte de cauda são observáveis. Nos servidores, um netem base (atraso de 10 ms ± 2 ms, distribuição normal) dá às conexões um RTT realista de cerca de 11 ms.")]),
  p([b("Saída para a Internet. "), r("Na primeira montagem, a renovação da licença falhava com \"no internet connection\". O nó NAT da GNS3 VM entrega por DHCP endereços de outra sub-rede (192.168.42.0/24), e não 192.168.122.1 como previsto. A correção foi fazer o próprio R1 assumir o endereço 192.168.122.1 e encaminhar com NAT a rede de gerência para a Internet; assim os containers mantêm a configuração original.")]),

  h1("4 Automação e reprodutibilidade"),
  p("Todo o fluxo é executado a partir do nó col por um único comando, sem configuração manual entre etapas:"),
  ...codeblock(["pibic verificar     # checklist do laboratório (19 itens)",
    "pibic mes2          # bateria do Mês 2 (ping + 7 testes iperf3, sem e com gargalo)",
    "pibic experimento --perfil teste | nao_uniforme | uniforme",
    "pibic noite         # tudo acima em sequência, com logs e pacote final"]),
  p("O pibic verificar confere a API REST, a licença, as interfaces e a fila do R1, o SSH e o endereço de cada nó, a conectividade pelo roteador, os servidores iperf3, o netem e uma vazão rápida de 5 s. Antes da bateria, os 19 itens passaram; a vazão rápida foi de 50,0 Mbit/s com o gargalo configurado em 50 Mbit/s."),
  p("Cada experimento gera um pacote .tar.gz com manifesto (horários, semente, versão do RouterOS, inventário), cenário, eventos de anomalia, telemetria, sondas e resultados de cada fluxo. A consolidação em Python (pibic.consolidar) transforma o pacote num dataset de 1 segundo. Tudo, incluindo os pacotes brutos e as somas SHA-256 de cada arquivo, está catalogado no repositório em execucoes/noite_20261211_230407/."),
  ...tabela("Etapas da bateria noturna de 11–12/12/2026", ["Etapa", "Início", "Duração", "Código de saída"], [
    ["verificar", "23:04", "0,3 min", "0 (19/19 OK)"],
    ["mes2", "23:04", "7,8 min", "0"],
    ["teste (validação)", "23:12", "5,9 min", "0"],
    ["nao_uniforme", "23:18", "120,9 min", "0"],
    ["uniforme", "01:18", "31,1 min", "0"],
  ], [2700, 1800, 2000, 2572]),

  h1("5 Mês 2 refeito: topologia e padrões de tráfego"),
  h2("5.1 Conectividade"),
  p("Os testes de conectividade (4 pacotes cada) tiveram 0% de perda: cli1 → gateway 0,73 ms, srv1 → gateway 0,71 ms, cli1 → srv1 1,18 ms e cli2 → srv2 0,96 ms de RTT médio. Nessa bateria o netem dos servidores fica desligado, para medir a topologia sem atraso artificial."),
  h2("5.2 Vazão por padrão de tráfego"),
  p("Foram executados sete testes iperf3 de 30 s em duas fases: sem limite na fila (capacidade do ambiente virtual) e com o gargalo de 50 Mbit/s. A Tabela 4 e a Figura 2 resumem os resultados."),
  ...tabela("Resultados do Mês 2 (vazão no receptor)", ["Teste", "Sem limite (Mbit/s)", "Com gargalo (Mbit/s)", "Retransm. com gargalo", "Observação com gargalo"], [
    ["TCP, 1 fluxo", "637,5", "51,1", "102", "RTT TCP 54,6 ms"],
    ["TCP, 4 fluxos (-P 4)", "702,0", "49,4", "433", "RTT TCP 48,2 ms"],
    ["TCP reverso (-R)", "603,0", "50,9", "48", "download"],
    ["UDP 10 Mbit/s", "10,0", "10,0", "–", "0% de perda"],
    ["UDP 80 Mbit/s", "80,0", "49,2", "–", "38,0% de perda"],
    ["TCP concorrente (cli1 / cli2)", "318,6 / 366,4", "25,6 / 23,6", "48 / 39", "divisão do enlace"],
  ], [2300, 1600, 1650, 1500, 2022], { esquerda: [4] }),
  ...figura(FIG + "mes2_vazao_por_teste.png", "Vazão por padrão de tráfego, sem limite e com o gargalo de 50 Mbit/s.", 600),
  p("Sem limite, a capacidade do ambiente ficou entre 600 e 700 Mbit/s, um teto dado pela virtualização aninhada (KVM dentro do VMware), muito acima do gargalo usado nos experimentos. Com o gargalo, todos os testes TCP convergiram para cerca de 50 Mbit/s. O UDP de 80 Mbit/s mostra o descarte na fila: 49,2 Mbit/s entregues e 38% de perda, coerente com a oferta 60% acima da capacidade. Os dois fluxos TCP concorrentes dividiram o enlace de forma aproximadamente justa (25,6 e 23,6 Mbit/s). O RTT das conexões TCP passou de cerca de 1,4 ms sem limite para 48–55 ms com o gargalo, efeito do enfileiramento na fila de 100 pacotes."),
  p([r("Comparado ao Mês 2 anterior (0,983 Mbit/s e 420 retransmissões), o mesmo teste TCP de 30 s entregou 51,1 Mbit/s com 102 retransmissões, limitado agora pelo gargalo do experimento e não pela licença do roteador.")]),
  ...figura(FIG + "mes2_telemetria.png", "Telemetria do R1 (1 amostra/s) durante a bateria do Mês 2. Faixas: testes iperf3.", 600),
  p("A Figura 3 mostra a mesma bateria vista pela telemetria do roteador. Os picos isolados de 1,3–1,4 Gbit/s, sempre seguidos de uma amostra próxima de zero, são um artefato de amostragem: em alta taxa, o contador da interface às vezes é atualizado depois da leitura, e o tráfego de dois segundos aparece num só. A média de duas amostras consecutivas permanece correta."),

  h1("6 Mês 3: telemetria e armazenamento"),
  h2("6.1 O que é coletado"),
  p("O coletor (nó col) consulta a API REST do RouterOS v7 pela rede de gerência a 1 Hz, numa agenda fixa: contadores das interfaces (bytes, pacotes, descartes, erros), contadores e ocupação da fila de gargalo, e CPU e memória do roteador. O horário de cada amostra é o ponto médio da requisição. Em paralelo, cli1 e cli2 executam sondas de RTT (ping a cada 0,2 s para srv1 e srv2) e registram cada fluxo iperf3 com o resultado em JSON."),
  p("A API REST foi escolhida por já existir no RouterOS v7 sem software adicional; a Seção 9 discute a diferença em relação à telemetria por streaming do RFC 9232."),
  h2("6.2 Armazenamento"),
  bullet([b("Durante o experimento: "), r("arquivos CSV e JSONL por fonte (tel_interfaces, tel_fila, tel_sistema, rtt_<cliente>, fluxos_<cliente>), gravados localmente em cada nó num diretório persistente.")]),
  bullet([b("Ao final de cada run: "), r("tudo é recolhido no col e empacotado em runs/<run_id>.tar.gz com manifest.json.")]),
  bullet([b("Dataset analítico: "), r("uma linha por segundo, em CSV e Parquet, com 47 colunas de métricas e o rótulo da anomalia ativa (dicionário em datasets/DICIONARIO.md).")]),
  h2("6.3 Qualidade da coleta"),
  p("No experimento principal (2 h), o coletor fez 6.921 amostras sem nenhuma falha de requisição. A latência da API REST teve mediana de 7,1 ms e percentil 95 de 12,5 ms, muito abaixo do intervalo de 1 s. Mesmo assim, 3,8% dos segundos ficaram sem observação por causa de um problema do ambiente, descrito na Seção 9.1."),

  h1("7 Geração de tráfego não uniforme"),
  p("O gerador (pibic.gerar_cenario) cria um cenário reprodutível (semente 42) com as propriedades conhecidas do tráfego real:"),
  bullet([b("Chegadas de Poisson não homogêneo: "), r("a intensidade λ(t) segue um perfil diário com madrugada, pico do almoço e pico da noite, comprimido em 30 min (4 \"dias\" em 2 h), com pico de 1,7 fluxo/s e um fator log-normal AR(1) que varia entre os dias.")]),
  bullet([b("Mistura de fluxos: "), r("mice TCP com tamanho log-normal (cerca de 80%), elefantes TCP com tamanho Pareto α = 1,5 (cerca de 8%) e streams UDP de taxa constante (cerca de 12%). Cerca de 60% dos fluxos são downloads (iperf3 -R).")]),
  bullet([b("Anomalias rotuladas: "), r("seis tipos, injetados em horários sorteados, com aplicação e reversão registradas em eventos.csv (Tabela 5).")]),
  ...tabela("Anomalias injetadas no experimento principal", ["Id", "Tipo", "Início (min)", "Duração (s)", "Como é produzida"], [
    ["a01", "latência alta", "2,9", "134", "netem 120 ms ± 30 ms nos servidores"],
    ["a02", "DDoS UDP", "17,0", "74", "4 fluxos UDP somando 2× a capacidade"],
    ["a03", "gargalo reduzido", "33,6", "125", "limite da fila cai para 30% (15 Mbit/s) via API"],
    ["a04", "perda de pacotes", "52,2", "132", "netem com 3% de perda"],
    ["a05", "flash crowd", "62,6", "125", "λ × 4, fluxos de ~0,5 MB"],
    ["a06", "falha de link", "77,8", "28", "ether3 desabilitada via API"],
    ["a07", "perda de pacotes", "92,6", "137", "netem com 3% de perda"],
    ["a08", "latência alta", "112,7", "100", "netem 120 ms ± 30 ms nos servidores"],
  ], [700, 1700, 1300, 1300, 4072], { esquerda: [4] }),
  p("A linha de base uniforme (30 min) usa 3 fluxos TCP de 10 Mbit/s e 1 UDP de 5 Mbit/s, renovados em blocos de 5 min, sem anomalias."),

  h1("8 Primeiro dataset e análise exploratória"),
  h2("8.1 Composição do dataset"),
  p("O experimento principal gerou 6.279 fluxos (6.189 concluídos), cerca de 34,4 mil medições de RTT por sonda e um dataset de 7.201 segundos. Dos 90 fluxos com erro ou timeout, 73 ocorreram durante DDoS, falha de link ou latência alta, ou seja, são efeito esperado das próprias anomalias."),
  ...tabela("Distribuição dos rótulos no dataset principal", ["Rótulo", "Segundos", "%"], [
    ["normal", "6.338", "88,0"], ["perda de pacotes", "271", "3,8"], ["latência alta", "236", "3,3"],
    ["gargalo reduzido", "126", "1,8"], ["flash crowd", "126", "1,8"], ["DDoS UDP", "75", "1,0"], ["falha de link", "29", "0,4"],
  ], [3600, 2700, 2772]),
  ...tabela("Fluxos do experimento principal por tipo", ["Tipo", "Fluxos", "Concluídos (%)", "Mediana (MB)", "Total (GB)"], [
    ["mice (TCP)", "5.165", "98,7", "0,25", "2,29"], ["elefantes (TCP)", "463", "98,3", "12,3", "9,14"],
    ["streams (UDP)", "647", "97,7", "10,3", "8,74"], ["ataque UDP", "4", "100", "119,1", "0,47"],
  ], [2400, 1500, 1800, 1700, 1672]),

  h2("8.2 Estatísticas descritivas"),
  p("A Tabela 8 traz as principais estatísticas das métricas do dataset. Coeficientes de variação próximos de 1 ou maiores, assimetria positiva e curtose elevada indicam carga variável, com cauda à direita e picos raros e intensos, ao contrário de uma carga constante."),
  ...tabela("Estatísticas descritivas (experimento principal, 1 amostra/s)", ["Métrica", "Média", "Mediana", "p95", "CV", "Assimetria", "Curtose"], [
    ["Vazão p/ clientes (Mbit/s)", "14,8", "11,4", "44,4", "0,91", "1,2", "1,1"],
    ["Vazão p/ servidores (Mbit/s)", "10,1", "7,4", "30,5", "1,04", "1,9", "4,7"],
    ["Utilização do gargalo", "0,35", "0,29", "0,99", "0,78", "1,0", "0,6"],
    ["RTT médio da sonda (ms)", "17,3", "11,2", "31,5", "4,06", "59,1", "4.222"],
    ["Perda na sonda (%)", "1,2", "0,0", "0,0", "7,52", "8,7", "78,7"],
    ["Fluxos ativos", "7,9", "7,0", "18,0", "0,68", "0,8", "0,0"],
    ["CPU do roteador (%)", "8,6", "7,0", "23,0", "0,82", "1,4", "2,2"],
  ], [2900, 950, 1000, 950, 850, 1150, 1272]),
  p("O RTT tem mediana de 11,2 ms (o atraso base do netem), mas média de 17,3 ms e curtose de 4.222: a distribuição é dominada por valores normais, com episódios raros e extremos, durante as anomalias de latência e de DDoS e nos saltos de relógio (Seção 9.1). Esse formato é típico de métricas de desempenho de rede e indica que médias simples são pouco representativas; percentis são mais informativos."),

  h2("8.3 Não uniformidade: o perfil diário"),
  ...figura(FIG + "mes3_perfil_diario.png", "Vazão média por \"hora\" do dia comprimido e intensidade de chegadas planejada × observada.", 600),
  p("A vazão média por \"hora\" reproduz o perfil diário, com razão de 11 vezes entre o pico (hora 20) e o vale (madrugada). A intensidade de chegadas observada acompanha a planejada com correlação de 0,995, o que confirma que o gerador entregou ao laboratório o processo pretendido."),
  ...tabela("Linha de base uniforme × tráfego não uniforme", ["Indicador", "Uniforme (30 min)", "Não uniforme (2 h)"], [
    ["Vazão média (Mbit/s)", "34,1", "23,8"], ["Coeficiente de variação", "0,29", "0,84"],
    ["Pico/média (p99/média)", "1,65", "3,43"], ["Assimetria da vazão", "−2,17", "1,00"],
    ["RTT p95 (ms)", "12,5", "31,5"], ["Fluxos", "24", "6.279"],
  ], [4000, 2536, 2536]),
  ...figura(FIG + "mes3_uniforme_vs_nao_uniforme.png", "Distribuição da vazão total e primeiros 30 min de cada perfil.", 600),
  p("Mesmo com vazão média menor, o tráfego não uniforme tem CV quase três vezes maior, pico/média duas vezes maior e assimetria positiva. A carga uniforme fica concentrada num platô em torno de 34 Mbit/s, com quedas nas trocas de bloco, por isso a assimetria é negativa. A carga não uniforme se espalha de 0 a mais de 80 Mbit/s. Nesse confronto, o índice de dispersão das chegadas não é comparável, porque a linha de base inicia seus 24 fluxos em blocos de propósito."),

  h2("8.4 Cauda pesada"),
  ...figura(FIG + "mes3_distribuicoes.png", "Utilização do gargalo, CDF do RTT e CCDF dos bytes por fluxo em escala log-log.", 600),
  p("A CCDF dos bytes por fluxo tem cauda aproximadamente linear em escala log-log, característica de distribuição de cauda pesada. O estimador de Hill sobre os 10% maiores fluxos dá α = 1,37 (α < 2 implica variância infinita), e esses 10% carregam 75,3% dos bytes. Como os tamanhos foram sorteados de distribuições escolhidas para isso (Pareto e log-normal), esse resultado valida o gerador; não é uma propriedade que tenha emergido da rede."),

  h2("8.5 Séries temporais e anomalias"),
  ...figura(FIG + "mes3_series_temporais.png", "Séries temporais do experimento principal (média móvel de 10 s). Faixas cinza: anomalias injetadas.", 600),
  ...tabela("Média de cada métrica por rótulo", ["Rótulo", "Utilização", "Descartes p/ servidores (pct/s)", "RTT (ms)", "Jitter (ms)", "Perda sonda (%)", "Fluxos ativos"], [
    ["normal", "0,35", "5,2", "12,1", "3,5", "0,1", "7,9"],
    ["DDoS UDP", "1,03", "4.104", "45,3", "27,6", "60,7", "15,3"],
    ["falha de link", "0,21", "0", "10,4", "2,4", "97,5", "11,0"],
    ["flash crowd", "0,74", "0", "22,2", "7,5", "0,6", "15,2"],
    ["gargalo reduzido", "0,25", "1,8", "57,0", "2,6", "0,0", "2,6"],
    ["latência alta", "0,10", "0", "127,8", "47,4", "0,0", "6,2"],
    ["perda de pacotes", "0,27", "2,3", "15,6", "9,6", "2,4", "5,9"],
  ], [1900, 1100, 1500, 1000, 1000, 1300, 1272]),
  ...figura(FIG + "mes3_normal_vs_anomalia.png", "Distribuição de quatro métricas por rótulo (boxplots sem outliers).", 600),
  p("Cada tipo de anomalia tem uma assinatura própria:"),
  bullet([b("DDoS UDP: "), r("utilização acima de 1, cerca de 4 mil descartes por segundo e perda de 61% na sonda.")]),
  bullet([b("Falha de link: "), r("perda de 97% na sonda, sem descartes na fila.")]),
  bullet([b("Latência alta: "), r("RTT de 128 ms e jitter de 47 ms, sem perda.")]),
  bullet([b("Flash crowd: "), r("muitos fluxos novos e utilização elevada.")]),
  bullet([b("Gargalo reduzido: "), r("aparece pelo RTT (57 ms), mesmo ocorrendo na madrugada, com apenas 2,6 fluxos ativos em média.")]),
  bullet([b("Perda de 3%: "), r("é a mais sutil: perda na sonda de 2,4% e jitter um pouco maior que o normal.")]),
  p("Nenhuma métrica isolada separa todos os tipos, o que indica a necessidade de modelos multivariados."),

  h2("8.6 Correlações"),
  p("Na correlação de Spearman (Figura 9, sem os segundos de lacuna), as métricas de volume formam um bloco fortemente correlacionado: utilização × fluxos ativos ρ = 0,80, utilização × CPU do roteador ρ = 0,74, fluxos ativos × CPU ρ = 0,78. São features parcialmente redundantes. O rótulo de anomalia quase não se correlaciona com o volume (ρ entre −0,20 e −0,03), mas se correlaciona com perda na sonda (0,37), RTT (0,32) e jitter (0,24). Para detectar anomalias, as métricas de desempenho trazem a informação que o volume não traz."),
  ...figura(FIG + "mes3_correlacao.png", "Correlação de Spearman entre as métricas (valores |ρ| ≥ 0,4 anotados).", 400),

  h2("8.7 Estrutura temporal"),
  ...figura(FIG + "mes3_estrutura_temporal.png", "Autocorrelação da vazão total e média/desvio móveis de 60 s.", 600),
  p("A autocorrelação da vazão total cai rapidamente (0,43 com defasagem de 1 min) e volta a subir a cada \"dia\": 0,26 em 30 min e 0,18 em 60 min. Média e desvio móveis variam ao longo do tempo, acompanhando o ciclo. O teste ADF rejeita raiz unitária (p < 0,001): não há tendência estocástica, e a não estacionariedade da série está na sazonalidade da média, determinística. Para os modelos do próximo mês, isso sugere incluir a fase do dia como variável ou remover a sazonalidade antes de modelar."),

  h1("9 Problemas encontrados e limitações"),
  h2("9.1 Saltos de relógio na GNS3 VM"),
  p("A análise de qualidade revelou que, a cada 62 a 67 s, o coletor e as duas sondas de RTT ficam ao mesmo tempo de 1 a 7 s sem registro: 94 ocorrências em 2 h, com durações que diminuem cerca de 0,5 s a cada ocorrência, em \"dente de serra\". Como as três fontes estão em containers diferentes, o fenômeno vem da própria GNS3 VM, não da coleta. Dois testes confirmaram isso:"),
  bullet([b("Nos intervalos com salto, "), r("os contadores do roteador registram em média o tráfego de um único segundo (mediana da razão = 1,00), embora o relógio tenha avançado de 2 a 8 s.")]),
  bullet([b("Fora dos saltos, "), r("a vazão medida pelo shaper do R1 e pelo iperf3 concorda (51,1 × 51,06 Mbit/s no teste TCP com gargalo).")]),
  p("Conclusão: o relógio da VM salta ou a VM inteira é pausada brevemente; nenhum tráfego real deixa de ser medido. O tratamento adotado foi:"),
  bullet("a taxa da amostra seguinte a um salto usa o intervalo nominal de 1 s;"),
  bullet("os segundos sem nenhuma observação são marcados na coluna lacuna_relogio (3,8% do experimento principal) e não são interpolados, para não inventar dados;"),
  bullet("as análises desta seção usam apenas segundos com observação."),
  p("O diagnóstico definitivo (sincronização de horário do VMware Tools, pressão de memória no host ou agendamento da virtualização aninhada) fica para a próxima bateria. O mesmo efeito explica o atraso de início de alguns fluxos: o percentil 95 foi de 1,7 s, contra 0,5 ms na mediana."),
  h2("9.2 Outras limitações"),
  bullet([b("Telemetria por polling: "), r("a API REST a 1 Hz é suficiente para este dataset, mas não captura eventos abaixo de 1 s, e a resolução dos contadores pode concentrar o tráfego de dois segundos numa amostra em taxas altas (Seção 5.2). A telemetria por streaming (MDT/gNMI, RFC 9232) é o caminho natural; o CHR não oferece gNMI, então a alternativa seria um coletor mais frequente ou outro sistema operacional de roteador.")]),
  bullet([b("Uma execução: "), r("os resultados vêm de uma única semente e uma única topologia. Para treinar e avaliar modelos, serão necessárias várias execuções com sementes diferentes.")]),
  bullet([b("Desequilíbrio de classes: "), r("88% dos segundos são normais e algumas anomalias têm poucos segundos (falha de link: 29 s).")]),
  bullet([b("Ambiente virtual: "), r("a capacidade (600–700 Mbit/s) e a estabilidade de tempo dependem do host. O gargalo de 50 Mbit/s mantém o experimento bem abaixo desse teto.")]),

  h1("10 Conclusão e próximos passos"),
  p("Os entregáveis dos Meses 2 e 3 foram concluídos:"),
  bullet("o laboratório funciona no VMware Workstation Pro com virtualização aninhada;"),
  bullet("a topologia é reproduzível por scripts, com endereços persistentes e verificação automática;"),
  bullet("os padrões de tráfego do Mês 2 foram medidos sem o limitador da licença;"),
  bullet("a telemetria do roteador é coletada a 1 Hz e armazenada de forma organizada, com tráfego não uniforme e anomalias rotuladas;"),
  bullet("o primeiro dataset de telemetria (7.201 segundos, 47 colunas, 7 rótulos) foi gerado e analisado em notebooks Python/Pandas."),
  p("A análise mostrou que o tráfego gerado tem as propriedades esperadas de tráfego real (ciclo diário, alta variabilidade, cauda pesada) e que as anomalias deixam assinaturas distintas nas métricas coletadas. Isso dá a base de dados para o Plano de Conhecimento discutido no Mês 1."),
  p("Próximos passos propostos:"),
  bullet("diagnosticar e eliminar os saltos de relógio da GNS3 VM;"),
  bullet("executar mais baterias com sementes diferentes, ampliando o dataset e equilibrando as classes;"),
  bullet("construir features em janelas (médias, percentis e tendências de 10 a 60 s);"),
  bullet("comparar várias famílias de modelos nos mesmos dados, com o mesmo critério, para escolher a melhor (Tabela 11);"),
  bullet("avaliar telemetria de maior frequência ou por streaming."),
  ...tabela("Modelos propostos para comparação no Mês 4", ["Tarefa", "Modelos a comparar", "Métricas"], [
    ["Classificar as anomalias (supervisionado)", "regressão logística (linha de base), k-NN, SVM, árvore de decisão, Random Forest, Gradient Boosting (XGBoost), rede MLP", "F1-macro, recall por tipo de anomalia, matriz de confusão, tempo de inferência"],
    ["Detectar sem rótulos (não supervisionado)", "Isolation Forest, One-Class SVM, autoencoder", "precisão e recall contra os rótulos, taxa de falsos positivos"],
    ["Prever utilização e RTT (séries temporais)", "persistência (linha de base), SARIMA, Random Forest regressor, LSTM, GRU", "MAE, RMSE, erro por horizonte de previsão"],
  ], [2400, 3836, 2836], { esquerda: [1, 2] }),
  p("Todos os modelos serão avaliados com treino e teste separados no tempo (o teste vem depois do treino), para que nenhum modelo use informação do futuro. A acurácia não será o critério principal: com 88% dos segundos normais, um modelo que sempre responde \"normal\" teria 88% de acurácia. Os modelos simples servem de linha de base, e um modelo mais complexo só se justifica se os superar. Os não supervisionados retomam o ponto do Mês 1: detectar comportamentos anômalos que não estão entre os rótulos."),

  h1("Referências"),
  ...[
    "CROVELLA, M. E.; BESTAVROS, A. Self-similarity in World Wide Web traffic: evidence and possible causes. IEEE/ACM Transactions on Networking, v. 5, n. 6, p. 835-846, 1997.",
    "FEAMSTER, N.; REXFORD, J. Why (and How) Networks Should Run Themselves. In: Proceedings of the ACM Workshop on Hot Topics in Networks (HotNets), 2017.",
    "IETF. RFC 9232: Network Telemetry Framework. Internet Engineering Task Force, maio 2022.",
    "LELAND, W. E.; TAQQU, M. S.; WILLINGER, W.; WILSON, D. V. On the self-similar nature of Ethernet traffic (extended version). IEEE/ACM Transactions on Networking, v. 2, n. 1, p. 1-15, 1994.",
    "MESTRES, A. et al. Knowledge-Defined Networking. ACM SIGCOMM Computer Communication Review, v. 47, n. 3, p. 2-10, jul. 2017.",
    "PAXSON, V.; FLOYD, S. Wide area traffic: the failure of Poisson modeling. IEEE/ACM Transactions on Networking, v. 3, n. 3, p. 226-244, 1995.",
    "WANG, S. et al. Machine Learning in Network Anomaly Detection: A Survey. IEEE Access, v. 9, p. 152379-152396, 2021.",
  ].map((t) => p(t, { alignment: AlignmentType.LEFT })),

  h1("Apêndice A – Reprodução"),
  p("Com o Windows em modo laboratório e a GNS3 VM preparada (ferramentas/preparar_gns3vm.sh), monte o projeto conforme docs/02-topologia-gns3.md, cole topologia/r1.rsc no console do R1, ative a licença de avaliação e execute no console do col:"),
  ...codeblock(["curl -fsSL https://raw.githubusercontent.com/mateusfers/data-driven-networking/main/ferramentas/atualizar_col.sh | sh",
    "pibic noite"]),
  p("Para analisar: copie os .tar.gz para dados/ e execute os notebooks em analise/ (analise_mes2.ipynb e analise_exploratoria_mes3.ipynb), ou use diretamente os datasets de datasets/."),
];

const doc = new Document({
  creator: "Mateus Fernandes Sousa", title: "Relatório Técnico – Meses 2 e 3",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "1F3864" }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 25, bold: true, color: "2E5597" }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1417, bottom: 1417, left: 1417, right: 1417 } } }, children: capa() },
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1417, bottom: 1417, left: 1417, right: 1417 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
        children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })] }) },
      children: corpo },
  ],
});
fs.writeFileSync("/home/claude/entrega/titulos.json", JSON.stringify(TITULOS));
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync("/home/claude/entrega/Entregavel_Mes2_Mes3_Relatorio_Tecnico.docx", buf); console.log("ok"); });
