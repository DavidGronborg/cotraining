"""The only ``EmailSender`` of W3: it logs that a magic link was issued, and sends nothing.

The log line carries the link id only, never the address, the link or its token. No network
library is imported here. The real sender (a mail provider, a sub-processor entry) is a later
step for David (W3 decision 13).
"""

from __future__ import annotations

import logging
from uuid import UUID

LOGGER_NAME = "cotraining.auth.email"
_log = logging.getLogger(LOGGER_NAME)


class LoggingEmailSender:
    """Implements ``cotraining.app.ports.EmailSender`` by logging one INFO line."""

    def send_magic_link(self, *, to: str, link: str, link_id: UUID) -> None:
        del to, link  # never logged, never stored here
        _log.info("magic link issued link_id=%s", link_id)
