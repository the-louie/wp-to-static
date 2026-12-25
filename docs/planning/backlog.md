# Backlog

Next ID: **B-023**

Open rows only, priority order, everything not in the active sprint. IDs are issued once and never reused.
Finished and dropped rows: [backlog-done.md](./backlog-done.md). Each blocked row says what it waits for.

## Last grooming 2026-12-25

Checked again after Sprint 03. The three rows the operator said go for (font, page jump, pictures) went into Sprint 04.
Every row below waits for a date.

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
