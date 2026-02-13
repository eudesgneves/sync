-- Silver: pedidos de venda tratados e deduplicados (chave id_bling).
CREATE TABLE IF NOT EXISTS sbling_silver_pedidos_vendas (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_bling BIGINT NOT NULL,
    numero VARCHAR(64) NULL,
    data_pedido DATE NULL,
    situacao VARCHAR(64) NULL,
    valor_total DECIMAL(18,4) NULL,
    contato_id BIGINT NULL,
    atualizado_em DATETIME NULL,
    raw_json JSON NULL,
    UNIQUE KEY uk_id_bling (id_bling),
    INDEX idx_data (data_pedido),
    INDEX idx_situacao (situacao)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
