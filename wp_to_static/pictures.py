"""Point the pages at WebP copies of their pictures, with a small size added.

WordPress keeps pictures in the format they were uploaded in, and photos saved
as PNG are about ten times heavier than they need to be. Its smallest file that
keeps the picture's shape is 720 px, while lists and galleries show 220 to 460.

Only `src` and `srcset` of <img> in pages are changed. Links to the full
picture, og:image, structured data and the feeds keep the original files, which
stay in the site.

A converted file is kept in the repo's .webp-cache/ under the checksum of its
source, because the output tree is wiped on every build and converting the
whole site takes minutes.
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from PIL import Image, ImageOps

from .config import Config

QUALITY = 82
SMALL_WIDTH = 480
# One at a time: a 12-megapixel photo takes about 0.5 GB while it is converted.
WORKERS = 1
# Part of the cache key: change it when the conversion below changes.
RECIPE = f"2-q{QUALITY}"

IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
SRC_RE = re.compile(r'(\ssrc=")([^"]+)(")', re.I)
SRCSET_RE = re.compile(r'(\ssrcset=")([^"]+)(")', re.I)
CANDIDATE_RE = re.compile(r"([^\s,]\S*)\s+(\d+)w")
PICTURE_RE = re.compile(r"^/(?!/)[^?#]+\.(?:png|jpe?g)$", re.I)


@dataclass
class PictureStats:
    converted: int = 0
    cached: int = 0
    kept: int = 0
    before: int = 0
    after: int = 0
    failed: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"{self.converted} converted, {self.cached} from the cache, "
            f"{self.kept} kept as they are, "
            f"{self.before / 1e6:.1f} -> {self.after / 1e6:.1f} MB"
        )


def encode(source: Path, width: int | None) -> bytes:
    """The picture as WebP, scaled down to `width` if one is given."""
    with Image.open(source) as opened:
        # Phones save photos as MPO, a JPG with an extra picture behind the first.
        if getattr(opened, "is_animated", False) and opened.format != "MPO":
            raise ValueError("animated")
        if opened.mode.startswith(("I", "F")) or opened.mode in ("CMYK", "YCCK", "LAB"):
            raise ValueError(f"colours of the type {opened.mode} would change")
        is_png = opened.format == "PNG"
        profile = opened.info.get("icc_profile")
        if profile and profile[16:20] != b"RGB ":
            profile = None  # a greyscale profile does not fit the RGB copy
        # The copy carries no EXIF, so a rotation stored there is carried out.
        image = ImageOps.exif_transpose(opened)
        has_alpha = "A" in image.getbands() or "transparency" in image.info
        image = image.convert("RGBA" if has_alpha else "RGB")
    if width is not None:
        height = max(1, round(image.height * width / image.width))
        image = image.resize((width, height), Image.Resampling.LANCZOS)

    def save(**options) -> bytes:
        out = io.BytesIO()
        image.save(out, "WEBP", icc_profile=profile, method=4, **options)
        return out.getvalue()

    lossy = save(quality=QUALITY)
    if is_png:
        # Screenshots and drawings are often as small without any loss, and
        # their text then stays sharp.
        lossless = save(lossless=True, quality=60)
        if len(lossless) <= len(lossy) * 1.2:
            return lossless
    return lossy


def is_whole(path: Path) -> bool:
    """Whether the file is a WebP of the length its own header states."""
    try:
        with path.open("rb") as handle:
            head = handle.read(12)
        return (
            head[:4] == b"RIFF"
            and head[8:] == b"WEBP"
            and int.from_bytes(head[4:8], "little") + 8 == path.stat().st_size
        )
    except OSError:
        return False


def cached_copy(cfg: Config, source: Path, width: int | None, stats: PictureStats) -> Path:
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    target = cfg.picture_cache / f"{digest}-{RECIPE}-{width or 'full'}.webp"
    if is_whole(target):
        stats.cached += 1
        return target
    data = encode(source, width)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Written beside the target and renamed, so that a build that is stopped
    # halfway never leaves a broken file in the cache.
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())  # or a power cut could leave an empty file under the final name
    Path(handle.name).chmod(0o664)
    Path(handle.name).replace(target)
    stats.converted += 1
    return target


def _split(value: str) -> list[tuple[str, int]]:
    return [(url, int(width)) for url, width in CANDIDATE_RE.findall(value)]


def _small_url(url: str) -> str:
    # The whole name, so that a.png and a.jpg never share a file.
    return f"{url}-{SMALL_WIDTH}w.webp"


def _small_source(candidates: list[tuple[str, int]]) -> str | None:
    """The file to scale down from: the smallest that is at least twice as wide, or the widest."""
    wider = sorted((w, u) for u, w in candidates if w > SMALL_WIDTH and PICTURE_RE.match(u))
    if not wider or any(w <= SMALL_WIDTH and w >= SMALL_WIDTH * 0.8 for _, w in candidates):
        return None
    return next((u for w, u in wider if w >= 2 * SMALL_WIDTH), wider[-1][1])


def _wanted(html: str) -> dict[str, tuple[str, int | None]]:
    """New address -> (original address, width) for every picture the page shows."""
    wanted: dict[str, tuple[str, int | None]] = {}
    for tag in IMG_RE.findall(html):
        src = SRC_RE.search(tag)
        srcset = SRCSET_RE.search(tag)
        candidates = _split(srcset[2]) if srcset else []
        for url in ([src[2]] if src else []) + [u for u, _ in candidates]:
            if PICTURE_RE.match(url):
                wanted[f"{url}.webp"] = (url, None)
        small = _small_source(candidates)
        if small:
            wanted[_small_url(small)] = (small, SMALL_WIDTH)
    return wanted


def rewrite_page(html: str, made: set[str]) -> str:
    """Use the copies in `made`; any other picture keeps its original address."""

    def swap(url: str) -> str:
        return f"{url}.webp" if f"{url}.webp" in made else url

    def fix(match: re.Match[str]) -> str:
        tag = SRC_RE.sub(lambda m: m[1] + swap(m[2]) + m[3], match[0], count=1)

        def fix_srcset(m: re.Match[str]) -> str:
            candidates = _split(m[2])
            if not candidates:
                return m[0]
            parts = [f"{swap(url)} {width}w" for url, width in candidates]
            small = _small_source(candidates)
            if small and _small_url(small) in made:
                parts.append(f"{_small_url(small)} {SMALL_WIDTH}w")
            return m[1] + ", ".join(parts) + m[3]

        return SRCSET_RE.sub(fix_srcset, tag, count=1)

    return IMG_RE.sub(fix, html)


def convert_tree(cfg: Config) -> PictureStats:
    stats = PictureStats()
    pages = {p: p.read_text(encoding="utf-8", errors="replace") for p in sorted(cfg.site_dir.rglob("*.html"))}
    wanted: dict[str, tuple[str, int | None]] = {}
    for html in pages.values():
        wanted.update(_wanted(html))

    def make(item: tuple[str, tuple[str, int | None]]) -> str | None:
        address, (original, width) = item
        # Any fault keeps the original picture. Pillow raises many kinds of errors
        # on damaged files, and none of them may stop a scheduled post.
        try:
            source = cfg.site_dir / unquote(original).lstrip("/")
            copy = cached_copy(cfg, source, width, stats)
            size, new = source.stat().st_size, copy.stat().st_size
            if new >= size:
                stats.kept += 1
                return None
            # copy2 keeps the time stamp, so rsync does not send the file again.
            shutil.copy2(copy, cfg.site_dir / unquote(address).lstrip("/"))
        except Exception as exc:
            stats.failed.append(f"{original}: {type(exc).__name__}: {exc}")
            return None
        if width is None:
            stats.before += size
            stats.after += new
        return address

    with ThreadPoolExecutor(WORKERS) as pool:
        made = {address for address in pool.map(make, wanted.items()) if address}
    for path, html in pages.items():
        new = rewrite_page(html, made)
        if new != html:
            path.write_text(new, encoding="utf-8")
    return stats
