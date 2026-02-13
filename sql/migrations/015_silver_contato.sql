-- Contato (detalhe GET /Api/v3/contatos/{id}): payload completo.
-- Estrutura dos campos: https://developer.bling.com.br/referencia
CREATE TABLE IF NOT EXISTS sbling_silver_contato (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_bling BIGINT NOT NULL,
    payload JSON NOT NULL COMMENT 'Resposta completa GET /contatos/{id}',
    atualizado_em DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_id_bling (id_bling)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
