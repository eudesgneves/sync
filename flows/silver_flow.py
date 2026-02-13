"""
Flow Silver: bronze → sbling_silver_* (deduplicado).
Deploy: prefect deploy flows/silver_flow.py:silver_flow --name bling-silver
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prefect import flow
from typing import Optional


@flow(name="bling-silver", log_prints=True)
def silver_flow(entity: Optional[str] = None) -> None:
    """Silver: bronze → sbling_silver_* (deduplicado)."""
    from src.stages.silver import run_silver
    results = run_silver(entity_name=entity)
    for ent, n in results:
        print(f"  {ent}: {n} linha(s)")
    print("Silver concluído.")


if __name__ == "__main__":
    silver_flow()
