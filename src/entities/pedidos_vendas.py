"""Entidade pedidos_vendas: config, extractor e SQL."""

from __future__ import annotations

from decimal import Decimal

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from src.core.utils import safe_date, safe_datetime, safe_decimal
from src.ingestion.endpoints import EndpointConfig

ENDPOINT_CONFIG = EndpointConfig(path="/Api/v3/pedidos/vendas", entity_name="pedidos_vendas", limit=100)
BRONZE_TABLE = "sbling_bronze_pedidos_vendas"
SILVER_TABLE = "sbling_silver_pedidos_vendas"

SILVER_UPSERT_SQL = """
INSERT INTO sbling_silver_pedidos_vendas
    (id_bling, numero, data_pedido, situacao, valor_total, contato_id, atualizado_em, raw_json)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    numero = VALUES(numero), data_pedido = VALUES(data_pedido), situacao = VALUES(situacao),
    valor_total = VALUES(valor_total), contato_id = VALUES(contato_id),
    atualizado_em = VALUES(atualizado_em), raw_json = VALUES(raw_json)
"""


def extract_row(row: dict) -> tuple:
    id_bling = int(row.get("id", 0) or 0)
    numero = row.get("numero") and str(row.get("numero"))[:64] or None
    data_pedido = safe_date(row.get("data") or row.get("dataPedido"))
    raw_sit = row.get("situacao")
    if isinstance(raw_sit, dict):
        situacao = str(raw_sit.get("valor", raw_sit.get("id", "")))[:64] or None
    else:
        situacao = raw_sit and str(raw_sit)[:64] or None
    valor_total = safe_decimal(row.get("valorTotal") or row.get("total"))
    contato = row.get("contato")
    contato_id = contato.get("id") if isinstance(contato, dict) else row.get("contatoId")
    contato_id = int(contato_id) if contato_id is not None else None
    atualizado = safe_datetime(row.get("dataAlteracao") or row.get("alteradoEm"))
    return id_bling, numero, data_pedido, situacao, valor_total, contato_id, atualizado


PEDIDOS_VENDAS_ENTITY = {
    "entity_name": "pedidos_vendas",
    "endpoint_config": ENDPOINT_CONFIG,
    "bronze_table": BRONZE_TABLE,
    "silver_table": SILVER_TABLE,
    "extract_row": extract_row,
    "silver_upsert_sql": SILVER_UPSERT_SQL,
    "run_enrich": None,
}
