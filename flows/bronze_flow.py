"""
Flow Bronze: arquivos landing → sbling_bronze_*.
Deploy: prefect deploy flows/bronze_flow.py:bronze_flow --name bling-bronze
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prefect import flow
from typing import Optional


@flow(name="bling-bronze", log_prints=True)
def bronze_flow(entity: Optional[str] = None) -> None:
    """Bronze: arquivos landing → sbling_bronze_*."""
    from src.stages.bronze import run_bronze
    results = run_bronze(entity_name=entity)
    for ent, n in results:
        print(f"  {ent}: {n} linha(s)")
    print("Bronze concluído.")


if __name__ == "__main__":
    bronze_flow()
