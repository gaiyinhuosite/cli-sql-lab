"""Hand-calculated output for every bundled exercise.

These oracles are independent of "the solution matches itself". If a reference
answer is wrong, the numbers below still fail the test.
"""

from __future__ import annotations

from cli_sql_lab.catalog import Exercise, load_catalog
from cli_sql_lab.grader import grade_exercise
from tests.conftest import ROOT

LINUX_LINES = {
    "linux/01-list-names": ["archive", "data.csv", "notes.txt", "todo.txt"],
    "linux/02-slice-lines": ["L05", "L06", "L07", "L08"],
    "linux/03-grep-error": [
        "2026-04-01T00:00:02 ERROR disk full",
        "2026-04-01T00:00:05 ERROR port 8080 busy",
    ],
    "linux/04-count-data": ["4"],
    "linux/05-cut-column": ["91", "78", "85"],
    "linux/06-unique-names": ["Ada", "Lin", "Wei", "ada"],
}

SQL_ORACLES: dict[str, tuple[list[str], list[tuple[object, ...]]]] = {
    "sql/01-recent-books": (
        ["title", "year"],
        [
            ("Copper Maps", 2020),
            ("Night Market", 2021),
            ("River Index", 2022),
            ("Salt Grammar", 2023),
        ],
    ),
    "sql/02-cheap-books": (
        ["title", "price_cents"],
        [
            ("Copper Maps", 1900),
            ("Blue Ledger", 2400),
            ("Quiet Arrays", 2500),
            ("Paper Boats", 2800),
        ],
    ),
    "sql/03-book-authors": (
        ["title", "author"],
        [
            ("Blue Ledger", "Omar Farid"),
            ("Copper Maps", "Mara Ellison"),
            ("Glass Orchard", "Mara Ellison"),
            ("Night Market", "Lin Xiahe"),
            ("Paper Boats", "Lin Xiahe"),
            ("Quiet Arrays", "Zhou Qiming"),
            ("River Index", "Zhou Qiming"),
            ("Salt Grammar", "Omar Farid"),
        ],
    ),
    "sql/04-sales-totals": (
        ["title", "total_qty"],
        [
            ("Night Market", 6),
            ("Copper Maps", 5),
            ("River Index", 5),
            ("Salt Grammar", 4),
            ("Paper Boats", 3),
            ("Quiet Arrays", 3),
            ("Blue Ledger", 1),
            ("Glass Orchard", 1),
        ],
    ),
    "sql/05-popular-books": (
        ["title", "total_qty"],
        [
            ("Night Market", 6),
            ("Copper Maps", 5),
            ("River Index", 5),
        ],
    ),
    "sql/06-above-average": (
        ["title", "price_cents"],
        [
            ("Glass Orchard", 5100),
            ("Night Market", 4200),
            ("River Index", 3600),
            ("Salt Grammar", 3300),
        ],
    ),
}


def test_linux_reference_matches_hand_calculation() -> None:
    catalog = _by_id()
    assert set(LINUX_LINES) == {item.id for item in catalog.values() if item.kind == "linux"}
    for exercise_id, expected in LINUX_LINES.items():
        result = grade_exercise(catalog[exercise_id], catalog[exercise_id].solution, "en")
        assert result.ok, result.detail
        assert result.status == "pass"
        assert result.actual_lines == expected


def test_sql_reference_matches_hand_calculation() -> None:
    catalog = _by_id()
    assert set(SQL_ORACLES) == {item.id for item in catalog.values() if item.kind == "sql"}
    for exercise_id, (columns, rows) in SQL_ORACLES.items():
        result = grade_exercise(catalog[exercise_id], catalog[exercise_id].solution, "en")
        assert result.ok, result.detail
        assert result.actual_columns is not None
        assert [name.casefold() for name in result.actual_columns] == columns
        assert result.actual_rows == rows


def test_reference_grade_is_deterministic() -> None:
    exercise = _by_id()["sql/04-sales-totals"]
    first = grade_exercise(exercise, exercise.solution, "en")
    second = grade_exercise(exercise, exercise.solution, "en")
    assert first.actual_rows == second.actual_rows
    assert first.ok and second.ok


def _by_id() -> dict[str, Exercise]:
    return {item.id: item for item in load_catalog(ROOT)}
