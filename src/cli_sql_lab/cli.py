"""Chinese-first command line for listing, showing, and grading exercises."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from cli_sql_lab import __version__
from cli_sql_lab.catalog import (
    CatalogError,
    Exercise,
    answer_path,
    find_repo_root,
    load_catalog,
    shared_schema_path,
)
from cli_sql_lab.grader import GradeResult, clean_answer, grade_exercise

USAGE_ZH = f"""\
cli-sql-lab {__version__}
本地 Linux 命令行与 SQL 练习，自动批改。

用法:
  lab path
  lab list [--track beginner|practice]
  lab show <题号>
  lab schema
  lab check <题号> [--answer <答案> | --answer-file <文件>]
  lab check <题号> --solutions
  lab check --track <beginner|practice> [--solutions]
  lab check --solutions
  lab --version

默认中文界面。改用英文: --lang en，或环境变量 LAB_LANG=en。
从仓库根目录运行。答案会在本机执行，只批改你自己写的或信任的答案。
"""

USAGE_EN = f"""\
cli-sql-lab {__version__}
Local Linux command-line and SQL drills with pass/fail grading.

Usage:
  lab path
  lab list [--track beginner|practice]
  lab show <id>
  lab schema
  lab check <id> [--answer <text> | --answer-file <path>]
  lab check <id> --solutions
  lab check --track <beginner|practice> [--solutions]
  lab check --solutions
  lab --version

The interface is Chinese unless you pass --lang en or set LAB_LANG=en.
Run it from the repository root. Answers execute on this machine;
only grade commands you wrote or trust.
"""


class UsageError(Exception):
    pass


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    try:
        lang, version, args = _extract_global(raw)
    except UsageError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if version:
        print(f"cli-sql-lab {__version__}")
        return 0
    if not args or args[0] in {"-h", "--help", "help"}:
        print(USAGE_ZH if lang == "zh" else USAGE_EN, end="")
        return 0
    command, rest = args[0], args[1:]
    try:
        repo = find_repo_root()
        if command == "path":
            _reject_extra(rest)
            return _cmd_path(load_catalog(repo), lang)
        if command == "list":
            return _cmd_list(load_catalog(repo), rest, lang)
        if command == "show":
            return _cmd_show(load_catalog(repo), rest, lang)
        if command == "schema":
            _reject_extra(rest)
            return _cmd_schema(repo, lang)
        if command == "check":
            return _cmd_check(repo, load_catalog(repo), rest, lang)
    except UsageError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except CatalogError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except KeyError as exc:
        missing = str(exc).strip("'")
        if lang == "zh":
            print(f"没有这道题: {missing}", file=sys.stderr)
        else:
            print(f"No such exercise: {missing}", file=sys.stderr)
        return 2
    if lang == "zh":
        print(f"未知命令: {command}\n\n{USAGE_ZH}", file=sys.stderr, end="")
    else:
        print(f"Unknown command: {command}\n\n{USAGE_EN}", file=sys.stderr, end="")
    return 2


def console_main() -> None:
    raise SystemExit(main())


def _cmd_path(catalog: list[Exercise], lang: str) -> int:
    beginner = [item for item in catalog if item.track == "beginner"]
    beginner_minutes = sum(item.minutes for item in beginner)
    total_minutes = sum(item.minutes for item in catalog)
    if lang == "zh":
        print("入门路径 beginner")
        print(f"预计 {beginner_minutes} 分钟，{len(beginner)} 题。适合考前热身。")
        print()
        for index, exercise in enumerate(beginner, start=1):
            print(f"  {index}. {exercise.id}  {exercise.title(lang)}（{exercise.minutes} 分钟）")
        print()
        print(f"全部 {len(catalog)} 题预计 {total_minutes} 分钟。")
        print("先看题: lab show <题号>")
        print("再批改: lab check <题号> --answer '<你的命令或 SQL>'")
    else:
        print("Beginner path")
        print(f"About {beginner_minutes} minutes, {len(beginner)} exercises.")
        print()
        for index, exercise in enumerate(beginner, start=1):
            minute = "minute" if exercise.minutes == 1 else "minutes"
            print(f"  {index}. {exercise.id}  {exercise.title(lang)} ({exercise.minutes} {minute})")
        print()
        print(f"All {len(catalog)} exercises are about {total_minutes} minutes.")
        print("Read one: lab show <id> --lang en")
        print("Grade it: lab check <id> --answer '<command or SQL>' --lang en")
    return 0


def _cmd_list(catalog: list[Exercise], rest: list[str], lang: str) -> int:
    track = _parse_track_flag(rest)
    selected = catalog if track is None else [item for item in catalog if item.track == track]
    if not selected:
        raise UsageError(_t(lang, "这个路径下没有题目", "That track has no exercises"))
    for name in ("beginner", "practice"):
        group = [item for item in selected if item.track == name]
        if not group:
            continue
        minutes = sum(item.minutes for item in group)
        if lang == "zh":
            label = "入门" if name == "beginner" else "巩固"
            print(f"{label} {name} · {minutes} 分钟 · {len(group)} 题")
        else:
            label = "Beginner" if name == "beginner" else "Practice"
            print(f"{label} {name} · {minutes} minutes · {len(group)} exercises")
        for exercise in group:
            print(f"  {exercise.id}  {exercise.title(lang)}  ({exercise.minutes})")
    return 0


def _cmd_show(catalog: list[Exercise], rest: list[str], lang: str) -> int:
    if len(rest) != 1 or rest[0].startswith("-"):
        raise UsageError(_t(lang, "用法: lab show <题号>", "Usage: lab show <id>"))
    exercise = _by_id(catalog, rest[0])
    print(f"{exercise.id}  {exercise.title(lang)}")
    if lang == "zh":
        print(f"路径: {exercise.track}    预计: {exercise.minutes} 分钟")
    else:
        print(f"track: {exercise.track}    estimate: {exercise.minutes} minutes")
    print()
    print(exercise.prompt(lang).rstrip())
    print()
    if exercise.kind == "sql" and exercise.schema_sql is not None:
        print("--- schema ---")
        print(exercise.schema_sql.rstrip())
        print("---")
        print()
    _print_rules(exercise, lang)
    suffix = ".sh" if exercise.kind == "linux" else ".sql"
    if lang == "zh":
        print(f"作答文件: answers/{exercise.id}{suffix}")
        print(f"批改: lab check {exercise.id}")
    else:
        print(f"Answer file: answers/{exercise.id}{suffix}")
        print(f"Grade: lab check {exercise.id} --lang en")
    return 0


def _cmd_schema(repo: Path, lang: str) -> int:
    path = shared_schema_path(repo)
    if not path.is_file():
        raise CatalogError(f"Missing {path}")
    if lang == "zh":
        print(f"书店数据: {path}")
    else:
        print(f"Bookstore schema: {path}")
    print(path.read_text(encoding="utf-8").rstrip())
    return 0


def _cmd_check(repo: Path, catalog: list[Exercise], rest: list[str], lang: str) -> int:
    exercise_id, track, answer, answer_file, solutions = _parse_check(rest, lang)
    if answer is not None and answer_file is not None:
        raise UsageError(
            _t(
                lang,
                "不要同时使用 --answer 和 --answer-file",
                "Use either --answer or --answer-file",
            )
        )
    if solutions and (answer is not None or answer_file is not None):
        raise UsageError(
            _t(
                lang,
                "--solutions 会批改参考答案，不要再提供答案",
                "Do not pass an answer with --solutions",
            )
        )
    if exercise_id and track:
        raise UsageError(
            _t(lang, "指定了题号就不要再加 --track", "Pass an exercise id or --track, not both")
        )
    if (answer is not None or answer_file is not None) and not exercise_id:
        raise UsageError(
            _t(lang, "使用 --answer 时要指定一道题", "Pass an exercise id with --answer")
        )

    if exercise_id:
        selected = [_by_id(catalog, exercise_id)]
    elif track:
        selected = [item for item in catalog if item.track == track]
    elif solutions:
        selected = list(catalog)
    else:
        raise UsageError(
            _t(
                lang,
                "用法: lab check <题号>，或 lab check --solutions，或 lab check --track beginner",
                "Usage: lab check <id>, lab check --solutions, or lab check --track beginner",
            )
        )
    if not selected:
        raise UsageError(_t(lang, "这个路径下没有题目", "That track has no exercises"))

    results: list[tuple[Exercise, GradeResult]] = []
    for exercise in selected:
        if solutions:
            text = exercise.solution
        elif answer is not None:
            text = answer
        elif answer_file is not None:
            file_path = Path(answer_file)
            if not file_path.is_file():
                raise UsageError(
                    _t(lang, f"找不到答案文件: {file_path}", f"Answer file not found: {file_path}")
                )
            text = clean_answer(file_path.read_text(encoding="utf-8"))
        else:
            saved = answer_path(repo, exercise)
            if not saved.is_file():
                missing = _missing_result(exercise, saved, lang)
                results.append((exercise, missing))
                _print_result(exercise, missing, lang)
                continue
            text = clean_answer(saved.read_text(encoding="utf-8"))
        result = grade_exercise(exercise, text, lang)
        results.append((exercise, result))
        _print_result(exercise, result, lang)

    passed = sum(1 for _, result in results if result.ok)
    failed = len(results) - passed
    if lang == "zh":
        print(f"合计: 通过 {passed}，未通过 {failed}")
    else:
        print(f"summary: passed {passed}, failed {failed}")
    return 0 if failed == 0 else 1


def _print_result(exercise: Exercise, result: GradeResult, lang: str) -> None:
    if lang == "zh":
        label = "通过" if result.ok else "未通过"
    else:
        label = "PASS" if result.ok else "FAIL"
    print(f"{label} {exercise.id}  {exercise.title(lang)}")
    if not result.ok and result.detail:
        for line in result.detail.splitlines():
            print(f"  {line}")


def _missing_result(exercise: Exercise, path: Path, lang: str) -> GradeResult:
    if lang == "zh":
        summary = f"未找到答案文件 {path}"
        detail = summary + "\n用 --answer 提交，或把答案写到该路径。"
    else:
        summary = f"No answer file at {path}"
        detail = summary + "\nPass --answer, or write the answer to that path."
    return GradeResult(
        exercise_id=exercise.id, ok=False, status="missing_answer", summary=summary, detail=detail
    )


def _print_rules(exercise: Exercise, lang: str) -> None:
    if exercise.kind == "linux":
        if lang == "zh":
            print(
                "规则: 在临时目录里用 bash --noprofile --norc 执行，"
                "LC_ALL=C，只看标准输出和退出码，忽略标准错误，"
                f"限时 {exercise.timeout_sec} 秒。"
            )
        else:
            print(
                "Rules: bash --noprofile --norc in a temp directory, "
                "LC_ALL=C, stdout and exit status only, stderr ignored, "
                f"time limit {exercise.timeout_sec}s."
            )
    else:
        if exercise.order_sensitive:
            order_zh = "按题目要求比较行顺序。"
            order_en = "Row order is graded."
        else:
            order_zh = "行顺序不影响对错。"
            order_en = "Row order is ignored."
        if lang == "zh":
            print(f"规则: 只提交一条 SELECT 或 WITH。列名不区分大小写，列顺序必须一致。{order_zh}")
        else:
            print(
                "Rules: submit one SELECT or WITH statement. "
                f"Column names are case-insensitive and column order matters. {order_en}"
            )
    print()


def _parse_check(
    rest: list[str], lang: str
) -> tuple[str | None, str | None, str | None, str | None, bool]:
    exercise_id: str | None = None
    track: str | None = None
    answer: str | None = None
    answer_file: str | None = None
    solutions = False
    index = 0
    while index < len(rest):
        token = rest[index]
        if token == "--solutions":
            solutions = True
            index += 1
            continue
        if token == "--track":
            track = _take_value(rest, index, "--track", lang)
            if track not in {"beginner", "practice"}:
                raise UsageError(
                    _t(
                        lang,
                        "--track 只能是 beginner 或 practice",
                        "--track must be beginner or practice",
                    )
                )
            index += 2
            continue
        if token == "--answer":
            answer = _take_value(rest, index, "--answer", lang)
            index += 2
            continue
        if token == "--answer-file":
            answer_file = _take_value(rest, index, "--answer-file", lang)
            index += 2
            continue
        if token.startswith("-"):
            raise UsageError(_t(lang, f"未知参数: {token}", f"Unknown option: {token}"))
        if exercise_id is not None:
            raise UsageError(_t(lang, "只能指定一道题", "Pass only one exercise id"))
        exercise_id = token
        index += 1
    return exercise_id, track, answer, answer_file, solutions


def _parse_track_flag(rest: list[str]) -> str | None:
    if not rest:
        return None
    if len(rest) == 2 and rest[0] == "--track" and rest[1] in {"beginner", "practice"}:
        return rest[1]
    raise UsageError("Usage: lab list [--track beginner|practice]")


def _take_value(rest: list[str], index: int, flag: str, lang: str) -> str:
    if index + 1 >= len(rest) or rest[index + 1].startswith("-"):
        raise UsageError(_t(lang, f"{flag} 缺少参数", f"{flag} needs a value"))
    return rest[index + 1]


def _reject_extra(rest: list[str]) -> None:
    if rest:
        raise UsageError(f"Unexpected arguments: {' '.join(rest)}")


def _by_id(catalog: list[Exercise], exercise_id: str) -> Exercise:
    for exercise in catalog:
        if exercise.id == exercise_id:
            return exercise
    raise KeyError(exercise_id)


def _extract_global(argv: list[str]) -> tuple[str, bool, list[str]]:
    lang = _env_lang()
    version = False
    kept: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "--version":
            version = True
            index += 1
            continue
        if token == "--lang":
            if index + 1 >= len(argv):
                raise UsageError("--lang needs zh or en")
            value = argv[index + 1]
            if value not in {"zh", "en"}:
                raise UsageError("--lang needs zh or en")
            lang = value
            index += 2
            continue
        kept.append(token)
        index += 1
    return lang, version, kept


def _env_lang() -> str:
    value = os.environ.get("LAB_LANG", "zh")
    if value in {"zh", "en"}:
        return value
    return "zh"


def _t(lang: str, zh: str, en: str) -> str:
    return zh if lang == "zh" else en
