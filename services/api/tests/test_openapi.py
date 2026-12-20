"""The OpenAPI dump is deterministic: sorted keys, LF only, one trailing newline (AC-X6)."""

from __future__ import annotations

import json
from pathlib import Path

from cotraining.http.openapi import main, render


def test_render_is_deterministic() -> None:
    assert render() == render()


def test_render_is_sorted_lf_and_ends_in_one_newline() -> None:
    text = render()
    assert "\r" not in text
    assert text.endswith("}\n")
    assert not text.endswith("\n\n")
    assert json.dumps(json.loads(text), sort_keys=True, indent=2, ensure_ascii=False) + "\n" == text


def test_main_writes_identical_bytes_twice(tmp_path: Path) -> None:
    first = tmp_path / "a" / "openapi.json"
    second = tmp_path / "b" / "openapi.json"
    assert main(["--out", str(first)]) == 0
    assert main(["--out", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert b"\r\n" not in first.read_bytes()
    assert "/health" in json.loads(first.read_text(encoding="utf-8"))["paths"]
