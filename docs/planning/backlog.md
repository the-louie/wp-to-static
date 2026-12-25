# Backlog

Next ID: **B-030**

Open rows only, priority order, everything not in the active sprint. IDs are issued once and never reused.
Finished and dropped rows: [backlog-done.md](./backlog-done.md). Each blocked row says what it waits for.

## Last grooming 2026-12-25

After the operator's answers "173 A" and "174 A" the fade-in and the lighter pictures went into Sprint 05. Every row below waits
for a date.

## Open

- [ ] **B-020 · Build louie.se once after blog links WP 842 to WP 1309** · 0.5h · prio P2 · src: blog 2026-12-25 · waits for: 2026-12-29 after 15:49, blog's message with the operator's yes
      WP 1309 (why I built MeshCore Sverige) goes live by itself at 15:49; check that it did. Then build and upload as in the handover,
      section 2, and answer blog with the time and the check. Done when the live WP 842 page links to WP 1309.
- [ ] **B-014 · Remove the style sheet backup on docker4** · 0.5h · prio P3 · src: handover blog, open row 3 · waits for: 2027-01-08
      `/root/style.css.louie-theme.bak-20261224`. Same sha256 as git c73b440 on 2026-12-25.
      Operator, typed 2026-12-25: "question 127, delete after jan 7". Delete only this file, without asking again.
- [ ] **B-015 · Ask whether the 1.1 GB site backup may be deleted** · 0.5h · prio P3 · src: handover blog, open row 4 · waits for: 2027-01-07
      `/code/misc/blog/backups/www2-20261224-before-seo.tgz`. On that date: add a typed question to the board, delete on a yes.
- [ ] **B-019 · Remove the two old comment lines in the crontab** · 0.5h · prio P3 · needs: B-016 · src: handover blog, section 1 · waits for: 2026-12-29 15:49 post live
      The lines "daily guard: hold mccontrol" and "hold the auto-scope" have no job left. Read the whole crontab, make one exact edit,
      compare afterwards.
- [ ] **B-024 · Correct the path of the SEO report in the old theme repository** · 0.5h · prio P3 · src: blog 2026-12-25 · waits for: 2027-01-08 (the repository louie.se-2022-theme has uncommitted changes that aren't ours; look again then)
      `backlog.md` line 3 and `docs/planning/roadmap.md` line 9 there: the report is now in `/srv/share/blog/reports/`.
- [ ] **B-026 · Ask whether today's theme backups on docker4 may be deleted** · 0.5h · prio P3 · src: Sprint 04 · waits for: 2027-01-08
      `/docker/louie-se/theme-backups/20261225-*`, 6 folders, all the same as versions in the theme's git. Ask with B-015.
- [ ] **B-028 · Decide what to do with the old folder `/wp-content/` on the live site** · 1h · prio P3 · src: Sprint 05 T-03 · waits for: 2027-01-07
      nginx on static5 serves `www2/wp-content/` directly, with files from before the paths were renamed. `_server/louie-legacy-paths.conf`, which would
      point those addresses at `content/`, is not in the configuration. Compare the folders, then ask hosting (configuration) and the operator (deletion), with B-015.
- [ ] **B-029 · Close `/dumpster/` on louie.se to the public** · 1h · prio P1 · src: Sprint 05 T-03 · waits for: question 192
      The nginx rule is in `louie.se.conf` on static5, which is root's, so hosting makes the change. Keep `misc/jpeg-distort/` open: post WP 89 loads its demo
      from there, the only link in all posts and pages. Visitors' use in the logs since 2 November: mostly that demo; 25 requests to `pics/trafping`.
