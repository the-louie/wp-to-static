# Sprint 06 — Clear every row that didn't really have to wait

**Status:** done (opened and closed 2026-12-25)
**Current ticket:** —
**Last completed:** T-04 (`done` — commit `8b25426`)
**Budget:** 2.5h estimated (band 20–40h; the two other rows wait for a date)

## Goal
Everything in the backlog that can be done today is done, and the operator has one question about the backups.

## Demo
The crontab has no comments without a job, `rowcheck.py free louie-site` lists nothing, and one question about the backups is on
the board.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Remove two old comment lines from the crontab | 0.5 | — | B-019 | done | Live 2026-12-25 22:30: 67 → 65 lines, checksum of the job lines the same before and after. Approval: the lines say themselves "remove once mccontrol is live" and "remove after 12-20". Way back: `crontab /home/claude/crontab-backup-20261225-before-comments.txt`, only while nobody else has changed the crontab; otherwise add the two lines by hand. Watch: autopublish at its next runs. Was: "daily guard: hold mccontrol" and "hold the auto-scope". Posts 944, 1088, 1077 and 1078 are live. Backup first; done when a compare shows exactly these two lines gone. |
| T-02 | Correct the path of the SEO report in the old theme repository | 0.5 | — | B-024 | done | Landed in louie.se-2022-theme 59eedb7, 2 lines. Was: `backlog.md` line 3 and `docs/planning/roadmap.md` line 9 in `louie.se-2022-theme`: `/srv/share/blog/reports/`. Commit only those two lines; four other files or changes there aren't ours. |
| T-03 | Decide what to do with the old folder `/wp-content/` on the live site | 1 | — | B-028 | done | Decided: leave it, no change on the server. Reasons and numbers in `_server/README.md`; 305 tests pass. Was: Compare it with `/content/`, count the requests, write the proposal, correct `_server/README.md`. No change on the server. |
| T-04 | Ask whether the site backup and the theme backups may be deleted | 0.5 | T-03 | B-015, B-026 | done | Question 232 is on the board. The deletion is B-030. Was: One typed question with what each holds and its size. The deletion becomes a row that waits for the answer. |

## Scope changes

## Retro
Shipped: two comment lines gone from the crontab (T-01), the report path corrected in the old theme repository (T-02), the old
folder `/wp-content/` stays, with the reasons in `_server/README.md` (T-03), one question about the backups on the board (T-04).

Demo reached: `rowcheck.py free louie-site` lists nothing; question 232 is on the board.
qa: no code changed. Estimated 2.5 h, 4 of 4 tickets closed. Open backlog rows 7 before, 3 after (B-030 new).
Lesson: five of seven rows were marked as waiting although work in them could be done, as I took "after the date" for a block
→ already covered by review 5 in `backlog-refinement` and by PM's `rowcheck.py`; the rows now use its form. No new rule.
