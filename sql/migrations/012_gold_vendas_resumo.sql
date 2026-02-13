-- Gold: resumo de vendas por período (a partir de pedidos).
CREATE TABLE IF NOT EXISTS sbling_gold_vendas_resumo (
    id INT AUTO_INCREMENT PRIMARY KEY,
    data_ref DATE NOT NULL COMMENT 'Data de referência (ex: mês)',
    tipo_ref VARCHAR(16) NOT NULL DEFAULT 'mes' COMMENT 'mes, ano, dia',
    total_pedidos INT NOT NULL DEFAULT 0,
    valor_total DECIMAL(18,4) NOT NULL DEFAULT 0,
    atualizado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_ref (data_ref, tipo_ref)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
