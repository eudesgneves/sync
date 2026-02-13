-- Ponteiro de sincronismo por endpoint/entidade (landing).
CREATE TABLE IF NOT EXISTS sbling_sync_pointer (
    id INT AUTO_INCREMENT PRIMARY KEY,
    endpoint VARCHAR(255) NOT NULL COMMENT 'Path do endpoint (ex: /Api/v3/produtos)',
    entity_name VARCHAR(128) NOT NULL COMMENT 'Nome da entidade (ex: produtos)',
    last_page INT DEFAULT 1 COMMENT 'Última página processada',
    last_cursor JSON NULL COMMENT 'Cursor opcional',
    last_run_at DATETIME NULL,
    status VARCHAR(32) DEFAULT 'ok',
    message TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_entity (entity_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
