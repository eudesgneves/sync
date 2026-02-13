-- Ponteiro Bronze: último arquivo de landing já carregado por entidade.
-- Bronze processa apenas arquivos com path > last_landing_path (ordem: data, nome).
CREATE TABLE IF NOT EXISTS sbling_bronze_pointer (
    entity_name VARCHAR(128) NOT NULL PRIMARY KEY,
    last_landing_path VARCHAR(512) NOT NULL DEFAULT '' COMMENT 'Caminho relativo ao landing_base, ex: produtos/2026-02-13/abc_page_1.json',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
