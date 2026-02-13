#!/usr/bin/env python3
"""
Cria o banco e aplica todas as migrations (sql/migrations/) do zero.
Usa as variáveis de MySQL do .env.

Uso (na raiz do projeto):
  python scripts/setup_db.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MIGRATIONS_DIR = ROOT / "sql" / "migrations"


def _run_sql_file(conn, filepath: Path) -> None:
    """Lê um .sql e executa cada statement (separado por ;)."""
    text = filepath.read_text(encoding="utf-8")
    statements = []
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        lines = [line for line in part.splitlines() if not line.strip().startswith("--")]
        stmt = "\n".join(lines).strip()
        if stmt:
            statements.append(stmt)
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0)

    try:
        from config.settings import get_settings
        import pymysql
    except ImportError as e:
        print(f"Erro ao importar: {e}")
        sys.exit(1)

    settings = get_settings()
    kwargs = settings.mysql_connect_kwargs()
    db_name = kwargs.pop("database")
    if not kwargs.get("user") or not db_name:
        print("Defina MYSQL_USER e MYSQL_DATABASE no .env")
        sys.exit(1)

    if not MIGRATIONS_DIR.exists():
        print(f"Pasta não encontrada: {MIGRATIONS_DIR}")
        sys.exit(1)

    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migration_files:
        print("Nenhum arquivo .sql em sql/migrations/")
        sys.exit(1)

    # 1) Criar o banco
    print("Criando banco", db_name, "...")
    try:
        conn = pymysql.connect(**kwargs)
        with conn.cursor() as cur:
            safe_name = db_name.replace("\\", "\\\\").replace("`", "``")
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{safe_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.close()
    except Exception as e:
        print("Falha ao criar banco:", e)
        sys.exit(1)

    # 2) Conectar no banco e rodar todas as migrations (ordem do nome do arquivo)
    kwargs["database"] = db_name
    try:
        conn = pymysql.connect(**kwargs)
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sbling_schema_version (
                    version VARCHAR(255) NOT NULL PRIMARY KEY,
                    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
        conn.commit()

        for filepath in migration_files:
            print("Aplicando", filepath.name, "...")
            try:
                _run_sql_file(conn, filepath)
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO sbling_schema_version (version) VALUES (%s)",
                        (filepath.name,),
                    )
                conn.commit()
            except Exception as e:
                conn.rollback()
                print("  ERRO:", e)
                conn.close()
                sys.exit(1)
        conn.close()
        print("Banco e tabelas criados com sucesso.")
    except Exception as e:
        print("Erro:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
