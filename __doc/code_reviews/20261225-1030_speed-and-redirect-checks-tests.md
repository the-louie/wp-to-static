# Test review: tools/speed.js and tools/check_redirects.py (2026-12-25)

Verdict: approved after two cycles. Tests 9 before, 22 after (12 for speed.js, 10 for check_redirects.py), all pass.

## [QA Architect] Report V1

- `node --test --experimental-test-coverage tools/speed.test.js`: 9 pass, speed.js 42.65 % of lines, 76.92 % of functions.
  Nothing tested the measuring, the saved file or the exit code.
- check_redirects.py had no tests.

## [Senior Test Engineer] V1

- `main` takes its arguments, base address and folder as parameters, so a test can measure a small local site in real Chrome.
- Added: order of the results, a page that paints nothing, a page that answers 404, a bad argument on the command line.
- check_redirects.py is run as a command against a local site that uses the real rules in `_server/louie-old-addresses.conf`:
  1 test where all is right, 6 with one wrong answer, 2 on the limit of 100 pages, 1 with a missing sitemap.

## [QA Architect] Report V2

- `break-check.py`, 12 deliberate faults in a copy: 11 caught, 1 missed. Sorting as text in `median` was not noticed,
  because the test used only two numbers.

## [Senior Test Engineer] V2

- The median test now has three numbers of different length. The missed fault is caught on a new run.

## [QA Architect] Final

- speed.js: 91.24 % of lines, 100 % of branches, 91.67 % of functions. The rest, lines 49 to 57 and 63 to 65, runs inside
  Chrome, where Node cannot count it. The test of the local site uses all of it except the layout shift and blocking time figures,
  whose values are not asserted.
- check_redirects.py: coverage not measured, the `coverage` package is not installed. By reading: the redirect, page, 404,
  too few pages and HTTP error paths each have a test. A connection that never answers has none; it ends the script with an error.
- Full suite: `.venv/bin/python -m pytest -q`, 190 pass.

All changes are in the commit "T-02: take the speed and redirect checks into this repo".
