"""The media-asset state machine (SPEC 6A State machines; AC-2.6, AC-4.3; ARCHITECTURE media
status ``pending_upload processing ready expired failed``).

``pending_upload -> processing -> ready -> expired``; ``processing -> failed``; ``failed ->
processing`` on a retry; ``ready | failed -> expired``. Every asset, ready or failed, expires
``media_retention_days`` after its capture (SPEC 6A, fork F7): a failed asset may hold uploaded
snap bytes. ``Retry`` from ``failed`` is bounded by the caller's ``retry_limit``: the state counts
``retry_count``, and a Retry at the limit is refused ``retry_limit_reached``, so the asset stays
``failed`` until ``Expire`` (legal at the limit) ends it (AC-4.3). ``Settings`` has no key for the
limit yet, so ``decide`` takes it as a parameter (W2 decisions).

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import StrEnum

from cotraining.domain.state_machine import (
    Allow,
    Decision,
    Deny,
    RefusalReason,
    Refused,
    Rule,
    Transitioned,
    decide_by_table,
    expect,
)
from cotraining.settings import Settings


class MediaStatus(StrEnum):
    PENDING_UPLOAD = "pending_upload"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    EXPIRED = "expired"


TERMINAL: frozenset[MediaStatus] = frozenset({MediaStatus.EXPIRED})


class MediaCommandKind(StrEnum):
    UPLOAD_COMPLETED = "upload_completed"
    PROCESSING_SUCCEEDED = "processing_succeeded"
    PROCESSING_FAILED = "processing_failed"
    RETRY = "retry"
    EXPIRE = "expire"


class MediaEventKind(StrEnum):
    MEDIA_UPLOADED = "media_uploaded"
    MEDIA_READY = "media_ready"
    MEDIA_FAILED = "media_failed"
    MEDIA_RETRIED = "media_retried"
    MEDIA_EXPIRED = "media_expired"


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaAssetState:
    asset_id: str
    status: MediaStatus
    captured_at: datetime
    expires_at: datetime | None = None
    retry_count: int = 0


@dataclass(frozen=True, slots=True, kw_only=True)
class UploadCompleted:
    at: datetime
    kind: MediaCommandKind = field(default=MediaCommandKind.UPLOAD_COMPLETED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessingSucceeded:
    at: datetime
    kind: MediaCommandKind = field(default=MediaCommandKind.PROCESSING_SUCCEEDED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ProcessingFailed:
    at: datetime
    kind: MediaCommandKind = field(default=MediaCommandKind.PROCESSING_FAILED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Retry:
    at: datetime
    kind: MediaCommandKind = field(default=MediaCommandKind.RETRY, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Expire:
    at: datetime
    kind: MediaCommandKind = field(default=MediaCommandKind.EXPIRE, init=False)


type MediaCommand = UploadCompleted | ProcessingSucceeded | ProcessingFailed | Retry | Expire


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaUploaded:
    asset_id: str
    at: datetime
    kind: MediaEventKind = field(default=MediaEventKind.MEDIA_UPLOADED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaReady:
    asset_id: str
    expires_at: datetime
    at: datetime
    kind: MediaEventKind = field(default=MediaEventKind.MEDIA_READY, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaFailed:
    asset_id: str
    at: datetime
    kind: MediaEventKind = field(default=MediaEventKind.MEDIA_FAILED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaRetried:
    asset_id: str
    at: datetime
    kind: MediaEventKind = field(default=MediaEventKind.MEDIA_RETRIED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MediaExpired:
    asset_id: str
    at: datetime
    kind: MediaEventKind = field(default=MediaEventKind.MEDIA_EXPIRED, init=False)


type MediaEvent = MediaUploaded | MediaReady | MediaFailed | MediaRetried | MediaExpired
type MediaDecision = Decision[MediaAssetState, MediaEvent]


@dataclass(frozen=True, slots=True, kw_only=True)
class _Context:
    settings: Settings
    retry_limit: int


def _upload_completed(
    state: MediaAssetState, command: MediaCommand, ctx: _Context
) -> MediaDecision:
    cmd = expect(command, UploadCompleted)
    return Transitioned(
        state=replace(state, status=MediaStatus.PROCESSING),
        events=(MediaUploaded(asset_id=state.asset_id, at=cmd.at),),
    )


def _processing_succeeded(
    state: MediaAssetState, command: MediaCommand, ctx: _Context
) -> MediaDecision:
    cmd = expect(command, ProcessingSucceeded)
    expires = state.captured_at + timedelta(days=ctx.settings.media_retention_days)
    return Transitioned(
        state=replace(state, status=MediaStatus.READY, expires_at=expires),
        events=(MediaReady(asset_id=state.asset_id, expires_at=expires, at=cmd.at),),
    )


def _processing_failed(
    state: MediaAssetState, command: MediaCommand, ctx: _Context
) -> MediaDecision:
    cmd = expect(command, ProcessingFailed)
    return Transitioned(
        state=replace(state, status=MediaStatus.FAILED),
        events=(MediaFailed(asset_id=state.asset_id, at=cmd.at),),
    )


def _retry(state: MediaAssetState, command: MediaCommand, ctx: _Context) -> MediaDecision:
    cmd = expect(command, Retry)
    if state.retry_count >= ctx.retry_limit:
        return Refused(
            state=state, reason=RefusalReason.RETRY_LIMIT_REACHED, detail="no retry is left"
        )
    return Transitioned(
        state=replace(state, status=MediaStatus.PROCESSING, retry_count=state.retry_count + 1),
        events=(MediaRetried(asset_id=state.asset_id, at=cmd.at),),
    )


def _expire(state: MediaAssetState, command: MediaCommand, ctx: _Context) -> MediaDecision:
    cmd = expect(command, Expire)
    expires = (
        state.expires_at
        if state.expires_at is not None
        else state.captured_at + timedelta(days=ctx.settings.media_retention_days)
    )
    if cmd.at < expires:
        return Refused(
            state=state, reason=RefusalReason.TOO_EARLY, detail="the retention has not run out"
        )
    return Transitioned(
        state=replace(state, status=MediaStatus.EXPIRED),
        events=(MediaExpired(asset_id=state.asset_id, at=cmd.at),),
    )


type MediaRule = Rule[MediaAssetState, MediaCommand, _Context, MediaEvent]

_ILLEGAL = Deny(reason=RefusalReason.ILLEGAL_TRANSITION)
_TERMINAL = Deny(reason=RefusalReason.TERMINAL_STATE)

_S = MediaStatus
_K = MediaCommandKind

RULES: Mapping[tuple[MediaStatus, MediaCommandKind], MediaRule] = {
    (_S.PENDING_UPLOAD, _K.UPLOAD_COMPLETED): Allow(apply=_upload_completed),
    (_S.PENDING_UPLOAD, _K.PROCESSING_SUCCEEDED): _ILLEGAL,
    (_S.PENDING_UPLOAD, _K.PROCESSING_FAILED): _ILLEGAL,
    (_S.PENDING_UPLOAD, _K.RETRY): _ILLEGAL,
    (_S.PENDING_UPLOAD, _K.EXPIRE): _ILLEGAL,
    (_S.PROCESSING, _K.UPLOAD_COMPLETED): _ILLEGAL,
    (_S.PROCESSING, _K.PROCESSING_SUCCEEDED): Allow(apply=_processing_succeeded),
    (_S.PROCESSING, _K.PROCESSING_FAILED): Allow(apply=_processing_failed),
    (_S.PROCESSING, _K.RETRY): _ILLEGAL,
    (_S.PROCESSING, _K.EXPIRE): _ILLEGAL,
    (_S.READY, _K.UPLOAD_COMPLETED): _ILLEGAL,
    (_S.READY, _K.PROCESSING_SUCCEEDED): _ILLEGAL,
    (_S.READY, _K.PROCESSING_FAILED): _ILLEGAL,
    (_S.READY, _K.RETRY): _ILLEGAL,
    (_S.READY, _K.EXPIRE): Allow(apply=_expire),
    (_S.FAILED, _K.UPLOAD_COMPLETED): _ILLEGAL,
    (_S.FAILED, _K.PROCESSING_SUCCEEDED): _ILLEGAL,
    (_S.FAILED, _K.PROCESSING_FAILED): _ILLEGAL,
    (_S.FAILED, _K.RETRY): Allow(apply=_retry),
    (_S.FAILED, _K.EXPIRE): Allow(apply=_expire),  # retention applies to every asset (F7)
    (_S.EXPIRED, _K.UPLOAD_COMPLETED): _TERMINAL,
    (_S.EXPIRED, _K.PROCESSING_SUCCEEDED): _TERMINAL,
    (_S.EXPIRED, _K.PROCESSING_FAILED): _TERMINAL,
    (_S.EXPIRED, _K.RETRY): _TERMINAL,
    (_S.EXPIRED, _K.EXPIRE): _TERMINAL,
}


def decide(
    state: MediaAssetState,
    command: MediaCommand,
    settings: Settings,
    *,
    retry_limit: int,
) -> MediaDecision:
    """Apply ``command`` to ``state``: a transition with one event, or a typed refusal.

    ``retry_limit`` is how many times a failed asset may go back to processing; it is a
    parameter because ``Settings`` has no key for it yet."""
    return decide_by_table(
        RULES, state, command, _Context(settings=settings, retry_limit=retry_limit)
    )
