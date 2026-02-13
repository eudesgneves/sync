"""Lista e configuração dos endpoints Bling a sincronizar."""

from dataclasses import dataclass
from typing import Any


@dataclass
class EndpointConfig:
    """Configuração de um endpoint da API Bling."""

    path: str  # ex: /Api/v3/produtos
    entity_name: str  # ex: produtos (para tabelas sbling_*_produtos)
    limit: int = 100
    extra_params: dict[str, Any] | None = None  # filtros opcionais (data, etc)
    # Filtro incremental por data de alteração (API Bling: intervalo máx. 1 ano)
    date_filter_initial_param: str = "dataAlteracaoInicial"
    date_filter_final_param: str = "dataAlteracaoFinal"


ENDPOINTS: list[EndpointConfig] = [
    EndpointConfig(path="/Api/v3/produtos", entity_name="produtos", limit=100),
    EndpointConfig(path="/Api/v3/pedidos/vendas", entity_name="pedidos_vendas", limit=100),
    EndpointConfig(path="/Api/v3/contatos", entity_name="contatos", limit=100),
]
