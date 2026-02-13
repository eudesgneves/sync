-- Gold: produtos ativos (visão consolidada para o ERP).
CREATE TABLE IF NOT EXISTS sbling_gold_produtos_ativos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_bling BIGINT NOT NULL,
    nome VARCHAR(512) NULL,
    codigo VARCHAR(128) NULL,
    sku VARCHAR(128) NULL,
    preco DECIMAL(18,4) NULL,
    custo DECIMAL(18,4) NULL,
    atualizado_em DATETIME NULL,
    INDEX idx_sku (sku)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
