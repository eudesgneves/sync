-- Bronze: backup raw da entidade pedidos de venda.
CREATE TABLE IF NOT EXISTS sbling_bronze_pedidos_vendas (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    payload JSON NOT NULL,
    ingested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR(64) NULL,
    source_file VARCHAR(512) NULL,
    endpoint VARCHAR(255) NULL,
    INDEX idx_ingested (ingested_at),
    INDEX idx_batch (batch_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
