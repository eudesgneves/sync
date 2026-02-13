"""
Flow pipeline completo: Landing → Bronze → Silver → Gold (chama os outros flows como subflows).
Deploy: prefect deploy flows/pipeline_flow.py:bling_sync_flow --name bling-sync-pipeline
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prefect import flow
from typing import Optional

# Import dos outros flows (serão subflows)
from flows.landing_flow import landing_flow
from flows.bronze_flow import bronze_flow
from flows.silver_flow import silver_flow
from flows.gold_flow import gold_flow


@flow(name="bling-sync-pipeline", log_prints=True)
def bling_sync_flow(
    entity: Optional[str] = None,
    force_full: bool = False,
) -> None:
    """Executa os estágios em sequência: Landing → Bronze → Silver → Gold."""
    print("Landing...")
    landing_flow(entity=entity, force_full=force_full)
    print("Bronze...")
    bronze_flow(entity=entity)
    print("Silver...")
    silver_flow(entity=entity)
    print("Gold...")
    gold_flow()
    print("Pipeline concluído.")


if __name__ == "__main__":
    bling_sync_flow()
