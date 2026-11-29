# Análise e Modelagem do Banco de Dados — Gitea (MySQL 8.0)

Projeto prático de Banco de Dados sobre o esquema real da plataforma open source **[Gitea](https://gitea.io)**. O trabalho cobre:

- **Engenharia reversa** de 15 tabelas do núcleo do Gitea (criadas pelo ORM XORM);
- **Carga de dados fictícios** consistentes com Python (`Faker` + `PyMySQL`);
- **Consultas analíticas** e **visões** respondendo a perguntas de negócio;
- **Análise de desempenho** com `EXPLAIN ANALYZE` antes e depois de um índice composto;
- **Proposta de remodelagem (DDL)** com integridade referencial e restrições de domínio no SGBD.

---

## Sumário

- [Estrutura do repositório](#estrutura-do-repositório)
- [Escopo das tabelas](#escopo-das-tabelas-15)
- [Pré-requisitos](#pré-requisitos)
- [Como reproduzir](#como-reproduzir)
- [Conteúdo dos scripts SQL](#conteúdo-dos-scripts-sql)
- [Credenciais de acesso](#credenciais-de-acesso)
- [Solução de problemas](#solução-de-problemas)

---

## Estrutura do repositório

| Arquivo | Descrição |
|---|---|
| [docker-compose.yml](docker-compose.yml) | Sobe os containers do MySQL 8.0 (`gitea-mysql`) e do Gitea (`gitea-app`). |
| [seed_gitea.py](seed_gitea.py) | Popula as 15 tabelas do escopo com dados fictícios e sincroniza os contadores redundantes. |
| [consultas.sql](consultas.sql) | 5 consultas de negócio, 2 visões e o teste de desempenho com `EXPLAIN ANALYZE` + `CREATE INDEX`. |
| [melhorias.sql](melhorias.sql) | DDL da proposta de remodelagem (tabelas `*_v2`). |
| [readme.md](readme.md) | Este documento. |

## Escopo das tabelas (15)

| Domínio | Tabelas |
|---|---|
| Usuários e acesso | `user`, `access`, `collaboration` |
| Repositórios | `repository`, `star`, `watch`, `release` |
| Issues e organização | `issue`, `comment`, `label`, `issue_label`, `milestone`, `issue_assignees` |
| Pull requests | `pull_request`, `review` |

## Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) e Docker Compose
- Python 3.10+ (com `pip` e `venv`)
- Um cliente SQL: DataGrip, DBeaver ou MySQL Workbench

---

## Como reproduzir

### 1. Subir os containers

```bash
docker compose up -d
```

O Gitea só inicia depois que o MySQL passa no *healthcheck*. Acompanhe com `docker compose ps` ou `docker compose logs -f gitea`.

### 2. Instalar o Gitea (cria as tabelas)

1. Acesse **http://localhost:3000**.
2. Na tela de configuração inicial, confira os parâmetros do banco (já vêm preenchidos pelas variáveis de ambiente):

   | Campo | Valor |
   |---|---|
   | Tipo de banco de dados | MySQL |
   | Host | `mysql:3306` |
   | Usuário | `gitea` |
   | Senha | `giteapassword` |
   | Nome do banco | `gitea` |

3. Clique em **Instalar Gitea**. O ORM interno (XORM) cria todas as tabelas no MySQL.

> ⚠️ O script de carga **depende dessas tabelas**. Não execute o passo 3 antes de concluir a instalação.

### 3. Popular o banco com dados fictícios

Crie o ambiente virtual e instale as dependências:

```bash
python -m venv .venv
```

Ative o ambiente de acordo com o seu terminal:

| Terminal | Comando |
|---|---|
| Linux / macOS | `source .venv/bin/activate` |
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |
| Windows (Git Bash) | `source .venv/Scripts/activate` |

Instale as dependências e rode a carga:

```bash
pip install faker pymysql
python seed_gitea.py
```

O script executa 6 etapas e termina com `Carga concluída com sucesso!`:

1. Usuários (`user`) — **60**
2. Repositórios (`repository`) — **45** (~25% privados)
3. Milestones, labels, releases, stars, watches, colaborações e permissões (`access`)
4. Issues e pull requests — **550** (~35% são PRs)
5. Comentários, labels nas issues, responsáveis e revisões de PR
6. Sincronização dos contadores redundantes (`num_stars`, `num_issues`, `num_comments` etc.)

As sementes do `Faker` e do `random` são fixas (`42`), então a carga é **reprodutível**.

### 4. Executar os scripts SQL

Conecte o cliente SQL em `127.0.0.1:3306`, banco `gitea` (veja [credenciais](#credenciais-de-acesso)) e execute, nesta ordem:

1. **[consultas.sql](consultas.sql)** — consultas, visões e teste de índice.
2. **[melhorias.sql](melhorias.sql)** — criação das tabelas remodeladas.

Pela linha de comando, também é possível:

```bash
docker exec -i gitea-mysql mysql -ugitea -pgiteapassword gitea < consultas.sql
docker exec -i gitea-mysql mysql -ugitea -pgiteapassword gitea < melhorias.sql
```

---

## Conteúdo dos scripts SQL

### Consultas de negócio ([consultas.sql](consultas.sql))

| # | Técnica | Pergunta respondida |
|---|---|---|
| 1 | `INNER JOIN` + `GROUP BY` + `COUNT` | Quantas issues abertas e fechadas cada repositório público possui? |
| 2 | `LEFT JOIN` (itens sem relação) | Quais issues abertas ainda não têm responsável? |
| 3 | Subconsulta | Quais repositórios têm mais estrelas que a média da plataforma? |
| 4 | `WHERE` + `ORDER BY` + `LIMIT` | Quais os 10 PRs integrados com mais commits à frente da branch base? |
| 5 | `GROUP BY` + `COUNT` / `AVG` | Qual o total e a média de comentários por issue para cada label? |

### Visões

| Visão | Conteúdo |
|---|---|
| `vw_resumo_repositorios` | Por repositório: visibilidade, estrelas, observadores, issues abertas, PRs abertos e releases. |
| `vw_atividade_usuarios` | Por usuário: repositórios próprios, issues criadas, comentários e revisões de PR. |

### Desafio extra: desempenho

A mesma consulta (`repository` ⨝ `issue` ⨝ `comment`, filtrando `is_closed = 0 AND priority = 3`) é medida com `EXPLAIN ANALYZE` **antes e depois** do índice composto:

```sql
CREATE INDEX idx_issue_status_priority_repo ON issue (is_closed, priority, repo_id);
```

Compare os dois planos de execução (tipo de acesso, linhas estimadas e tempo real).

### Proposta de remodelagem ([melhorias.sql](melhorias.sql))

Cria tabelas `*_v2` **ao lado** das originais (as tabelas do Gitea não são alteradas) e elas começam vazias.

| Tabela | Principais melhorias |
|---|---|
| `repository_v2` | FK para `user` (`ON DELETE RESTRICT`), `UNIQUE (owner_id, lower_name)`, `TIMESTAMP` nativo. |
| `issue_v2` | FKs para repositório, autor e milestone; `UNIQUE (repo_id, issue_number)`; `CHECK` de prioridade (0–5), flags booleanas e coerência entre `is_closed` e `closed_at`. |
| `star_v2` | Padroniza `uid` → `user_id`, FKs reais e `UNIQUE (user_id, repo_id)`. |
| `issue_assignees_v2` | FKs com `ON DELETE CASCADE` e `UNIQUE (issue_id, assignee_id)`. |
| `issue_label_v2` | FKs com `ON DELETE CASCADE` e `UNIQUE (issue_id, label_id)`. |

Problemas do esquema original que a proposta corrige:

- ausência de chaves estrangeiras declaradas (integridade só no ORM);
- datas armazenadas como *Unix timestamp* (`BIGINT`) em vez de tipos temporais;
- falta de restrições `CHECK` / `UNIQUE` para garantir o domínio dos dados;
- nomenclatura inconsistente de colunas (`uid` × `user_id`).

---

## Credenciais de acesso

> Credenciais apenas para ambiente local de estudo. **Não use em produção.**

| Serviço | Endereço | Usuário | Senha |
|---|---|---|---|
| Gitea (web) | http://localhost:3000 | definido na instalação | definido na instalação |
| MySQL (app) | `127.0.0.1:3306`, banco `gitea` | `gitea` | `giteapassword` |
| MySQL (root) | `127.0.0.1:3306` | `root` | `rootpassword` |
| Gitea (SSH) | `localhost:2222` | — | — |

---

## Solução de problemas

| Problema | Causa provável / solução |
|---|---|
| `Table 'gitea.user' doesn't exist` ao rodar o seed | A instalação do Gitea (passo 2) não foi concluída. |
| Erros de chave duplicada ao rodar o seed de novo | O script não é idempotente. Recrie o ambiente do zero (abaixo). |
| `Duplicate key name 'idx_issue_status_priority_repo'` | O índice já existe. Remova com `DROP INDEX idx_issue_status_priority_repo ON issue;` antes de repetir o teste. |
| `Table 'repository_v2' already exists` | `melhorias.sql` já foi executado. Remova as tabelas `*_v2` (na ordem inversa das FKs) ou recrie o ambiente. |
| Porta 3306 ou 3000 ocupada | Pare o serviço local que usa a porta ou altere o mapeamento em `docker-compose.yml`. |

Para **recriar tudo do zero** (apaga os volumes com os dados):

```bash
docker compose down -v
docker compose up -d
```

Depois, repita a instalação do Gitea e a carga de dados.
