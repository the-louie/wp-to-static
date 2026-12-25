"""Take the GPS position out of every picture and video before it is published.

Phones store where a photo was taken, in EXIF, in XMP or, for videos, as text.
The position is overwritten in place: nothing is decoded, converted or moved, so
the picture, its rotation and its colours stay exactly as they were. WordPress
keeps its originals; only the copies in the output tree are changed.

`clean` writes only inside the metadata blocks of a file, never in the picture
itself. If a block still holds a position after the careful way, the whole block
is emptied and only the rotation is kept.

`position_in` checks the result with a reader of its own that looks wider than
`clean` does, and the build is not published if it finds anything.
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

# Raise this with every change of `clean`: it becomes the time stamp of the
# cleaned files, and rsync sends them again only when that changes.
VERSION = 2

MEDIA = {
    ".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".webp", ".gif", ".avif", ".heic", ".heif",
    ".tif", ".tiff", ".dng", ".mp4", ".mov", ".m4v", ".3gp", ".webm",
}
GPS_TAG, ROTATION_TAG = 0x8825, 0x0112
PNG_START = b"\x89PNG\r\n\x1a\n"
PNG_TEXT = (b"tEXt", b"zTXt", b"iTXt")
# A metadata block in a JPG. Phones put a second picture, with blocks of its
# own, behind the first, so the whole file is searched.
JPG_BLOCK_RE = re.compile(rb"\xff\xe1(..)(?:Exif\x00\x00|http://ns\.adobe\.com/xmp/extension/\x00|http://ns\.adobe\.com/xap/1\.0/\x00)", re.S)
TIFF_RE = re.compile(rb"II\*\x00|MM\x00\*")
XMP_RE = re.compile(
    rb"""(?<![\w-])[\w-]{1,40}:GPS\w{1,40}\s{0,9}=\s{0,9}(?:"[^"<]{0,300}"|'[^'<]{0,300}')"""
    rb"""|<([\w-]{1,40}:GPS\w{1,40})\b[^>]{0,300}(?<!/)>.{0,2000}?</\1\s{0,9}>""",
    re.I | re.S,
)
# What counts as a position in text, whatever the notation around it.
TEXT_RE = re.compile(rb"(?:GPS(?:Latitude|Longi?tude|Position|Coordinates)|geo:lat|geo:long)(?!Ref)[^<>\d]{0,40}>?[^<>\d]{0,20}\d", re.I)
# ISO 6709, as videos store it: +12.3456+012.3456/. Android leaves out the zero in 012.
VIDEO_RE = re.compile(rb"[+-]\d{1,7}\.\d{2,}[+-]\d{1,7}\.\d{2,}(?:[+-]\d+(?:\.\d+)?)?")
ATOM_RE = re.compile(rb"(....)(\xa9xyz|loci)", re.S)


@dataclass
class PositionStats:
    files: int = 0
    cleaned: int = 0
    left: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return f"removed from {self.cleaned} of {self.files} pictures and videos, {len(self.left)} still have one"


class _Exif:
    """The bare structure of an EXIF block: numbers, and the entries of its lists."""

    def __init__(self, data: bytes | bytearray, start: int = 0) -> None:
        self.data, self.start = data, start
        self.order = "little" if data[start : start + 1] == b"I" else "big"

    def number(self, at: int, size: int) -> int:
        at += self.start
        return int.from_bytes(self.data[at : at + size], self.order)

    def entries(self, at: int, most: int = 500) -> list[int]:
        count = self.number(at, 2)
        whole = self.start + at + 2 + 12 * count <= len(self.data)
        return [at + 2 + 12 * i for i in range(count)] if whole and count <= most else []

    def lists(self) -> list[int]:
        """The main list and those chained to it, such as the thumbnail's."""
        found, at = [], self.number(4, 4)
        while at >= 8 and at not in found and len(found) < 8 and self.entries(at):
            found.append(at)
            at = self.number(at + 2 + 12 * self.number(at, 2), 4)
        return found

    def value(self, entry: int) -> int:
        return self.number(entry + 8, 2 if self.number(entry + 2, 2) == 3 else 4)

    def find(self, tag: int) -> list[int]:
        return [e for at in self.lists() for e in self.entries(at) if self.number(e, 2) == tag]

    def has_position(self) -> bool:
        return any(
            self.start + self.value(e) + 2 <= len(self.data) and self.number(self.value(e), 2) > 0
            for e in self.find(GPS_TAG)
        )


SIZES = (0, 1, 1, 2, 4, 8, 1, 1, 2, 4, 8, 4, 8, 4)


def _clean_exif(block: bytes) -> bytes:
    """An EXIF block of the same length, without its GPS lists."""
    out = bytearray(block)
    exif = _Exif(block)
    for pointer in exif.find(GPS_TAG):
        gps = exif.value(pointer)
        for entry in exif.entries(gps, 64):
            kind = exif.number(entry + 2, 2)
            size = exif.number(entry + 4, 4) * (SIZES[kind] if kind < len(SIZES) else 0)
            at = exif.value(entry)
            if 4 < size <= 4096 and at + size <= len(block):
                out[at : at + size] = bytes(size)
        length = 2 + 12 * len(exif.entries(gps, 64))
        if gps >= 8 and gps + length <= len(block):
            out[gps : gps + length] = bytes(length)
    if not _Exif(out).has_position():
        return bytes(out)
    # Something in it is odd. Only the rotation is worth keeping.
    turn = next((exif.value(e) for e in exif.find(ROTATION_TAG)), 1)
    small = b"MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01" + (turn & 0xFF).to_bytes(2, "big") + bytes(6)
    return small.ljust(len(block), b"\0") if len(block) >= len(small) else bytes(len(block))


def _clean_text(block: bytes) -> bytes:
    out = XMP_RE.sub(lambda m: b" " * len(m[0]), block)
    return b" " * len(block) if _text_has_position(out) else out


def _text_has_position(text: bytes) -> bool:
    # Without the zero bytes, UTF-16 reads like plain text.
    return bool(TEXT_RE.search(text) or TEXT_RE.search(text.replace(b"\0", b"")))


def _clean_block(block: bytes) -> bytes:
    return _clean_exif(block) if TIFF_RE.match(block) else _clean_text(block)


def _png_chunks(data: bytes) -> list[tuple[bytes, int, int]]:
    """Name, start and end of every part of a PNG, up to its end mark."""
    chunks, at = [], len(PNG_START)
    while at + 12 <= len(data):
        end = at + 8 + int.from_bytes(data[at : at + 4], "big")
        if end + 4 > len(data):
            break
        chunks.append((data[at + 4 : at + 8], at + 8, end))
        if chunks[-1][0] == b"IEND":
            break
        at = end + 4
    return chunks


def _png_text(chunk: bytes) -> bytes:
    """The text of a PNG part, unpacked where it is packed or written as hex."""
    text = chunk
    for start in {m.end() for m in re.finditer(rb"\0", chunk[:300])}:
        try:
            text += b"\n" + zlib.decompressobj().decompress(chunk[start:], 20_000_000)
        except zlib.error:
            pass
    for hexed in re.findall(rb"(?:[0-9a-fA-F]{2}\s*){40,}", text):
        text += b"\n" + bytes.fromhex(hexed.decode())
    return text


def _png_text_has_position(chunk: bytes) -> bool:
    text = _png_text(chunk)
    return _text_has_position(text) or any(_Exif(text, m.start()).has_position() for m in TIFF_RE.finditer(text))


def _clean_png(data: bytes) -> bytes:
    out = bytearray(data)
    for name, start, end in _png_chunks(data):
        chunk = data[start:end]
        if name == b"eXIf":
            chunk = _clean_exif(chunk)
        elif name in PNG_TEXT and _png_text_has_position(chunk):
            chunk = _clean_text(chunk)
            if _png_text_has_position(chunk):  # packed, so it can't be overwritten in part
                name, chunk = b"tEXt", b"Comment\0".ljust(end - start, b" ")[: end - start]
        if chunk != data[start:end]:
            out[start - 4 : end] = name + chunk
            out[end : end + 4] = zlib.crc32(name + chunk).to_bytes(4, "big")
    return bytes(out)


def _clean_atom(match: re.Match[bytes], data: bytes) -> tuple[int, int]:
    size = int.from_bytes(match[1], "big")
    return (match.end(), match.start() + size) if 8 < size <= 512 and match.start() + size <= len(data) else (0, 0)


def clean(data: bytes) -> bytes:
    """The same file, of the same length, without a position."""
    if data.startswith(PNG_START):
        return _clean_png(data)
    out = bytearray(data)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        at = 12
        while at + 8 <= len(data):
            end = at + 8 + int.from_bytes(data[at + 4 : at + 8], "little")
            if data[at : at + 4] in (b"EXIF", b"XMP ") and end <= len(data):
                skip = 6 if data[at + 8 : at + 14] == b"Exif\0\0" else 0
                out[at + 8 + skip : end] = _clean_block(data[at + 8 + skip : end])
            at = end + end % 2
        return bytes(out)
    for match in JPG_BLOCK_RE.finditer(data):
        end = match.start() + 2 + int.from_bytes(match[1], "big")
        if match.end() < end <= len(data):
            out[match.end() : end] = _clean_block(data[match.end() : end])
    for match in ATOM_RE.finditer(data):
        start, end = _clean_atom(match, data)
        out[start:end] = bytes(end - start)
    return VIDEO_RE.sub(lambda m: re.sub(rb"\d", b"0", m[0]), bytes(out))


def position_in(path: Path) -> str | None:
    """Where the file still holds a position, or None."""
    data = path.read_bytes()
    if any(re.search(rb"[1-9]", m[0]) for m in VIDEO_RE.finditer(data)):
        return "video"
    for match in ATOM_RE.finditer(data):
        start, end = _clean_atom(match, data)
        if any(data[start:end]):
            return "video"
    if any(_Exif(data, m.start()).has_position() for m in TIFF_RE.finditer(data)):
        return "EXIF"
    if _text_has_position(data):
        return "XMP"
    if data.startswith(PNG_START) and any(
        _png_text_has_position(data[start:end]) for name, start, end in _png_chunks(data) if name in PNG_TEXT
    ):
        return "text in the PNG"
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # Pillow's remarks on odd EXIF
            with Image.open(path) as image:
                gps = image.getexif().get_ifd(GPS_TAG)
    except Exception:
        return None  # not a picture Pillow can read; the searches above are done
    return "EXIF" if any(gps.get(tag) for tag in (2, 4, 20, 22)) else None  # own and destination latitude, longitude


def clean_tree(cfg: Config) -> PositionStats:
    stats = PositionStats()
    for path in sorted(cfg.site_dir.rglob("*")):
        if path.suffix.lower() not in MEDIA or not path.is_file():
            continue
        stats.files += 1
        try:
            original = path.read_bytes()
            cleaned = clean(original)
            if cleaned != original:
                before = path.stat()
                path.write_bytes(cleaned)
                # The size is the same, so rsync would take the file for unchanged.
                # Always the same seconds more than WordPress's own time, so that
                # it is sent once and not on every build.
                os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + VERSION * 1_000_000_000))
                stats.cleaned += 1
            where = position_in(path)
        except Exception as exc:
            where = f"could not be checked: {type(exc).__name__}: {exc}"
        if where:
            stats.left.append(f"{path.relative_to(cfg.site_dir)} ({where})")
    return stats
