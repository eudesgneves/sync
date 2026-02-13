-- Silver: contatos tratados e deduplicados (chave id_bling).
CREATE TABLE IF NOT EXISTS sbling_silver_contatos (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_bling BIGINT NOT NULL,
    nome VARCHAR(512) NULL,
    cpf_cnpj VARCHAR(32) NULL,
    email VARCHAR(256) NULL,
    tipo_pessoa VARCHAR(16) NULL,
    situacao VARCHAR(32) NULL,
    atualizado_em DATETIME NULL,
    raw_json JSON NULL,
    UNIQUE KEY uk_id_bling (id_bling),
    INDEX idx_cpf_cnpj (cpf_cnpj)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
