# Pipeline Bling – Ingestão (Arquitetura Medalhão)

Pipeline de dados **unidirecional**: **Bling → Sistema**. Consome a API do Bling, grava em Landing (arquivos), depois Bronze, Silver e Gold no MySQL. O ERP/sistema consome apenas as tabelas **Gold**.

## Arquitetura

- **Landing:** Respostas brutas da API em JSON por página (`data/landing/{entidade}/{data}/`).
- **Bronze:** Tabelas `sbling_bronze_*` no MySQL (payload raw + metadados). Backup e base para reprocessamento.
- **Silver:** Tabelas `sbling_silver_*` (dados tratados, deduplicados por `id_bling`).
- **Gold:** Tabelas `sbling_gold_*` (agregados para o ERP: vendas por mês, produtos ativos, etc.).
- **Ponteiros:** Tabela `sbling_sync_pointer` controla a última página/execução por entidade (sync incremental).

Todas as tabelas do pipeline usam o prefixo **`sbling_`** para não misturar com o restante do sistema.

## Requisitos

- Python 3.11+
- MySQL 8 (ou compatível)
- Conta Bling com acesso à API

## Configuração

### 1. Credenciais Bling (OAuth 2.0)

1. Acesse [Bling – API](https://www.bling.com.br/api-bling) ou [developer.bling.com.br](https://developer.bling.com.br).
2. Crie um aplicativo na Central de Extensões e obtenha **Client ID** e **Client Secret**.
3. No cadastro do app, defina o **Link de redirecionamento** como `http://localhost:8765/callback` (ou o valor que estiver em `BLING_REDIRECT_URI`).
4. Rode o script de login para obter e salvar os tokens:

```bash
python scripts/login_bling.py
```

O script abre o navegador para você autorizar o app no Bling, recebe o redirect em um servidor local, troca o `code` por tokens e grava em `data/tokens.json`. O pipeline (e o `BlingClient`) usa esse arquivo automaticamente quando `BLING_ACCESS_TOKEN` não estiver definido no `.env`. Fluxo detalhado: [docs/bling_oauth_flow.md](docs/bling_oauth_flow.md).

### 2. Variáveis de ambiente

Copie `.env.example` para `.env` e preencha:

```bash
# Bling (obrigatórios para login_bling; token pode vir de data/tokens.json)
BLING_CLIENT_ID=...
BLING_CLIENT_SECRET=...
BLING_ACCESS_TOKEN=...
BLING_REFRESH_TOKEN=...
# Opcional: base OAuth e redirect (default: localhost:8765/callback)
# BLING_OAUTH_BASE=https://www.bling.com.br
# BLING_REDIRECT_URI=http://localhost:8765/callback
# BLING_TOKENS_FILE=data/tokens.json

# MySQL
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=...
MYSQL_PASSWORD=...
MYSQL_DATABASE=bling_sync

# Pipeline
LANDING_BASE_PATH=data/landing
```

**Não commite o arquivo `.env`.** Ele já está no `.gitignore`.

### 3. Banco de dados

Preencha no `.env`: `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`. Para testar a conexão:

```bash
python scripts/test_db.py
```

Para criar o banco e todas as tabelas (usa o .env):

```bash
python scripts/setup_db.py
```

O script cria o banco e aplica **todas as migrations** em `sql/migrations/` (uma tabela por arquivo, na ordem). Para aplicar só as pendentes depois: `python scripts/run_migrations.py`. Ver [docs/migrations.md](docs/migrations.md).

## Instalação

```bash
cd bling_sync
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

## Menu de setup

Para configurar o projeto use o menu interativo (com **questionary** você navega com setas; sem ele, com números):

```bash
python scripts/setup.py
```

**Primeiro nível:** Bling | Database | Pipeline | Sair

- **Bling:** Login (obter tokens), Ver credenciais (config e se o arquivo de token existe; tokens não são exibidos por segurança)
- **Database:** Executar scripts (criar banco e tabelas, ou rodar um .sql), Ver tabelas (lista tabelas `sbling_*`, ao escolher uma exibe os 10 primeiros registros), Testar conexão
- **Pipeline:** Executar por nível (completo, landing, bronze, silver, gold)

Dependências do menu: `questionary` (menus com setas), `tabulate` (visualização das tabelas). Instale com `pip install -r requirements.txt`.

## Uso

### CLI (recomendado para cron)

Executar todos os estágios em sequência:

```bash
python scripts/run_pipeline.py --stage all
```

Só um estágio:

```bash
python scripts/run_pipeline.py --stage landing
python scripts/run_pipeline.py --stage bronze
python scripts/run_pipeline.py --stage silver
python scripts/run_pipeline.py --stage gold
```

Apenas uma entidade (ex.: produtos):

```bash
python scripts/run_pipeline.py --stage landing --entity produtos
```

Forçar sync completo (ignorar ponteiro):

```bash
python scripts/run_pipeline.py --stage landing --full
```

Enriquecer produtos (GET /produtos/{id} → tabela `sbling_silver_produto`; rate limit com `--enrich-delay`):

```bash
python scripts/run_pipeline.py --stage enrich --entity produtos --enrich-delay 0.5
```

### Logs

- **Console:** saída básica (data/hora, nível, mensagem) durante a execução.
- **Arquivo:** log detalhado em JSON Lines, um arquivo por dia, em `data/logs/` (ou em `LOG_DIR` no .env). Nome: **`pipeline_YYYY-MM-DD.jsonl`**. Cada linha é um objeto JSON com timestamp, nível, estágio, resultados, duração em ms, etc. Útil para auditoria e análise.

### Prefect (opcional)

Com [Prefect](https://www.prefect.io/) instalado:

```bash
prefect run flows/bling_sync_flow.py
```

Ou registre o flow e agende no Prefect Server/Cloud.

## Ordem de execução

1. **Landing** – Chama a API Bling (GET paginado) e salva cada resposta em `data/landing/{entidade}/{data}/`.
2. **Bronze** – Lê os JSON da landing e insere em `sbling_bronze_*`.
3. **Silver** – Lê Bronze, aplica regras de limpeza e faz UPSERT em `sbling_silver_*`.
4. **Gold** – Agrega Silver e preenche `sbling_gold_*`.

Para rodar o pipeline completo, execute **landing → bronze → silver → gold** (ou use `--stage all`).

## Consumo pelo ERP

O sistema/ERP deve ler **somente** as tabelas **`sbling_gold_*`**:

| Tabela | Conteúdo |
|--------|----------|
| `sbling_gold_vendas_resumo` | Total de pedidos e valor por mês (`data_ref`, `tipo_ref`, `total_pedidos`, `valor_total`) |
| `sbling_gold_produtos_ativos` | Produtos ativos (id_bling, nome, codigo, sku, preco, custo, etc.) |

Assim o ERP não depende do formato bruto da API nem das camadas intermediárias.

## Endpoints sincronizados (Fase 1)

- **Produtos** – `/Api/v3/produtos`
- **Pedidos de venda** – `/Api/v3/pedidos/vendas`
- **Contatos** – `/Api/v3/contatos`

A lista é configurável em `src/ingestion/endpoints.py`. Novos endpoints exigem DDL Bronze/Silver (e Gold se houver agregação) e regras em `src/stages/silver.py` e `gold.py`.

### Produtos: listagem vs detalhe

A **listagem** (`GET /Api/v3/produtos`) retorna um **resumo** por produto: `id`, `nome`, `codigo`, `preco`, `precoCusto`, `tipo`, `situacao`, `formato`, `estoque`, etc. — **não** traz estrutura, marca, categoria ou outros campos completos.

O **detalhe** (`GET /Api/v3/produtos/{id}`) retorna o produto **completo**, incluindo estrutura, marca, categoria e demais atributos. Para inspecionar a resposta de um produto:

```bash
python scripts/get_produto.py <id_produto>
```

Ex.: `python scripts/get_produto.py 16582338036`. O `BlingClient` expõe `get_produto(id)` para uso em código. Se precisar enriquecer a Silver com esses campos, é possível adicionar um passo que chama o detalhe por ID (respeitando rate limit).

## Estrutura do projeto (por entidade)

A lógica do pipeline é **por entidade**; o core é reutilizável. Com muitas entidades, basta adicionar um módulo em `src/entities/` e registrar.

```
bling_sync/
├── config/settings.py
├── src/
│   ├── core/             # Landing, Bronze, Silver genéricos (um entidade por vez)
│   ├── entities/         # Um módulo por entidade (produtos, pedidos_vendas, contatos)
│   ├── connectors/      # Bling API, MySQL
│   ├── ingestion/       # Landing (delega ao core por entidade)
│   ├── stages/          # Bronze, Silver, Gold (delegam ao core)
│   └── sync/             # Ponteiros
├── sql/migrations/       # Schema do banco (uma tabela por migration, ordem 001, 002, …)
├── data/landing/
├── scripts/run_pipeline.py   # Itera entidades; stages: landing, bronze, silver, enrich, gold
├── scripts/get_produto.py    # GET /produtos/{id} (inspecionar JSON)
└── docs/pipeline_estrutura.md # Detalhes, uso com Jupyter/pandas, Ploomber
```

Ver [docs/pipeline_estrutura.md](docs/pipeline_estrutura.md) para adicionar entidades, enriquecimento (detalhe do produto) e uso com **notebook/pandas** ou **Ploomber**.

## Licença e suporte

Uso interno. API Bling sujeita aos termos e limites do [Bling](https://developer.bling.com.br/).
