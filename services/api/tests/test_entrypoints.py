"""One image, four entrypoints: api, tick, moment, media."""

from __future__ import annotations

import pytest
import uvicorn

from cotraining import entrypoints


@pytest.mark.parametrize("role", ["tick", "moment", "media"])
def test_job_roles_call_their_module_main(monkeypatch: pytest.MonkeyPatch, role: str) -> None:
    called: list[str] = []
    module = entrypoints.JOB_MODULES[role]

    def fake_main() -> int:
        called.append(role)
        return 0

    monkeypatch.setattr(module, "main", fake_main)
    assert entrypoints.main([role]) == 0
    assert called == [role]


def test_api_role_runs_uvicorn_on_the_http_app(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, str, int]] = []

    def fake_run(target: str, *, host: str, port: int) -> None:
        calls.append((target, host, port))

    monkeypatch.setattr(uvicorn, "run", fake_run)
    monkeypatch.setenv("PORT", "8123")
    assert entrypoints.main(["api"]) == 0
    assert calls == [("cotraining.http:app", "0.0.0.0", 8123)]  # noqa: S104 - container bind


def test_unknown_role_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        entrypoints.main(["bogus"])
    assert excinfo.value.code == 2


def test_the_roles_are_exactly_four() -> None:
    assert entrypoints.ROLES == ("api", "tick", "moment", "media")
