-- Ponteiro Bronze: último arquivo de landing já carregado por entidade.
CREATE TABLE IF NOT EXISTS sbling_bronze_pointer (
    entity_name VARCHAR(128) NOT NULL PRIMARY KEY,
    last_landing_path VARCHAR(512) NOT NULL DEFAULT '' COMMENT 'Caminho relativo ao landing_base',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
