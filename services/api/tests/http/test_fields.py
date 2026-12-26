"""Shared request field rules: the IANA timezone validator (review F-M5, round-2 F-M1)."""

from __future__ import annotations

import zoneinfo
from collections.abc import Iterator
from importlib import resources
from pathlib import Path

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


_HOST_ONLY = ["posixrules", "localtime", "posix/Europe/Copenhagen"]


@pytest.fixture
def host_tzpath(tmp_path: Path) -> Iterator[Path]:
    """A temporary host zoneinfo holding TZif files that are no IANA zone, as a Linux host does.

    ``ZoneInfo`` searches ``TZPATH`` before the ``tzdata`` package, so these keys load here on
    every host, Windows included; the zone list must still refuse them (round-2 review RT19).
    """
    tzif = resources.files("tzdata.zoneinfo.Europe").joinpath("Copenhagen").read_bytes()
    for name in _HOST_ONLY:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(tzif)
    saved = zoneinfo.TZPATH
    zoneinfo.reset_tzpath(to=[str(tmp_path)])
    zoneinfo.ZoneInfo.clear_cache()
    try:
        yield tmp_path
    finally:
        zoneinfo.reset_tzpath(to=list(saved))
        zoneinfo.ZoneInfo.clear_cache()


@pytest.mark.parametrize("key", _HOST_ONLY)
def test_a_host_only_tzif_file_is_refused_when_zoneinfo_would_load_it(
    host_tzpath: Path, key: str
) -> None:
    # The precondition that makes this test able to fail: the key loads from the host path.
    assert zoneinfo.ZoneInfo(key).key == key
    with pytest.raises(ValidationError):
        _TIMEZONE.validate_python(key)


@pytest.mark.parametrize("error", [PermissionError, IsADirectoryError])
def test_an_oserror_from_the_zone_loader_is_a_validation_error(
    monkeypatch: pytest.MonkeyPatch, error: type[OSError]
) -> None:
    # A listed zone whose host TZif file cannot be read (round-2 review RT18).
    def unreadable(key: str) -> zoneinfo.ZoneInfo:
        raise error(key)

    monkeypatch.setattr("cotraining.http.fields.ZoneInfo", unreadable)
    with pytest.raises(ValidationError):
        _TIMEZONE.validate_python("Europe/Copenhagen")
