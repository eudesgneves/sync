-- Silver: produtos tratados e deduplicados (chave id_bling).
CREATE TABLE IF NOT EXISTS sbling_silver_produtos (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_bling BIGINT NOT NULL,
    nome VARCHAR(512) NULL,
    codigo VARCHAR(128) NULL,
    sku VARCHAR(128) NULL,
    tipo VARCHAR(32) NULL,
    situacao VARCHAR(32) NULL,
    preco DECIMAL(18,4) NULL,
    custo DECIMAL(18,4) NULL,
    atualizado_em DATETIME NULL,
    raw_json JSON NULL,
    UNIQUE KEY uk_id_bling (id_bling),
    INDEX idx_sku (sku),
    INDEX idx_situacao (situacao)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
