-- 1. Tabela de Repositórios remodelada
CREATE TABLE repository_v2 (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    owner_id BIGINT NOT NULL,
    name VARCHAR(255) NOT NULL,
    lower_name VARCHAR(255) NOT NULL,
    description TEXT NULL,
    is_private TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT uq_repo_owner_name UNIQUE (owner_id, lower_name),
    CONSTRAINT chk_repo_is_private CHECK (is_private IN (0, 1)),
    CONSTRAINT fk_repo_owner FOREIGN KEY (owner_id)
        REFERENCES `user`(id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Tabela de Issues remodelada
CREATE TABLE issue_v2 (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    repo_id BIGINT UNSIGNED NOT NULL,
    issue_number INT UNSIGNED NOT NULL,
    poster_id BIGINT NULL,
    milestone_id BIGINT NULL,
    title VARCHAR(255) NOT NULL,
    content LONGTEXT NULL,
    priority TINYINT UNSIGNED NOT NULL DEFAULT 0,
    is_closed TINYINT(1) NOT NULL DEFAULT 0,
    is_pull TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    closed_at TIMESTAMP NULL DEFAULT NULL,

    CONSTRAINT uq_issue_repo_number UNIQUE (repo_id, issue_number),
    CONSTRAINT chk_issue_priority CHECK (priority BETWEEN 0 AND 5),
    CONSTRAINT chk_issue_flags CHECK (is_closed IN (0, 1) AND is_pull IN (0, 1)),
    CONSTRAINT chk_issue_closed_date CHECK (is_closed = 0 OR closed_at IS NOT NULL),
    CONSTRAINT fk_issue_repo FOREIGN KEY (repo_id)
        REFERENCES repository_v2(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_issue_poster FOREIGN KEY (poster_id)
        REFERENCES `user`(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_issue_milestone FOREIGN KEY (milestone_id)
        REFERENCES milestone(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Tabela Associativa de Estrelas (Star) remodelada
-- Correção: Padronização de 'uid' para 'user_id', FK real e UNIQUE composto
CREATE TABLE star_v2 (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    repo_id BIGINT UNSIGNED NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_star_user_repo UNIQUE (user_id, repo_id),
    CONSTRAINT fk_star_user FOREIGN KEY (user_id)
        REFERENCES `user`(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_star_repo FOREIGN KEY (repo_id)
        REFERENCES repository_v2(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Tabela Associativa de Responsáveis (Issue Assignees) remodelada
CREATE TABLE issue_assignees_v2 (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    issue_id BIGINT UNSIGNED NOT NULL,
    assignee_id BIGINT NOT NULL,
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_issue_assignee UNIQUE (issue_id, assignee_id),
    CONSTRAINT fk_ia_issue FOREIGN KEY (issue_id)
        REFERENCES issue_v2(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_ia_user FOREIGN KEY (assignee_id)
        REFERENCES `user`(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Tabela Associativa de Etiquetas nas Issues (Issue Label) remodelada
CREATE TABLE issue_label_v2 (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    issue_id BIGINT UNSIGNED NOT NULL,
    label_id BIGINT NOT NULL,

    CONSTRAINT uq_issue_label UNIQUE (issue_id, label_id),
    CONSTRAINT fk_il_issue FOREIGN KEY (issue_id)
        REFERENCES issue_v2(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_il_label FOREIGN KEY (label_id)
        REFERENCES label(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;