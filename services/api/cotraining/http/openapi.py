"""Dump the OpenAPI schema: ``python -m cotraining.http.openapi --out <path>``.

The output is deterministic (sorted keys, two-space indent, LF, one trailing newline), so the
committed copy in ``packages/contracts`` can be byte-compared by the stale-client check (AC-X6).
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from cotraining.http import app

JSON_INDENT = 2


def render() -> str:
    return json.dumps(app.openapi(), sort_keys=True, indent=JSON_INDENT, ensure_ascii=False) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cotraining.http.openapi")
    parser.add_argument("--out", type=Path, required=True, help="where to write openapi.json")
    args = parser.parse_args(argv)
    out: Path = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
