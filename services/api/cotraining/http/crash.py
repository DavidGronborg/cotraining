"""The crash middleware (W12b, wp10-admin-metrics-crash; AC-10.2, Q-P8 open).

``CrashReportMiddleware`` wraps the app as plain ASGI. When an HTTP request raises an exception
nothing handled, it reports one closed ``CrashEvent`` (component, exception class name, the
matched route's template or ``None``, the instant, the release) to the ``CrashReporter`` port and
re-raises the original exception, so the response is the same 500 as before. It never reads the
request path, the query string, a header or the body, and never the exception's message or
traceback, so the concrete ids in a path cannot reach a report. A reporter that raises is ignored:
reporting never changes a response.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from datetime import datetime

from starlette.types import ASGIApp, Receive, Scope, Send

from cotraining.app.ports import CrashEvent, CrashReporter

COMPONENT = "api"


def _route_template(scope: Scope) -> str | None:
    """The matched route's path template (``/v1/sessions/{session_id}``), or ``None``."""
    route = scope.get("route")
    template = getattr(route, "path", None)
    return template if isinstance(template, str) else None


class CrashReportMiddleware:
    """Reports an unhandled exception through the port, then re-raises it."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        reporter: CrashReporter,
        release: str,
        now: Callable[[], datetime],
    ) -> None:
        self._app = app
        self._reporter = reporter
        self._release = release
        self._now = now

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        try:
            await self._app(scope, receive, send)
        except Exception as exc:
            with contextlib.suppress(Exception):
                self._reporter.report(
                    CrashEvent(
                        component=COMPONENT,
                        exception_type=type(exc).__name__,
                        route=_route_template(scope),
                        occurred_at=self._now(),
                        release=self._release,
                    )
                )
            raise
