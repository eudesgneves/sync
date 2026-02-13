#!/usr/bin/env python3
"""
Testa a conexão com o banco MySQL usando as variáveis do .env.

Uso (na raiz do projeto):
  python scripts/test_db.py

Requisitos:
  - MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE no .env
"""

import sys
from pathlib import Path

# Raiz do projeto no path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0)

    try:
        from config.settings import get_settings
        from src.connectors.mysql import get_connection
    except ImportError as e:
        print(f"Erro ao importar: {e}")
        sys.exit(1)

    settings = get_settings()
    host = settings.mysql_host
    port = settings.mysql_port
    user = settings.mysql_user
    database = settings.mysql_database

    if not user or not database:
        print("Defina MYSQL_USER e MYSQL_DATABASE no .env")
        sys.exit(1)

    print(f"Conectando em {host}:{port} / banco '{database}' como '{user}'...")
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            version = cur.fetchone()[0]
            cur.execute("SELECT DATABASE()")
            current_db = cur.fetchone()[0]
        conn.close()
        print("Conexão OK.")
        print(f"  MySQL: {version}")
        print(f"  Banco atual: {current_db}")
        sys.exit(0)
    except Exception as e:
        print(f"Falha na conexão: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
