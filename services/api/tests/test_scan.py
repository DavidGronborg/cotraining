"""The clock/random guard (AC-X4) and the literal scan (AC-X1), with planted negative controls.

Planted files live in ``tmp_path`` only, never in the real tree.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from cotraining.settings import settings_default_values
from tools.scan import (
    API_ROOT,
    Finding,
    domain_roots,
    scan_clock_random,
    scan_literals,
)
from tools.scan_allowlist import ALLOWED_SITES, ALLOWED_VALUES


def _plant(tmp_path: Path, source: str, rel: str = "cotraining/domain/planted.py") -> Path:
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


def _clock(tmp_path: Path, source: str) -> list[Finding]:
    _plant(tmp_path, source)
    return scan_clock_random([tmp_path / "cotraining" / "domain"])


@pytest.mark.parametrize(
    ("source", "line"),
    [
        ("from datetime import datetime\n\ndef f():\n    return datetime.now()\n", 4),
        ("from datetime import UTC, datetime\nx = datetime.now(UTC)\n", 2),
        ("import datetime\nx = datetime.datetime.utcnow()\n", 2),
        ("from datetime import date\nx = date.today()\n", 2),
        ("from datetime import datetime as dt\nx = dt.now()\n", 2),
        ("import datetime as d\nx = d.datetime.today()\n", 2),
        ("import time\nx = time.time()\n", 1),
        ("import time\nx = time.monotonic()\n", 1),
        ("from time import perf_counter\n", 1),
        ("import random\n", 1),
        ("from random import choice\n", 1),
        ("import secrets\n", 1),
        ("import os\nx = os.urandom(8)\n", 2),
        ("from os import urandom\nx = urandom(8)\n", 2),
        ("import uuid\nx = uuid.uuid4()\n", 2),
        ("import numpy.random\n", 1),
        ("from numpy import random as npr\n", 1),
        ("from datetime import datetime\nnow = datetime.now\n", 2),
        ("m = __import__('random')\n", 1),
    ],
)
def test_clock_and_random_reads_are_reported(tmp_path: Path, source: str, line: int) -> None:
    findings = _clock(tmp_path, source)
    assert findings, f"not reported: {source!r}"
    assert any(f.line == line for f in findings), findings
    assert all(f.path.name == "planted.py" for f in findings)


@pytest.mark.parametrize(
    "source",
    [
        '"""Never call datetime.now() or random.random() here."""\n',
        "# datetime.now() is banned in the domain\nX = 'time.time()'\n",
        "from datetime import UTC, datetime\nx = datetime(2026, 1, 1, tzinfo=UTC)\n",
        "from datetime import timedelta\n\ndef f(x: int) -> timedelta:\n"
        "    return timedelta(seconds=x)\n",
        "from datetime import datetime\n\ndef f(now: datetime) -> datetime:\n    return now\n",
    ],
)
def test_mentions_types_and_construction_are_not_reported(tmp_path: Path, source: str) -> None:
    assert _clock(tmp_path, source) == []


def _literals(
    tmp_path: Path, source: str, rel: str = "cotraining/domain/planted.py"
) -> list[Finding]:
    _plant(tmp_path, source, rel)
    return scan_literals(
        tmp_path / "cotraining",
        base=tmp_path,
        defaults=settings_default_values(),
        allowed_values=ALLOWED_VALUES,
        allowed_sites={},
    )


def test_a_settings_default_as_a_literal_is_reported(tmp_path: Path) -> None:
    findings = _literals(tmp_path, "X = 120\n")
    assert [(f.line, f.code) for f in findings] == [(1, "LIT001")]


def test_a_negative_default_is_reported(tmp_path: Path) -> None:
    assert _literals(tmp_path, "X = -90\n")


def test_a_float_equal_to_a_default_is_reported(tmp_path: Path) -> None:
    assert _literals(tmp_path, "X = 24.0\n")


@pytest.mark.parametrize("source", ["X = 0\n", "X = 1\n", "X = -1\n", "X = True\n", "X = 7\n"])
def test_allowed_and_non_default_values_are_not_reported(tmp_path: Path, source: str) -> None:
    assert 7 not in settings_default_values()
    assert _literals(tmp_path, source) == []


def test_strings_holding_numbers_are_not_reported(tmp_path: Path) -> None:
    assert _literals(tmp_path, "X = '120'\n") == []


def test_the_settings_module_is_exempt(tmp_path: Path) -> None:
    assert _literals(tmp_path, "X = 120\n", rel="cotraining/settings.py") == []


def test_an_allowed_site_is_exempt_only_at_its_site(tmp_path: Path) -> None:
    _plant(tmp_path, "X = 120\n", "cotraining/a.py")
    _plant(tmp_path, "X = 120\n", "cotraining/b.py")
    findings = scan_literals(
        tmp_path / "cotraining",
        base=tmp_path,
        defaults=settings_default_values(),
        allowed_values=ALLOWED_VALUES,
        allowed_sites={("cotraining/a.py", 120): "test reason"},
    )
    assert [f.path.name for f in findings] == ["b.py"]


def test_domain_roots_cover_both_spec_readings() -> None:
    roots = domain_roots(API_ROOT, include_missing=True)
    rel = {r.relative_to(API_ROOT).as_posix() for r in roots}
    assert rel == {"cotraining/domain", "domain"}


def test_the_real_tree_is_clean() -> None:
    assert scan_clock_random(domain_roots(API_ROOT)) == []
    assert (
        scan_literals(
            API_ROOT / "cotraining",
            base=API_ROOT,
            defaults=settings_default_values(),
            allowed_values=ALLOWED_VALUES,
            allowed_sites=ALLOWED_SITES,
        )
        == []
    )


def test_every_allowlist_entry_has_a_reason() -> None:
    assert all(reason.strip() for reason in ALLOWED_VALUES.values())
    assert all(reason.strip() for reason in ALLOWED_SITES.values())


def test_no_allowed_site_is_stale() -> None:
    for (rel, value), _reason in ALLOWED_SITES.items():
        tree = ast.parse((API_ROOT / rel).read_text(encoding="utf-8"))
        values = [
            n.value
            for n in ast.walk(tree)
            if isinstance(n, ast.Constant)
            and isinstance(n.value, int | float)
            and not isinstance(n.value, bool)
        ]
        assert value in values, f"stale allowlist site: {rel} {value}"
