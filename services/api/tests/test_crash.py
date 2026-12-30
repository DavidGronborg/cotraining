"""Crash reporting behind a port (W12b, wp10-admin-metrics-crash; AC-10.2, Q-P8 open).

The no-op adapter drops events and is what production wires; the middleware reports one closed
``CrashEvent`` per unhandled exception and re-raises, so the response stays a 500; the event
carries the route template, never the concrete path, the query string or the exception's message;
a reporter that raises changes nothing; a request that succeeds or raises a handled error reports
nothing; the module-level app wires composition's reporter into the middleware. The last test is
the negative control for the no-leak check.
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

import cotraining.http
from cotraining.adapters.crash import NoopCrashReporter
from cotraining.app.ports import CrashEvent, CrashReporter
from cotraining.composition import crash_reporter
from cotraining.http import VERSION, create_app
from cotraining.http.crash import CrashReportMiddleware
from tests.app.identity_support import World
from tests.http.conftest import container_for

MESSAGE = "synthetic-crash-message user-synthetic-a"
ITEM = "item-synthetic-42"
TEMPLATE = "/v1/test-crash/{item_id}"
AT = datetime(2026, 12, 30, tzinfo=UTC)


class RecordingReporter:
    def __init__(self) -> None:
        self.events: list[CrashEvent] = []

    def report(self, event: CrashEvent) -> None:
        self.events.append(event)


class RaisingReporter:
    def __init__(self) -> None:
        self.calls = 0

    def report(self, event: CrashEvent) -> None:
        self.calls += 1
        raise RuntimeError("the reporter itself failed")


def _app(reporter: CrashReporter) -> FastAPI:
    container = container_for(World())
    app = create_app(lambda: container, reporter)

    @app.get(TEMPLATE, include_in_schema=False)
    def crash(item_id: str) -> dict[str, str]:
        raise RuntimeError(MESSAGE)

    @app.get("/v1/test-handled", include_in_schema=False)
    def handled() -> dict[str, str]:
        raise HTTPException(status_code=409, detail="synthetic")

    return app


def _leaks(event: CrashEvent) -> list[str]:
    found: list[str] = []
    for field in dataclasses.fields(event):
        value = getattr(event, field.name)
        if isinstance(value, str) and (MESSAGE in value or ITEM in value):
            found.append(field.name)
    return found


def test_the_noop_reporter_drops_the_event_and_is_the_production_reporter() -> None:
    event = CrashEvent(
        component="api", exception_type="RuntimeError", route=None, occurred_at=AT, release=VERSION
    )
    NoopCrashReporter().report(event)
    assert isinstance(crash_reporter(), NoopCrashReporter)


def test_the_event_has_exactly_five_fields() -> None:
    assert [f.name for f in dataclasses.fields(CrashEvent)] == [
        "component",
        "exception_type",
        "route",
        "occurred_at",
        "release",
    ]


def test_an_unhandled_exception_is_reported_once_and_still_answers_500() -> None:
    reporter = RecordingReporter()
    with TestClient(_app(reporter), raise_server_exceptions=False) as client:
        response = client.get(f"/v1/test-crash/{ITEM}", params={"q": ITEM})
    assert response.status_code == 500
    (event,) = reporter.events
    assert event.component == "api"
    assert event.exception_type == "RuntimeError"
    assert event.route == TEMPLATE
    assert event.release == VERSION
    assert event.occurred_at.tzinfo is not None
    assert _leaks(event) == []
    assert MESSAGE not in repr(event)
    assert ITEM not in repr(event)


def test_a_raising_reporter_does_not_change_the_500() -> None:
    reporter = RaisingReporter()
    with TestClient(_app(reporter), raise_server_exceptions=False) as client:
        response = client.get(f"/v1/test-crash/{ITEM}")
    assert response.status_code == 500
    assert reporter.calls == 1


def test_a_success_or_a_handled_error_reports_nothing() -> None:
    reporter = RecordingReporter()
    with TestClient(_app(reporter), raise_server_exceptions=False) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/v1/test-handled").status_code == 409
        assert client.get("/v1/no-such-route").status_code == 404
    assert reporter.events == []


def _middleware_reporter(app: FastAPI) -> object:
    found = [m for m in app.user_middleware if getattr(m, "cls", None) is CrashReportMiddleware]
    (middleware,) = found
    return middleware.kwargs["reporter"]


def test_the_module_app_wires_the_production_reporter(monkeypatch: pytest.MonkeyPatch) -> None:
    # The module-level app carries the middleware with composition's reporter (review F-m3)...
    assert isinstance(_middleware_reporter(cotraining.http.app), NoopCrashReporter)
    # ...and passes it explicitly: a sentinel from composition reaches the middleware, so dropping
    # the argument (which falls back to a fresh no-op) fails here.
    sentinel = RecordingReporter()
    monkeypatch.setattr(cotraining.http, "production_crash_reporter", lambda: sentinel)
    assert _middleware_reporter(cotraining.http.production_app()) is sentinel


def test_the_leak_check_catches_a_message_or_a_concrete_path() -> None:
    # Negative control: an event that carried the message or the concrete path would be caught.
    leaky = CrashEvent(
        component="api",
        exception_type=MESSAGE,
        route=f"/v1/test-crash/{ITEM}",
        occurred_at=AT,
        release=VERSION,
    )
    assert _leaks(leaky) == ["exception_type", "route"]
