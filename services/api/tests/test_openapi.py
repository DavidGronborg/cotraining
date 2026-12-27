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


def test_week_rescues_is_optional_in_the_contract() -> None:
    """WeekResponse.rescues has no schema default and is not required (union F-C1, decision 14).

    A literal default (`= []`) writes "default": [] into the schema, and the generated client
    then types the field as always present, which breaks every WeekResponse literal without it.
    """
    schema = json.loads(render())["components"]["schemas"]["WeekResponse"]
    assert "rescues" in schema["properties"]
    assert "rescues" not in schema.get("required", [])
    assert "default" not in schema["properties"]["rescues"]


def test_recap_rescued_is_optional_in_the_contract() -> None:
    """MemberRecapResponse.rescued (wp6-projections-stats-api round 2) is optional like rescues."""
    schema = json.loads(render())["components"]["schemas"]["MemberRecapResponse"]
    assert "rescued" in schema["properties"]
    assert "rescued" not in schema.get("required", [])
    assert "default" not in schema["properties"]["rescued"]
