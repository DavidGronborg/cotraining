"""The repository layout matches ARCHITECTURE 10 (AC-0.1) and the AGENTS.md set of SPEC 6 item 5."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]

TOP_LEVEL = [
    "AGENTS.md",
    "CLAUDE.md",
    "apps/mobile",
    "apps/web",
    "services/api",
    "services/worker",
    "packages/contracts",
    "e2e",
    "infra",
    "infra/compose.yaml",
    "services/worker/Dockerfile",
    "scripts/check.mjs",
    "docs/DECISIONS.md",
]
AGENTS_DIRS = [
    ".",
    "apps/mobile",
    "apps/web",
    "services/api",
    "services/worker",
    "packages/contracts",
    "infra",
    "e2e",
]


@pytest.mark.parametrize("rel", TOP_LEVEL)
def test_layout_path_exists(rel: str) -> None:
    assert (REPO / rel).exists(), rel


@pytest.mark.parametrize("number", ["0001", "0002", "0003", "0004", "0005"])
def test_adr_exists(number: str) -> None:
    assert len(list((REPO / "docs" / "adr").glob(f"{number}-*.md"))) == 1


@pytest.mark.parametrize("rel", AGENTS_DIRS)
def test_agents_md_exists(rel: str) -> None:
    assert (REPO / rel / "AGENTS.md").is_file(), rel


def test_claude_md_has_one_repeat_threshold_line() -> None:
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = [ln for ln in text.split("\n") if re.fullmatch(r"Repeat threshold: \d+", ln)]
    assert len(lines) == 1
