-- backend/schema.sql
CREATE TABLE IF NOT EXISTS contracts (
    id CHAR(36) PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    status ENUM('INDEXING', 'READY', 'FAILED') NOT NULL DEFAULT 'INDEXING',
    analysis JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clauses (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    contract_id CHAR(36) NOT NULL,
    heading VARCHAR(255) NULL,
    text TEXT NOT NULL,
    page_number INT NOT NULL,
    embedding JSON NOT NULL,
    char_start INT NOT NULL DEFAULT 0,
    INDEX idx_clauses_contract_id (contract_id),
    CONSTRAINT fk_clauses_contract FOREIGN KEY (contract_id)
        REFERENCES contracts(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    contract_id CHAR(36) NOT NULL,
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_chat_contract_id (contract_id),
    CONSTRAINT fk_chat_contract FOREIGN KEY (contract_id)
        REFERENCES contracts(id) ON DELETE CASCADE
);

