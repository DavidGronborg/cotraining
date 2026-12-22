"""Shared request field rules: the IANA timezone validator (review F-M5, round-2 F-M1)."""

from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from cotraining.http.fields import Timezone

_TIMEZONE = TypeAdapter(Timezone)

# Keys that name a tzdata directory or file that is not a zone, path tricks and junk. A
# directory key (America, Etc) made ZoneInfo raise PermissionError or IsADirectoryError, an
# OSError that Pydantic does not turn into a 422, so the request answered 500. The last four
# are TZif files a Linux host's /usr/share/zoneinfo holds and ZoneInfo loads there, but no IANA
# zone: the answer must not depend on the host (round-2 review F-M1).
_REFUSED = [
    "America",
    "Etc",
    "America/",
    "../etc",
    "a/b/c",
    "Nope/Zone",
    "Europe" + chr(0) + "Copenhagen",
    "zone.tab",
    "posixrules",
    "localtime",
    "posix/Europe/Copenhagen",
    "right/UTC",
    "Europe/København",
    "",
    " UTC",
]


@pytest.mark.parametrize("key", _REFUSED)
def test_a_key_that_is_not_a_zone_is_a_validation_error(key: str) -> None:
    with pytest.raises(ValidationError):
        _TIMEZONE.validate_python(key)


# US/Eastern is a backward-compatible name in the pinned tzdata package that a recent Ubuntu
# leaves out of its system zoneinfo: accepted on every host all the same.
@pytest.mark.parametrize(
    "key", ["UTC", "Etc/UTC", "Europe/Copenhagen", "America/New_York", "US/Eastern"]
)
def test_a_zone_is_accepted(key: str) -> None:
    assert _TIMEZONE.validate_python(key) == key
