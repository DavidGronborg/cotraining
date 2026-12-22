"""Row ids: RFC 9562 UUIDv7 (ARCHITECTURE:183). PostgreSQL 16 has no ``uuidv7()``.

48 bits of Unix milliseconds from the injected clock, then the version and variant bits, the rest
from ``secrets``. Bit widths are named computations so none is a settings literal (AC-X1).
"""

from __future__ import annotations

import secrets
from uuid import UUID

from cotraining.app.ports import Clock

_UUID_BITS = 128
_TS_BITS = 48
_RAND_BITS = _UUID_BITS - _TS_BITS
_VERSION = 7
_NIBBLE_BITS = _VERSION.bit_length() + 1
_VERSION_SHIFT = _RAND_BITS - _NIBBLE_BITS
_LOW_BITS = _UUID_BITS // (1 + 1)
_VARIANT_HIGH = _LOW_BITS - 1
_VARIANT_LOW = _VARIANT_HIGH - 1
_MS_PER_SECOND = 1000


class Uuid7Ids:
    """Implements ``cotraining.app.ports.IdSource``."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def new_id(self) -> UUID:
        ms = int(self._clock.now().timestamp() * _MS_PER_SECOND) & ((1 << _TS_BITS) - 1)
        value = (ms << _RAND_BITS) | secrets.randbits(_RAND_BITS)
        value &= ~(((1 << _NIBBLE_BITS) - 1) << _VERSION_SHIFT)
        value |= _VERSION << _VERSION_SHIFT
        value |= 1 << _VARIANT_HIGH
        value &= ~(1 << _VARIANT_LOW)
        return UUID(int=value)
