"""Busca na API Bling e grava na Landing. Delega por entidade ao core."""

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from config.settings import get_settings
from src.entities import get_entities
from src.core.landing import run_landing_one, run_landing_produto, run_landing_contato


def run_landing(
    entity_name: str | None = None,
    force_full: bool = False,
    delay_seconds: float = 0.5,
) -> list[tuple[str, int]]:
    """
    Para cada entidade (ou só entity_name), executa landing.
    Produto e contato: listagem em memória + detalhe → 1 arquivo (nome da entidade).
    Outras entidades: GET paginado → arquivos. Retorna (entity_name, arquivos ou itens).
    """
    landing_base = get_settings().landing_path
    entities = get_entities(entity_name)
    results: list[tuple[str, int]] = []
    for spec in entities:
        name = spec["entity_name"]
        if name == "produto":
            n, _, _ = run_landing_produto(landing_base, delay_seconds=delay_seconds)
            results.append((name, n))
        elif name == "contato":
            n, _, _ = run_landing_contato(landing_base, delay_seconds=delay_seconds)
            results.append((name, n))
        else:
            n, _, _ = run_landing_one(spec["endpoint_config"], force_full=force_full)
            results.append((name, n))
    return results
