"""One image, four entrypoints: api, tick, moment, media."""

from __future__ import annotations

import pytest
import uvicorn

from cotraining import entrypoints
from cotraining.settings import Settings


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


def _capture_run(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, object]]:
    calls: list[dict[str, object]] = []

    def fake_run(target: str, **kwargs: object) -> None:
        calls.append({"target": target, **kwargs})

    monkeypatch.setattr(uvicorn, "run", fake_run)
    return calls


def test_api_role_runs_uvicorn_on_the_http_app(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture_run(monkeypatch)
    monkeypatch.setenv("PORT", "8123")
    monkeypatch.delenv(entrypoints.FORWARDED_ALLOW_IPS_ENV, raising=False)
    monkeypatch.setenv("FORWARDED_ALLOW_IPS", "*")  # uvicorn's own variable is not read
    assert entrypoints.main(["api"]) == 0
    assert calls == [
        {
            "target": "cotraining.http:app",
            "host": "0.0.0.0",  # noqa: S104 - container bind
            "port": 8123,
            "proxy_headers": True,
            "forwarded_allow_ips": "127.0.0.1",
            "ws_max_size": Settings().ws_max_frame_bytes,
        }
    ]


def test_api_role_trusts_the_configured_proxy_hops(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _capture_run(monkeypatch)
    monkeypatch.setenv(entrypoints.FORWARDED_ALLOW_IPS_ENV, " 192.0.2.0/24 ")
    assert entrypoints.main(["api"]) == 0
    assert calls[0]["forwarded_allow_ips"] == "192.0.2.0/24"
    assert calls[0]["proxy_headers"] is True


def test_unknown_role_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        entrypoints.main(["bogus"])
    assert excinfo.value.code == 2


def test_the_roles_are_exactly_four() -> None:
    assert entrypoints.ROLES == ("api", "tick", "moment", "media")
