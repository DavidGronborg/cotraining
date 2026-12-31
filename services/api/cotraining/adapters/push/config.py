"""The push switch and the optional Expo access token, read from the environment (W14c).

``COTRAINING_PUSH_SENDER`` is the switch: only the exact value ``expo`` turns the sender on, so an
unset, empty or any other value leaves the tick without a sender (off by default; compose sets
none). ``COTRAINING_EXPO_ACCESS_TOKEN`` is optional: hosted it comes from Key Vault by
``secretRef`` (``infra/main.bicep``, ``expoAccessTokenSecretName``); when it is unset no
``Authorization`` header is sent. The token is returned, never logged.
"""

from __future__ import annotations

from collections.abc import Mapping

PUSH_SENDER_ENV = "COTRAINING_PUSH_SENDER"
PUSH_SENDER_ON = "expo"
EXPO_ACCESS_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"


def push_sender_enabled(environ: Mapping[str, str]) -> bool:
    """True only when ``COTRAINING_PUSH_SENDER`` is ``expo``; reads no other variable."""
    return environ.get(PUSH_SENDER_ENV, "").strip() == PUSH_SENDER_ON


def access_token_from(environ: Mapping[str, str]) -> str | None:
    """The optional Expo access token, stripped; ``None`` when it is unset or empty."""
    value = environ.get(EXPO_ACCESS_ENV, "").strip()
    return value or None
