# Contributing

Thanks for improving the lab. The project is MIT licensed. By contributing, you agree that your contributions are under that license. Please read `CODE_OF_CONDUCT.md` before you participate.

`AGENTS.md` is the working policy for this repository (layout, grader rules, and the 20-minute beginner total). This file is the human process around it.

## Setup

Python 3.11 or newer, bash, and git. From a clone:

```bash
python3 -m pip install -e ".[dev]"
ruff check .
ruff format --check .
python3 -m pytest
lab check --solutions --lang en
```

Run those commands from the repository root. The same commands are what `.github/workflows/ci.yml` runs on pull requests and on pushes to `main`.

## Changes

- Keep exercises short, original, and exam-shaped. Do not paste questions from textbooks, paid papers, or other people's write-ups.
- Chinese prompt plus English prompt. The default UI stays Chinese.
- Add a hand-calculated oracle in `tests/test_oracles.py` when you add or change an exercise. A reference solution that only matches itself is not enough.
- If the beginner total stops being 20 minutes, or the full set stops being 33 minutes, update `README.md` in the same change.
- User-facing changes go in `CHANGELOG.md` under the Unreleased or version heading, in Keep a Changelog form.
- Do not commit files under `answers/` (except `.gitkeep`), secrets, or personal email addresses. Security reports use GitHub private vulnerability reporting, described in `SECURITY.md`.

## Pull requests

Use a focused branch. Fill in `.github/PULL_REQUEST_TEMPLATE.md`. The maintainer identity for this project is gaiyinhuosite.

Bug reports and feature ideas use the templates in `.github/ISSUE_TEMPLATE/`.
