# AGENTS.md

This file is the source of truth for agents working in this repository.
`CLAUDE.md` only points here and adds Claude-specific notes. Do not copy these rules into other files.

## Project

`cli-sql-lab` is a local exam-prep lab for the Linux command line and SQL.
Students read a short prompt, write a shell command or one SQL query, and run
`lab check` for pass or fail. Version 0.1.0. License: MIT.
Maintainer identity: gaiyinhuosite.

The beginner track is exactly 20 minutes (the sum of `minutes` on those
exercises). The full v0.1 catalog is 12 exercises and 33 minutes. Keep drills
short. Write original prompts. Do not copy textbook, paper, or blog exercises.

## Commands

From the repository root, with Python 3.11+ and bash:

```bash
python3 -m pip install -e ".[dev]"
ruff check .
ruff format --check .
python3 -m pytest
lab check --solutions --lang en
```

Runtime dependencies are the Python standard library only. Pytest and Ruff are
dev extras. SQL uses the `sqlite3` module. Docker is not required. `lab` is the
console script; `python3 -m cli_sql_lab` is the same entrypoint.

Run from the checkout that contains `pyproject.toml` and `exercises/`.
`CLI_SQL_LAB_ROOT` overrides discovery. The default UI language is Chinese.
`--lang en` or `LAB_LANG=en` switches to English.

## Layout

- `src/cli_sql_lab/` catalog loader, grader, CLI
- `exercises/linux/<id>/` and `exercises/sql/<id>/`
- `exercises/sql/schema.sql` fictional bookstore shared by SQL drills
- `answers/` student work, gitignored except `.gitkeep`
- `tests/` oracles and grader tests

## Exercise format

Directory name is the id suffix. `meta.json` `id` must be `linux/<dir>` or
`sql/<dir>`, matching `^[0-9]{2}-[a-z0-9-]+`.

Required `meta.json` keys: `id`, `kind` (`linux` or `sql`), `track`
(`beginner` or `practice`), `minutes` (integer 1–15), `title_zh`, `title_en`,
`timeout_sec` (integer 1–10), `order_sensitive` (boolean). Linux also needs
`compare`: `lines` or `integer`. SQL needs `schema`, a relative path that stays
inside `exercises/`.

Files: `prompt.zh.md`, `prompt.en.md`, `solution.sh` or `solution.sql`.
Linux also needs `setup.sh`, which builds the fixture in the current directory.
Prompts must not contain the solution text. `lab show` must not print it.
SQL `lab show` does print the schema and seed rows; students need that data.

## Grader

- Linux answers run with `bash --noprofile --norc` in a fresh temp directory.
  The script file itself lives outside that directory so `ls` does not see it.
- Environment: `PATH=/usr/bin:/bin`, `LC_ALL=C`, `LANG=C`, `TZ=UTC`,
  `QUOTING_STYLE=literal`. Stderr is ignored. Exit status must be 0.
- `lines`: drop a trailing newline, strip trailing spaces on each line.
  Sort only when `order_sensitive` is false.
- `integer`: the whole stdout is one integer (`wc` padding is fine).
- Wall-clock timeout uses `timeout_sec`. Stdout stops at 100000 bytes.
- This is not a sandbox. It runs answers as the local user.
- SQL loads the schema into a new in-memory database with foreign keys on.
- One statement, starting with `SELECT` or `WITH`. Comments and quoted text do
  not count as extra statements or forbidden words. `replace()` is allowed.
  `REPLACE INTO` and other write or admin statements are not.
- Column names compare case-insensitively. Column order matters.
- Row order matters when `order_sensitive` is true.
- A solution grading itself is not proof it is correct. Oracles in
  `tests/test_oracles.py` are hand-calculated and must cover every exercise.

## Changes

- Keep `CHANGELOG.md` in Keep a Changelog form.
- Package metadata stays SPDX `MIT`, the same as `LICENSE`.
- No secrets, `.env` files, or personal emails.
- Security contact is GitHub private vulnerability reporting (`SECURITY.md`).
- CI is `.github/workflows/ci.yml` on `pull_request` and `push` to `main`.
- Prefer the standard library. Do not add a runtime dependency without a reason
  recorded in the changelog.
