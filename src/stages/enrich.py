"""Enrich: por entidade que tem run_enrich (ex.: produtos → detalhe)."""

import sys
from pathlib import Path as P

_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from src.entities import get_entities


def run_enrich(
    entity_name: str | None = None,
    delay_seconds: float = 0.5,
) -> list[tuple[str, int]]:
    """
    Para cada entidade que tem run_enrich (ex.: produtos), executa o enriquecimento.
    Retorna lista de (entity_name, registros_processados).
    """
    entities = get_entities(entity_name)
    results: list[tuple[str, int]] = []
    for spec in entities:
        run_enrich_fn = spec.get("run_enrich")
        if not run_enrich_fn:
            continue
        n = run_enrich_fn(delay_seconds=delay_seconds)
        results.append((spec["entity_name"], n))
    return results
