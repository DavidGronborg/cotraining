"""The logging email sender logs the link id only: never the address, the link or its token."""

from __future__ import annotations

import ast
import logging
import secrets
import uuid
from pathlib import Path

import pytest

from cotraining.adapters.auth import email_logging
from cotraining.adapters.auth.email_logging import LOGGER_NAME, LoggingEmailSender

ADDRESS = "user-synthetic-a@example.test"


def test_logs_the_link_id_and_nothing_else(caplog: pytest.LogCaptureFixture) -> None:
    secret_part = secrets.token_urlsafe()
    link = f"cotraining://auth/magic-link?token={secret_part}"
    link_id = uuid.UUID(int=5150)
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        LoggingEmailSender().send_magic_link(to=ADDRESS, link=link, link_id=link_id)

    assert str(link_id) in caplog.text
    assert "magic link issued" in caplog.text
    for forbidden in (link, secret_part, ADDRESS, "synthetic-a"):
        assert forbidden not in caplog.text
    for record in caplog.records:
        assert all(secret_part not in str(arg) for arg in (record.args or ()))


def test_module_imports_no_network_library() -> None:
    tree = ast.parse(Path(email_logging.__file__).read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert imported.isdisjoint({"smtplib", "httpx", "urllib", "socket", "requests", "http"})
