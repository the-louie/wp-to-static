"""No published picture or video may show where it was taken. All positions here are made up."""

import io
import os
import struct
import zlib
from dataclasses import replace

import pytest
from PIL import Image, PngImagePlugin

from wp_to_static import positions
from wp_to_static.positions import clean, clean_tree, position_in

LATITUDE, LONGITUDE = (12.0, 34.0, 56.78), (98.0, 76.0, 54.32)
XMP_ATTRIBUTES = b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:Description exif:GPSLatitude="12,34.5N" exif:GPSLongitude=\'98,7.6E\' tiff:Make="phone"/></x:xmpmeta>'
XMP_ELEMENTS = b"<x:xmpmeta><exif:GPSLatitude>12,34.5N</exif:GPSLatitude><drone-dji:GpsLongtitude>98.76</drone-dji:GpsLongtitude><tiff:Make>phone</tiff:Make></x:xmpmeta>"


def exif(endian: str = "<", rotation: int = 6) -> Image.Exif:
    block = Image.Exif()
    block.endian = endian
    block[0x010F] = "phone"
    block[0x0112] = rotation
    block.get_ifd(0x8825).update({1: "N", 2: LATITUDE, 3: "E", 4: LONGITUDE, 29: "2020:01:02"})
    return block


def file(kind: str, **save) -> bytes:
    out = io.BytesIO()
    Image.effect_noise((60, 40), 50).convert("RGB").save(out, kind, **save)
    return out.getvalue()


@pytest.fixture
def place(tmp_path):
    def write(data: bytes, name: str = "a.jpg"):
        path = tmp_path / name
        path.write_bytes(data)
        return path
    return write


def same_picture(a: bytes, b: bytes) -> bool:
    return Image.open(io.BytesIO(a)).convert("RGB").tobytes() == Image.open(io.BytesIO(b)).convert("RGB").tobytes()


@pytest.mark.parametrize("endian", ["<", ">"])
@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
def test_the_exif_position_goes_and_the_rest_stays(place, kind, endian):
    original = file(kind, exif=exif(endian))
    assert position_in(place(original)) == "EXIF"
    cleaned = clean(original)
    assert position_in(place(cleaned)) is None
    assert len(cleaned) == len(original) and same_picture(original, cleaned)
    left = Image.open(io.BytesIO(cleaned)).getexif()
    assert (left[0x010F], left[0x0112]) == ("phone", 6)
    assert not left.get_ifd(0x8825)
    for seconds in ((2839, 50), (1358, 25)):  # 56.78 and 54.32 as EXIF stores them
        assert struct.pack(endian + "II", *seconds) in original
        assert struct.pack(endian + "II", *seconds) not in cleaned, "only the pointer to the position is gone"


@pytest.mark.parametrize("packet", [XMP_ATTRIBUTES, XMP_ELEMENTS])
def test_the_xmp_position_goes_and_the_rest_stays(place, packet):
    original = file("JPEG", xmp=packet)
    assert position_in(place(original)) == "XMP"
    cleaned = clean(original)
    assert position_in(place(cleaned)) is None
    assert b"12,34.5" not in cleaned and b"98" not in cleaned[cleaned.index(b"<x:xmpmeta") : cleaned.index(b"</x:xmpmeta")]
    assert b"phone" in cleaned and len(cleaned) == len(original)


def test_a_second_picture_behind_the_first_is_cleaned_too():
    original = file("JPEG", exif=exif()) + file("JPEG", exif=exif())
    seconds = struct.pack("<II", 2839, 50)
    assert (original.count(seconds), clean(original).count(seconds)) == (2, 0)


@pytest.mark.parametrize("text", [b"+12.3456+098.7654/", b"+12.3456+98.7654/", b"-1.23456-8.76543+123.4/"])
def test_the_position_of_a_video_goes(place, text):
    original = b"\0\0\0\x18ftypmp42" + os.urandom(50) + b"\xa9xyz\0\x12\x15\xc7" + text + b"\0\0"
    assert position_in(place(original, "a.mp4")) == "video"
    cleaned = clean(original)
    assert position_in(place(cleaned, "a.mp4")) is None
    assert len(cleaned) == len(original) and b"12.3" not in cleaned


def test_a_png_keeps_valid_checksums():
    cleaned = clean(file("PNG", exif=exif()))
    at = 8
    while at < len(cleaned):
        end = at + 8 + int.from_bytes(cleaned[at : at + 4], "big")
        assert int.from_bytes(cleaned[end : end + 4], "big") == zlib.crc32(cleaned[at + 4 : end])
        at = end + 4


@pytest.mark.parametrize("data", [
    b"", b"II*\0", b"MM\0*\xff\xff\xff\xff", b"II*\0\x08\0\0\0\xff\xff", b"II*\0\x08\0\0\0\x01\0\x25\x88\x04\0\x01\0\0\0\xff\xff\0\0",
    b"\x89PNG\r\n\x1a\n\xff\xff\xff\xff", b"exif:GPSLatitude=", b"+12.3+45.6",
])
def test_broken_or_unrelated_bytes_are_left_alone(data):
    assert clean(data) == data


def test_random_bytes_that_look_like_exif_are_left_alone():
    """A pointer to a block that is not a GPS block must not lead to overwriting the picture."""
    no_gps_tag = b"\x99\x99" + b"\x04\0" + b"\x01\0\0\0" + bytes(4)
    data = b"II*\0\x08\0\0\0\x01\0\x25\x88\x04\0\x01\0\0\0\x20\0\0\0" + bytes(10) + b"\x02\0" + no_gps_tag * 2 + bytes(40)
    assert clean(data) == data


def test_a_file_without_a_position_is_not_changed(place):
    plain = Image.Exif()
    plain[0x0112] = 6
    original = file("JPEG", exif=plain)
    assert clean(original) == original
    assert position_in(place(original)) is None


@pytest.fixture
def tree(cfg, tmp_path):
    cfg = replace(cfg, repo_dir=tmp_path)
    (cfg.site_dir / "content").mkdir(parents=True)
    return cfg


def test_a_cleaned_file_gets_a_new_time_once_so_that_it_is_uploaded(tree):
    """The size is the same, and rsync compares only size and time."""
    path, other = tree.site_dir / "content/a.JPG", tree.site_dir / "content/b.jpg"
    for _ in range(2):  # every build starts from WordPress's file and time
        path.write_bytes(file("JPEG", exif=exif()))
        other.write_bytes(file("JPEG"))
        for p in (path, other):
            os.utime(p, (1_000_000, 1_000_000))
        stats = clean_tree(tree)
        assert (stats.files, stats.cleaned, stats.left) == (2, 1, [])
        assert (path.stat().st_mtime, other.stat().st_mtime) == (1_000_001, 1_000_000)


def hidden_position() -> bytes:
    """XMP that is compressed in a PNG: found by the check, but out of reach for overwriting in place."""
    info = PngImagePlugin.PngInfo()
    info.add_itxt("XML:com.adobe.xmp", XMP_ELEMENTS.decode(), zip=True)
    return file("PNG", pnginfo=info)


def test_a_position_that_cannot_be_removed_stops_the_upload(tree, capsys, monkeypatch):
    from test_pipeline import make_args
    from wp_to_static import publish
    from wp_to_static.__main__ import build

    monkeypatch.setattr(publish, "upload", lambda *a, **k: pytest.fail("uploaded"))
    (tree.site_dir / "content/a.png").write_bytes(hidden_position())
    assert build(tree, {"positions", "upload"}, make_args()) == 1
    out = capsys.readouterr()
    assert "content/a.png (XMP)" in out.out + out.err


def test_the_build_removes_positions(tree, capsys):
    from test_pipeline import make_args
    from wp_to_static.__main__ import STAGES, build

    path = tree.site_dir / "content/a.jpg"
    path.write_bytes(file("JPEG", exif=exif()))
    (tree.site_dir / "content/notes.txt").write_bytes(b"+12.3456+098.7654")
    assert build(tree, {"positions"}, make_args()) == 0
    assert position_in(path) is None
    assert "removed from 1 of 1" in capsys.readouterr().out
    assert STAGES.index("pictures") < STAGES.index("positions") < STAGES.index("upload")
