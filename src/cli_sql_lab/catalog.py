"""Load exercise metadata from the repository tree."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

ID_RE = re.compile(r"^(linux|sql)/[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")
TRACKS = frozenset({"beginner", "practice"})
LINUX_KEYS = frozenset(
    {
        "id",
        "kind",
        "track",
        "minutes",
        "title_zh",
        "title_en",
        "timeout_sec",
        "order_sensitive",
        "compare",
    }
)
SQL_KEYS = (LINUX_KEYS - {"compare"}) | {"schema"}


class CatalogError(Exception):
    """The exercise tree is missing a file or has invalid metadata."""


@dataclass(frozen=True)
class Exercise:
    id: str
    kind: str
    track: str
    minutes: int
    title_zh: str
    title_en: str
    timeout_sec: int
    order_sensitive: bool
    compare: str
    directory: Path
    prompt_zh: str
    prompt_en: str
    solution: str
    setup: str | None
    schema_sql: str | None

    def title(self, lang: str) -> str:
        return self.title_zh if lang == "zh" else self.title_en

    def prompt(self, lang: str) -> str:
        return self.prompt_zh if lang == "zh" else self.prompt_en


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the clone that contains `pyproject.toml` and `exercises/`."""
    override = os.environ.get("CLI_SQL_LAB_ROOT")
    if override:
        root = Path(override).resolve()
        if (root / "pyproject.toml").is_file() and (root / "exercises").is_dir():
            return root
        raise CatalogError(f"CLI_SQL_LAB_ROOT is not a lab checkout: {root}")

    start = (start or Path.cwd()).resolve()
    candidates = [start, *start.parents]
    packaged = Path(__file__).resolve().parents[2]
    if packaged not in candidates:
        candidates.append(packaged)
    for candidate in candidates:
        if (candidate / "pyproject.toml").is_file() and (candidate / "exercises").is_dir():
            return candidate
    raise CatalogError(
        "Could not find the lab root. Run lab from the repository checkout "
        "(the directory that contains pyproject.toml)."
    )


def load_catalog(repo_root: Path | None = None) -> list[Exercise]:
    root = repo_root or find_repo_root()
    exercises_root = root / "exercises"
    if not exercises_root.is_dir():
        raise CatalogError(f"Missing exercises directory: {exercises_root}")

    found: list[Exercise] = []
    seen: set[str] = set()
    for kind in ("linux", "sql"):
        kind_dir = exercises_root / kind
        if not kind_dir.is_dir():
            raise CatalogError(f"Missing exercises/{kind}")
        for directory in sorted(path for path in kind_dir.iterdir() if path.is_dir()):
            exercise = load_exercise_dir(directory, exercises_root)
            if exercise.id in seen:
                raise CatalogError(f"Duplicate exercise id {exercise.id}")
            seen.add(exercise.id)
            found.append(exercise)

    if not found:
        raise CatalogError("No exercises found")

    found.sort(key=lambda item: (_track_order(item.track), _kind_order(item.kind), item.id))
    return found


def load_exercise_dir(directory: Path, exercises_root: Path) -> Exercise:
    meta_path = directory / "meta.json"
    meta = _read_meta(meta_path)
    kind = directory.parent.name
    exercise_id = f"{kind}/{directory.name}"
    if meta.get("id") != exercise_id or not isinstance(meta.get("id"), str):
        raise CatalogError(f"{meta_path}: id must be {exercise_id}")
    if not ID_RE.fullmatch(exercise_id):
        raise CatalogError(f"{meta_path}: id {exercise_id} does not match {ID_RE.pattern}")
    if meta.get("kind") != kind:
        raise CatalogError(f"{meta_path}: kind must be {kind}")

    allowed = LINUX_KEYS if kind == "linux" else SQL_KEYS
    unknown = set(meta) - allowed
    if unknown:
        raise CatalogError(f"{meta_path}: unknown keys {sorted(unknown)}")
    missing = allowed - set(meta)
    if missing:
        raise CatalogError(f"{meta_path}: missing keys {sorted(missing)}")

    track = meta["track"]
    if track not in TRACKS:
        raise CatalogError(f"{meta_path}: track must be beginner or practice")

    minutes = _bounded_int(meta["minutes"], "minutes", 1, 15, meta_path)
    timeout_sec = _bounded_int(meta["timeout_sec"], "timeout_sec", 1, 10, meta_path)
    order_sensitive = meta["order_sensitive"]
    if not isinstance(order_sensitive, bool):
        raise CatalogError(f"{meta_path}: order_sensitive must be true or false")

    title_zh = _nonempty_str(meta["title_zh"], "title_zh", meta_path)
    title_en = _nonempty_str(meta["title_en"], "title_en", meta_path)
    prompt_zh = _nonempty_file(directory / "prompt.zh.md")
    prompt_en = _nonempty_file(directory / "prompt.en.md")

    schema_sql: str | None = None
    setup: str | None = None
    if kind == "linux":
        compare = meta["compare"]
        if compare not in {"lines", "integer"}:
            raise CatalogError(f"{meta_path}: compare must be lines or integer")
        setup = _nonempty_file(directory / "setup.sh")
        solution = _nonempty_file(directory / "solution.sh")
    else:
        compare = "rows"
        solution = _nonempty_file(directory / "solution.sql")
        schema_field = meta["schema"]
        if not isinstance(schema_field, str) or not schema_field:
            raise CatalogError(f"{meta_path}: schema must be a relative path")
        schema_path = (directory / schema_field).resolve()
        try:
            schema_path.relative_to(exercises_root.resolve())
        except ValueError as exc:
            raise CatalogError(f"{meta_path}: schema escapes exercises/") from exc
        schema_sql = _nonempty_file(schema_path)

    return Exercise(
        id=exercise_id,
        kind=kind,
        track=track,
        minutes=minutes,
        title_zh=title_zh,
        title_en=title_en,
        timeout_sec=timeout_sec,
        order_sensitive=order_sensitive,
        compare=compare,
        directory=directory,
        prompt_zh=prompt_zh,
        prompt_en=prompt_en,
        solution=solution,
        setup=setup,
        schema_sql=schema_sql,
    )


def answer_path(repo_root: Path, exercise: Exercise) -> Path:
    suffix = ".sh" if exercise.kind == "linux" else ".sql"
    return repo_root / "answers" / f"{exercise.id}{suffix}"


def shared_schema_path(repo_root: Path) -> Path:
    return repo_root / "exercises" / "sql" / "schema.sql"


def _track_order(track: str) -> int:
    return 0 if track == "beginner" else 1


def _kind_order(kind: str) -> int:
    return 0 if kind == "linux" else 1


def _read_meta(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise CatalogError(f"Missing {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CatalogError(f"{path}: invalid JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise CatalogError(f"{path}: metadata must be a JSON object")
    return data


def _bounded_int(value: object, name: str, low: int, high: int, meta_path: Path) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise CatalogError(f"{meta_path}: {name} must be an integer from {low} to {high}")
    return value


def _nonempty_str(value: object, name: str, meta_path: Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{meta_path}: {name} must be a non-empty string")
    return value


def _nonempty_file(path: Path) -> str:
    if not path.is_file():
        raise CatalogError(f"Missing {path}")
    text = path.read_text(encoding="utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    if not text.strip():
        raise CatalogError(f"{path} is empty")
    return text
