"""Request field rules shared by the routers: IANA timezones, locales, addresses."""

from __future__ import annotations

import re
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AfterValidator, Field

from cotraining.settings import DEFAULTS

DEFAULT_TIMEZONE = "Europe/Copenhagen"
DEFAULT_LOCALE = "da"
_ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _iana_timezone(value: str) -> str:
    if not value or value != value.strip():
        raise ValueError("timezone must be an IANA zone name")
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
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
EmailAddress = Annotated[
    str, Field(max_length=DEFAULTS.device_field_max_chars), AfterValidator(_address)
]
ShortText = Annotated[str, Field(min_length=1, max_length=DEFAULTS.device_field_max_chars)]
