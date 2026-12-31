"""The push switch and the optional access token; ``build_push_sender`` is off by default."""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from cotraining.adapters.push.config import (
    EXPO_ACCESS_ENV,
    PUSH_SENDER_ENV,
    access_token_from,
    push_sender_enabled,
)
from cotraining.adapters.push.expo import ExpoPushSender
from cotraining.composition import build_push_sender

# A synthetic stand-in for the optional Expo access token; never a real credential.
SAMPLE_BEARER = "synthetic-expo-bearer-2"


class RecordingEnv(dict[str, str]):
    """An environment that records every key read."""

    def __init__(self, values: Mapping[str, str]) -> None:
        super().__init__(values)
        self.reads: list[str] = []

    def get(self, key: str, default: str | None = None) -> str | None:  # type: ignore[override]
        self.reads.append(key)
        return super().get(key, default)

    def __getitem__(self, key: str) -> str:
        self.reads.append(key)
        return super().__getitem__(key)


@pytest.mark.parametrize("value", [None, "", "off", "EXPO", "expo-later", "1", "true"])
def test_the_switch_is_off_unless_it_is_exactly_expo(value: str | None) -> None:
    environ = {} if value is None else {PUSH_SENDER_ENV: value}
    assert push_sender_enabled(environ) is False


@pytest.mark.parametrize("value", ["expo", " expo ", "expo\n"])
def test_the_switch_is_on_for_expo(value: str) -> None:
    assert push_sender_enabled({PUSH_SENDER_ENV: value}) is True


def test_the_access_token_is_optional() -> None:
    assert access_token_from({}) is None
    assert access_token_from({EXPO_ACCESS_ENV: "  "}) is None
    assert access_token_from({EXPO_ACCESS_ENV: f" {SAMPLE_BEARER} "}) == SAMPLE_BEARER


def test_with_the_switch_off_no_sender_is_built_and_only_the_switch_is_read() -> None:
    environ = RecordingEnv({EXPO_ACCESS_ENV: SAMPLE_BEARER})
    assert build_push_sender(environ=environ) is None
    assert environ.reads == [PUSH_SENDER_ENV]


def test_with_the_switch_on_the_expo_sender_is_built() -> None:
    sender = build_push_sender(environ={PUSH_SENDER_ENV: "expo", EXPO_ACCESS_ENV: SAMPLE_BEARER})
    assert isinstance(sender, ExpoPushSender)
    assert SAMPLE_BEARER not in repr(sender)


def test_the_default_reads_the_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(PUSH_SENDER_ENV, raising=False)
    assert build_push_sender() is None
    monkeypatch.setenv(PUSH_SENDER_ENV, "expo")
    assert isinstance(build_push_sender(), ExpoPushSender)
