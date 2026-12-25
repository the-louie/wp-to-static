# QA: theme changes and tools/pictures.js (2026-12-25, Sprint 04)

One independent reviewer (Opus), read only, for the theme changes 0f6b8ae..96eae60 and `tools/pictures.js`. Small, separate functions
called only by WordPress or from the command line, so the tracing agents of the full routine were not used. After the fixes no new
reviewer was sent: the PHP function was run with 5 cases in PHP 8.3, `pictures.js` has 9 tests, and the live site was measured again.

| Issue | Severity | Description | Fix | Status |
|---|---|---|---|---|
| Large embedded picture empties a post | Medium | The expression gives up at about 320,000 characters and returned nothing | The original text is kept | Fixed, cfdde16 |
| Text invisible while PT Sans loads | Medium | Google's style sheet had no display setting | `display=swap`, main content on a phone 2.0 to 0.7 s | Fixed, cfdde16 |
| One failing page discards the picture scan | Medium | Only the error was printed | Reported at the end, exit code 1 | Fixed |
| `data-src` could be taken for `src` | Low | Loose word limit in the expression | Requires a space before | Fixed |
| Redirected picture counted as 0 kB | Low | Stored under the wrong address | Stored under the address in the page | Fixed |
| Path without a slash opened another host | Low | Text was joined | Proper address handling | Fixed |
| Stalled picture could hold the scan | Low | No time limit | 15 s | Fixed |
| Lists claim 580 px, shown 460 | Low | Same file is chosen with today's sizes | None, belongs with B-025 | Accepted |
| Italic text still reflows | Low | 5 % narrower than the stand-in | None, few italic paragraphs | Accepted |
| Bold stand-in may be missing on new Android phones | Low | Falls back as before | None | Accepted |
