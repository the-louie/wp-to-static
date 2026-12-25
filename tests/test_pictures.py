"""The WebP stage: which addresses change in a page, which files are made, and what happens when a picture can't be converted."""

import io
import os
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from wp_to_static import pictures
from wp_to_static.pictures import convert_tree, encode, rewrite_page


def noise(width: int, height: int, mode: str = "RGB") -> Image.Image:
    """A picture that compresses badly as PNG, as a photo does."""
    size = width * height * len(mode)
    return Image.frombytes(mode, (width, height), os.urandom(size)).resize((width, height))


def photo(width: int, height: int) -> Image.Image:
    return noise(max(1, width // 8), max(1, height // 8)).resize((width, height), Image.Resampling.BICUBIC)


@pytest.fixture
def site(cfg, tmp_path):
    cfg = replace(cfg, repo_dir=tmp_path)
    (cfg.site_dir / "content").mkdir(parents=True)

    def page(html: str) -> Path:
        path = cfg.site_dir / "index.html"
        path.write_text(html, encoding="utf-8")
        return path

    def picture(name: str, width: int, height: int = 0, **save) -> Path:
        path = cfg.site_dir / "content" / name
        photo(width, height or width // 2).save(path, **save)
        return path

    return cfg, page, picture


def img(*sizes: int, name: str = "a", ext: str = "png") -> str:
    """An <img> as WordPress writes it: the widest file first, the others with their size in the name."""
    urls = [f"/content/{name}{'' if i == 0 else f'-{w}x{w // 2}'}.{ext}" for i, w in enumerate(sizes)]
    srcset = ", ".join(f"{u} {w}w" for u, w in zip(urls, sizes))
    return f'<img src="{urls[0]}" srcset="{srcset}" sizes="680px" alt="x">'


def test_src_and_srcset_point_at_copies_that_exist(site):
    cfg, page, picture = site
    picture("a.png", 1600), picture("a-720x360.png", 720)
    path = page(img(1600, 720))
    stats = convert_tree(cfg)
    html = path.read_text()
    assert html == (
        '<img src="/content/a.png.webp" srcset="/content/a.png.webp 1600w, /content/a-720x360.png.webp 720w, '
        '/content/a.png-480w.webp 480w" sizes="680px" alt="x">'
    )
    for url in ("a.png.webp", "a-720x360.png.webp", "a.png-480w.webp"):
        assert Image.open(cfg.site_dir / "content" / url).format == "WEBP"
    assert Image.open(cfg.site_dir / "content/a.png-480w.webp").size == (480, 240)
    assert (stats.converted, stats.cached, stats.kept, stats.failed) == (3, 0, 0, [])
    assert stats.after < stats.before


def test_links_share_pictures_and_feeds_keep_the_originals(site):
    cfg, page, picture = site
    original = picture("a.png", 1600).read_bytes()
    head = '<meta property="og:image" content="https://louie.se/content/a.png"><a href="/content/a.png">'
    path = page(head + '<img src="/content/a.png"></a>')
    feed = cfg.site_dir / "feed.xml"
    feed.write_text('<img src="/content/a.png">')
    convert_tree(cfg)
    assert path.read_text() == head + '<img src="/content/a.png.webp"></a>'
    assert feed.read_text() == '<img src="/content/a.png">'
    assert (cfg.site_dir / "content/a.png").read_bytes() == original


@pytest.mark.parametrize("tag", [
    '<img src="https://example.com/a.png">',
    '<img src="//example.com/a.png">',
    '<img src="//content/a.png">',  # a server called "content", not our folder
    '<img src="data:image/png;base64,AAAA">',
    '<img src="/content/a.svg">',
    '<img src="/content/a.gif">',
    '<img src="/content/a.png?x=1">',
    '<img data-src="/content/a.png">',
    '<img src="/content/a.gif" srcset="broken">',
    "<img>",
])
def test_everything_else_is_left_alone(site, tag):
    cfg, page, picture = site
    picture("a.png", 600)
    path = page(tag)
    stats = convert_tree(cfg)
    assert path.read_text() == tag
    assert (stats.converted, stats.failed) == (0, [])


def test_a_picture_that_cannot_be_read_keeps_its_address_and_is_reported(site):
    cfg, page, picture = site
    picture("good.jpg", 600, quality=95)
    (cfg.site_dir / "content/bad.png").write_bytes(b"not a picture")
    path = page('<img src="/content/bad.png"><img src="/content/good.jpg">')
    stats = convert_tree(cfg)
    assert path.read_text() == '<img src="/content/bad.png"><img src="/content/good.jpg.webp">'
    assert len(stats.failed) == 1 and stats.failed[0].startswith("/content/bad.png: ")


def test_a_truncated_picture_is_reported_not_published_half(site):
    cfg, page, picture = site
    whole = picture("a.jpg", 800, quality=95)
    whole.write_bytes(whole.read_bytes()[:2000])
    path = page('<img src="/content/a.jpg">')
    assert len(convert_tree(cfg).failed) == 1
    assert path.read_text() == '<img src="/content/a.jpg">'


def test_an_animation_is_not_flattened(site):
    cfg, page, _ = site
    frames = [photo(300, 200) for _ in range(3)]
    frames[0].save(cfg.site_dir / "content/a.png", save_all=True, append_images=frames[1:])
    path = page('<img src="/content/a.png">')
    assert convert_tree(cfg).failed == ["/content/a.png: ValueError: animated"]
    assert path.read_text() == '<img src="/content/a.png">'


def test_a_copy_that_is_not_smaller_is_not_used(site):
    cfg, page, picture = site
    picture("a.jpg", 600, quality=5)
    path = page('<img src="/content/a.jpg">')
    stats = convert_tree(cfg)
    assert stats.kept == 1
    assert path.read_text() == '<img src="/content/a.jpg">'
    assert not (cfg.site_dir / "content/a.jpg.webp").exists()


def test_the_second_build_takes_the_files_from_the_cache(site):
    cfg, page, picture = site
    picture("a.png", 1600)
    page(img(1600))
    convert_tree(cfg)
    copy = cfg.site_dir / "content/a.png.webp"
    first = copy.stat().st_mtime_ns
    copy.unlink()
    page(img(1600))
    stats = convert_tree(cfg)
    assert (stats.converted, stats.cached) == (0, 2)
    assert copy.stat().st_mtime_ns == first, "rsync must not send it again"


def test_a_picture_replaced_under_the_same_name_is_converted_again(site):
    cfg, page, picture = site
    for width in (600, 500):
        picture("a.png", width)
        page('<img src="/content/a.png">')
        convert_tree(cfg)
        assert Image.open(cfg.site_dir / "content/a.png.webp").width == width


def test_an_address_with_an_encoded_name_finds_its_file(site):
    cfg, page, picture = site
    picture("två bilder.png", 600)
    path = page('<img src="/content/tv%C3%A5%20bilder.png">')
    assert convert_tree(cfg).converted == 1
    assert path.read_text() == '<img src="/content/tv%C3%A5%20bilder.png.webp">'
    assert (cfg.site_dir / "content/två bilder.png.webp").is_file()


def test_transparency_survives():
    source = io.BytesIO()
    noise(200, 100, "RGBA").save(source, "PNG")
    copy = Image.open(io.BytesIO(encode(source, None)))
    assert copy.mode == "RGBA"
    assert copy.getchannel("A").getextrema() != (255, 255)


def test_a_drawing_keeps_every_pixel():
    drawing = Image.new("RGB", (400, 200), "white")
    drawing.paste("black", (50, 50, 60, 150))
    source = io.BytesIO()
    drawing.save(source, "PNG")
    assert Image.open(io.BytesIO(encode(source, None))).convert("RGB").tobytes() == drawing.tobytes()


def test_a_rotation_stored_beside_the_picture_is_carried_out():
    exif = Image.Exif()
    exif[0x0112] = 6  # lying on its side
    source = io.BytesIO()
    photo(400, 200).save(source, "JPEG", exif=exif)
    assert Image.open(io.BytesIO(encode(source, None))).size == (200, 400)


@pytest.mark.parametrize("widths, source", [
    ((1600, 1200, 720), 1200),  # the smallest that is at least twice as wide
    ((960, 720), 960),
    ((959, 720), 959),  # none is, so the widest
    ((481,), 481),
    ((480,), None),
    ((1600, 384), None),  # 384 is near enough to 480 to do its work
    ((1600, 383), 1600),
])
def test_what_the_small_size_is_made_from(widths, source):
    candidates = [(f"/content/a-{w}.png", w) for w in widths]
    assert pictures._small_source(candidates) == (source and f"/content/a-{source}.png")


def test_a_page_never_points_at_a_copy_that_was_not_made():
    tag = img(1600, 720)
    assert rewrite_page(tag, set()) == tag
    assert rewrite_page(tag, {"/content/a-720x360.png.webp"}) == tag.replace("x360.png 720w", "x360.png.webp 720w")


def test_the_build_converts_before_the_quotes_are_minified_away(site, capsys):
    """In the order of the real build: bake drops the quotes that this stage looks for."""
    from test_pipeline import make_args
    from wp_to_static.__main__ import build

    cfg, page, picture = site
    picture("a.png", 1600)
    (cfg.site_dir / "content/bad.png").write_bytes(b"x")
    path = page(f'<html><body>{img(1600)}<img src="/content/bad.png"></body></html>')
    assert build(cfg, {"pictures", "bake"}, make_args()) == 0
    assert path.read_text().count(".webp") == 3
    out = capsys.readouterr()
    assert "pictures: 2 converted, 0 from the cache" in out.out
    assert "picture kept in its original format: /content/bad.png" in out.out + out.err


def test_a_missing_file_is_reported_and_keeps_its_address(site):
    cfg, page, _ = site
    path = page('<img src="/content/gone.png">')
    assert convert_tree(cfg).failed[0].startswith("/content/gone.png: FileNotFoundError")
    assert path.read_text() == '<img src="/content/gone.png">'


@pytest.mark.parametrize("error", [SyntaxError("broken PNG file"), TypeError("x"), MemoryError()])
def test_no_kind_of_error_stops_the_build(site, monkeypatch, error):
    """Pillow raises SyntaxError, TypeError and struct.error on damaged files."""
    cfg, page, picture = site
    picture("a.png", 600)
    path = page('<img src="/content/a.png">')
    monkeypatch.setattr(pictures, "encode", lambda *_: (_ for _ in ()).throw(error))
    assert len(convert_tree(cfg).failed) == 1
    assert path.read_text() == '<img src="/content/a.png">'


def test_a_name_too_long_for_a_copy_does_not_stop_the_build(site):
    cfg, page, picture = site
    name = "a" * 248 + ".png"
    picture(name, 600)
    path = page(f'<img src="/content/{name}">')
    assert len(convert_tree(cfg).failed) == 1
    assert ".webp" not in path.read_text()


@pytest.mark.parametrize("damage", [lambda b: b"", lambda b: b[:-10], lambda b: b"X" + b[1:]])
def test_a_damaged_file_in_the_cache_is_made_again(site, damage):
    cfg, page, picture = site
    picture("a.png", 600)
    page('<img src="/content/a.png">')
    convert_tree(cfg)
    (entry,) = cfg.picture_cache.iterdir()
    whole = entry.read_bytes()
    entry.write_bytes(damage(whole))
    page('<img src="/content/a.png">')
    assert convert_tree(cfg).converted == 1
    assert (cfg.site_dir / "content/a.png.webp").read_bytes() == whole


def test_two_pictures_with_the_same_name_keep_their_own_small_size(site):
    cfg, page, picture = site
    picture("a.png", 1200, 600), picture("a.jpg", 1000, 1000, quality=95)
    page(img(1200) + img(1000, ext="jpg"))
    convert_tree(cfg)
    assert Image.open(cfg.site_dir / "content/a.png-480w.webp").size == (480, 240)
    assert Image.open(cfg.site_dir / "content/a.jpg-480w.webp").size == (480, 480)


@pytest.mark.parametrize("mode, kind", [("I;16", "PNG"), ("CMYK", "JPEG")])
def test_colours_that_would_change_are_refused(mode, kind):
    source = io.BytesIO()
    Image.new(mode, (50, 50)).save(source, kind)
    with pytest.raises(ValueError, match="would change"):
        encode(source, None)


@pytest.mark.parametrize("space, kept", [(b"RGB ", True), (b"GRAY", False)])
def test_only_a_colour_profile_that_fits_follows_along(space, kept):
    profile = bytes(16) + space + bytes(108)
    source = io.BytesIO()
    photo(200, 100).save(source, "PNG", icc_profile=profile)
    assert ("icc_profile" in Image.open(io.BytesIO(encode(source, None))).info) is kept


def test_a_phone_photo_with_a_second_picture_is_converted_without_its_position():
    exif = Image.Exif()
    exif.get_ifd(0x8825)[1] = "N"
    exif[0x010F] = "phone"
    source = io.BytesIO()
    photo(400, 200).save(source, "MPO", save_all=True, append_images=[photo(400, 200)], exif=exif)
    copy = Image.open(io.BytesIO(encode(source, None)))
    assert copy.size == (400, 200)
    assert not dict(copy.getexif())


def test_a_srcset_without_spaces_after_the_commas(site):
    cfg, page, picture = site
    picture("a.png", 1600), picture("b.png", 720)
    path = page('<img src="/content/a.png" srcset="/content/a.png 1600w,/content/b.png 720w">')
    convert_tree(cfg)
    assert 'srcset="/content/a.png.webp 1600w, /content/b.png.webp 720w, ' in path.read_text()
