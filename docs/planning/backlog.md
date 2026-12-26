# Backlog

Next ID: **B-031**

Open rows only, priority order, everything not in the active sprint. IDs are issued once and never reused.
Finished and dropped rows: [backlog-done.md](./backlog-done.md). Each blocked row says what it waits for.

## Last grooming 2026-12-25 (evening)

Refined after the rule "a row waits only if nothing useful in it can be done today": five rows went into Sprint 06, two wait.
The wait for the crontab lines (B-019) was our own caution and not needed: they are comments, and their posts are live.

## Open

- [ ] **B-020 · Build louie.se once after blog links WP 842 to WP 1309** · 0.5h · prio P2 · src: blog 2026-12-25
      WAITS (date: 2026-12-29, WP 1309 goes live by itself at 15:49, then blog adds the link; the operator's yes is given: "163 A")
      Check that WP 1309 is live. Then build and upload as in the handover, section 2, and answer blog with the time and the check.
      Done when the live WP 842 page links to WP 1309.
- [ ] **B-014 · Remove the style sheet backup on docker4** · 0.5h · prio P3 · src: handover blog, open row 3
      WAITS (date: 2027-01-08, operator typed 2026-12-25: "question 127, delete after jan 7")
      `/root/style.css.louie-theme.bak-20261224`, 282,512 bytes. Same sha256 as git c73b440 on 2026-12-25. Delete only this file,
      without asking again.
- [ ] **B-030 · Delete the site copy, the theme backups and the crontab copy** · 0.5h · prio P3 · src: Sprint 06 T-04
      WAITS (date: 2027-01-08, operator typed 2026-12-26: "232 A: yes, delete all three backups on 8 January if nothing on louie.se has gone wrong by then")
      First check that nothing on louie.se has gone wrong; if something has, delete nothing and ask. Delete only these three: `/code/misc/blog/backups/www2-20261224-before-seo.tgz`,
      `/docker/louie-se/theme-backups/20261225-*` on docker4 (6 folders), `/home/claude/crontab-backup-20261225-before-comments.txt`.
