"""Entidade contatos: config, extractor e SQL. Contato (detalhe) = GET /contatos/{id}."""

from __future__ import annotations

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from src.core.utils import safe_datetime
from src.ingestion.endpoints import EndpointConfig

ENDPOINT_CONFIG = EndpointConfig(path="/Api/v3/contatos", entity_name="contatos", limit=100)
BRONZE_TABLE = "sbling_bronze_contatos"
SILVER_TABLE = "sbling_silver_contatos"

# Contato (detalhe): tabela e SQL para payload completo GET /contatos/{id}
# Campos da resposta: ver https://developer.bling.com.br/referencia
BRONZE_TABLE_CONTATO = "sbling_bronze_contato"
SILVER_TABLE_CONTATO = "sbling_silver_contato"
CONTATO_UPSERT_SQL = """
INSERT INTO sbling_silver_contato (id_bling, payload)
VALUES (%s, %s)
ON DUPLICATE KEY UPDATE payload = VALUES(payload), atualizado_em = CURRENT_TIMESTAMP
"""

SILVER_UPSERT_SQL = """
INSERT INTO sbling_silver_contatos
    (id_bling, nome, cpf_cnpj, email, tipo_pessoa, situacao, atualizado_em, raw_json)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    nome = VALUES(nome), cpf_cnpj = VALUES(cpf_cnpj), email = VALUES(email),
    tipo_pessoa = VALUES(tipo_pessoa), situacao = VALUES(situacao),
    atualizado_em = VALUES(atualizado_em), raw_json = VALUES(raw_json)
"""


def extract_row(row: dict) -> tuple:
    id_bling = int(row.get("id", 0) or 0)
    nome = row.get("nome") and str(row.get("nome"))[:512] or None
    cpf_cnpj = (row.get("cpfCnpj") or row.get("numeroDocumento")) and str(row.get("cpfCnpj") or row.get("numeroDocumento"))[:32] or None
    email = row.get("email") and str(row.get("email"))[:256] or None
    tipo_pessoa = row.get("tipoPessoa") and str(row.get("tipoPessoa"))[:16] or None
    situacao = row.get("situacao") and str(row.get("situacao"))[:32] or None
    atualizado = safe_datetime(row.get("dataAlteracao") or row.get("alteradoEm"))
    return id_bling, nome, cpf_cnpj, email, tipo_pessoa, situacao, atualizado


def extract_row_contato_detalhe(doc: dict) -> tuple:
    """Extrai (id_bling,) do JSON de detalhe GET /contatos/{id}. Silver usa (*t, json.dumps(item))."""
    id_bling = int((doc.get("id") or doc.get("data", {}).get("id") or 0) or 0)
    return (id_bling,)


CONTATOS_ENTITY = {
    "entity_name": "contatos",
    "endpoint_config": ENDPOINT_CONFIG,
    "bronze_table": BRONZE_TABLE,
    "silver_table": SILVER_TABLE,
    "extract_row": extract_row,
    "silver_upsert_sql": SILVER_UPSERT_SQL,
    "run_enrich": None,
}

# Entidade contato (detalhe): pasta landing/contato/ → bronze_contato → silver_contato
CONTATO_ENTITY = {
    "entity_name": "contato",
    "endpoint_config": EndpointConfig(path="/Api/v3/contatos", entity_name="contato", limit=100),
    "bronze_table": BRONZE_TABLE_CONTATO,
    "silver_table": SILVER_TABLE_CONTATO,
    "extract_row": extract_row_contato_detalhe,
    "silver_upsert_sql": CONTATO_UPSERT_SQL,
}
