# Execuções

Uma pasta por bateria (`noite_AAAAMMDD_HHMMSS/`), com:

- `geral.log`, `<etapa>.log` – saída de cada etapa, como apareceu no console;
- `noite.json` – etapas, códigos de saída, durações e pacotes gerados;
- `runs/` – manifestos e resumos de cada experimento;
- `datasets/` – datasets consolidados (1 s) em CSV e Parquet;
- `figuras/` – figuras geradas pelos notebooks com esses dados;
- `brutos/` – pacotes `.tar.gz` de cada run, exatamente como saíram do laboratório;
- `CATALOGO.md` – inventário com tamanhos, SHA-256 e resumo de cada experimento
  (gerado por `ferramentas/catalogar.py`).

Para reprocessar: copie os `.tar.gz` de `brutos/` para `dados/` e rode
`python -m pibic.consolidar dados/<run>.tar.gz` ou os notebooks de `analise/`.
