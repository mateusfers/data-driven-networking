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

const borda = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const bordas = { top: borda, bottom: borda, left: borda, right: borda };
function tabela(legenda, cab, linhas, larguras, opts = {}) {
  nTab += 1;
  const total = larguras.reduce((a, v) => a + v, 0);
  const ultima = linhas.length;
  const cel = (t, i, head, k) => new TableCell({
    borders: bordas, width: { size: larguras[i], type: WidthType.DXA },
    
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
    children: [new TextRun({ text: "Meses 2 e 3: Laboratório no VMware Workstation Pro, Telemetria e Primeiro Dataset", bold: true, size: 36 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Relatório Técnico – Iniciação Científica (PIBIC)", size: 26 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 1800 }, children: [new TextRun({ text: "Dezembro de 2026", size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "MATEUS FERNANDES SOUSA", bold: true, size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Orientador: Prof. Dr. Wendley Souza da Silva", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Projeto: Data-Driven Networking: An Architecture for Infrastructure Self-Management", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Universidade Federal do Ceará – Engenharia de Computação, Campus Sobral", size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "github.com/mateusfers/data-driven-networking", size: 22 })] }),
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
  p("Este relatório apresenta o que foi feito nos meses 2 e 3 do projeto. Na última reunião, o orientador pediu duas mudanças: passar o laboratório para o VMware Workstation Pro e gerar um tráfego mais parecido com o de uma rede real, que não fosse uniforme. Por isso, o Mês 2 foi refeito do zero no VMware e o Mês 3 foi construído em cima dele."),
  p("Pela ficha de acompanhamento, o Mês 2 consiste em montar o ambiente no GNS3, criar uma topologia e gerar tráfego com o iPerf3. O Mês 3 consiste em coletar a telemetria do roteador, guardar esses dados, fazer uma primeira análise em Python com Pandas e simular tráfego não uniforme. O entregável do Mês 3 é o primeiro dataset de telemetria e um notebook com gráficos."),
  p("Todos os números deste relatório vêm de uma única rodada de experimentos, feita automaticamente na noite de 11 para 12 de dezembro de 2026. Os scripts, os dados e os notebooks estão no repositório do projeto no GitHub."),

  h1("2 Ambiente de virtualização"),
  h2("2.1 Por que o VMware não funcionava antes"),
  p("Na primeira versão do Mês 2, o VMware não conseguia usar a virtualização do processador (VT-x), e por isso o laboratório foi montado no WSL2. Desta vez foi encontrada a causa: um recurso de segurança do Windows 11, a VBS (Segurança Baseada em Virtualização), continuava ligado por causa do Windows Hello. Com ele ligado, o próprio Windows ocupa a virtualização do processador e o VMware fica sem acesso a ela."),
  p("A solução foi criar dois scripts. O \"modo laboratório\" desliga a VBS e reinicia o computador; o \"modo normal\" liga de novo. O único efeito colateral é que o PIN da conta Microsoft não funciona enquanto o modo laboratório está ativo."),
  h2("2.2 Configuração usada"),
  ...tabela("Configuração do ambiente", ["Item", "Configuração"], [
    ["Virtualizador", "VMware Workstation Pro no Windows 11"],
    ["GNS3 VM", "versão 2.2.61, 8 GB de RAM, 6 processadores virtuais"],
    ["Roteador", "MikroTik CHR 7.25.2"],
    ["Computadores da rede", "containers Linux (Alpine) com iperf3, ping e Python"],
  ], [2700, 6372], { esquerda: [1] }),
  p("Os computadores da rede agora são containers em vez de máquinas virtuais. Cada um se configura sozinho quando liga (endereço IP, rotas, servidores iperf3). Isso resolveu duas pendências do Mês 2 anterior: os IPs não se perdem mais ao reiniciar, e o iperf3 é instalado normalmente, sem precisar da imagem ISO."),
  h2("2.3 A vazão baixa do Mês 2 anterior"),
  p("Na primeira versão, o teste TCP de 30 segundos deu apenas 0,98 Mbit/s, com 420 retransmissões. O problema não era a topologia: a licença gratuita do MikroTik CHR limita cada interface a 1 Mbit/s. Nesta etapa foi ativada a licença de avaliação (p-unlimited), que não tem esse limite. Com ela, o mesmo teste chegou a 51,1 Mbit/s."),
  ...figura("/home/claude/entrega/pb/print_licenca.png", "Console do R1 no GNS3 mostrando a licença p-unlimited ativa.", 330),

  h1("3 Topologia"),
  ...figura("/home/claude/entrega/pb/topologia.png", "Topologia montada no GNS3. As linhas tracejadas são a rede de gerência, à qual todos os nós estão ligados (nem todas as ligações aparecem no desenho).", 600),
  ...figura("/home/claude/entrega/pb/print_gns3.png", "O projeto pibic-lab aberto no GNS3. Na captura os nós estavam desligados (em vermelho); durante os experimentos todos ficam ligados.", 560),
  p("A rede tem dois lados ligados pelo roteador R1: os clientes (cli1 e cli2) e os servidores (srv1 e srv2). Todo o tráfego entre eles passa pelo R1. Além disso, existe uma rede separada, chamada de rede de gerência, que liga todos os nós a um computador coletor (col). É por ela que o coletor lê os dados do roteador, sem atrapalhar o tráfego que está sendo medido."),
  ...tabela("Endereços IP", ["Nó", "Rede de dados", "Rede de gerência", "Função"], [
    ["R1", "10.0.1.1 e 10.0.2.1", "192.168.122.10", "roteador"],
    ["col", "–", "192.168.122.20", "coleta os dados e controla os testes"],
    ["cli1, cli2", "10.0.1.11, 10.0.1.12", "192.168.122.31, .32", "clientes"],
    ["srv1, srv2", "10.0.2.21, 10.0.2.22", "192.168.122.41, .42", "servidores"],
  ], [1500, 2500, 2400, 2672], { esquerda: [3] }),
  p("No R1 foi criado um gargalo: uma fila que limita a passagem para 50 Mbit/s em cada sentido e guarda no máximo 100 pacotes. Quando chega mais tráfego do que isso, a fila enche e os pacotes começam a ser descartados. Nos servidores foi colocado um atraso de cerca de 10 ms, para que o tempo de resposta (RTT) fique parecido com o de uma rede real."),

  h1("4 Como os experimentos foram executados"),
  p("Para não depender de configuração manual, todo o experimento roda a partir de um único comando no nó col, o pibic noite. Ele executa, em sequência, uma verificação do laboratório, os testes do Mês 2 e os experimentos do Mês 3, e no fim junta todos os resultados num arquivo compactado."),
  p("A verificação confere 19 itens: se o roteador responde, se a licença está ativa, se os nós têm os IPs certos, se o ping passa pelo roteador e se o iperf3 está funcionando. Antes da rodada, os 19 itens passaram, e um teste rápido de vazão deu 50,0 Mbit/s, exatamente o limite do gargalo."),
  ...figura("/home/claude/entrega/pb/print_verificar.png", "Resultado da verificação no console do nó col: 19 de 19 itens OK.", 540),
  ...tabela("Etapas da rodada de 11 para 12 de dezembro", ["Etapa", "Início", "Duração", "Resultado"], [
    ["Verificação", "23:04", "menos de 1 min", "19 de 19 itens OK"],
    ["Testes do Mês 2", "23:04", "8 min", "sem erros"],
    ["Teste curto do Mês 3", "23:12", "6 min", "sem erros"],
    ["Tráfego não uniforme", "23:18", "2 h", "sem erros"],
    ["Tráfego uniforme", "01:18", "31 min", "sem erros"],
  ], [3000, 1500, 2000, 2572]),
  ...figura("/home/claude/entrega/pb/print_bateria.png", "Final da rodada no console do nó col.", 560),

  h1("5 Resultados do Mês 2"),
  p("Os testes de ping entre os nós tiveram 0% de perda e tempo de resposta de cerca de 1 ms. Em seguida foram feitos seis testes com o iPerf3, de 30 segundos cada, em duas situações: primeiro sem nenhum limite no roteador e depois com o gargalo de 50 Mbit/s ligado."),
  ...tabela("Vazão medida em cada teste (Mbit/s)", ["Teste", "Sem limite", "Com gargalo"], [
    ["TCP, 1 conexão", "637,5", "51,1"],
    ["TCP, 4 conexões em paralelo", "702,0", "49,4"],
    ["TCP no sentido contrário (download)", "603,0", "50,9"],
    ["UDP a 10 Mbit/s", "10,0", "10,0"],
    ["UDP a 80 Mbit/s", "80,0", "49,2 (38% de perda)"],
    ["Dois clientes TCP ao mesmo tempo", "318,6 + 366,4", "25,6 + 23,6"],
  ], [4200, 2200, 2672]),
  ...figura("/home/claude/entrega/pb/fig_mes2.png", "Vazão por teste, sem limite e com o gargalo de 50 Mbit/s.", 560),
  p("Sem limite, o ambiente chegou a cerca de 600 a 700 Mbit/s. Esse é o máximo que a virtualização consegue entregar, e fica bem acima dos 50 Mbit/s usados nos experimentos. Com o gargalo ligado, todos os testes TCP ficaram em torno de 50 Mbit/s, como esperado."),
  p("O teste UDP de 80 Mbit/s mostra o que acontece quando se envia mais do que o gargalo aguenta: só 49,2 Mbit/s chegaram e 38% dos pacotes foram perdidos na fila. No teste com dois clientes ao mesmo tempo, a banda foi dividida quase igualmente entre eles. Também foi possível ver o efeito da fila no tempo de resposta: as conexões TCP passaram de cerca de 1,4 ms sem limite para cerca de 50 ms com o gargalo, porque os pacotes ficam esperando na fila cheia."),

  h1("6 Telemetria e armazenamento"),
  p("Telemetria é a coleta automática de dados sobre o funcionamento da rede. Neste projeto, o coletor consulta o roteador uma vez por segundo pela sua API REST, que já vem no RouterOS 7. Em cada consulta ele lê quantos bytes e pacotes passaram por cada interface, quantos pacotes foram descartados, como está a fila do gargalo e quanto do processador do roteador está em uso."),
  p("Ao mesmo tempo, os clientes medem o tempo de resposta até os servidores com ping, cinco vezes por segundo, e cada transferência do iperf3 tem seu resultado salvo. Durante o experimento, cada nó grava seus dados em arquivos CSV. No final, tudo é reunido num único arquivo compactado por experimento e depois transformado numa tabela com uma linha por segundo, que é o dataset."),
  p("A coleta foi estável. Em 2 horas de experimento foram feitas 6.921 leituras do roteador, sem nenhuma falha, e cada leitura levou em média 7 ms."),

  h1("7 Tráfego não uniforme"),
  p("Numa rede real, o tráfego muda ao longo do dia: é baixo de madrugada, sobe no horário de trabalho e tem picos no almoço e à noite. Também existem muitas transferências pequenas (como abrir uma página) e poucas muito grandes (como baixar um arquivo pesado), e são essas poucas grandes que carregam a maior parte dos dados."),
  p("O gerador de tráfego criado para o projeto reproduz essas duas características. Para caber no experimento, um \"dia\" foi comprimido em 30 minutos, então as 2 horas do experimento correspondem a quatro dias. A quantidade de novas conexões por segundo segue esse ciclo, e cada conexão é sorteada entre três tipos: pequenas (cerca de 80%), grandes (cerca de 8%) e transmissões contínuas em UDP, como um vídeo (cerca de 12%)."),
  p("Durante o experimento também foram provocados problemas de propósito, chamados de anomalias. Cada anomalia tem o horário de início e de fim registrado, e esse registro serve como gabarito (rótulo) para cada segundo do dataset."),
  ...tabela("Anomalias provocadas durante as 2 horas", ["Anomalia", "Como foi provocada", "Duração"], [
    ["Latência alta (2 vezes)", "atraso de 120 ms nos servidores", "100 a 134 s"],
    ["Ataque DDoS em UDP", "tráfego UDP igual a 2 vezes a capacidade do gargalo", "74 s"],
    ["Gargalo reduzido", "limite da fila baixado de 50 para 15 Mbit/s", "125 s"],
    ["Perda de pacotes (2 vezes)", "3% dos pacotes descartados nos servidores", "132 a 137 s"],
    ["Pico de acessos (flash crowd)", "4 vezes mais conexões novas por segundo", "125 s"],
    ["Queda de link", "interface do lado dos servidores desligada", "28 s"],
  ], [2900, 4372, 1800], { esquerda: [1] }),
  p("Para comparação, também foi feito um experimento de 30 minutos com tráfego uniforme: quatro conexões com taxa fixa, trocadas a cada 5 minutos, sem anomalias."),

  h1("8 Análise do dataset"),
  h2("8.1 O dataset"),
  p("O experimento principal gerou um dataset com 7.201 linhas, uma por segundo, e 47 colunas, com as medidas do roteador, o tempo de resposta, a perda, o número de conexões ativas e o rótulo daquele segundo. Ao todo foram 6.279 conexões, das quais 6.189 terminaram normalmente. A maior parte das que falharam aconteceu durante o DDoS, a queda de link ou a latência alta, o que é esperado. Do total de segundos, 88% são normais e 12% têm alguma anomalia."),
  h2("8.2 O ciclo diário"),
  ...figura("/home/claude/entrega/pb/fig_ciclo.png", "À esquerda, a vazão média em cada hora do \"dia\". À direita, as conexões novas por segundo planejadas e as observadas (só nos segundos sem anomalia).", 600),
  p("O gráfico da esquerda mostra o ciclo diário: a vazão é baixa na madrugada e tem dois picos, um perto do meio-dia e outro à noite. No horário de pico, a vazão média é cerca de 11 vezes maior que na madrugada. O gráfico da direita mostra que o laboratório seguiu o que foi planejado: as duas curvas praticamente se sobrepõem."),
  ...tabela("Tráfego uniforme comparado com o não uniforme", ["Medida", "Uniforme", "Não uniforme"], [
    ["Vazão média (Mbit/s)", "34,1", "23,8"],
    ["Quanto a vazão varia em relação à média", "29%", "84%"],
    ["Pico em relação à média", "1,6 vez", "3,4 vezes"],
  ], [4600, 2236, 2236]),
  p("Mesmo com uma vazão média menor, o tráfego não uniforme varia muito mais e tem picos bem mais altos, como acontece numa rede real. O tráfego uniforme fica quase parado em torno de 34 Mbit/s."),
  h2("8.3 O efeito das anomalias"),
  ...figura("/home/claude/entrega/pb/fig_anomalias.png", "Vazão, tempo de resposta e perda ao longo das 2 horas (mediana a cada 15 s). As faixas cinza marcam as anomalias.", 600),
  ...tabela("Média de algumas medidas em cada situação", ["Situação", "Uso médio do gargalo", "Tempo de resposta típico (ms)", "Perda média no ping"], [
    ["Normal", "35%", "11", "0,1%"],
    ["Ataque DDoS", "103%", "33", "61%"],
    ["Queda de link", "21%", "10", "97%"],
    ["Pico de acessos", "74%", "18", "0,6%"],
    ["Gargalo reduzido", "25%", "11", "0%"],
    ["Latência alta", "10%", "121", "0%"],
    ["Perda de pacotes", "27%", "11", "2,4%"],
  ], [2900, 1900, 2400, 1872]),
  p("O tempo de resposta da tabela é a mediana, ou seja, o valor do meio. A média seria enganosa aqui, porque poucos valores muito altos puxam a média para cima."),
  p("A maioria das anomalias muda as medidas de um jeito próprio. O DDoS enche o gargalo e causa muita perda. A queda de link quase não muda o uso do gargalo, mas faz o ping parar de responder. A latência alta aumenta muito o tempo de resposta sem causar perda. O pico de acessos aumenta o uso do gargalo e um pouco o tempo de resposta."),
  p("Duas anomalias quase não apareceram. A perda de 3% muda muito pouco as medidas. O gargalo reduzido aconteceu numa \"madrugada\", com pouco tráfego: mesmo com o limite menor, a fila quase não encheu, e por isso o tempo de resposta continuou igual ao normal. Na próxima rodada, essa anomalia deve ser provocada num horário de mais movimento."),
  p("A tabela também mostra que nenhuma medida sozinha consegue separar todos os tipos de anomalia. Olhando só o uso do gargalo, por exemplo, a latência alta e a queda de link parecem tráfego normal. Por isso, os modelos do próximo mês precisarão usar várias medidas ao mesmo tempo."),
  h2("8.4 Conexões pequenas e grandes"),
  p("Como planejado, a maioria das conexões é pequena (a mediana foi de 0,25 MB), mas as poucas grandes concentram os dados: os 10% maiores fluxos carregaram 75% de todos os bytes. Esse comportamento, chamado de cauda pesada, é típico de redes reais e foi reproduzido pelo gerador."),

  h1("9 Problema encontrado: saltos no relógio"),
  p("Ao analisar os dados, apareceu um problema no ambiente. Mais ou menos a cada minuto, o coletor e os dois clientes ficavam todos ao mesmo tempo de 1 a 7 segundos sem registrar nada. Como isso acontecia nos três ao mesmo tempo, a causa não era a rede nem o programa de coleta, e sim a própria máquina virtual do GNS3, cujo relógio dava saltos."),
  p("Isso foi confirmado pelos contadores do roteador: nesses intervalos, passava só cerca de 1 segundo de tráfego, embora o relógio marcasse vários segundos. Fora desses momentos, as medidas do roteador e do iperf3 batiam (51,1 e 51,06 Mbit/s no mesmo teste)."),
  p("Ao todo foram 94 saltos em 2 horas, o que deixou 3,8% dos segundos sem nenhuma medida. Esses segundos foram marcados no dataset e deixados de fora da análise, sem preencher valores inventados. Descobrir a causa exata e corrigi-la é o primeiro passo do próximo mês."),

  h1("10 Conclusão e próximos passos"),
  p("Os objetivos dos dois meses foram cumpridos. O laboratório agora funciona no VMware Workstation Pro, os testes do Mês 2 foram refeitos sem o limite da licença, a telemetria do roteador é coletada a cada segundo e o tráfego segue um ciclo diário, com anomalias registradas. O resultado é o primeiro dataset do projeto, com 7.201 segundos de dados e sete situações diferentes (normal e seis anomalias)."),
  p("A análise mostrou que o tráfego gerado se parece com o de uma rede real e que cada anomalia deixa uma marca diferente nos dados. Isso é a base para o próximo mês, que será dedicado a modelos de aprendizado de máquina. A proposta é comparar vários modelos nos mesmos dados para escolher o melhor:"),
  ...tabela("Modelos que serão comparados no Mês 4", ["Objetivo", "Modelos"], [
    ["Identificar o tipo de anomalia", "regressão logística, k-NN, SVM, árvore de decisão, Random Forest, XGBoost, rede neural MLP"],
    ["Detectar anomalias sem usar o gabarito", "Isolation Forest, One-Class SVM, autoencoder"],
    ["Prever o uso do gargalo e o tempo de resposta", "SARIMA, Random Forest, LSTM, GRU"],
  ], [3600, 5472], { esquerda: [1] }),
  p("Para a comparação ser justa, todos os modelos serão treinados com a parte inicial dos dados e testados com a parte final. Como 88% dos segundos são normais, a acurácia não serve como medida principal: um modelo que sempre respondesse \"normal\" acertaria 88%. Por isso será usado o F1, que leva em conta os acertos em cada tipo de anomalia. Antes disso, também será preciso corrigir os saltos de relógio e fazer mais rodadas de experimento, para ter mais exemplos das anomalias."),

  h1("Glossário"),
  ...[
    ["Gargalo", "ponto da rede com capacidade limitada; aqui, a fila de 50 Mbit/s no roteador."],
    ["Vazão", "quantidade de dados que passa por segundo, medida em Mbit/s."],
    ["RTT (tempo de resposta)", "tempo para um pacote ir e voltar, medido pelo ping."],
    ["Telemetria", "coleta automática de dados de funcionamento dos equipamentos de rede."],
    ["API REST", "forma de pedir dados ao roteador pela rede, usando requisições web."],
    ["TCP e UDP", "TCP confirma a entrega e reenvia o que se perde; UDP envia sem confirmar."],
    ["Anomalia", "comportamento fora do normal, como um ataque ou uma falha."],
    ["Rótulo", "indicação, para cada segundo, se ele é normal ou qual anomalia estava ativa."],
    ["Cauda pesada", "quando poucos casos muito grandes concentram a maior parte do total."],
    ["VBS", "recurso de segurança do Windows que usa a virtualização do processador."],
  ].map(([t, d]) => p([b(t + ": "), r(d)], { alignment: AlignmentType.LEFT, spacing: { after: 80, line: 290 } })),

  h1("Referências"),
  ...[
    "FEAMSTER, N.; REXFORD, J. Why (and How) Networks Should Run Themselves. In: Proceedings of the ACM Workshop on Hot Topics in Networks (HotNets), 2017.",
    "IETF. RFC 9232: Network Telemetry Framework. Internet Engineering Task Force, maio 2022.",
    "MESTRES, A. et al. Knowledge-Defined Networking. ACM SIGCOMM Computer Communication Review, v. 47, n. 3, p. 2-10, jul. 2017.",
    "PAXSON, V.; FLOYD, S. Wide area traffic: the failure of Poisson modeling. IEEE/ACM Transactions on Networking, v. 3, n. 3, p. 226-244, 1995.",
  ].map((t) => p(t, { alignment: AlignmentType.LEFT })),
  p([r("Repositório do projeto: "), r("github.com/mateusfers/data-driven-networking", { italics: true })], { alignment: AlignmentType.LEFT }),
];

const doc = new Document({
  creator: "Mateus Fernandes Sousa", title: "Relatório Técnico – Meses 2 e 3",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "000000" }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 25, bold: true, color: "000000" }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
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
