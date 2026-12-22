"""Opaque tokens (refresh, magic link): made with ``secrets``, stored as SHA-256 only."""

from __future__ import annotations

import hashlib
import secrets

from cotraining.settings import Settings


def new_opaque_token(settings: Settings) -> str:
    return secrets.token_urlsafe(settings.opaque_token_bytes)


def hash_token(value: str) -> bytes:
    return hashlib.sha256(value.encode("utf-8")).digest()
