#!/usr/bin/env python3
"""
Aplica migrations pendentes (sql/migrations/*.sql) na ordem do nome do arquivo.
Registra cada uma em sbling_schema_version para não reaplicar.
Requer que a tabela sbling_schema_version exista (criada pelo setup_db ou pela primeira migration).

Uso (na raiz do projeto):
  python scripts/run_migrations.py
  python scripts/run_migrations.py --dry-run   # só lista pendentes
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MIGRATIONS_DIR = ROOT / "sql" / "migrations"


def _run_sql_file(conn, filepath: Path) -> None:
    """Executa cada statement do arquivo (separado por ;)."""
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
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    try:
        from config.settings import get_settings
        import pymysql
    except ImportError as e:
        print(f"Erro ao importar: {e}")
        sys.exit(1)

    if not MIGRATIONS_DIR.exists():
        print(f"Pasta não encontrada: {MIGRATIONS_DIR}")
        sys.exit(1)

    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not migration_files:
        print("Nenhum arquivo .sql em sql/migrations/")
        sys.exit(0)

    settings = get_settings()
    kwargs = settings.mysql_connect_kwargs()
    db_name = kwargs.get("database")
    if not kwargs.get("user") or not db_name:
        print("Defina MYSQL_USER e MYSQL_DATABASE no .env")
        sys.exit(1)

    try:
        conn = pymysql.connect(**kwargs)
    except Exception as e:
        print(f"Erro ao conectar: {e}")
        sys.exit(1)

    try:
        with conn.cursor() as cur:
            # Garante que a tabela de controle existe
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sbling_schema_version (
                    version VARCHAR(255) NOT NULL PRIMARY KEY,
                    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            cur.execute("SELECT version FROM sbling_schema_version")
            applied = {row[0] for row in cur.fetchall()}
        conn.commit()

        pending = [f for f in migration_files if f.name not in applied]
        if not pending:
            print("Nenhuma migration pendente.")
            conn.close()
            sys.exit(0)

        if dry_run:
            print("Migrations pendentes:")
            for f in pending:
                print(" ", f.name)
            conn.close()
            sys.exit(0)

        for filepath in pending:
            print("Aplicando", filepath.name, "...")
            try:
                _run_sql_file(conn, filepath)
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO sbling_schema_version (version) VALUES (%s)",
                        (filepath.name,),
                    )
                conn.commit()
                print("  OK")
            except Exception as e:
                conn.rollback()
                print("  ERRO:", e)
                conn.close()
                sys.exit(1)
        conn.close()
        print("Migrations aplicadas com sucesso.")
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
