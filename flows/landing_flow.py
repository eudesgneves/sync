"""
Flow de ingestão (Landing): API Bling → arquivos JSON.
Produto e contato: uma task cada (listagem em memória + detalhe → 1 arquivo com nome da entidade).
Bronze lê só produto/ e contato/ (um arquivo por run). Pedidos: uma task.
Deploy: prefect deploy flows/landing_flow.py:landing_flow --name bling-landing
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from prefect import flow, task
from typing import Optional


@task(name="landing-produto", log_prints=True)
def landing_produto_task(delay_seconds: float = 0.5) -> int:
    """Listagem em memória + GET /produtos/{id} para cada ID → 1 arquivo produto/<date>/<ts>_produto.json."""
    from config.settings import get_settings
    from src.core.landing import run_landing_produto
    n, _, _ = run_landing_produto(get_settings().landing_path, delay_seconds=delay_seconds)
    print(f"  produto: {n} itens em 1 arquivo")
    return n


@task(name="landing-contato", log_prints=True)
def landing_contato_task(delay_seconds: float = 0.5) -> int:
    """Listagem em memória + GET /contatos/{id} para cada ID → 1 arquivo contato/<date>/<ts>_contato.json."""
    from config.settings import get_settings
    from src.core.landing import run_landing_contato
    n, _, _ = run_landing_contato(get_settings().landing_path, delay_seconds=delay_seconds)
    print(f"  contato: {n} itens em 1 arquivo")
    return n


@task(name="landing-pedidos-vendas", log_prints=True)
def landing_pedidos_vendas_task(force_full: bool = False) -> int:
    """Ingestão: API Bling → landing pedidos de venda."""
    from src.entities.pedidos_vendas import PEDIDOS_VENDAS_ENTITY
    from src.core.landing import run_landing_one
    n, _, _ = run_landing_one(PEDIDOS_VENDAS_ENTITY["endpoint_config"], force_full=force_full)
    print(f"  pedidos_vendas: {n} arquivo(s)")
    return n


@flow(name="bling-landing", log_prints=True)
def landing_flow(
    entity: Optional[str] = None,
    force_full: bool = False,
) -> None:
    """Landing: produto e contato = 1 task cada (1 arquivo com nome da entidade); pedidos_vendas = 1 task."""
    total = 0
    if entity is None or entity == "produto":
        total += landing_produto_task()
    if entity is None or entity == "pedidos_vendas":
        total += landing_pedidos_vendas_task(force_full=force_full)
    if entity is None or entity == "contato":
        total += landing_contato_task()
    print(f"Landing concluído: {total} itens/arquivos no total.")


if __name__ == "__main__":
    landing_flow()
