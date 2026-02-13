"""Bronze → Silver. Delega por entidade ao core (extractors e SQL por entidade)."""

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from src.entities import get_entities
from src.core.silver import run_silver_one


def run_silver(entity_name: str | None = None) -> list[tuple[str, int]]:
    """
    Para cada entidade (ou só entity_name), lê Bronze e faz UPSERT em sbling_silver_*.
    Retorna lista de (entity_name, linhas_afetadas). Compatível com run_pipeline e setup.
    """
    entities = get_entities(entity_name)
    results: list[tuple[str, int]] = []
    for spec in entities:
        n = run_silver_one(
            spec["entity_name"],
            spec["bronze_table"],
            spec["silver_table"],
            spec["extract_row"],
            spec["silver_upsert_sql"],
        )
        results.append((spec["entity_name"], n))
    return results
