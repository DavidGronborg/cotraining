"""Request field rules shared by the routers: IANA timezones, locales, addresses."""

from __future__ import annotations

import re
from functools import cache
from importlib import resources
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AfterValidator, Field

from cotraining.settings import DEFAULTS

DEFAULT_TIMEZONE = "Europe/Copenhagen"
DEFAULT_LOCALE = "da"
_ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@cache
def _iana_zones() -> frozenset[str]:
    """The zone names of the pinned ``tzdata`` package, the same list on every host.

    ``ZoneInfo`` searches the host's zoneinfo first, and a Linux host holds TZif files that are
    no IANA zone (``posixrules``, ``localtime``, ``posix/``, ``right/``): loading alone would
    accept them there and refuse them on Windows (round-2 review F-M1).
    """
    text = resources.files("tzdata").joinpath("zones").read_text(encoding="utf-8")
    return frozenset(line.strip() for line in text.splitlines() if line.strip())


def _iana_timezone(value: str) -> str:
    if not value or value != value.strip() or value not in _iana_zones():
        raise ValueError("timezone must be an IANA zone name")
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        # OSError: a listed key whose TZif file cannot be read (ZoneInfo searches the host's
        # zoneinfo first: a permission or I/O error) would escape Pydantic as a 500 (review
        # F-M5). Directory keys (America, Etc) no longer get here: the zone list refuses them.
        raise ValueError("timezone must be an IANA zone name") from None
    return value


def _address(value: str) -> str:
    if not _ADDRESS.match(value.strip()):
        raise ValueError("not an email address")
    return value.strip()


Timezone = Annotated[
    str, Field(max_length=DEFAULTS.device_field_max_chars), AfterValidator(_iana_timezone)
]
LocaleCode = Literal["da", "en"]
# A consent text version token the app sends (W15a, wp4-mobile-start-live; AC-4.5, AC-9.5, T8):
# recorded, not judged (W15a decision 3). The bound lives in the pattern, the shape of ``w5-1``.
ConsentVersion = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9.-]{0,31}$")]
EmailAddress = Annotated[
    str, Field(max_length=DEFAULTS.device_field_max_chars), AfterValidator(_address)
]
ShortText = Annotated[str, Field(min_length=1, max_length=DEFAULTS.device_field_max_chars)]
# An ID token, an opaque token or a passphrase: a provider JWT is a few KB, so it cannot share
# the short-text cap (W3 decision 20, review F-m19).
Credential = Annotated[str, Field(min_length=1, max_length=DEFAULTS.credential_field_max_chars)]
# A planned session's label and one of its preset tags (W6 decision 9).
SlotLabel = Annotated[str, Field(min_length=1, max_length=DEFAULTS.plan_label_max_chars)]
SlotTag = Annotated[str, Field(min_length=1, max_length=DEFAULTS.plan_tag_max_chars)]
# The partner's dispute reason (W7 decision 9): no minimum here, so a blank reason reaches the
# session machine, which refuses it ``reason_required`` (AC-5.1).
DisputeReason = Annotated[str, Field(max_length=DEFAULTS.dispute_reason_max_chars)]
