import random
import time
import hashlib
import uuid
import pymysql
from faker import Faker

fake = Faker("pt_BR")
Faker.seed(42)
random.seed(42)

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "gitea",
    "password": "giteapassword",
    "database": "gitea",
    "charset": "utf8mb4",
    "autocommit": False,
}

NOW = int(time.time())
ONE_YEAR_AGO = NOW - 365 * 24 * 3600


def rand_ts(start=ONE_YEAR_AGO, end=NOW):
    return random.randint(start, end)


def main():
    conn = pymysql.connect(**DB_CONFIG)
    cur = conn.cursor()

    print("1. Inserindo utilizadores (user)...")
    users = []
    for i in range(60):
        uname = f"{fake.user_name()}_{i}"[:40]
        email = f"{uname}@exemplo.com"
        created = rand_ts()
        cur.execute(
            """
            INSERT INTO `user` (
                lower_name, name, full_name, email, keep_email_private,
                email_notifications_preference, passwd, passwd_hash_algo,
                must_change_password, login_type, login_source, login_name,
                type, location, website, rands, salt, language, description,
                created_unix, updated_unix, last_login_unix,
                last_repo_visibility, max_repo_creation, is_active, is_admin,
                is_restricted, allow_git_hook, allow_import_local,
                allow_create_organization, prohibit_login, avatar, avatar_email,
                use_custom_avatar, num_followers, num_following, num_stars,
                num_repos, num_teams, num_members, visibility,
                repo_admin_change_team_access, diff_view_style, theme,
                keep_activity_private
            ) VALUES (
                %s, %s, %s, %s, 0, 'enabled', %s, 'pbkdf2', 0, 0, 0, '',
                0, %s, %s, %s, %s, 'pt-BR', %s, %s, %s, %s, 0, -1, 1, 0,
                0, 0, 0, 1, 0, %s, %s, 0, 0, 0, 0, 0, 0, 0, 0, 0, '', 'gitea-auto', 0
            )
            """,
            (
                uname.lower(),
                uname,
                fake.name(),
                email,
                hashlib.sha256(b"senha123").hexdigest(),
                fake.city(),
                fake.url(),
                uuid.uuid4().hex[:16],
                uuid.uuid4().hex[:16],
                fake.sentence(nb_words=8),
                created,
                created,
                rand_ts(created, NOW),
                uuid.uuid4().hex,
                email,
            ),
        )
        users.append((cur.lastrowid, uname))

    user_ids = [u[0] for u in users]

    print("2. Inserindo repositórios (repository)...")
    repos = []
    for i in range(45):
        owner_id, owner_name = random.choice(users)
        rname = f"{fake.slug()}-{i}"
        created = rand_ts()
        is_private = 1 if random.random() < 0.25 else 0
        cur.execute(
            """
            INSERT INTO `repository` (
                owner_id, owner_name, lower_name, name, description, website,
                original_service_type, original_url, default_branch,
                default_wiki_branch, num_watches, num_stars, num_forks,
                num_issues, num_closed_issues, num_pulls, num_closed_pulls,
                num_milestones, num_closed_milestones, num_projects,
                num_closed_projects, num_action_runs, num_closed_action_runs,
                is_private, is_empty, is_archived, is_mirror, status,
                is_fork, fork_id, is_template, template_id, size, git_size,
                lfs_size, is_fsck_enabled, close_issues_via_commit_in_any_branch,
                topics, trust_model, avatar, created_unix, updated_unix,
                archived_unix, object_format_name
            ) VALUES (
                %s, %s, %s, %s, %s, %s, 0, '', 'main', 'main',
                0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                %s, 0, 0, 0, 0, 0, 0, 0, 0, %s, %s, 0, 1, 0,
                '[]', 0, '', %s, %s, 0, 'sha1'
            )
            """,
            (
                owner_id,
                owner_name,
                rname.lower(),
                rname,
                fake.sentence(nb_words=12),
                fake.url(),
                is_private,
                random.randint(1024, 500000),
                random.randint(1024, 500000),
                created,
                rand_ts(created, NOW),
            ),
        )
        repos.append((cur.lastrowid, owner_id))

    repo_ids = [r[0] for r in repos]

    print("3. Inserindo milestones, labels, releases, stars, watches e permissões...")
    milestones_by_repo = {rid: [] for rid in repo_ids}
    for rid in repo_ids:
        for m in range(random.randint(1, 3)):
            created = rand_ts()
            is_closed = 1 if random.random() < 0.4 else 0
            cur.execute(
                """
                INSERT INTO `milestone` (
                    repo_id, name, content, is_closed, num_issues,
                    num_closed_issues, completeness, created_unix, updated_unix,
                    deadline_unix, closed_date_unix
                ) VALUES (%s, %s, %s, %s, 0, 0, 0, %s, %s, %s, %s)
                """,
                (
                    rid,
                    f"v{m+1}.0 - {fake.word().capitalize()}",
                    fake.sentence(),
                    is_closed,
                    created,
                    created,
                    created + 30 * 86400,
                    NOW if is_closed else 0,
                ),
            )
            milestones_by_repo[rid].append(cur.lastrowid)

    base_labels = [
        ("bug", "#ee0701"),
        ("enhancement", "#84b6eb"),
        ("documentation", "#0075ca"),
        ("help wanted", "#008672"),
        ("priority: high", "#d93f0b"),
        ("wontfix", "#cccccc"),
    ]
    labels_by_repo = {rid: [] for rid in repo_ids}
    for rid in repo_ids:
        for lname, color in random.sample(base_labels, k=random.randint(3, 6)):
            created = rand_ts()
            cur.execute(
                """
                INSERT INTO `label` (
                    repo_id, org_id, name, exclusive, exclusive_order,
                    description, color, num_issues, num_closed_issues,
                    created_unix, updated_unix, archived_unix
                ) VALUES (%s, 0, %s, 0, 0, %s, %s, 0, 0, %s, %s, 0)
                """,
                (rid, lname, fake.sentence(nb_words=5), color, created, created),
            )
            labels_by_repo[rid].append(cur.lastrowid)

    for rid in repo_ids:
        for v in range(random.randint(1, 3)):
            created = rand_ts()
            tag = f"v1.{v}.{random.randint(0, 9)}"
            cur.execute(
                """
                INSERT INTO `release` (
                    repo_id, publisher_id, tag_name, original_author,
                    original_author_id, lower_tag_name, target, title,
                    sha1, num_commits, note, is_draft, is_prerelease,
                    is_tag, created_unix, published_unix
                ) VALUES (%s, %s, %s, '', 0, %s, 'main', %s, %s, %s, %s, 0, %s, 0, %s, %s)
                """,
                (
                    rid,
                    random.choice(user_ids),
                    tag,
                    tag.lower(),
                    f"Release {tag}",
                    uuid.uuid4().hex + uuid.uuid4().hex[:8],
                    random.randint(5, 120),
                    fake.paragraph(),
                    1 if random.random() < 0.2 else 0,
                    created,
                    created,
                ),
            )

    # Stars, Watches, Collaboration e Access (evitando duplicados)
    for rid, owner_id in repos:
        sample_users = random.sample(user_ids, k=random.randint(4, 15))
        for uid in sample_users:
            ts = rand_ts()
            cur.execute(
                "INSERT INTO `star` (uid, repo_id, created_unix) VALUES (%s, %s, %s)",
                (uid, rid, ts),
            )
            if random.random() < 0.7:
                cur.execute(
                    """
                    INSERT INTO `watch` (
                        user_id, repo_id, mode, include_pull_requests,
                        include_issues, include_releases, created_unix, updated_unix
                    ) VALUES (%s, %s, 1, 1, 1, 1, %s, %s)
                    """,
                    (uid, rid, ts, ts),
                )

        collabs = random.sample([u for u in user_ids if u != owner_id], k=random.randint(1, 4))
        for cid in collabs:
            mode = random.choice([1, 2, 3])  # 1=read, 2=write, 3=admin
            ts = rand_ts()
            cur.execute(
                """
                INSERT INTO `collaboration` (repo_id, user_id, mode, created_unix, updated_unix)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (rid, cid, mode, ts, ts),
            )
            cur.execute(
                "INSERT INTO `access` (user_id, repo_id, mode) VALUES (%s, %s, %s)",
                (cid, rid, mode),
            )

    print("4. Inserindo issues e pull_requests...")
    issues = []
    repo_index_counter = {rid: 0 for rid in repo_ids}
    for _ in range(550):
        rid = random.choice(repo_ids)
        repo_index_counter[rid] += 1
        idx = repo_index_counter[rid]
        poster_id = random.choice(user_ids)
        is_pull = 1 if random.random() < 0.35 else 0
        is_closed = 1 if random.random() < 0.55 else 0
        created = rand_ts()
        closed_ts = rand_ts(created, NOW) if is_closed else 0
        ms_id = random.choice(milestones_by_repo[rid]) if random.random() < 0.6 else 0

        cur.execute(
            """
            INSERT INTO `issue` (
                repo_id, `index`, poster_id, original_author, original_author_id,
                name, content, content_version, milestone_id, priority,
                is_closed, is_pull, num_comments, ref, deadline_unix,
                created_unix, updated_unix, closed_unix, is_locked, time_estimate
            ) VALUES (
                %s, %s, %s, '', 0, %s, %s, 1, %s, %s,
                %s, %s, 0, '', 0, %s, %s, %s, 0, %s
            )
            """,
            (
                rid,
                idx,
                poster_id,
                fake.sentence(nb_words=6)[:200],
                fake.paragraph(nb_sentences=3),
                ms_id,
                random.randint(0, 3),
                is_closed,
                is_pull,
                created,
                closed_ts or created,
                closed_ts,
                random.choice([0, 1800, 3600, 7200, 14400]),
            ),
        )
        issue_id = cur.lastrowid
        issues.append((issue_id, rid, is_pull, is_closed, created))

        if is_pull:
            has_merged = 1 if (is_closed and random.random() < 0.8) else 0
            cur.execute(
                """
                INSERT INTO `pull_request` (
                    type, status, conflicted_files, commits_ahead, commits_behind,
                    changed_protected_files, issue_id, `index`, head_repo_id,
                    base_repo_id, head_branch, base_branch, merge_base,
                    allow_maintainer_edit, has_merged, merged_commit_id,
                    merger_id, merged_unix, flow
                ) VALUES (
                    0, %s, '[]', %s, %s, '[]', %s, %s, %s, %s,
                    %s, 'main', %s, 1, %s, %s, %s, %s, 0
                )
                """,
                (
                    1 if has_merged else 0,
                    random.randint(1, 15),
                    random.randint(0, 5),
                    issue_id,
                    idx,
                    rid,
                    rid,
                    f"feat/{fake.slug()}",
                    uuid.uuid4().hex + uuid.uuid4().hex[:8],
                    has_merged,
                    (uuid.uuid4().hex + uuid.uuid4().hex[:8]) if has_merged else "",
                    random.choice(user_ids) if has_merged else 0,
                    closed_ts if has_merged else 0,
                ),
            )

    print("5. Inserindo comments, issue_label, issue_assignees e reviews...")
    for issue_id, rid, is_pull, is_closed, created in issues:
        # Labels
        repo_lbls = labels_by_repo[rid]
        if repo_lbls and random.random() < 0.75:
            for lid in random.sample(repo_lbls, k=random.randint(1, min(3, len(repo_lbls)))):
                cur.execute(
                    "INSERT INTO `issue_label` (issue_id, label_id) VALUES (%s, %s)",
                    (issue_id, lid),
                )

        # Assignees (deixa ~25% sem responsável para consultas de negócio!)
        if random.random() < 0.75:
            for aid in random.sample(user_ids, k=random.randint(1, 2)):
                cur.execute(
                    "INSERT INTO `issue_assignees` (assignee_id, issue_id) VALUES (%s, %s)",
                    (aid, issue_id),
                )

        # Reviews (apenas em PRs)
        review_id = 0
        if is_pull and random.random() < 0.8:
            for _ in range(random.randint(1, 3)):
                rev_ts = rand_ts(created, NOW)
                cur.execute(
                    """
                    INSERT INTO `review` (
                        type, reviewer_id, reviewer_team_id, original_author,
                        original_author_id, issue_id, content, official,
                        commit_id, stale, dismissed, created_unix, updated_unix
                    ) VALUES (%s, %s, 0, '', 0, %s, %s, 1, %s, 0, 0, %s, %s)
                    """,
                    (
                        random.choice([1, 2, 3]),  # 1=Approve, 2=Comment, 3=Request changes
                        random.choice(user_ids),
                        issue_id,
                        fake.sentence(nb_words=10),
                        uuid.uuid4().hex + uuid.uuid4().hex[:8],
                        rev_ts,
                        rev_ts,
                    ),
                )
                review_id = cur.lastrowid

        # Comments
        for _ in range(random.randint(0, 5)):
            c_ts = rand_ts(created, NOW)
            cur.execute(
                """
                INSERT INTO `comment` (
                    type, poster_id, original_author, original_author_id,
                    issue_id, label_id, old_project_id, project_id,
                    old_milestone_id, milestone_id, time_id, assignee_id,
                    assignee_team_id, removed_assignee, resolve_doer_id,
                    old_title, new_title, old_ref, new_ref, dependent_issue_id,
                    commit_id, line, tree_path, content, content_version,
                    patch, created_unix, updated_unix, invalidated, review_id,
                    commit_sha, ref_repo_id, ref_issue_id, ref_comment_id,
                    ref_action, ref_is_pull, comment_meta_data
                ) VALUES (
                    0, %s, '', 0, %s, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                    '', '', '', '', 0, 0, 0, '', %s, 1, '', %s, %s, 0, %s,
                    '', 0, 0, 0, 0, 0, ''
                )
                """,
                (
                    random.choice(user_ids),
                    issue_id,
                    fake.paragraph(nb_sentences=2),
                    c_ts,
                    c_ts,
                    review_id if (is_pull and random.random() < 0.3) else 0,
                ),
            )

    print("6. Sincronizando contadores redundantes...")
    cur.execute("""
        UPDATE repository r SET
            num_stars = (SELECT COUNT(*) FROM star s WHERE s.repo_id = r.id),
            num_watches = (SELECT COUNT(*) FROM watch w WHERE w.repo_id = r.id),
            num_issues = (SELECT COUNT(*) FROM issue i WHERE i.repo_id = r.id AND i.is_pull = 0),
            num_closed_issues = (SELECT COUNT(*) FROM issue i WHERE i.repo_id = r.id AND i.is_pull = 0 AND i.is_closed = 1),
            num_pulls = (SELECT COUNT(*) FROM issue i WHERE i.repo_id = r.id AND i.is_pull = 1),
            num_closed_pulls = (SELECT COUNT(*) FROM issue i WHERE i.repo_id = r.id AND i.is_pull = 1 AND i.is_closed = 1),
            num_milestones = (SELECT COUNT(*) FROM milestone m WHERE m.repo_id = r.id),
            num_closed_milestones = (SELECT COUNT(*) FROM milestone m WHERE m.repo_id = r.id AND m.is_closed = 1)
    """)
    cur.execute("""
        UPDATE `user` u SET
            num_repos = (SELECT COUNT(*) FROM repository r WHERE r.owner_id = u.id),
            num_stars = (SELECT COUNT(*) FROM star s WHERE s.uid = u.id)
    """)
    cur.execute("""
        UPDATE issue i SET
            num_comments = (SELECT COUNT(*) FROM comment c WHERE c.issue_id = i.id)
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("Carga concluída com sucesso!")


if __name__ == "__main__":
    main()