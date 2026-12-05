"""Catalog shape: the beginner path is a 20-minute set."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cli_sql_lab.catalog import CatalogError, find_repo_root, load_catalog, load_exercise_dir
from tests.conftest import ROOT


def test_catalog_tracks_and_minutes() -> None:
    catalog = load_catalog(ROOT)
    assert len(catalog) == 12
    beginner = [item for item in catalog if item.track == "beginner"]
    practice = [item for item in catalog if item.track == "practice"]
    assert len(beginner) == 8
    assert len(practice) == 4
    assert sum(item.minutes for item in beginner) == 20
    assert sum(item.minutes for item in practice) == 13
    assert sum(item.minutes for item in catalog) == 33
    assert [item.id for item in catalog if item.kind == "linux"] == [
        "linux/01-list-names",
        "linux/02-slice-lines",
        "linux/03-grep-error",
        "linux/04-count-data",
        "linux/05-cut-column",
        "linux/06-unique-names",
    ]
    assert sum(1 for item in catalog if item.kind == "sql") == 6


def test_prompts_are_bilingual_and_hide_solutions() -> None:
    for exercise in load_catalog(ROOT):
        assert _has_cjk(exercise.prompt_zh)
        assert _has_cjk(exercise.title_zh)
        assert exercise.prompt_en.strip()
        solution = exercise.solution.strip()
        assert solution not in exercise.prompt_zh
        assert solution not in exercise.prompt_en
        if exercise.kind == "linux":
            assert exercise.setup is not None
            assert exercise.compare in {"lines", "integer"}
        else:
            assert exercise.schema_sql is not None
            assert "CREATE TABLE books" in exercise.schema_sql


def test_beginner_order_is_linux_then_sql() -> None:
    beginner = [item.id for item in load_catalog(ROOT) if item.track == "beginner"]
    assert beginner == [
        "linux/01-list-names",
        "linux/02-slice-lines",
        "linux/03-grep-error",
        "linux/04-count-data",
        "sql/01-recent-books",
        "sql/02-cheap-books",
        "sql/03-book-authors",
        "sql/04-sales-totals",
    ]


def test_find_repo_root_from_subdirectory(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT / "exercises" / "sql")
    assert find_repo_root() == ROOT


def test_find_repo_root_honors_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CLI_SQL_LAB_ROOT", str(tmp_path))
    with pytest.raises(CatalogError):
        find_repo_root()


def test_loader_rejects_unknown_key(tmp_path: Path) -> None:
    directory = _bare_linux(tmp_path, "09-bad-key")
    meta_path = directory / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["hint"] = "nope"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(CatalogError, match="unknown keys"):
        load_exercise_dir(directory, tmp_path / "exercises")


def test_loader_rejects_schema_escape(tmp_path: Path) -> None:
    exercises = tmp_path / "exercises"
    directory = exercises / "sql" / "09-escape"
    directory.mkdir(parents=True)
    (exercises / "sql" / "schema.sql").write_text(
        "CREATE TABLE t (id INTEGER);\n", encoding="utf-8"
    )
    meta = {
        "id": "sql/09-escape",
        "kind": "sql",
        "track": "practice",
        "minutes": 2,
        "title_zh": "越界",
        "title_en": "Escape",
        "timeout_sec": 2,
        "order_sensitive": True,
        "schema": "../../../schema.sql",
    }
    (directory / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (directory / "prompt.zh.md").write_text("题\n", encoding="utf-8")
    (directory / "prompt.en.md").write_text("Question\n", encoding="utf-8")
    (directory / "solution.sql").write_text("SELECT 1;\n", encoding="utf-8")
    with pytest.raises(CatalogError, match="escapes"):
        load_exercise_dir(directory, exercises)


def _bare_linux(tmp_path: Path, name: str) -> Path:
    directory = tmp_path / "exercises" / "linux" / name
    directory.mkdir(parents=True)
    meta = {
        "id": f"linux/{name}",
        "kind": "linux",
        "track": "practice",
        "minutes": 2,
        "title_zh": "临时题",
        "title_en": "Temp",
        "timeout_sec": 2,
        "order_sensitive": True,
        "compare": "lines",
    }
    (directory / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (directory / "prompt.zh.md").write_text("题\n", encoding="utf-8")
    (directory / "prompt.en.md").write_text("Question\n", encoding="utf-8")
    (directory / "setup.sh").write_text("printf 'a\\n' > items.txt\n", encoding="utf-8")
    (directory / "solution.sh").write_text("cat items.txt\n", encoding="utf-8")
    return directory


def _has_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)
