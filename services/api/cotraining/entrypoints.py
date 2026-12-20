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

ROLES = ("api", "tick", "moment", "media")
JOB_MODULES: dict[str, ModuleType] = {"tick": tick, "moment": moment, "media": media}
API_TARGET = "cotraining.http:app"
API_HOST = "0.0.0.0"  # noqa: S104 - binds inside the container; compose publishes on 127.0.0.1 only


def _run_api() -> int:
    uvicorn.run(API_TARGET, host=API_HOST, port=int(os.environ.get("PORT", "8000")))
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
