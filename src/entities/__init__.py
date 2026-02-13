"""
Entidades do pipeline: cada módulo define config, extractors e SQL.
O run_pipeline itera sobre as entidades registradas; com 100 entidades
só precisamos adicionar um arquivo por entidade e registrar aqui.
"""

from src.entities.produtos import PRODUTO_ENTITY
from src.entities.pedidos_vendas import PEDIDOS_VENDAS_ENTITY
from src.entities.contatos import CONTATO_ENTITY

# Registry: bronze/silver/gold só uma entidade por recurso (produto, contato, pedidos_vendas).
# Landing faz listagem em memória + detalhe e grava 1 arquivo: produto/<date>/<ts>_produto.json e contato/ idem.
ENTITIES = [
    PRODUTO_ENTITY,
    CONTATO_ENTITY,
    PEDIDOS_VENDAS_ENTITY,
]


def get_entities(entity_name: str | None = None):
    """Retorna as entidades a processar. entity_name=None = todas."""
    if entity_name is None:
        return ENTITIES
    return [e for e in ENTITIES if e["entity_name"] == entity_name]
