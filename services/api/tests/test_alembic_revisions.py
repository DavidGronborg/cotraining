"""Alembic revisions are frozen history: none reads the application's live constants.

A revision that imported ``cotraining`` (the role names, the grant matrix) would change what it
does on a new database whenever those constants change, while databases already migrated keep
the old effect; ``tests/db/test_grants.py`` could then not see a widened matrix. Each revision
writes its role names and grants as literals (W2 decision 8, review finding F-M1).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
REVISIONS = sorted(VERSIONS.glob("*.py"))


def test_there_is_at_least_one_revision() -> None:
    assert REVISIONS, f"no revision under {VERSIONS}"


@pytest.mark.parametrize("path", REVISIONS, ids=lambda p: p.name)
def test_revision_imports_nothing_from_the_application(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.append(node.module)
    application = [name for name in imported if name.split(".")[0] == "cotraining"]
    assert application == [], f"{path.name} imports {application}"
