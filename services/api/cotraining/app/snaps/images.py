"""The media job's re-encode with Pillow (W14a, wp4-media-pipeline; AC-4.2, AC-4.3, T11).

``render`` opens the upload lazily and refuses it before any pixel is decoded when it is not a
JPEG (a JPEG carrying an MPF secondary image, which Pillow opens as ``MPO``, is a JPEG: its first
frame is used, rework round 2, F-m2) or holds more than ``snap_max_pixels`` (the
decompression-bomb cap), then applies the EXIF orientation and builds each rendition
(``display`` at ``snap_display_px``, ``thumb`` at ``snap_thumb_px``, longest side, never
upscaled) as a new RGB image from pixel data alone, saved as JPEG at ``snap_jpeg_quality`` with no
``exif``, no ``icc_profile`` and no other ``info``: no location, device or maker field reaches a
rendition (AC-4.2). CPU-bound and blocking: the processor runs it through ``asyncio.to_thread``.
No model reads the image (AI-RISK section 3).
"""

from __future__ import annotations

import io
from collections.abc import Mapping

from PIL import Image, ImageOps, UnidentifiedImageError

from cotraining.domain.snaps import MediaFailure, Rendition, fits_pixel_cap, rendition_px
from cotraining.settings import Settings

JPEG = "JPEG"
# The formats Pillow reports for a JPEG file: plain, or with MPF secondary images (phone cameras).
JPEG_FORMATS = frozenset({JPEG, "MPO"})
RENDITION_CONTENT_TYPE = "image/jpeg"


class ImageRefused(Exception):
    """The upload cannot become a rendition; ``code`` is a ``MediaFailure`` value. Permanent."""

    def __init__(self, code: MediaFailure) -> None:
        super().__init__(code.value)
        self.code = code


def _encode(image: Image.Image, longest: int, quality: int) -> bytes:
    scaled = image.copy()
    scaled.thumbnail((longest, longest), Image.Resampling.LANCZOS)
    clean = Image.new("RGB", scaled.size)  # a new image: no info, exif or icc_profile carried
    clean.paste(scaled)
    out = io.BytesIO()
    clean.save(out, format=JPEG, quality=quality, optimize=True)
    return out.getvalue()


def render(data: bytes, settings: Settings) -> Mapping[Rendition, bytes]:
    """The renditions of the JPEG ``data``; ``ImageRefused`` when it cannot be one."""
    try:
        with Image.open(io.BytesIO(data)) as opened:
            if opened.format not in JPEG_FORMATS:
                raise ImageRefused(MediaFailure.NOT_AN_IMAGE)
            width, height = opened.size
            if not fits_pixel_cap(width, height, settings):
                raise ImageRefused(MediaFailure.TOO_MANY_PIXELS)
            upright = ImageOps.exif_transpose(opened)
            rgb = upright.convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError):
        raise ImageRefused(MediaFailure.NOT_AN_IMAGE) from None
    return {
        rendition: _encode(rgb, rendition_px(rendition, settings), settings.snap_jpeg_quality)
        for rendition in Rendition
    }
