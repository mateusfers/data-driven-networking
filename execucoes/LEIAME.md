# Execuções

Uma pasta por bateria (`noite_AAAAMMDD_HHMMSS/`), com:

- `geral.log`, `<etapa>.log` – saída de cada etapa, como apareceu no console;
- `noite.json` – etapas, códigos de saída, durações e pacotes gerados;
- `runs/` – manifestos e resumos de cada experimento;
- `datasets/` – datasets consolidados (1 s) em CSV e Parquet.

Os pacotes brutos (`*.tar.gz`) são anexados às Releases do repositório, para
não inflar o histórico do git.
