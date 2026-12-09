---
name: native-live-ship
description: Review, commit and push the current changes of the Native Life API, then, if the push includes new migrations or seed changes, run them on the live database named by NEW_LIVE_DATABASE_URL in .env. Use only when the user types /native-live-ship or asks to ship, push and migrate live.
disable-model-invocation: true
---

# Native Life — ship to live

Ship the working tree: check, commit, push, then migrate and seed the live database.
Never print, echo, log or commit a database URL or any value from `.env`. Pass URLs through
environment variables only and show host and database name when reporting.

## Environment

- Repo: this project root. Branch: the current feature branch, never `main` directly.
- Python tools: use the project virtualenv if `.venv` exists, otherwise
  `/Users/ajithm/App/native-life-api/.venv/bin/python -m <tool>` from the project root.
- Live database: `NEW_LIVE_DATABASE_URL` in `.env`. Convert the scheme for SQLAlchemy:
  `postgresql://` becomes `postgresql+psycopg://`. Set it as `DATABASE_URL` for the migrate
  and seed commands only (`export` inside the one command), never write it to a file.
- Connections to Neon can drop or hang once. Use `PGCONNECT_TIMEOUT=30` and retry a failed
  read-only check once before reporting a problem.
- Scratch files go in the session scratchpad, not the repo.

## 1. Inspect

1. `git fetch`, `git status -sb`, `git diff --stat HEAD`, and `git log HEAD..origin/<branch>`.
   If the remote has commits this branch lacks, stop and tell the user.
2. Nothing to commit and nothing unpushed: say so and stop.
3. Read the whole diff and every new file. Look for problems, not just a summary.

## 2. Check

Run all of these and fix real problems introduced by the change before committing:

- `ruff check .` and `mypy app` (the two old ruff errors in `scripts/seed_popular_places.py`
  and `tests/unit/plugins/test_packages_cancellation_policy.py` are known and not yours).
- `alembic heads` shows exactly one head. New migrations chain in a straight line.
- Project rules in CLAUDE.md: no comments or docstrings in code, messages in
  `app/core/messages.py`, action names in `ActivityAction`, tags from `ApiTag`, Postman and
  `docs/schema.dbml` updated when endpoints or schema changed.
- OpenAPI: every operation tag is declared in `OPENAPI_TAGS` and none are unused.
- Secrets: grep the diff of `postman/` and `tools/` for passwords, tokens, URLs with
  credentials. Only `{{variable}}` placeholders are allowed. Never stage `.env`.
- Tests: run the folders touched by the change (`tests/integration/<area>` one folder at a
  time, `PUSH_PROVIDER=disabled`), because running everything in one process clashes on the
  test schema. Compare against the same folders at `HEAD` in a temporary
  `git worktree` when failures appear, and report only failures that are new. Say plainly which
  failures are old and which areas have no working tests (for example `tests/integration/deals`).
- Read every migration `upgrade()`. Enum `ADD VALUE` must use `IF NOT EXISTS` inside
  `autocommit_block()`. If a migration drops, renames or rewrites data, or adds a NOT NULL
  column without a default, stop and ask the user before shipping.

## 3. Commit and push

- Stage by folder (`app docs migrations postman scripts tools` and any other source folder
  the diff touches), then check `git status` so `.env`, dumps and scratch files are not staged.
- Message: `feat:` / `fix:` / `chore:` style subject, a short body explaining why, ending with
  the attribution line the session instructions require.
- Commit, then `git push origin <current-branch>`. Never force push.

## 4. Decide whether live needs work

Run live steps only if the pushed commit(s) changed `migrations/versions/` or `scripts/seed.py`
(or anything it imports that changes seeded values, such as default settings or role
permissions). Otherwise report "no migration or seed changes" and stop.

## 5. Live database

1. Read-only check first (`SET TRANSACTION READ ONLY`): the current `alembic_version`, and
   `show timezone`. The revision must be the head of the previous release, that is, one of the
   migration ancestors of the new head. If it is not, or the database is unreachable after a
   retry, stop and report.
2. If the new migrations change data semantics, query the affected rows read-only first and
   report counts (for example open requests that a new rule would treat differently).
3. `alembic upgrade head`, then `alembic current`.
4. If `scripts/seed.py` changed, or migrations added permissions, settings or roles: run
   `python -m scripts.seed`. It only inserts what is missing and never overwrites existing
   settings. Report what it printed, including "nothing" when it printed nothing.
5. Verify read-only: revision equals the repo head, user count is unchanged, and
   `compare_metadata` against `app.models.Base.metadata` shows no new differences other than
   the known plugin (`plg_`) tables, PostGIS `spatial_ref_sys` and raw-SQL spatial indexes.

## 6. Report

Short and plain:

- Commit hash and branch pushed.
- Live: revision before and after, what the seed added, schema check result.
- Check results, with old failures called old and untested areas named.
- Anything that must happen before the new code is deployed (empty prerequisite settings,
  scheduled scripts, API contract changes the mobile developer must know).
- Open questions that appeared in `docs/v1/open-questions.md` or that the diff raises.
