"""A wired ``SnapService`` and ``MediaProcessor`` on the fakes, on top of ``CheckInWorld``
(W14a, wp4-media-pipeline).

The pact of ``planning_support``: ``user-synthetic-a`` and ``user-synthetic-b``, the first week
locked. ``camera_live`` starts a member's first session with ``planned_minutes`` (a camera Start,
W12a) with the synthetic consent sheet version a camera Start needs since W15a
(``checkin_support.CONSENT``; integration round 2), so it is ``live`` and ``camera``. Images
are built at test time with Pillow: solid colours with a synthetic EXIF block (GPS and maker
fields); no image file is committed.
"""

from __future__ import annotations

import io
import uuid
from dataclasses import dataclass
from datetime import timedelta

from PIL import Image

from cotraining.app.ports import PlannedSessionRecord
from cotraining.app.snaps.commands import SnapService
from cotraining.app.snaps.processor import MediaProcessor
from tests.app.checkin_support import CONSENT, CheckInWorld, first_session, locked_week
from tests.app.planning_support import Pair
from tests.fakes import (
    FakeBlobStore,
    FakeMediaClaims,
    FakeUnitOfWork,
    InMemorySnapStore,
    RecordingMediaWakeup,
)

# EXIF tag ids (the EXIF standard): Make, Model, Orientation and the GPS IFD pointer.
MAKE, MODEL, ORIENTATION, GPS_IFD = 0x010F, 0x0110, 0x0112, 0x8825
GPS_LATITUDE_REF, GPS_LATITUDE = 1, 2


def synthetic_jpeg(
    width: int = 2000, height: int = 1500, *, colour: tuple[int, int, int] = (40, 120, 200)
) -> bytes:
    """A solid-colour JPEG with a synthetic EXIF block naming a maker, a model and a GPS
    position, and an ICC profile placeholder: what a rendition must never carry."""
    image = Image.new("RGB", (width, height), colour)
    exif = Image.Exif()
    exif[MAKE] = "maker-synthetic"
    exif[MODEL] = "model-synthetic"
    exif[ORIENTATION] = 1
    exif.get_ifd(GPS_IFD)[GPS_LATITUDE_REF] = "N"
    exif.get_ifd(GPS_IFD)[GPS_LATITUDE] = (55.0, 40.0, 0.0)
    out = io.BytesIO()
    image.save(out, format="JPEG", exif=exif.tobytes(), icc_profile=b"icc-synthetic")
    return out.getvalue()


def synthetic_png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (8, 8)).save(out, format="PNG")
    return out.getvalue()


@dataclass
class SnapWorld(CheckInWorld):
    """``CheckInWorld`` plus the snaps, a fake blob store, a recording wake-up and the media job."""

    def __post_init__(self) -> None:
        super().__post_init__()
        self.snaps_store = InMemorySnapStore()
        self.blobs = FakeBlobStore()
        self.wakeup = RecordingMediaWakeup()
        self.snaps = SnapService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            blobs=self.blobs,
            wakeup=self.wakeup,
        )
        self.claims = FakeMediaClaims(self.snaps_store, identity=self.store)
        self.processor = MediaProcessor(
            claims=self.claims, blobs=self.blobs, clock=self.clock, settings=self.settings
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            outbox=self.outbox,
            planning=self.planning_store,
            trust=self.trust_store,
            snap_moments=self.snap_store,
            snaps=self.snaps_store,
        )


async def ready_pair(world: SnapWorld) -> Pair:
    pair = await world.pair()
    await locked_week(world, pair)
    return pair


async def camera_live(world: SnapWorld, owner: uuid.UUID) -> PlannedSessionRecord:
    """The owner's first session, started with a planned length and the consent a camera Start
    carries (W15a): live and camera."""
    session = first_session(world, owner)
    world.at(session.slot_start_at)
    planned = world.settings.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))
    await world.checkin.start(owner, session.id, planned, **CONSENT)
    return world.row(session.id)
