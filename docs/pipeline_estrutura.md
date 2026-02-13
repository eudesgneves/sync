# Estrutura do pipeline por entidade

O pipeline está organizado **por entidade** (produtos, pedidos_vendas, contatos), não por estágio único. Assim, com dezenas de entidades você só adiciona um módulo em `src/entities/` e registra em `src/entities/__init__.py`; a lógica de cada estágio fica na entidade.

## Pastas

- **`src/core/`** — Métodos reutilizáveis: `run_landing_one(cfg)`, `run_bronze_one(...)`, `run_silver_one(..., extract_row, upsert_sql)`. Sem regras de negócio; recebem config e funções por parâmetro.

### Bronze → Silver: só dados novos

O Silver não reprocessa todo o Bronze. A tabela **`sbling_silver_pointer`** guarda, por entidade, o último `id` do Bronze já processado. A cada execução o Silver lê apenas linhas com `id > last_bronze_id`; depois atualiza o ponteiro. Assim só entram no Silver os registros novos da Bronze.
- **`src/entities/`** — Uma “spec” por entidade: `endpoint_config`, `bronze_table`, `silver_table`, `extract_row`, `silver_upsert_sql` e opcionalmente `run_enrich`. O `run_pipeline` itera sobre `get_entities()` e chama o core para cada uma.
- **`src/stages/`** e **`src/ingestion/landing.py`** — Mantidos por compatibilidade: delegam para o fluxo por entidade.

## Adicionar nova entidade

1. Criar `src/entities/minha_entidade.py` com `ENDPOINT_CONFIG`, `extract_row`, `SILVER_UPSERT_SQL`, e o dicionário `MINHA_ENTIDADE_ENTITY`.
2. Adicionar as migrations Bronze/Silver em `sql/migrations/` se necessário (uma por tabela).
3. Registrar em `src/entities/__init__.py`: `from src.entities.minha_entidade import ...` e incluir na lista `ENTITIES`.

## Referência da API Bling

Estrutura dos endpoints e campos: **[developer.bling.com.br/referencia](https://developer.bling.com.br/referencia)**. Ver também [docs/api_bling_referencia.md](api_bling_referencia.md).

## Enriquecimento (ex.: produtos)

Depois de popular a Silver da listagem, pode ser necessário chamar a API **por ID** para obter detalhes (estrutura, marca, categoria). Para produtos:

- **Tabela:** `sbling_silver_produto` (id_bling, payload JSON) — informações completas do produto (GET /produtos/{id}).
- **Estágio:** `enrich` — para cada `id_bling` em `sbling_silver_produtos` chama `GET /Api/v3/produtos/{id}` e grava o JSON em `sbling_silver_produto`.
- **CLI:** `python scripts/run_pipeline.py --stage enrich --entity produtos`
- **Rate limit:** use `--enrich-delay 0.5` (segundos entre requests).

---

# Uso com notebook (Jupyter) e pandas

Você pode orquestrar o pipeline ou explorar dados usando **Jupyter** e **pandas**, chamando o mesmo core por entidade.

## Rodar estágios a partir do notebook

```python
# No Jupyter (raiz do projeto no path)
from src.entities import get_entities
from src.core.landing import run_landing_one
from src.core.bronze import run_bronze_one
from src.core.silver import run_silver_one

# Uma entidade
for spec in get_entities("produtos"):
    run_landing_one(spec["endpoint_config"], force_full=False)
    run_bronze_one(spec["entity_name"], spec["bronze_table"], spec["endpoint_config"].path)
    run_silver_one(spec["entity_name"], spec["bronze_table"], spec["silver_table"],
                   spec["extract_row"], spec["silver_upsert_sql"])
```

## Ler landing com pandas

```python
import json
import pandas as pd
from pathlib import Path

landing = Path("data/landing/produtos")
rows = []
for f in landing.rglob("*.json"):
    with open(f, encoding="utf-8") as fp:
        data = json.load(fp)
    items = data.get("data", [])
    if isinstance(items, list):
        rows.extend(items)
df = pd.DataFrame(rows)
# Explorar: df.head(), df.columns, etc.
```

## Escrever no MySQL com pandas

```python
from sqlalchemy import create_engine
from config.settings import get_settings

s = get_settings()
url = f"mysql+pymysql://{s.mysql_user}:{s.mysql_password}@{s.mysql_host}:{s.mysql_port}/{s.mysql_database}"
engine = create_engine(url)
# Ex.: após transformar df
# df.to_sql("sbling_bronze_produtos", engine, if_exists="append", index=False, method="multi")
```

## Orquestração em DAG (Ploomber / Dagster)

Para definir o pipeline como **DAG** (cada nó = um estágio por entidade ou um script):

- **Ploomber** — Pipeline como notebooks ou scripts; cada task é um arquivo. Bom para manter etapas em `.ipynb` ou `.py` e rodar em ordem.
- **Dagster** — Assets por tabela/entidade; ops chamam o core. Bom para muitos entidades e dependências entre tabelas.

Exemplo conceitual com Ploomber: um `pipeline.yaml` com tasks `landing_produtos`, `bronze_produtos`, `silver_produtos`, `enrich_produtos`, cada um chamando o core ou um script. Assim você mantém a lógica por entidade e o agendamento/orquestração por ferramenta.
