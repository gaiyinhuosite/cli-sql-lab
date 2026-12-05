"""Shared paths for the lab test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _run_from_repo_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    monkeypatch.delenv("LAB_LANG", raising=False)
    monkeypatch.delenv("CLI_SQL_LAB_ROOT", raising=False)
