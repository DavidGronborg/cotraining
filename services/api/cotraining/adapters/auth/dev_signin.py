"""The D8 dev sign-in policy: off unless every guard holds (W3 decision 9).

Available only when all of these hold:

- ``COTRAINING_DEV_SIGNIN=on``;
- ``COTRAINING_DEV_SIGNIN_PASSPHRASE`` is set, at least ``dev_signin_passphrase_min_chars`` long;
- ``COTRAINING_DEV_SIGNIN_EMAILS`` lists at least one address, every one at ``example.test``
  (synthetic accounts only, AC-X10);
- the environment is ``local``, or ``COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes``. An unset
  ``COTRAINING_ENVIRONMENT`` reads as hosted.

When it is unavailable, ``POST /v1/auth/dev`` answers 404 as if it did not exist. It issues the
same tokens as any sign-in and never an admin claim.
"""

from __future__ import annotations

import hmac
import logging

from cotraining.adapters.auth.config import LOCAL, DevSignInConfig
from cotraining.settings import Settings

SYNTHETIC_DOMAIN = "@example.test"
ON = "on"
YES = "yes"
_log = logging.getLogger("cotraining.auth.dev")


class DevSignInPolicy:
    """Decides whether the dev sign-in exists and whether a request passes it."""

    def __init__(self, config: DevSignInConfig, environment: str, settings: Settings) -> None:
        self._config = config
        self._environment = environment
        self._settings = settings
        self._warned = False

    def available(self) -> bool:
        c = self._config
        if c.enabled_flag != ON:
            return False
        if (
            c.passphrase is None
            or len(c.passphrase) < self._settings.dev_signin_passphrase_min_chars
        ):
            return False
        if not c.allowed_emails or not all(e.endswith(SYNTHETIC_DOMAIN) for e in c.allowed_emails):
            return False
        return self._environment == LOCAL or c.allow_hosted == YES

    def check(self, email: str, passphrase: str) -> bool:
        """Whether ``email`` and ``passphrase`` pass; false whenever the route is unavailable."""
        if not self.available() or self._config.passphrase is None:
            return False
        good = hmac.compare_digest(
            passphrase.encode("utf-8"), self._config.passphrase.encode("utf-8")
        )
        listed = email.strip().lower() in self._config.allowed_emails
        if good and listed and self._environment != LOCAL and not self._warned:
            self._warned = True
            _log.warning("dev sign-in used")
        return good and listed
