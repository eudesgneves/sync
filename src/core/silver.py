"""Silver: lê Bronze e faz UPSERT em Silver (um entidade por vez, extractor injetado)."""

from __future__ import annotations

import json
from typing import Any, Callable

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from src.connectors.mysql import connection_ctx
from src.sync.pointer import get_silver_pointer, update_silver_pointer

try:
    from config.logging_config import get_logger
    _log = get_logger("bling_sync.core.silver")
except ImportError:
    _log = None


def rows_from_bronze_payload(payload_str: str | dict | None, data_key: str = "data") -> list[dict]:
    if payload_str is None:
        return []
    data = json.loads(payload_str) if isinstance(payload_str, str) else payload_str
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return [data] if isinstance(data, dict) else []
    items = data.get(data_key)
    if isinstance(items, list):
        return items
    if isinstance(items, dict):
        return [items]
    # Payload é um único objeto (ex.: detalhe GET /produtos/{id} ou /contatos/{id})
    if items is None and isinstance(data, dict) and "id" in data:
        return [data]
    return []


def run_silver_one(
    entity_name: str,
    table_bronze: str,
    table_silver: str,
    extract_row: Callable[[dict], tuple],
    upsert_sql: str,
    log_prefix: str | None = None,
) -> int:
    """
    Lê sbling_bronze_<entity>, extrai itens do payload, aplica extract_row a cada item
    e executa upsert_sql com (*extract_row(item), json.dumps(item)).
    upsert_sql deve ter N+1 placeholders (N colunas do extract_row + raw_json).
    Retorna total de linhas afetadas (rowcount).
    """
    prefix = log_prefix or table_silver
    last_bronze_id = get_silver_pointer(entity_name)
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT id, payload FROM {table_bronze} WHERE id > %s ORDER BY id",
                (last_bronze_id,),
            )
            rows = cur.fetchall()
            total_bronze = len(rows)
            if _log:
                _log.info(
                    "Silver: tabela=%s, entidade=%s, bronze_novos=%s (id > %s)",
                    table_silver,
                    entity_name,
                    total_bronze,
                    last_bronze_id,
                    extra={"tabela": table_silver, "entidade": entity_name, "bronze_novos": total_bronze, "last_bronze_id": last_bronze_id},
                )
            if total_bronze == 0 and _log:
                _log.info("Silver: nenhum registro novo no Bronze (id > %s). Nada a processar.", last_bronze_id)
                return 0
            count = 0
            processed = 0
            max_bronze_id = last_bronze_id
            for bronze_id, payload in rows:
                if bronze_id > max_bronze_id:
                    max_bronze_id = bronze_id
                for item in rows_from_bronze_payload(payload):
                    processed += 1
                    if _log and processed % 200 == 0 and processed > 0:
                        _log.info("  %s: processados %s, upserts %s", prefix, processed, count)
                    t = extract_row(item)
                    cur.execute(upsert_sql, (*t, json.dumps(item, ensure_ascii=False)))
                    count += cur.rowcount
                    if processed % 500 == 0:
                        conn.commit()
            conn.commit()
            if max_bronze_id > last_bronze_id:
                update_silver_pointer(entity_name, max_bronze_id)
            if _log:
                _log.info(
                    "Silver concluído: tabela=%s, registros_processados=%s, upserts=%s, last_bronze_id=%s",
                    table_silver,
                    processed,
                    count,
                    max_bronze_id,
                    extra={"tabela": table_silver, "entidade": entity_name, "registros_processados": processed, "upserts": count, "last_bronze_id": max_bronze_id},
                )
            return count
    return 0
