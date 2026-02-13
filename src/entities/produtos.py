"""Entidade produtos: config, extractor, SQL e enriquecimento (GET /produtos/{id})."""

from __future__ import annotations

import json
import time
from decimal import Decimal

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from config.settings import get_settings
from src.connectors.bling import BlingClient, BlingAPIError
from src.connectors.mysql import connection_ctx
from src.core.utils import safe_decimal, safe_datetime
from src.ingestion.endpoints import EndpointConfig

try:
    from config.logging_config import get_logger
    _log = get_logger("bling_sync.entities.produtos")
except ImportError:
    _log = None

# Produto (detalhe): uma entidade — bronze_produto → silver_produto
BRONZE_TABLE_PRODUTO = "sbling_bronze_produto"
TABLE_PRODUTO = "sbling_silver_produto"
PRODUTO_UPSERT_SQL = """
INSERT INTO sbling_silver_produto (id_bling, payload)
VALUES (%s, %s)
ON DUPLICATE KEY UPDATE payload = VALUES(payload), atualizado_em = CURRENT_TIMESTAMP
"""

# Config do endpoint (listagem — só para referência; landing faz listagem em memória)
ENDPOINT_CONFIG = EndpointConfig(path="/Api/v3/produtos", entity_name="produtos", limit=100)

BRONZE_TABLE = "sbling_bronze_produtos"
SILVER_TABLE = "sbling_silver_produtos"

SILVER_UPSERT_SQL = """
INSERT INTO sbling_silver_produtos
    (id_bling, nome, codigo, sku, tipo, situacao, preco, custo, atualizado_em, raw_json)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    nome = VALUES(nome), codigo = VALUES(codigo), sku = VALUES(sku),
    tipo = VALUES(tipo), situacao = VALUES(situacao), preco = VALUES(preco),
    custo = VALUES(custo), atualizado_em = VALUES(atualizado_em), raw_json = VALUES(raw_json)
"""


def extract_row(row: dict) -> tuple[int, str | None, str | None, str | None, str | None, str | None, Decimal | None, Decimal | None, str | None]:
    id_bling = int(row.get("id", 0) or 0)
    nome = (row.get("nome") or row.get("descricao")) and str(row.get("nome") or row.get("descricao"))[:512] or None
    codigo = row.get("codigo") and str(row.get("codigo"))[:128] or None
    sku = row.get("sku") and str(row.get("sku"))[:128] or None
    tipo = row.get("tipo") and str(row.get("tipo"))[:32] or None
    situacao = row.get("situacao") and str(row.get("situacao"))[:32] or None
    preco = safe_decimal(row.get("preco") or row.get("precoPreco"))
    custo = safe_decimal(row.get("custo") or row.get("custoMedio"))
    atualizado = safe_datetime(row.get("dataAlteracao") or row.get("alteradoEm") or row.get("modificado"))
    return id_bling, nome, codigo, sku, tipo, situacao, preco, custo, atualizado


def run_enrich_produtos(
    delay_seconds: float = 0.5,
    limit: int | None = None,
) -> int:
    """
    Para cada id_bling em sbling_silver_produtos, chama GET /produtos/{id}
    e grava o JSON completo em sbling_silver_produto (estrutura, marca, categoria).
    delay_seconds: intervalo entre requests (rate limit). limit: max produtos a enriquecer (None = todos).
    Retorna quantidade de registros atualizados.
    """
    client = BlingClient()
    updated = 0
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_bling FROM sbling_silver_produtos ORDER BY id_bling")
            ids = [row[0] for row in cur.fetchall()]
            if limit is not None:
                ids = ids[:limit]
            total = len(ids)
            if _log:
                _log.info("Enrich produtos: %s id(s) a buscar", total)
            for i, id_bling in enumerate(ids, 1):
                try:
                    data = client.get_produto(id_bling)
                    # API pode retornar { "data": { ... } } ou o objeto direto
                    payload = data.get("data", data) if isinstance(data, dict) else data
                    payload_str = json.dumps(payload, ensure_ascii=False) if isinstance(payload, dict) else json.dumps(data, ensure_ascii=False)
                    cur.execute(PRODUTO_UPSERT_SQL, (id_bling, payload_str))
                    updated += cur.rowcount
                    if _log:
                        _log.debug(
                            "Enrich produto OK",
                            extra={"id_bling": id_bling, "url": f"/Api/v3/produtos/{id_bling}", "gravado": cur.rowcount},
                        )
                    if _log and i % 100 == 0:
                        _log.info("  enrich: %s/%s, atualizados=%s", i, total, updated)
                    if i % 500 == 0:
                        conn.commit()
                except BlingAPIError as e:
                    if _log:
                        _log.warning(
                            "Enrich produto falhou",
                            extra={"id_bling": id_bling, "url": f"/Api/v3/produtos/{id_bling}", "status_code": getattr(e, "status_code"), "erro": str(e)},
                        )
                if delay_seconds > 0:
                    time.sleep(delay_seconds)
            conn.commit()
    if _log:
        _log.info("Enrich produtos concluído: %s registro(s) atualizado(s)", updated)
    return updated


def extract_row_produto_detalhe(doc: dict) -> tuple:
    """Extrai (id_bling,) do JSON de detalhe GET /produtos/{id}. Silver usa (*t, json.dumps(item))."""
    id_bling = int((doc.get("id") or doc.get("data", {}).get("id") or 0) or 0)
    return (id_bling,)


# Entidade produto (detalhe): landing produto/ → bronze_produto → silver_produto (uma entidade)
PRODUTO_ENTITY = {
    "entity_name": "produto",
    "endpoint_config": EndpointConfig(path="/Api/v3/produtos", entity_name="produto", limit=100),
    "bronze_table": BRONZE_TABLE_PRODUTO,
    "silver_table": TABLE_PRODUTO,
    "extract_row": extract_row_produto_detalhe,
    "silver_upsert_sql": PRODUTO_UPSERT_SQL,
}

PRODUTOS_ENTITY = {
    "entity_name": "produtos",
    "endpoint_config": ENDPOINT_CONFIG,
    "bronze_table": BRONZE_TABLE,
    "silver_table": SILVER_TABLE,
    "extract_row": extract_row,
    "silver_upsert_sql": SILVER_UPSERT_SQL,
    "run_enrich": run_enrich_produtos,
}
