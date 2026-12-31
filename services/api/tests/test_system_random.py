"""The production random source (W12a, wp4-session-start-draw; TECH-SPEC ADR-01 CSPRNG; T7).

``SystemRandom`` draws from ``secrets`` and satisfies ``RandomSource``; the production graph wires
it into ``CheckInService`` and never a seeded source.
"""

from __future__ import annotations

import secrets

import pytest

from cotraining import composition
from cotraining.adapters.system_random import SystemRandom
from cotraining.app.checkin.commands import CheckInService
from cotraining.app.ports import RandomSource
from cotraining.settings import DEFAULTS
from tests.fakes import SeededRandom


@pytest.mark.parametrize("n", [1, 2, 7, 1_000, 2**40])
def test_randbelow_stays_in_range(n: int) -> None:
    source = SystemRandom()
    draws = [source.randbelow(n) for _ in range(500)]
    assert all(0 <= d < n for d in draws)
    if n > 1:
        assert len(set(draws)) > 1


def test_randbelow_refuses_a_non_positive_bound() -> None:
    with pytest.raises(ValueError):
        SystemRandom().randbelow(0)


def test_it_is_a_random_source() -> None:
    source: RandomSource = SystemRandom()
    assert source.randbelow(1) == 0


def test_the_graph_wires_the_csprng_into_the_check_in(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(composition, "create_engine_from_env", lambda: object())
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    container = composition.build_container()
    assert isinstance(container.checkin, CheckInService)
    source = container.checkin._random  # noqa: SLF001 - wiring under test
    assert isinstance(source, SystemRandom)
    assert not isinstance(source, SeededRandom)
