"""The media-asset machine (SPEC 6A State machines; AC-2.6, AC-4.3; ARCHITECTURE media status
``failed``): written before ``cotraining.domain.media_asset``."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.domain.media_asset import (
    RULES,
    TERMINAL,
    Expire,
    MediaAssetState,
    MediaCommand,
    MediaCommandKind,
    MediaExpired,
    MediaFailed,
    MediaReady,
    MediaRetried,
    MediaStatus,
    MediaUploaded,
    ProcessingFailed,
    ProcessingSucceeded,
    Retry,
    UploadCompleted,
    decide,
)
from cotraining.domain.state_machine import Deny, RefusalReason, Refused, Transitioned
from cotraining.settings import Settings

SETTINGS = Settings()
CAPTURED_AT = datetime(2026, 3, 2, 7, 18, tzinfo=UTC)  # synthetic instant
RETENTION = timedelta(days=SETTINGS.media_retention_days)
AT = CAPTURED_AT + timedelta(minutes=1)
ONE_SECOND = timedelta(seconds=1)
RETRY_LIMIT = 2  # synthetic: Settings has no media retry key yet (W2 decisions)


def asset(status: MediaStatus = MediaStatus.PENDING_UPLOAD) -> MediaAssetState:
    expires = CAPTURED_AT + RETENTION if status is MediaStatus.READY else None
    return MediaAssetState(
        asset_id="asset-demo-1", status=status, captured_at=CAPTURED_AT, expires_at=expires
    )


def ok(
    state: MediaAssetState, command: MediaCommand, settings: Settings = SETTINGS
) -> Transitioned[MediaAssetState, object]:
    result = decide(state, command, settings, retry_limit=RETRY_LIMIT)
    assert isinstance(result, Transitioned), result
    assert len(result.events) == 1
    return result


def test_upload_completed_starts_processing() -> None:
    result = ok(asset(), UploadCompleted(at=AT))
    assert result.state.status is MediaStatus.PROCESSING
    assert result.events == (MediaUploaded(asset_id="asset-demo-1", at=AT),)


def test_processing_succeeded_is_ready_with_retention() -> None:
    result = ok(asset(MediaStatus.PROCESSING), ProcessingSucceeded(at=AT))
    assert result.state.status is MediaStatus.READY
    assert result.state.expires_at == CAPTURED_AT + RETENTION
    assert result.events == (
        MediaReady(asset_id="asset-demo-1", expires_at=CAPTURED_AT + RETENTION, at=AT),
    )


def test_retention_follows_the_setting() -> None:
    result = ok(
        asset(MediaStatus.PROCESSING), ProcessingSucceeded(at=AT), Settings(media_retention_days=7)
    )
    assert result.state.expires_at == CAPTURED_AT + timedelta(days=7)


def test_processing_failed() -> None:
    result = ok(asset(MediaStatus.PROCESSING), ProcessingFailed(at=AT))
    assert result.state.status is MediaStatus.FAILED
    assert result.events == (MediaFailed(asset_id="asset-demo-1", at=AT),)


def test_retry_reprocesses() -> None:
    result = ok(asset(MediaStatus.FAILED), Retry(at=AT))
    assert result.state.status is MediaStatus.PROCESSING
    assert result.events == (MediaRetried(asset_id="asset-demo-1", at=AT),)


def test_expire_at_expires_at() -> None:
    at = CAPTURED_AT + RETENTION
    result = ok(asset(MediaStatus.READY), Expire(at=at))
    assert result.state.status is MediaStatus.EXPIRED
    assert result.events == (MediaExpired(asset_id="asset-demo-1", at=at),)


def test_expire_early_is_refused() -> None:
    state = asset(MediaStatus.READY)
    result = decide(
        state, Expire(at=CAPTURED_AT + RETENTION - ONE_SECOND), SETTINGS, retry_limit=RETRY_LIMIT
    )
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.TOO_EARLY
    assert result.state is state


def test_a_failed_asset_expires_after_the_retention() -> None:
    at = CAPTURED_AT + RETENTION
    result = ok(asset(MediaStatus.FAILED), Expire(at=at))
    assert result.state.status is MediaStatus.EXPIRED
    assert result.events == (MediaExpired(asset_id="asset-demo-1", at=at),)


def test_a_failed_asset_expiring_early_is_refused() -> None:
    state = asset(MediaStatus.FAILED)
    result = decide(
        state, Expire(at=CAPTURED_AT + RETENTION - ONE_SECOND), SETTINGS, retry_limit=RETRY_LIMIT
    )
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.TOO_EARLY
    assert result.state is state


def test_failed_asset_retention_follows_the_setting() -> None:
    shorter = replace(SETTINGS, media_retention_days=SETTINGS.media_retention_days - 1)
    at = CAPTURED_AT + timedelta(days=shorter.media_retention_days)
    assert isinstance(
        decide(asset(MediaStatus.FAILED), Expire(at=at), SETTINGS, retry_limit=RETRY_LIMIT), Refused
    )
    ok(asset(MediaStatus.FAILED), Expire(at=at), shorter)


def test_retry_counts() -> None:
    result = ok(asset(MediaStatus.FAILED), Retry(at=AT))
    assert result.state.retry_count == 1


def test_retry_below_the_limit_reprocesses() -> None:
    state = replace(asset(MediaStatus.FAILED), retry_count=RETRY_LIMIT - 1)
    result = ok(state, Retry(at=AT))
    assert result.state.status is MediaStatus.PROCESSING
    assert result.state.retry_count == RETRY_LIMIT


def test_retry_at_the_limit_is_refused() -> None:
    state = replace(asset(MediaStatus.FAILED), retry_count=RETRY_LIMIT)
    result = decide(state, Retry(at=AT), SETTINGS, retry_limit=RETRY_LIMIT)
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.RETRY_LIMIT_REACHED
    assert result.state is state


def test_a_zero_limit_refuses_the_first_retry() -> None:
    state = asset(MediaStatus.FAILED)
    result = decide(state, Retry(at=AT), SETTINGS, retry_limit=0)
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.RETRY_LIMIT_REACHED
    assert result.state is state


def test_a_failed_asset_at_the_retry_limit_still_expires() -> None:
    state = replace(asset(MediaStatus.FAILED), retry_count=RETRY_LIMIT)
    at = CAPTURED_AT + RETENTION
    result = ok(state, Expire(at=at))
    assert result.state.status is MediaStatus.EXPIRED
    late = ok(state, Expire(at=at + timedelta(days=1)))
    assert late.state.status is MediaStatus.EXPIRED


def _command(kind: MediaCommandKind) -> MediaCommand:
    commands: dict[MediaCommandKind, MediaCommand] = {
        MediaCommandKind.UPLOAD_COMPLETED: UploadCompleted(at=AT),
        MediaCommandKind.PROCESSING_SUCCEEDED: ProcessingSucceeded(at=AT),
        MediaCommandKind.PROCESSING_FAILED: ProcessingFailed(at=AT),
        MediaCommandKind.RETRY: Retry(at=AT),
        MediaCommandKind.EXPIRE: Expire(at=CAPTURED_AT + RETENTION),
    }
    return commands[kind]


DENIED = [(pair, rule.reason) for pair, rule in RULES.items() if isinstance(rule, Deny)]


@pytest.mark.parametrize(
    ("pair", "reason"), DENIED, ids=[f"{s.value}-{k.value}" for (s, k), _ in DENIED]
)
def test_declared_refusal(
    pair: tuple[MediaStatus, MediaCommandKind], reason: RefusalReason
) -> None:
    status, kind = pair
    state = replace(asset(MediaStatus.READY), status=status)
    result = decide(state, _command(kind), SETTINGS, retry_limit=RETRY_LIMIT)
    assert isinstance(result, Refused)
    assert result.reason is reason
    assert result.state is state


def test_declared_refusal_reasons() -> None:
    reasons = dict(DENIED)
    for status in TERMINAL:
        for kind in MediaCommandKind:
            assert reasons[(status, kind)] is RefusalReason.TERMINAL_STATE
    assert (MediaStatus.FAILED, MediaCommandKind.EXPIRE) not in reasons  # retention (6A, F7)
    assert len(DENIED) == 25 - 6
