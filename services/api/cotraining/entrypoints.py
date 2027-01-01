"""The image's one entrypoint: ``python -m cotraining.entrypoints <role>``.

Roles: ``api`` (uvicorn serving ``cotraining.http:app`` on ``$PORT``, default 8000) and the jobs
``tick``, ``moment`` and ``media`` (``python -m cotraining.jobs.<role>``, ARCHITECTURE 2.3). An
unknown role is a usage error (exit 2, from argparse).
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Sequence
from types import ModuleType

import uvicorn

from cotraining.jobs import media, moment, tick
from cotraining.settings import DEFAULTS

ROLES = ("api", "tick", "moment", "media")
JOB_MODULES: dict[str, ModuleType] = {"tick": tick, "moment": moment, "media": media}
API_TARGET = "cotraining.http:app"
API_HOST = "0.0.0.0"  # noqa: S104 - binds inside the container; compose publishes on 127.0.0.1 only
# The hops whose X-Forwarded-For uvicorn believes (W3 decision 8, review F-M2). Unset or blank
# trusts loopback only, uvicorn's own default, whatever uvicorn's FORWARDED_ALLOW_IPS says. Hosted
# behind the Container Apps ingress, David sets it to the ingress hop's addresses, so the
# per-client magic-link limit keys on the caller rather than on the ingress.
FORWARDED_ALLOW_IPS_ENV = "COTRAINING_FORWARDED_ALLOW_IPS"
LOOPBACK_ONLY = "127.0.0.1"


def forwarded_allow_ips() -> str:
    """The trusted proxy hops for ``uvicorn``; loopback only unless configured."""
    value = os.environ.get(FORWARDED_ALLOW_IPS_ENV, "").strip()
    return value or LOOPBACK_ONLY


def _run_api() -> int:
    uvicorn.run(
        API_TARGET,
        host=API_HOST,
        port=int(os.environ.get("PORT", "8000")),
        proxy_headers=True,
        forwarded_allow_ips=forwarded_allow_ips(),
        # The live channel's frame cap at the library, before the app reads a byte (W14e).
        ws_max_size=DEFAULTS.ws_max_frame_bytes,
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cotraining.entrypoints")
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args(argv)
    role: str = args.role
    if role == "api":
        return _run_api()
    result: int = JOB_MODULES[role].main()
    return result


if __name__ == "__main__":
    raise SystemExit(main())
