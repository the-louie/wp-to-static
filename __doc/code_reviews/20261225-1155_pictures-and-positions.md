# QA: WebP copies, lists without fade-in, and GPS positions (2026-12-25, Sprint 05)

Two independent reviewers (Opus), read only: one before the picture stage went live (`pictures.py`, theme e7a4057), one after the
urgent removal of positions (`positions.py` 24ed87e, and the fixes in `pictures.py` and `publish.py`). The second confirmed that the
first one's findings were solved. After the last fixes no third reviewer was sent: each finding has a test, 12 of 13 deliberate faults
were caught (the last has no effect), and all 476 originals from WordPress were cleaned and compared, pixel by pixel.

| Issue | Severity | Fix | Status |
|---|---|---|---|
| A damaged picture stopped the build, and with it a scheduled post | High | Any fault keeps the original and gives a warning | Fixed, 3b914aa |
| Photos showed where they were taken (old fault) | High | New stage `positions` | Fixed, 24ed87e |
| The check missed the same rare forms as the cleaner | High | The check has its own, wider reader | Fixed |
| A file that can't be cleaned stopped every scheduled post | High | The whole metadata block is emptied, except the rotation. Left: GIF, HEIC, TIFF with a position still stop the upload, by design | Fixed |
| Pages were uploaded before their pictures | Medium | Pages last | Fixed, 3b914aa |
| An empty file in the cache was published | Medium | Length checked, written to disk before the rename | Fixed, 3b914aa |
| Two pictures could share a small size | Medium | Full name in the file name | Fixed, 3b914aa |
| A better cleaner would not have reached the live site | Medium | Version number in the time stamp | Fixed |
| Corrupt EXIF could lead to the picture being overwritten | Medium | Writes only inside the metadata block | Fixed |
| Slow search on long runs of letters | Medium | Bounded expression | Fixed |
| 16-bit and CMYK colours, MPO photos, `srcset` without spaces, PNG checksums | Low | See the tests | Fixed |
| A cache file of the right length but wrong content is used | Low | None, needs a disk fault | Accepted |
| Place names in IPTC and XMP are not searched for | Low | None, no real file has one | Accepted |
| `--only upload` skips the check | Low | None, by hand only | Accepted |
| A 1 GB video would need about 4 GB of memory | Low | None, the largest is 30 MB | Accepted |
