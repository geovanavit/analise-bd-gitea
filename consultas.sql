-- Consulta 1: INNER JOIN + GROUP BY + COUNT
-- Pergunta: Quantas issues abertas e fechadas cada repositório público possui?
SELECT
    r.id AS repo_id,
    r.owner_name AS proprietario,
    r.name AS repositorio,
    COUNT(i.id) AS total_issues,
    SUM(CASE WHEN i.is_closed = 0 THEN 1 ELSE 0 END) AS issues_abertas,
    SUM(CASE WHEN i.is_closed = 1 THEN 1 ELSE 0 END) AS issues_fechadas
FROM repository r
INNER JOIN issue i ON i.repo_id = r.id
WHERE r.is_private = 0
  AND i.is_pull = 0
GROUP BY r.id, r.owner_name, r.name
ORDER BY total_issues DESC
LIMIT 10;

-- Consulta 2: LEFT JOIN (Itens sem relação)
-- Pergunta: Quais issues abertas ainda não possuem responsável (assignee)?
SELECT
    r.name AS repositorio,
    i.index AS numero_issue,
    i.name AS titulo_issue,
    u.name AS autor,
    FROM_UNIXTIME(i.created_unix) AS data_criacao
FROM issue i
INNER JOIN repository r ON r.id = i.repo_id
INNER JOIN `user` u ON u.id = i.poster_id
LEFT JOIN issue_assignees ia ON ia.issue_id = i.id
WHERE i.is_pull = 0
  AND i.is_closed = 0
  AND ia.id IS NULL
ORDER BY i.created_unix ASC
LIMIT 10;

-- Consulta 3: Subconsulta
-- Pergunta: Quais repositórios têm mais estrelas que a média geral da plataforma?
SELECT
    u.id,
    u.name AS usuario,
    u.full_name AS nome_completo,
    r.name AS repositorio,
    r.num_stars AS estrelas
FROM `user` u
INNER JOIN repository r ON r.owner_id = u.id
WHERE r.num_stars > (
    SELECT AVG(num_stars)
    FROM repository
)
ORDER BY r.num_stars DESC
LIMIT 10;

-- Consulta 4: WHERE + ORDER BY + LIMIT
-- Pergunta: Quais os 10 PRs integrados com mais commits à frente da branch base?
SELECT
    r.name AS repositorio,
    i.index AS pr_numero,
    i.name AS titulo_pr,
    pr.head_branch AS branch_origem,
    pr.commits_ahead AS commits_a_frente,
    u.name AS integrado_por,
    FROM_UNIXTIME(pr.merged_unix) AS data_merge
FROM pull_request pr
INNER JOIN issue i ON i.id = pr.issue_id
INNER JOIN repository r ON r.id = pr.base_repo_id
INNER JOIN `user` u ON u.id = pr.merger_id
WHERE pr.has_merged = 1
ORDER BY pr.commits_ahead DESC
LIMIT 10;

-- Consulta 5: GROUP BY + Agregação (COUNT / AVG)
-- Pergunta: Qual o total e a média de comentários por issue para cada label?
SELECT
    l.name AS etiqueta,
    l.color AS cor,
    COUNT(DISTINCT il.issue_id) AS qtd_issues_com_etiqueta,
    COUNT(c.id) AS total_comentarios,
    ROUND(COUNT(c.id) / COUNT(DISTINCT il.issue_id), 2) AS media_comentarios_por_issue
FROM label l
INNER JOIN issue_label il ON il.label_id = l.id
LEFT JOIN comment c ON c.issue_id = il.issue_id
GROUP BY l.name, l.color
ORDER BY qtd_issues_com_etiqueta DESC;

-- ============================================================================
-- VISÕES (CREATE VIEW)
-- ============================================================================

CREATE OR REPLACE VIEW vw_resumo_repositorios AS
SELECT
    r.id AS repo_id,
    r.owner_name AS proprietario,
    r.name AS repositorio,
    CASE WHEN r.is_private = 1 THEN 'Privado' ELSE 'Público' END AS visibilidade,
    r.num_stars AS estrelas,
    r.num_watches AS observadores,
    COUNT(DISTINCT CASE WHEN i.is_pull = 0 AND i.is_closed = 0 THEN i.id END) AS issues_abertas,
    COUNT(DISTINCT CASE WHEN i.is_pull = 1 AND i.is_closed = 0 THEN i.id END) AS prs_abertos,
    COUNT(DISTINCT rel.id) AS total_releases
FROM repository r
LEFT JOIN issue i ON i.repo_id = r.id
LEFT JOIN `release` rel ON rel.repo_id = r.id
GROUP BY r.id, r.owner_name, r.name, r.is_private, r.num_stars, r.num_watches;

SELECT * FROM vw_resumo_repositorios ORDER BY estrelas DESC LIMIT 10;

CREATE OR REPLACE VIEW vw_atividade_usuarios AS
SELECT
    u.id AS user_id,
    u.name AS username,
    u.full_name AS nome_completo,
    COUNT(DISTINCT r.id) AS repositorios_proprios,
    COUNT(DISTINCT i.id) AS issues_criadas,
    COUNT(DISTINCT c.id) AS comentarios_feitos,
    COUNT(DISTINCT rev.id) AS revisoes_pr_feitas
FROM `user` u
LEFT JOIN repository r ON r.owner_id = u.id
LEFT JOIN issue i ON i.poster_id = u.id
LEFT JOIN comment c ON c.poster_id = u.id
LEFT JOIN review rev ON rev.reviewer_id = u.id
GROUP BY u.id, u.name, u.full_name;

SELECT * FROM vw_atividade_usuarios ORDER BY comentarios_feitos DESC LIMIT 10;

-- ============================================================================
-- DESAFIO EXTRA: EXPLAIN ANALYZE E ÍNDICE
-- ============================================================================

EXPLAIN ANALYZE
SELECT r.name, i.name, c.content
FROM repository r
INNER JOIN issue i ON i.repo_id = r.id
INNER JOIN comment c ON c.issue_id = i.id
WHERE i.is_closed = 0 AND i.priority = 3;

CREATE INDEX idx_issue_status_priority_repo ON issue (is_closed, priority, repo_id);

EXPLAIN ANALYZE
SELECT r.name, i.name, c.content
FROM repository r
INNER JOIN issue i ON i.repo_id = r.id
INNER JOIN comment c ON c.issue_id = i.id
WHERE i.is_closed = 0 AND i.priority = 3;