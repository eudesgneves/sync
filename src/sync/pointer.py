"""Leitura e atualização dos ponteiros de sincronismo (sbling_sync_pointer)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import sys
from pathlib import Path
_root = Path(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from config.settings import get_settings
from src.connectors.mysql import get_connection, connection_ctx


def get_pointer(entity_name: str) -> dict[str, Any] | None:
    """
    Retorna o registro do ponteiro para a entidade.
    Chave: entity_name. Retorna None se não existir.
    """
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT endpoint, entity_name, last_page, last_cursor, last_run_at, status, message "
                "FROM sbling_sync_pointer WHERE entity_name = %s",
                (entity_name,),
            )
            row = cur.fetchone()
    if not row:
        return None
    return {
        "endpoint": row[0],
        "entity_name": row[1],
        "last_page": row[2] or 1,
        "last_cursor": json.loads(row[3]) if row[3] else None,
        "last_run_at": row[4],
        "status": row[5] or "ok",
        "message": row[6],
    }


def update_pointer(
    entity_name: str,
    endpoint: str,
    last_page: int = 1,
    last_cursor: dict[str, Any] | None = None,
    status: str = "ok",
    message: str | None = None,
) -> None:
    """Cria ou atualiza o ponteiro da entidade (UPSERT por entity_name). Horário local."""
    now = datetime.now()
    cursor_json = json.dumps(last_cursor) if last_cursor else None
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sbling_sync_pointer
                    (endpoint, entity_name, last_page, last_cursor, last_run_at, status, message, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    endpoint = VALUES(endpoint),
                    last_page = VALUES(last_page),
                    last_cursor = VALUES(last_cursor),
                    last_run_at = VALUES(last_run_at),
                    status = VALUES(status),
                    message = VALUES(message),
                    updated_at = VALUES(updated_at)
                """,
                (endpoint, entity_name, last_page, cursor_json, now, status, message, now),
            )


def get_silver_pointer(entity_name: str) -> int:
    """
    Retorna o last_bronze_id já processado para esta entidade no Silver.
    Retorna 0 se não existir registro (processar tudo).
    """
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT last_bronze_id FROM sbling_silver_pointer WHERE entity_name = %s",
                (entity_name,),
            )
            row = cur.fetchone()
    if not row:
        return 0
    return int(row[0] or 0)


def update_silver_pointer(entity_name: str, last_bronze_id: int) -> None:
    """Atualiza o último id Bronze processado para esta entidade."""
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sbling_silver_pointer (entity_name, last_bronze_id)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE last_bronze_id = VALUES(last_bronze_id), updated_at = CURRENT_TIMESTAMP
                """,
                (entity_name, last_bronze_id),
            )


def get_bronze_pointer(entity_name: str) -> str | None:
    """
    Retorna o last_landing_path já processado para esta entidade no Bronze.
    Retorna None se não existir (processar todos os arquivos).
    """
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT last_landing_path FROM sbling_bronze_pointer WHERE entity_name = %s",
                (entity_name,),
            )
            row = cur.fetchone()
    if not row or not (row[0] or "").strip():
        return None
    return str(row[0]).strip()


def update_bronze_pointer(entity_name: str, last_landing_path: str) -> None:
    """Atualiza o último arquivo de landing processado para esta entidade."""
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sbling_bronze_pointer (entity_name, last_landing_path)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE last_landing_path = VALUES(last_landing_path), updated_at = CURRENT_TIMESTAMP
                """,
                (entity_name, last_landing_path),
            )
