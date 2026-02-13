"""Conexão e helpers MySQL (PyMySQL)."""

from contextlib import contextmanager
from typing import Any, Generator

import pymysql
from pymysql.connections import Connection

# Permite importar config quando o projeto é executado a partir da raiz
import sys
from pathlib import Path
_root = Path(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

try:
    from config.settings import get_settings
except ImportError:
    get_settings = None


def get_connection() -> Connection:
    """Retorna uma conexão MySQL usando config (get_settings)."""
    settings = get_settings()
    if not settings:
        raise RuntimeError("config.settings.get_settings não disponível")
    return pymysql.connect(**settings.mysql_connect_kwargs())


@contextmanager
def connection_ctx() -> Generator[Connection, None, None]:
    """Context manager para conexão MySQL (commit em sucesso, rollback em erro)."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute_many(
    conn: Connection,
    sql: str,
    rows: list[tuple[Any, ...]],
) -> int:
    """Executa executemany e retorna o número de linhas afetadas."""
    with conn.cursor() as cur:
        count = cur.executemany(sql, rows)
    return count
