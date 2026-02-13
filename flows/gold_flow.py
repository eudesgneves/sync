"""
Flow Gold: silver → sbling_gold_* (agregados).
Deploy: prefect deploy flows/gold_flow.py:gold_flow --name bling-gold
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prefect import flow


@flow(name="bling-gold", log_prints=True)
def gold_flow() -> None:
    """Gold: silver → sbling_gold_* (agregados)."""
    from src.stages.gold import run_gold
    results = run_gold()
    for tbl, n in results:
        print(f"  {tbl}: {n} linha(s)")
    print("Gold concluído.")


if __name__ == "__main__":
    gold_flow()
