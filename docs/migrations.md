# Migrations do banco

Mudanças incrementais no schema (novas tabelas, ALTER TABLE, índices, etc.) ficam em **migrations** para não impactar ambientes já existentes e para ter histórico aplicado.

## Como funciona

1. **Tabela de controle** `sbling_schema_version`: guarda o nome de cada arquivo de migration já aplicado (`version`, `applied_at`).
2. **Pasta** `sql/migrations/`: arquivos numerados na ordem em que devem rodar, por exemplo:
   - `001_silver_produto.sql` (ou `014_rename_...` para renomear tabelas)
   - `002_adicionar_indice_xyz.sql`
   - `003_nova_tabela_foo.sql`
3. **Script** `scripts/run_migrations.py`: lê todos os `.sql` em `sql/migrations/` em ordem alfabética, aplica só os que ainda não constam em `sbling_schema_version` e registra cada um após aplicar.

## Convenções

- **Nome do arquivo**: `NNN_descricao.sql` (ex.: `001_`, `002_`) para garantir a ordem.
- **Conteúdo**: use `CREATE TABLE IF NOT EXISTS`, `ALTER TABLE` quando fizer sentido, para facilitar idempotência se alguém rodar o SQL à mão. O script **não reaplica** migrations já registradas.
- **Um arquivo = uma migration**: pode ter vários `statement;` no mesmo arquivo; todos são executados na mesma “rodada”.

## Uso

```bash
# Aplicar migrations pendentes
python scripts/run_migrations.py

# Só listar pendentes (não aplica)
python scripts/run_migrations.py --dry-run
```

Pelo menu: **Database → Rodar migrations**.

## Fresh install vs ambiente existente

- **Novo ambiente (banco do zero)**: `python scripts/setup_db.py` cria o banco e aplica **todas** as migrations em `sql/migrations/` na ordem (e registra em `sbling_schema_version`). Alternativamente, crie o banco à mão e rode `run_migrations.py` — ele aplica as pendentes.
- **Ambiente já existente**: após dar pull em novas migrations, rode só `run_migrations.py`; ele aplica apenas as que ainda não constam em `sbling_schema_version`.

## Adicionar uma nova migration

1. Crie `sql/migrations/002_minha_mudanca.sql` (próximo número na sequência).
2. Escreva o SQL (CREATE, ALTER, etc.).
3. Rode `python scripts/run_migrations.py` (ou use o menu).

Não altere ou apague migrations já aplicadas em ambientes compartilhados; para “desfazer” algo, crie uma nova migration (ex.: `003_reverter_foo.sql`) com o ALTER/DROP correspondente.
