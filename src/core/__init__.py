"""
Core reutilizável do pipeline: landing, bronze e silver por entidade.
Cada entidade (produtos, pedidos_vendas, contatos) usa estes métodos;
a lógica de negócio (extractors, SQL) fica nos módulos em src/entities/.
"""

from src.core.landing import run_landing_one
from src.core.bronze import run_bronze_one
from src.core.silver import run_silver_one, rows_from_bronze_payload
from src.core.utils import safe_decimal, safe_date, safe_datetime

__all__ = [
    "run_landing_one",
    "run_bronze_one",
    "run_silver_one",
    "rows_from_bronze_payload",
    "safe_decimal",
    "safe_date",
    "safe_datetime",
]
