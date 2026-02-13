-- Ponteiro Silver: último id do Bronze processado por entidade.
-- Silver processa apenas linhas com id > last_bronze_id.
CREATE TABLE IF NOT EXISTS sbling_silver_pointer (
    entity_name VARCHAR(128) NOT NULL PRIMARY KEY,
    last_bronze_id BIGINT NOT NULL DEFAULT 0 COMMENT 'Último id da bronze processado para esta entidade',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
