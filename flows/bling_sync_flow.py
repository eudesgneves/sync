"""
Atalho para o pipeline completo. O flow está em pipeline_flow.py.
Cada estágio tem seu próprio arquivo: landing_flow.py, bronze_flow.py, silver_flow.py, gold_flow.py.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from flows.pipeline_flow import bling_sync_flow

if __name__ == "__main__":
    bling_sync_flow()
