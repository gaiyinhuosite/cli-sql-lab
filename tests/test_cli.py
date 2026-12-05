"""Command-line behavior, including the README's first exercise."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from cli_sql_lab.cli import main
from tests.conftest import ROOT


def test_readme_first_exercise_passes_in_chinese(capsys) -> None:
    code = main(["check", "linux/01-list-names", "--answer", "ls -1"])
    captured = capsys.readouterr()
    assert code == 0
    assert "通过 linux/01-list-names" in captured.out
    assert "合计: 通过 1，未通过 0" in captured.out
    assert captured.err == ""


def test_english_failure_shows_expected_lines(capsys) -> None:
    code = main(
        [
            "--lang",
            "en",
            "check",
            "linux/02-slice-lines",
            "--answer",
            "echo nope",
        ]
    )
    captured = capsys.readouterr()
    assert code == 1
    assert "FAIL linux/02-slice-lines" in captured.out
    assert "expected:" in captured.out
    assert "L05" in captured.out
    assert "summary: passed 0, failed 1" in captured.out


def test_show_does_not_print_the_solution(capsys) -> None:
    exercise_id = "sql/03-book-authors"
    solution = (ROOT / "exercises" / "sql" / "03-book-authors" / "solution.sql").read_text(
        encoding="utf-8"
    )
    assert main(["show", exercise_id]) == 0
    output = capsys.readouterr().out
    assert "书与作者" in output
    assert "CREATE TABLE books" in output
    assert solution.strip() not in output
    assert "JOIN authors" not in output


def test_path_prints_estimated_lengths(capsys) -> None:
    assert main(["path"]) == 0
    output = capsys.readouterr().out
    assert "20 分钟" in output
    assert "8 题" in output
    assert "33 分钟" in output
    assert "12 题" in output
    assert "linux/01-list-names" in output


def test_list_beginner_track(capsys) -> None:
    assert main(["list", "--track", "beginner"]) == 0
    output = capsys.readouterr().out
    assert "入门 beginner · 20 分钟 · 8 题" in output
    assert "linux/06-unique-names" not in output


def test_missing_answer_file(capsys) -> None:
    code = main(["check", "linux/06-unique-names"])
    captured = capsys.readouterr()
    assert code == 1
    assert "未找到答案文件" in captured.out
    assert "answers/linux/06-unique-names.sh" in captured.out


def test_answer_file_and_schema(capsys, tmp_path: Path) -> None:
    answer = tmp_path / "mine.sql"
    answer.write_text(
        "SELECT title, price_cents FROM books WHERE price_cents < 3000\n"
        "ORDER BY price_cents ASC, title ASC;\n",
        encoding="utf-8",
    )
    assert main(["check", "sql/02-cheap-books", "--answer-file", str(answer)]) == 0
    assert "通过 sql/02-cheap-books" in capsys.readouterr().out
    assert main(["schema", "--lang", "en"]) == 0


def test_solutions_track_and_version(capsys) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == "cli-sql-lab 0.1.0"
    assert main(["check", "--solutions", "--track", "beginner", "--lang", "en"]) == 0


def test_module_entrypoint_matches_readme() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "cli_sql_lab",
            "check",
            "linux/01-list-names",
            "--answer",
            "ls -1",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "通过 linux/01-list-names" in completed.stdout


def test_unknown_exercise_is_usage(capsys) -> None:
    assert main(["show", "linux/99-missing", "--lang", "en"]) == 2
    assert "No such exercise" in capsys.readouterr().err
