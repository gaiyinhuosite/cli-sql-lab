"""Repository files required for a public v0.1."""

from __future__ import annotations

import re
from pathlib import Path

from tests.conftest import ROOT

REQUIRED = [
    "LICENSE",
    "README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "CHANGELOG.md",
    "AGENTS.md",
    "CLAUDE.md",
    ".gitignore",
    ".editorconfig",
    "pyproject.toml",
    ".github/workflows/ci.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml",
    "answers/.gitkeep",
]


def test_required_files_exist() -> None:
    missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
    assert missing == []


def test_readme_order_and_estimates() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    english, _, chinese = text.partition("## 中文")
    assert chinese
    headings = ["## Install", "## First exercise", "## Add an exercise", "## License"]
    positions = [english.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert english.index("## Install") > 0
    assert "20 minutes" in english
    assert "33 minutes" in english
    assert "lab check linux/01-list-names --answer 'ls -1'" in english
    assert 'python3 -m pip install -e ".[dev]"' in english
    assert "python3 -m pytest" in english
    assert "ruff check ." in english
    assert "ruff format --check ." in english
    assert "lab check --solutions --lang en" in english
    assert "MIT" in english
    assert "20 分钟" in chinese
    assert "33 分钟" in chinese


def test_agents_and_claude_split() -> None:
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    assert len(agents) < 200
    claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("@AGENTS.md\n")


def test_license_metadata_matches_mit() -> None:
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "Copyright (c) 2026 gaiyinhuosite" in license_text
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'license = "MIT"' in project
    assert 'name = "cli-sql-lab"' in project
    assert 'version = "0.1.0"' in project
    assert "gaiyinhuosite" in project


def test_security_docs_use_github_reporting_without_email() -> None:
    security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    conduct = (ROOT / "CODE_OF_CONDUCT.md").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert (
        "private vulnerability reporting" in security.lower()
        or "Report a vulnerability" in security
    )
    assert "Contributor Covenant" in conduct
    assert "## [0.1.0]" in changelog
    email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    assert email.search(security) is None
    assert email.search(conduct) is None


def test_ci_runs_lint_and_sample_suite() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "pull_request:" in workflow
    assert "main" in workflow
    assert "ruff check ." in workflow
    assert "ruff format --check ." in workflow
    assert "python3 -m pytest" in workflow
    assert "lab check --solutions --lang en" in workflow


def test_no_private_keys() -> None:
    private_key = "-----BEGIN " + "PRIVATE KEY-----"
    rsa_key = "-----BEGIN " + "RSA PRIVATE KEY-----"
    for path in _text_files(ROOT):
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert private_key not in text
        assert rsa_key not in text


def _text_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(
            part in {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
            for part in path.parts
        ):
            continue
        found.append(path)
    return found
