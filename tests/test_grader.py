"""Grader behavior that the reference solutions do not cover by themselves."""

from __future__ import annotations

import json
import time
from pathlib import Path

from cli_sql_lab.catalog import Exercise, load_catalog, load_exercise_dir
from cli_sql_lab.grader import grade_exercise, normalize_lines, parse_single_select, run_bash
from tests.conftest import ROOT


def test_wrong_answer_fails_every_exercise() -> None:
    for exercise in load_catalog(ROOT):
        answer = "echo wrong" if exercise.kind == "linux" else "SELECT 1 AS nope"
        result = grade_exercise(exercise, answer, "en")
        assert not result.ok
        assert result.status in {"mismatch", "exit_status", "sql_rejected", "sql_error"}


def test_hidden_names_and_reversed_listing_fail() -> None:
    exercise = _exercise("linux/01-list-names")
    hidden = grade_exercise(exercise, "ls -1A", "en")
    assert hidden.status == "mismatch"
    assert hidden.actual_lines is not None
    assert ".secret" in hidden.actual_lines
    reversed_listing = grade_exercise(exercise, "ls -1r", "en")
    assert reversed_listing.status == "mismatch"


def test_equivalent_listing_and_stderr_are_accepted() -> None:
    exercise = _exercise("linux/01-list-names")
    printf = "printf '%s\\n' archive data.csv notes.txt todo.txt"
    assert grade_exercise(exercise, printf, "en").ok
    noisy = "echo noise >&2\nls -1\n"
    assert grade_exercise(exercise, noisy, "en").ok


def test_crlf_and_bom_answers_match() -> None:
    exercise = _exercise("linux/01-list-names")
    assert grade_exercise(exercise, "ls -1\r\n", "en").ok
    assert grade_exercise(exercise, "\ufeffls -1\n", "en").ok


def test_nonzero_exit_fails_even_if_text_looks_close() -> None:
    exercise = _exercise("linux/01-list-names")
    result = grade_exercise(exercise, "ls missing-file", "en")
    assert result.status == "exit_status"
    assert result.ok is False


def test_integer_accepts_wc_padding_and_rejects_extra_text() -> None:
    exercise = _exercise("linux/04-count-data")
    padded = grade_exercise(exercise, "grep -i data essay.txt | wc -l", "en")
    assert padded.ok
    assert padded.actual_lines == ["4"]
    prose = grade_exercise(exercise, "echo count is 4", "en")
    assert prose.status == "mismatch"
    assert prose.ok is False


def test_timeout_and_output_cap() -> None:
    exercise = _exercise("linux/02-slice-lines")
    started = time.monotonic()
    timed = grade_exercise(exercise, "sleep 5", "en")
    elapsed = time.monotonic() - started
    assert timed.status == "timeout"
    assert elapsed < 4
    huge = grade_exercise(exercise, "dd if=/dev/zero bs=1000 count=200", "en")
    assert huge.status == "too_large"


def test_run_bash_timeout_is_short(tmp_path: Path) -> None:
    script = tmp_path / "sleep.sh"
    script.write_text("sleep 5\n", encoding="utf-8")
    started = time.monotonic()
    result = run_bash(script, tmp_path, timeout=0.4, env=_env(tmp_path))
    assert result.timed_out
    assert time.monotonic() - started < 2


def test_sql_policy_and_equivalent_queries() -> None:
    exercise = _exercise("sql/01-recent-books")
    dropped = (
        "SELECT title, year FROM books WHERE year >= 2020 ORDER BY year, title; DROP TABLE books;"
    )
    assert grade_exercise(exercise, dropped, "en").status == "sql_rejected"
    commented = (
        "SELECT title, year FROM books WHERE year >= 2020\n"
        "ORDER BY year ASC, title ASC; -- drop table books\n"
    )
    assert grade_exercise(exercise, commented, "en").ok
    literal = (
        "SELECT title, year FROM books\n"
        "WHERE year >= 2020 AND title != 'DROP TABLE books'\n"
        "ORDER BY year ASC, title ASC\n"
    )
    assert grade_exercise(exercise, literal, "en").ok
    upper = "SELECT TITLE, YEAR FROM books WHERE year >= 2020\nORDER BY year ASC, title ASC\n"
    cased = grade_exercise(exercise, upper, "en")
    assert cased.ok
    assert cased.actual_columns is not None
    assert [name.casefold() for name in cased.actual_columns] == ["title", "year"]
    with_query = """
    WITH recent AS (
      SELECT title, year FROM books WHERE year >= 2020
    )
    SELECT title, year FROM recent ORDER BY year ASC, title ASC
    """
    assert grade_exercise(exercise, with_query, "en").ok
    replaced = (
        "SELECT replace(title, 'Copper', 'Copper') AS title, year\n"
        "FROM books WHERE year >= 2020\n"
        "ORDER BY year ASC, title ASC\n"
    )
    assert grade_exercise(exercise, replaced, "en").ok
    assert (
        grade_exercise(exercise, "REPLACE INTO books (id) VALUES (1)", "en").status
        == "sql_rejected"
    )
    assert grade_exercise(exercise, "-- just a comment\n", "en").status == "sql_rejected"
    wrong_order = (
        "SELECT title, year FROM books WHERE year >= 2020\nORDER BY year DESC, title ASC\n"
    )
    assert grade_exercise(exercise, wrong_order, "en").status == "mismatch"


def test_rejected_write_does_not_affect_the_next_grade() -> None:
    exercise = _exercise("sql/02-cheap-books")
    assert grade_exercise(exercise, "DROP TABLE books", "en").status == "sql_rejected"
    assert grade_exercise(exercise, exercise.solution, "en").ok


def test_parse_single_select_rejects_shapes() -> None:
    import pytest

    from cli_sql_lab.grader import SqlRejected

    with pytest.raises(SqlRejected) as multiple:
        parse_single_select("SELECT 1; SELECT 2")
    assert multiple.value.reason == "multiple"
    with pytest.raises(SqlRejected) as unclosed:
        parse_single_select("SELECT '")
    assert unclosed.value.reason == "unclosed"
    kept = parse_single_select("SELECT ';'\n")
    assert kept == "SELECT ';'"


def test_order_insensitive_lines(tmp_path: Path) -> None:
    exercise = _temp_linux(tmp_path, "09-any-order", order_sensitive=False)
    assert grade_exercise(exercise, "printf 'a\\nb\\n'", "en").ok
    ordered = _temp_linux(tmp_path, "10-keep-order", order_sensitive=True)
    assert grade_exercise(ordered, "printf 'a\\nb\\n'", "en").status == "mismatch"


def test_normalize_lines_strips_trailing_spaces_only() -> None:
    assert normalize_lines("a \r\nb\n") == ["a", "b"]
    assert normalize_lines("a\n\nb") == ["a", "", "b"]


def _exercise(exercise_id: str) -> Exercise:
    for exercise in load_catalog(ROOT):
        if exercise.id == exercise_id:
            return exercise
    raise AssertionError(exercise_id)


def _env(root: Path) -> dict[str, str]:
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(root),
        "TMPDIR": str(root),
        "LANG": "C",
        "LC_ALL": "C",
        "TZ": "UTC",
        "QUOTING_STYLE": "literal",
    }


def _temp_linux(tmp_path: Path, name: str, *, order_sensitive: bool) -> Exercise:
    directory = tmp_path / "exercises" / "linux" / name
    directory.mkdir(parents=True)
    meta = {
        "id": f"linux/{name}",
        "kind": "linux",
        "track": "practice",
        "minutes": 1,
        "title_zh": "顺序",
        "title_en": "Order",
        "timeout_sec": 2,
        "order_sensitive": order_sensitive,
        "compare": "lines",
    }
    (directory / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (directory / "prompt.zh.md").write_text("题\n", encoding="utf-8")
    (directory / "prompt.en.md").write_text("Question\n", encoding="utf-8")
    (directory / "setup.sh").write_text("printf 'b\\na\\n' > items.txt\n", encoding="utf-8")
    (directory / "solution.sh").write_text("cat items.txt\n", encoding="utf-8")
    return load_exercise_dir(directory, tmp_path / "exercises")
