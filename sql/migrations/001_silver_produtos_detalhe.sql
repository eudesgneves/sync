-- Migration 001: tabela de detalhe do produto (GET /Api/v3/produtos/{id}).
-- Idempotente: CREATE TABLE IF NOT EXISTS.
CREATE TABLE IF NOT EXISTS sbling_silver_produtos_detalhe (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_bling BIGINT NOT NULL,
    payload JSON NOT NULL COMMENT 'Resposta completa GET /produtos/{id}',
    atualizado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_id_bling (id_bling)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
