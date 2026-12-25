"""Take the GPS position out of every picture and video before it is published.

Phones store where a photo was taken, in EXIF, in XMP or, for videos, as text.
The position is overwritten in place: nothing is decoded, converted or moved, so
the picture, its rotation and its colours stay exactly as they were. WordPress
keeps its originals; only the copies in the output tree are changed.

`position_in` checks the result in another way than `clean` removes it, and the
build is not published if it finds anything.
"""

from __future__ import annotations

import os
import re
import warnings
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from .config import Config

MEDIA = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".heic", ".heif",
    ".tif", ".tiff", ".dng", ".mp4", ".mov", ".m4v", ".3gp", ".webm",
}
GPS_TAG = 0x8825
# The start of an EXIF block, in either byte order. A file can hold several:
# phones put a second picture, with its own EXIF, behind the first.
TIFF_RE = re.compile(rb"II\*\x00|MM\x00\*")
XMP_RE = re.compile(
    rb"""[\w-]+:GPS\w+\s*=\s*(?:"[^"<]{0,300}"|'[^'<]{0,300}')"""
    rb"""|<([\w-]+:GPS\w+)\b[^>]{0,300}>.{0,2000}?</\1\s*>""",
    re.I | re.S,
)
# ISO 6709, as videos store it: +12.3456+012.3456/. Android leaves out the zero in 012.
VIDEO_RE = re.compile(rb"[+-]\d{1,2}\.\d{3,}[+-]\d{1,3}\.\d{3,}(?:[+-]\d+(?:\.\d+)?)?")


@dataclass
class PositionStats:
    files: int = 0
    cleaned: int = 0
    left: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return f"removed from {self.cleaned} of {self.files} pictures and videos, {len(self.left)} still have one"


def _clear_exif(data: bytearray, start: int) -> None:
    """Empty the GPS block of the EXIF that begins at `start`."""
    order = "little" if data[start : start + 1] == b"I" else "big"

    def number(at: int, size: int) -> int:
        return int.from_bytes(data[start + at : start + at + size], order)

    def entries(ifd: int) -> list[int]:
        return [ifd + 2 + 12 * i for i in range(number(ifd, 2))]

    # Bytes that only happen to look like EXIF are ruled out by the checks below.
    ifd = number(4, 4)
    if not 8 <= ifd < 1 << 20 or number(ifd, 2) > 500:
        return
    for entry in entries(ifd):
        if number(entry, 2) != GPS_TAG or number(entry + 2, 2) not in (4, 13) or number(entry + 4, 4) != 1:
            continue
        gps = number(entry + 8, 4)
        fields = entries(gps) if number(gps, 2) <= 64 else []
        if start + gps + 2 + 12 * len(fields) > len(data) or not all(number(f, 2) <= 0x1F and 1 <= number(f + 2, 2) <= 13 for f in fields):
            continue
        for f in fields:
            size = number(f + 4, 4) * (0, 1, 1, 2, 4, 8, 1, 1, 2, 4, 8, 4, 8, 4)[number(f + 2, 2)]
            at = start + number(f + 8, 4)
            if 4 < size <= 4096 and at + size <= len(data):
                data[at : at + size] = bytes(size)
        length = 2 + 12 * len(fields)
        data[start + gps : start + gps + length] = bytes(length)


def _repair_png(data: bytearray) -> None:
    """Every part of a PNG carries a checksum, which has to match again."""
    at = 8
    while at + 12 <= len(data):
        end = at + 8 + int.from_bytes(data[at : at + 4], "big")
        if end + 4 > len(data):
            return
        data[end : end + 4] = zlib.crc32(data[at + 4 : end]).to_bytes(4, "big")
        at = end + 4


def clean(original: bytes) -> bytes:
    """The same file, of the same length, without a position."""
    data = bytearray(original)
    for match in TIFF_RE.finditer(original):
        _clear_exif(data, match.start())
    data = bytearray(XMP_RE.sub(lambda m: b" " * len(m[0]), data))
    data = bytearray(VIDEO_RE.sub(lambda m: re.sub(rb"\d", b"0", m[0]), data))
    if data != original and original.startswith(b"\x89PNG"):
        _repair_png(data)
    return bytes(data)


def position_in(path: Path) -> str | None:
    """Where the file still holds a position, or None."""
    data = path.read_bytes()
    if any(re.search(rb"[1-9]", m[0]) for m in VIDEO_RE.finditer(data)):
        return "video"
    texts = [data]
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # Pillow's remarks on odd EXIF
            with Image.open(path) as image:
                gps = image.getexif().get_ifd(GPS_TAG)
                if any(gps.get(tag) for tag in (2, 4, 20, 22)):  # own and destination latitude, longitude
                    return "EXIF"
                texts += [v if isinstance(v, bytes) else str(v).encode() for v in image.info.values()]
    except Exception:
        pass  # not a picture Pillow knows, such as a video; the raw bytes are still searched
    return "XMP" if any(re.search(rb":GPS(Latitude|Longi?tude|Position)", t, re.I) for t in texts) else None


def clean_tree(cfg: Config) -> PositionStats:
    stats = PositionStats()
    for path in sorted(cfg.site_dir.rglob("*")):
        if path.suffix.lower() not in MEDIA or not path.is_file():
            continue
        stats.files += 1
        original = path.read_bytes()
        cleaned = clean(original)
        if cleaned != original:
            before = path.stat()
            path.write_bytes(cleaned)
            # The size is the same, so rsync would take the file for unchanged.
            # Always one second more than WordPress's own time, so that it is
            # sent once and not on every build.
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000_000))
            stats.cleaned += 1
        where = position_in(path)
        if where:
            stats.left.append(f"{path.relative_to(cfg.site_dir)} ({where})")
    return stats
