# Backlog

Next ID: **B-027**

Open rows only, priority order, everything not in the active sprint. IDs are issued once and never reused.
Finished and dropped rows: [backlog-done.md](./backlog-done.md). Each blocked row says what it waits for.

## Last grooming 2026-12-25

Checked again after Sprint 03. The three rows the operator said go for (font, page jump, pictures) went into Sprint 04.
Every row below waits for a date.

## Open

- [ ] **B-020 · Build louie.se once after blog links WP 842 to WP 1309** · 0.5h · prio P2 · src: blog 2026-12-25 · waits for: 2026-12-29 after 15:49, blog's message with the operator's yes
      WP 1309 (why I built MeshCore Sverige) goes live by itself at 15:49; check that it did. Then build and upload as in the handover,
      section 2, and answer blog with the time and the check. Done when the live WP 842 page links to WP 1309.
- [ ] **B-023 · Show the category and tag pages at once, without the fade-in** · 1h · prio P2 · src: Sprint 04 T-01 · waits for: question 173
      `data-uk-scrollspy` with `visibility: hidden` in the theme's `partials/content-loop.php`, `entry-header.php`, `functions.php` and
      `inc/eisai-template-functions.php`. Done when speed.js reports the main content of /category/projects/ on a phone within 2.5 s.
- [ ] **B-025 · Lighter pictures: WebP copies, and a 480 px size** · 6h · prio P2 · src: Sprint 04 T-03 · waits for: question 174
      The builder makes WebP copies of the pictures that pages show and points `src` and `srcset` at them; originals stay for the
      lightbox, feeds and og:image. Test 2026-12-25: 25 PNG 17.6 → 1.5 MB, 21 JPG 4.5 → 2.6 MB at quality 82 (Pillow, a new
      dependency). Also a 480 px copy: 94 files are too large mostly because 720 px is the smallest there is. Keep converted files
      between builds, so that autopublish stays fast. Done when `tools/pictures.js` finds at most 10 files too large.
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
      `/docker/louie-se/theme-backups/20261225-*`, 5 folders, all the same as versions in the theme's git. Ask with B-015.
