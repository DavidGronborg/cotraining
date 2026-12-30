"""The crash reporter's adapters (W12b, wp10-admin-metrics-crash; AC-10.2, open question Q-P8).

Q-P8 (provider, region, consent basis) is open, so ``NoopCrashReporter`` is the only adapter: it
drops every event, sends nothing and opens no socket. A provider adapter is a named follow-up for
after David decides Q-P8: it is off by default, reads its DSN from an environment variable that the
hosted environment fills from Key Vault, and no DSN or key is ever written in the repository
(DECISIONS W12b items 8 to 10).
"""

from __future__ import annotations

from cotraining.app.ports import CrashEvent


class NoopCrashReporter:
    """Implements ``cotraining.app.ports.CrashReporter`` by doing nothing (Q-P8 open)."""

    def report(self, event: CrashEvent) -> None:
        return None
