"""The spike S-2 flag (W8, wp4-spike-s2-hosted; docs/spikes/S-2.md).

``COTRAINING_SPIKE_S2`` opens the synthetic WebSocket echo ``/spike/s2/ws`` only when it is exactly
``on``; unset, empty or any other value (``On``, ``true``, ``1``, `` on``) keeps it refused. It
is read per connection, so a revision's environment change applies without a code change. It is
not a secret and carries no identity. No committed file sets it: the S-2 runbook switches it on the
running app for the measurement window and off again (``infra/verify.mjs`` refuses it on in the
committed parameters).
"""

from __future__ import annotations

import os

SPIKE_S2_ENV = "COTRAINING_SPIKE_S2"
ON = "on"


def spike_s2_enabled() -> bool:
    """True only for ``COTRAINING_SPIKE_S2=on``."""
    return os.environ.get(SPIKE_S2_ENV) == ON
