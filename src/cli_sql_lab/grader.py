"""Run a student answer and compare it with the reference solution."""

from __future__ import annotations

import os
import re
import select
import signal
import sqlite3
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from cli_sql_lab.catalog import Exercise

MAX_STDOUT_BYTES = 100_000
MAX_STDERR_BYTES = 20_000

# Whole words that must not appear outside literals. `replace()` stays allowed.
FORBIDDEN_SQL = frozenset(
    {
        "alter",
        "analyze",
        "attach",
        "begin",
        "commit",
        "create",
        "delete",
        "detach",
        "drop",
        "grant",
        "insert",
        "pragma",
        "reindex",
        "release",
        "revoke",
        "rollback",
        "savepoint",
        "update",
        "vacuum",
    }
)


class SqlRejected(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass
class ProcessResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool
    too_large: bool


@dataclass
class LinuxExecution:
    setup_ok: bool
    setup_note: str
    process: ProcessResult | None


@dataclass
class GradeResult:
    exercise_id: str
    ok: bool
    status: str
    summary: str
    detail: str = ""
    actual_lines: list[str] | None = None
    expected_lines: list[str] | None = None
    actual_rows: list[tuple[object, ...]] | None = None
    expected_rows: list[tuple[object, ...]] | None = None
    actual_columns: list[str] | None = None
    expected_columns: list[str] | None = None


def grade_exercise(exercise: Exercise, answer: str, lang: str = "zh") -> GradeResult:
    """Grade `answer` against the exercise reference. `lang` is `zh` or `en`."""
    cleaned = clean_answer(answer)
    if not cleaned.strip():
        return _result(exercise, False, "empty", lang, "答案是空的", "The answer is empty")
    if exercise.kind == "linux":
        return _grade_linux(exercise, cleaned, lang)
    if exercise.kind == "sql":
        return _grade_sql(exercise, cleaned, lang)
    return _result(
        exercise,
        False,
        "bad_exercise",
        lang,
        "未知的题目类型",
        "Unknown exercise kind",
    )


def clean_answer(text: str) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_single_select(sql: str) -> str:
    """Return the single SELECT/WITH statement, or raise SqlRejected."""
    statements = _split_sql(sql)
    if not statements:
        raise SqlRejected("empty")
    if len(statements) != 1:
        raise SqlRejected("multiple")
    statement = statements[0]
    masked = _mask_literals(statement)
    if re.search(r"\breplace\s+into\b", masked, flags=re.IGNORECASE):
        raise SqlRejected("forbidden")
    words = re.findall(r"[A-Za-z_]+", masked)
    if not words or words[0].lower() not in {"select", "with"}:
        raise SqlRejected("not_select")
    for word in words:
        if word.lower() in FORBIDDEN_SQL:
            raise SqlRejected("forbidden")
    return statement


def run_bash(script_path: Path, cwd: Path, timeout: float, env: dict[str, str]) -> ProcessResult:
    """Run a bash script off to the side of `cwd` so it is not part of the fixture."""
    proc = subprocess.Popen(
        ["bash", "--noprofile", "--norc", str(script_path)],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    assert proc.stdout is not None
    assert proc.stderr is not None
    stdout_buf = bytearray()
    stderr_buf = bytearray()
    timed_out = False
    too_large = False
    streams = {proc.stdout, proc.stderr}
    start = time_monotonic()
    try:
        while streams:
            elapsed = time_monotonic() - start
            if elapsed > timeout:
                timed_out = True
                break
            remaining = max(0.0, timeout - elapsed)
            ready, _, _ = select.select(list(streams), [], [], min(0.1, remaining))
            if not ready:
                if proc.poll() is not None:
                    ready, _, _ = select.select(list(streams), [], [], 0)
                    if not ready:
                        break
                else:
                    continue
            for stream in ready:
                try:
                    chunk = os.read(stream.fileno(), 8192)
                except OSError:
                    streams.discard(stream)
                    continue
                if not chunk:
                    streams.discard(stream)
                    continue
                if stream is proc.stderr:
                    if len(stderr_buf) < MAX_STDERR_BYTES:
                        room = MAX_STDERR_BYTES - len(stderr_buf)
                        stderr_buf.extend(chunk[:room])
                    continue
                room = MAX_STDOUT_BYTES - len(stdout_buf)
                if room <= 0:
                    too_large = True
                    break
                if len(chunk) > room:
                    stdout_buf.extend(chunk[:room])
                    too_large = True
                    break
                stdout_buf.extend(chunk)
            if too_large:
                break
    finally:
        if timed_out or too_large:
            _kill_group(proc)
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _kill_group(proc)
            proc.wait(timeout=2)

    code = proc.returncode if proc.returncode is not None else -1
    return ProcessResult(
        returncode=code,
        stdout=bytes(stdout_buf).decode("utf-8", "replace"),
        stderr=bytes(stderr_buf).decode("utf-8", "replace"),
        timed_out=timed_out,
        too_large=too_large,
    )


def normalize_lines(text: str) -> list[str]:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [line.rstrip() for line in lines]


def execute_linux(exercise: Exercise, answer: str) -> LinuxExecution:
    if exercise.setup is None:
        return LinuxExecution(False, "linux exercise has no setup.sh", None)
    with tempfile.TemporaryDirectory(prefix="cli-sql-lab-") as work_name:
        work = Path(work_name)
        fixture = work / "fixture"
        home = work / "home"
        tmp = work / "tmp"
        fixture.mkdir()
        home.mkdir()
        tmp.mkdir()
        setup_path = work / "setup.sh"
        answer_path = work / "answer.sh"
        _write_script(setup_path, exercise.setup)
        _write_script(answer_path, answer)
        env = _clean_env(home, tmp)
        setup = run_bash(setup_path, fixture, timeout=exercise.timeout_sec, env=env)
        if setup.timed_out or setup.too_large or setup.returncode != 0:
            note = setup.stderr.strip() or f"setup exit {setup.returncode}"
            return LinuxExecution(False, note, setup)
        process = run_bash(answer_path, fixture, timeout=exercise.timeout_sec, env=env)
        return LinuxExecution(True, "", process)


def time_monotonic() -> float:
    return time.monotonic()


def _grade_linux(exercise: Exercise, answer: str, lang: str) -> GradeResult:
    reference_text = clean_answer(exercise.solution)
    reference = execute_linux(exercise, reference_text)
    if not reference.setup_ok or reference.process is None:
        return _result(
            exercise,
            False,
            "setup_failed",
            lang,
            "题目环境初始化失败",
            "Could not build the exercise fixture",
            reference.setup_note,
        )
    ref_proc = reference.process
    if ref_proc.timed_out or ref_proc.too_large or ref_proc.returncode != 0:
        return _result(
            exercise,
            False,
            "reference_failed",
            lang,
            "参考答案无法执行，这是题库错误",
            "The reference solution failed; this is a catalog bug",
        )

    student = execute_linux(exercise, answer)
    if not student.setup_ok or student.process is None:
        return _result(
            exercise,
            False,
            "setup_failed",
            lang,
            "题目环境初始化失败",
            "Could not build the exercise fixture",
            student.setup_note,
        )
    proc = student.process
    if proc.timed_out:
        return _result(
            exercise,
            False,
            "timeout",
            lang,
            f"超过 {exercise.timeout_sec} 秒未结束",
            f"Timed out after {exercise.timeout_sec} seconds",
        )
    if proc.too_large:
        return _result(
            exercise,
            False,
            "too_large",
            lang,
            f"标准输出超过 {MAX_STDOUT_BYTES} 字节",
            f"Standard output exceeded {MAX_STDOUT_BYTES} bytes",
        )
    if proc.returncode != 0:
        return _result(
            exercise,
            False,
            "exit_status",
            lang,
            f"退出码为 {proc.returncode}，期望 0",
            f"Exit status was {proc.returncode}, expected 0",
        )

    if exercise.compare == "integer":
        return _compare_integer(exercise, proc.stdout, ref_proc.stdout, lang)
    return _compare_lines(
        exercise,
        normalize_lines(proc.stdout),
        normalize_lines(ref_proc.stdout),
        lang,
    )


def _compare_integer(
    exercise: Exercise, actual_text: str, expected_text: str, lang: str
) -> GradeResult:
    expected = _parse_integer(expected_text)
    if expected is None:
        return _result(
            exercise,
            False,
            "reference_failed",
            lang,
            "参考答案没有输出一个整数",
            "The reference solution did not print one integer",
        )
    actual = _parse_integer(actual_text)
    expected_lines = [str(expected)]
    if actual is None:
        preview = actual_text.strip().splitlines()
        shown = preview[0][:80] if preview else ""
        return _result(
            exercise,
            False,
            "mismatch",
            lang,
            "应只输出一个整数",
            "Print a single integer and nothing else",
            detail_en=f"actual: {shown}" if shown else "actual: (empty)",
            detail_zh=f"实际: {shown}" if shown else "实际: （空）",
            actual_lines=normalize_lines(actual_text),
            expected_lines=expected_lines,
        )
    actual_lines = [str(actual)]
    if actual != expected:
        return _result(
            exercise,
            False,
            "mismatch",
            lang,
            f"整数不一致。期望 {expected}，实际 {actual}",
            f"Integer mismatch. Expected {expected}, got {actual}",
            actual_lines=actual_lines,
            expected_lines=expected_lines,
        )
    return _result(
        exercise,
        True,
        "pass",
        lang,
        "通过",
        "pass",
        actual_lines=actual_lines,
        expected_lines=expected_lines,
    )


def _compare_lines(
    exercise: Exercise,
    actual: list[str],
    expected: list[str],
    lang: str,
) -> GradeResult:
    if exercise.order_sensitive:
        ok = actual == expected
    else:
        ok = sorted(actual) == sorted(expected)
    if ok:
        return _result(
            exercise,
            True,
            "pass",
            lang,
            "通过",
            "pass",
            actual_lines=actual,
            expected_lines=expected,
        )
    if lang == "zh":
        order_note = "" if exercise.order_sensitive else "（比较时忽略顺序）\n"
        detail = (
            "标准输出不一致\n"
            + order_note
            + _block("期望:", expected)
            + "\n"
            + _block("实际:", actual)
        )
        summary = "标准输出不一致"
    else:
        order_note = "" if exercise.order_sensitive else "(order ignored)\n"
        detail = (
            "Standard output does not match\n"
            + order_note
            + _block("expected:", expected)
            + "\n"
            + _block("actual:", actual)
        )
        summary = "Standard output does not match"
    return _result(
        exercise,
        False,
        "mismatch",
        lang,
        summary,
        summary,
        detail_override=detail,
        actual_lines=actual,
        expected_lines=expected,
    )


def _grade_sql(exercise: Exercise, answer: str, lang: str) -> GradeResult:
    if exercise.schema_sql is None:
        return _result(
            exercise,
            False,
            "setup_failed",
            lang,
            "缺少数据库脚本",
            "Missing schema SQL",
        )
    try:
        student_sql = parse_single_select(answer)
    except SqlRejected as exc:
        return _sql_rejected(exercise, exc.reason, lang)
    try:
        reference_sql = parse_single_select(clean_answer(exercise.solution))
    except SqlRejected:
        return _result(
            exercise,
            False,
            "reference_failed",
            lang,
            "参考答案不是一条 SELECT / WITH",
            "The reference solution is not a single SELECT or WITH",
        )

    try:
        expected_columns, expected_rows = _run_sql(exercise.schema_sql, reference_sql)
    except sqlite3.Error:
        return _result(
            exercise,
            False,
            "reference_failed",
            lang,
            "参考答案执行失败，这是题库错误",
            "The reference query failed; this is a catalog bug",
        )
    try:
        actual_columns, actual_rows = _run_sql(exercise.schema_sql, student_sql)
    except sqlite3.Error as exc:
        message = str(exc).splitlines()[0][:200]
        return _result(
            exercise,
            False,
            "sql_error",
            lang,
            f"SQL 执行失败: {message}",
            f"SQL failed: {message}",
        )

    if [column.casefold() for column in actual_columns] != [
        column.casefold() for column in expected_columns
    ]:
        detail_zh = (
            "列不一致。期望 "
            + _column_list(expected_columns)
            + "；实际 "
            + _column_list(actual_columns)
        )
        detail_en = (
            "Column mismatch. Expected "
            + _column_list(expected_columns)
            + "; got "
            + _column_list(actual_columns)
        )
        return _result(
            exercise,
            False,
            "mismatch",
            lang,
            detail_zh,
            detail_en,
            actual_rows=actual_rows,
            expected_rows=expected_rows,
            actual_columns=actual_columns,
            expected_columns=expected_columns,
            actual_lines=[_format_row(row) for row in actual_rows],
            expected_lines=[_format_row(row) for row in expected_rows],
        )

    rows_ok = _rows_equal(actual_rows, expected_rows, exercise.order_sensitive)
    actual_lines = [_format_row(row) for row in actual_rows]
    expected_lines = [_format_row(row) for row in expected_rows]
    if rows_ok:
        return _result(
            exercise,
            True,
            "pass",
            lang,
            "通过",
            "pass",
            actual_rows=actual_rows,
            expected_rows=expected_rows,
            actual_columns=actual_columns,
            expected_columns=expected_columns,
            actual_lines=actual_lines,
            expected_lines=expected_lines,
        )
    if lang == "zh":
        order_note = "" if exercise.order_sensitive else "（比较时忽略顺序）\n"
        detail = (
            "结果行不一致\n"
            + order_note
            + _block("期望:", expected_lines)
            + "\n"
            + _block("实际:", actual_lines)
        )
        summary = "结果行不一致"
    else:
        order_note = "" if exercise.order_sensitive else "(order ignored)\n"
        detail = (
            "Result rows do not match\n"
            + order_note
            + _block("expected:", expected_lines)
            + "\n"
            + _block("actual:", actual_lines)
        )
        summary = "Result rows do not match"
    return _result(
        exercise,
        False,
        "mismatch",
        lang,
        summary,
        summary,
        detail_override=detail,
        actual_rows=actual_rows,
        expected_rows=expected_rows,
        actual_columns=actual_columns,
        expected_columns=expected_columns,
        actual_lines=actual_lines,
        expected_lines=expected_lines,
    )


def _run_sql(schema_sql: str, statement: str) -> tuple[list[str], list[tuple[object, ...]]]:
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(schema_sql)
        cursor = connection.execute(statement)
        description = cursor.description or ()
        columns = [str(item[0]) for item in description]
        rows = [_norm_row(tuple(row)) for row in cursor.fetchall()]
        return columns, rows
    finally:
        connection.close()


def _rows_equal(
    actual: list[tuple[object, ...]],
    expected: list[tuple[object, ...]],
    order_sensitive: bool,
) -> bool:
    if order_sensitive:
        return actual == expected
    return sorted(actual, key=_row_sort_key) == sorted(expected, key=_row_sort_key)


def _norm_row(row: tuple[object, ...]) -> tuple[object, ...]:
    normalized: list[object] = []
    for value in row:
        if isinstance(value, float):
            normalized.append(round(value, 6))
        else:
            normalized.append(value)
    return tuple(normalized)


def _row_sort_key(row: tuple[object, ...]) -> tuple[tuple[int, str], ...]:
    key: list[tuple[int, str]] = []
    for value in row:
        if value is None:
            key.append((0, ""))
        elif isinstance(value, (int, float)):
            key.append((1, f"{float(value):.6f}"))
        else:
            key.append((2, str(value)))
    return tuple(key)


def _format_row(row: tuple[object, ...]) -> str:
    parts: list[str] = []
    for value in row:
        parts.append("NULL" if value is None else str(value))
    return " | ".join(parts)


def _column_list(columns: list[str]) -> str:
    return ", ".join(columns) if columns else "(none)"


def _sql_rejected(exercise: Exercise, reason: str, lang: str) -> GradeResult:
    messages = {
        "empty": ("查询是空的", "The query is empty"),
        "multiple": ("只允许一条语句", "Only one statement is allowed"),
        "not_select": ("只允许 SELECT 或 WITH", "Only SELECT or WITH is allowed"),
        "forbidden": (
            "查询里有不允许的写入或管理语句",
            "The query contains a statement that is not allowed",
        ),
        "unclosed": ("引号或注释没有闭合", "A quote or comment is not closed"),
    }
    zh, en = messages.get(reason, ("这条 SQL 不能批改", "This SQL cannot be graded"))
    return _result(exercise, False, "sql_rejected", lang, zh, en)


def _parse_integer(text: str) -> int | None:
    stripped = text.strip()
    if re.fullmatch(r"-?\d+", stripped):
        return int(stripped)
    return None


def _block(title: str, lines: list[str], limit: int = 8) -> str:
    shown = lines[:limit]
    body = "\n".join(shown) if shown else "(empty)"
    extra = len(lines) - len(shown)
    if extra:
        body += f"\n... ({extra} more)"
    return f"{title}\n{body}"


def _result(
    exercise: Exercise,
    ok: bool,
    status: str,
    lang: str,
    summary_zh: str,
    summary_en: str,
    detail_zh: str | None = None,
    detail_en: str | None = None,
    detail_override: str | None = None,
    actual_lines: list[str] | None = None,
    expected_lines: list[str] | None = None,
    actual_rows: list[tuple[object, ...]] | None = None,
    expected_rows: list[tuple[object, ...]] | None = None,
    actual_columns: list[str] | None = None,
    expected_columns: list[str] | None = None,
) -> GradeResult:
    summary = summary_zh if lang == "zh" else summary_en
    if detail_override is not None:
        detail = "" if ok else detail_override
    elif ok:
        detail = ""
    else:
        extra = detail_zh if lang == "zh" else detail_en
        detail = summary if not extra else f"{summary}\n{extra}"
    return GradeResult(
        exercise_id=exercise.id,
        ok=ok,
        status=status,
        summary=summary,
        detail=detail,
        actual_lines=actual_lines,
        expected_lines=expected_lines,
        actual_rows=actual_rows,
        expected_rows=expected_rows,
        actual_columns=actual_columns,
        expected_columns=expected_columns,
    )


def _write_script(path: Path, body: str) -> None:
    if not body.endswith("\n"):
        body += "\n"
    path.write_text(body, encoding="utf-8")


def _clean_env(home: Path, tmp: Path) -> dict[str, str]:
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": str(tmp),
        "LANG": "C",
        "LC_ALL": "C",
        "TZ": "UTC",
        "QUOTING_STYLE": "literal",
        "TERM": "dumb",
        "HISTFILE": "/dev/null",
        "BASH_ENV": "",
    }


def _kill_group(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    except PermissionError:
        proc.kill()


def _split_sql(sql: str) -> list[str]:
    statements: list[str] = []
    buf: list[str] = []
    i = 0
    length = len(sql)
    state = "normal"
    while i < length:
        char = sql[i]
        nxt = sql[i + 1] if i + 1 < length else ""
        if state == "normal":
            if char == "-" and nxt == "-":
                state = "line_comment"
                i += 2
                continue
            if char == "/" and nxt == "*":
                state = "block_comment"
                i += 2
                continue
            if char == "'":
                state = "sq"
                buf.append(char)
                i += 1
                continue
            if char == '"':
                state = "dq"
                buf.append(char)
                i += 1
                continue
            if char == ";":
                statements.append("".join(buf))
                buf = []
                i += 1
                continue
            buf.append(char)
            i += 1
            continue
        if state == "line_comment":
            if char == "\n":
                state = "normal"
                buf.append(" ")
            i += 1
            continue
        if state == "block_comment":
            if char == "*" and nxt == "/":
                state = "normal"
                buf.append(" ")
                i += 2
                continue
            i += 1
            continue
        if state == "sq":
            buf.append(char)
            if char == "'" and nxt == "'":
                buf.append(nxt)
                i += 2
                continue
            if char == "'":
                state = "normal"
            i += 1
            continue
        if state == "dq":
            buf.append(char)
            if char == '"':
                state = "normal"
            i += 1
            continue
    if state in {"sq", "dq", "block_comment"}:
        raise SqlRejected("unclosed")
    statements.append("".join(buf))
    return [part.strip() for part in statements if part.strip()]


def _mask_literals(sql: str) -> str:
    out: list[str] = []
    i = 0
    length = len(sql)
    state = "normal"
    while i < length:
        char = sql[i]
        nxt = sql[i + 1] if i + 1 < length else ""
        if state == "normal":
            if char == "-" and nxt == "-":
                state = "line_comment"
                out.append(" ")
                i += 2
                continue
            if char == "/" and nxt == "*":
                state = "block_comment"
                out.append(" ")
                i += 2
                continue
            if char == "'":
                state = "sq"
                out.append(" ")
                i += 1
                continue
            if char == '"':
                state = "dq"
                out.append(" ")
                i += 1
                continue
            out.append(char)
            i += 1
            continue
        if state == "line_comment":
            if char == "\n":
                state = "normal"
                out.append("\n")
            else:
                out.append(" ")
            i += 1
            continue
        if state == "block_comment":
            if char == "*" and nxt == "/":
                state = "normal"
                out.append(" ")
                i += 2
                continue
            out.append(" ")
            i += 1
            continue
        if state == "sq":
            if char == "'" and nxt == "'":
                out.append(" ")
                i += 2
                continue
            if char == "'":
                state = "normal"
            out.append(" ")
            i += 1
            continue
        if state == "dq":
            if char == '"':
                state = "normal"
            out.append(" ")
            i += 1
            continue
    return "".join(out)
