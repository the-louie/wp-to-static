# QA: tools/speed.js and tools/check_redirects.py (2026-12-25, Sprint 03)

Two independent reviewers (Opus), one per file, read only. Both tools are commands of one file each with no callers in the code, found
by a search of the repository, so the tracing and mapping agents of the full routine were not used. After the fixes no new
reviewer was sent: each fix has a test, and `break-check.py` showed that the tests fail without it (8 of 8 caught).

| Function | Bugs | Side effects | Functionality | Leakage | Robustness |
|---|---|---|---|---|---|
| check_redirects: `get` | fixed | none | ok | none | fixed |
| check_redirects: main part | fixed | none | ok, all 14 rules match nginx | none | ok |
| speed: `median`, `parseArgs` | ok | none | ok | none | ok |
| speed: `overLimits` | ok | none | ok | none | ok |
| speed: `load` | fixed | none | fixed, one limit documented | none | ok |
| speed: `summarize` | fixed | none | ok | none | ok |
| speed: `main` | fixed | writes one file | ok | none | ok, one failed page stops the run |

| Issue | Severity | Description | Fix | Status |
|---|---|---|---|---|
| Redirect to another host or to http passed | High | Host and scheme were removed before the comparison | Only the site's own address is removed | Fixed |
| A run without a largest paint was averaged in as 0 ms | High | 0 and 4800 ms gave 2400 ms, within the limit | Counts as the slowest run | Fixed |
| Measuring stopped 3 s after the page had loaded | High | A late picture was never seen, the page looked fast | Waits for open downloads, at most 30 s, otherwise an error | Fixed |
| One dropped connection threw away all redirect results | Medium | Traceback, no list of wrong answers | Reported as a wrong answer | Fixed |
| Cancelled downloads counted as 0 bytes | Medium | A 3.5 MB video was missing from the page's size | Counted as the data arrives | Fixed |
| All layout shifts were added up | Medium | Google counts the worst group of shifts | Same grouping as Google | Fixed |
| A second run on the same day replaced the first | Medium | Same file name | Time in the file name | Fixed |
| An empty sitemap was not noticed | Low | Only the total number of pages was checked | Each sitemap must have a page | Fixed |
| Pictures inside the page were saved as long addresses | Low | 9,218 characters in one entry | Left out, long addresses cut | Fixed |
| Frames from another site are not slowed down | Low | No standard page has one | Stated in the file | Accepted |
| Limits are checked after rounding | Low | 0.1004 counts as 0.1 | None, smaller than the measuring error | Accepted |
| The host in the sitemaps is not checked | Low | The build's own verify step writes them | None | Accepted |
