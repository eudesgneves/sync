"""Landing → Bronze. Delega por entidade ao core."""

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from config.settings import get_settings
from src.entities import get_entities
from src.core.bronze import run_bronze_one


def run_bronze(entity_name: str | None = None) -> list[tuple[str, int]]:
    """
    Para cada entidade (ou só entity_name), lê JSON da landing e insere em sbling_bronze_*.
    Retorna lista de (entity_name, linhas_inseridas). Compatível com run_pipeline e setup.
    """
    landing_base = get_settings().landing_path
    entities = get_entities(entity_name)
    results: list[tuple[str, int]] = []
    for spec in entities:
        n = run_bronze_one(
            spec["entity_name"],
            spec["bronze_table"],
            spec["endpoint_config"].path,
            landing_base=landing_base,
        )
        results.append((spec["entity_name"], n))
    return results
