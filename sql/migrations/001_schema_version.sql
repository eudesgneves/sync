-- Controle de migrations: registra quais arquivos em sql/migrations/ já foram aplicados.
CREATE TABLE IF NOT EXISTS sbling_schema_version (
    version VARCHAR(255) NOT NULL COMMENT 'Nome do arquivo (ex: 001_nome.sql)',
    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
