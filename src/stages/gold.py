"""Silver → Gold: agregações para consumo pelo ERP (sbling_gold_*)."""

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from src.connectors.mysql import connection_ctx

try:
    from config.logging_config import get_logger
    _log = get_logger("bling_sync.pipeline.gold")
except ImportError:
    _log = None


def run_gold() -> list[tuple[str, int]]:
    """
    Preenche tabelas Gold a partir da Silver:
    - sbling_gold_vendas_resumo: totais por mês (pedidos)
    - sbling_gold_produtos_ativos: produtos ativos para o ERP
    Retorna lista de (nome_tabela, linhas_afetadas).
    """
    results: list[tuple[str, int]] = []

    with connection_ctx() as conn:
        with conn.cursor() as cur:
            # Vendas resumo: agregação por mês a partir de pedidos
            if _log:
                _log.info("Gold: preenchendo tabela sbling_gold_vendas_resumo")
            cur.execute("""
                INSERT INTO sbling_gold_vendas_resumo (data_ref, tipo_ref, total_pedidos, valor_total)
                SELECT
                    DATE_FORMAT(data_pedido, '%Y-%m-01') AS data_ref,
                    'mes' AS tipo_ref,
                    COUNT(*) AS total_pedidos,
                    COALESCE(SUM(valor_total), 0) AS valor_total
                FROM sbling_silver_pedidos_vendas
                WHERE data_pedido IS NOT NULL
                GROUP BY DATE_FORMAT(data_pedido, '%Y-%m-01')
                ON DUPLICATE KEY UPDATE
                    total_pedidos = VALUES(total_pedidos),
                    valor_total = VALUES(valor_total),
                    atualizado_em = CURRENT_TIMESTAMP
            """)
            n1 = cur.rowcount
            if _log:
                _log.info("Gold concluído: sbling_gold_vendas_resumo, linhas=%s", n1)
            results.append(("sbling_gold_vendas_resumo", n1))

            # Produtos ativos: extração do payload (sbling_silver_produto = uma entidade)
            if _log:
                _log.info("Gold: preenchendo tabela sbling_gold_produtos_ativos (truncate + insert)")
            cur.execute("TRUNCATE TABLE sbling_gold_produtos_ativos")
            cur.execute("""
                INSERT INTO sbling_gold_produtos_ativos (id_bling, nome, codigo, sku, preco, custo, atualizado_em)
                SELECT
                    id_bling,
                    JSON_UNQUOTE(JSON_EXTRACT(payload, '$.nome')),
                    JSON_UNQUOTE(JSON_EXTRACT(payload, '$.codigo')),
                    NULL,
                    JSON_EXTRACT(payload, '$.preco'),
                    JSON_EXTRACT(payload, '$.fornecedor.precoCusto'),
                    atualizado_em
                FROM sbling_silver_produto
                WHERE COALESCE(JSON_UNQUOTE(JSON_EXTRACT(payload, '$.situacao')), '') IN ('', 'A', 'Ativo', 'ativo', 'ATIVO')
            """)
            n2 = cur.rowcount
            if _log:
                _log.info("Gold concluído: sbling_gold_produtos_ativos, linhas=%s", n2)
            results.append(("sbling_gold_produtos_ativos", n2))
    return results
