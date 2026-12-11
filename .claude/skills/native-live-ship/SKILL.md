---
name: native-live-ship
description: Commit and push the current changes of the Native Life API, then, if the push includes new migrations or seed changes, run them on the live database named by NEW_LIVE_DATABASE_URL in .env. Use only when the user types /native-live-ship or asks to ship, push and migrate live.
disable-model-invocation: true
---

# Native Life — ship to live

Ship the working tree: commit, push, then migrate and seed the live database.
Do not run tests, ruff, mypy or other checks: another agent tests the code separately.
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
  command once before reporting a problem.
- Scratch files go in the session scratchpad, not the repo.

## 1. Inspect

1. `git fetch`, `git status -sb`, `git diff --stat HEAD`, and `git log HEAD..origin/<branch>`.
   If the remote has commits this branch lacks, stop and tell the user.
2. Nothing to commit and nothing unpushed: say so and stop.
3. Note whether the change adds or changes files in `migrations/versions/` or `scripts/seed.py`.

## 2. Commit and push

- Stage by folder (`app docs migrations postman scripts tools` and any other source folder
  the diff touches), then check `git status` so `.env`, dumps and scratch files are not staged.
- Message: `feat:` / `fix:` / `chore:` style subject, a short body explaining why, ending with
  the attribution line the session instructions require.
- Commit, then `git push origin <current-branch>`. Never force push.

## 3. Live database

Only if the pushed commit(s) changed `migrations/versions/` or `scripts/seed.py`; otherwise
report "no migration or seed changes" and stop.

1. `alembic current` against live, so the revision before is known.
2. `alembic upgrade head`, then `alembic current`.
3. `python -m scripts.seed`. It only inserts what is missing and never overwrites existing
   settings. Report what it printed, including "nothing" when it printed nothing.

## 4. Report

Short and plain:

- Commit hash and branch pushed.
- Live: revision before and after, what the seed printed.
- Anything that must happen after the new code is deployed (one-off scripts, empty
  prerequisite settings, API contract changes the mobile developer must know).
