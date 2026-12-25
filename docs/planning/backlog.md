# Backlog

Next ID: **B-023**

Open rows only, priority order, everything not in the active sprint. IDs are issued once and never reused.
Finished and dropped rows: [backlog-done.md](./backlog-done.md). Each blocked row says what it waits for.

## Last grooming 2026-12-25

Refined on 2026-12-25 from the open rows in [the handover from blog](../handover/blog.md), each checked against the live site,
the dev WordPress and the code. The font comes first: it is what makes the pages slow. Three rows went into Sprint 03
(B-016, B-017, B-018). Rows without "waits for" can be worked.

## Open

- [ ] **B-012 · Shrink the title font** · 1h · prio P1 · src: handover blog, open row 1 · operator 2026-12-25: "Font and jump, go live, also review any images in blog posts to ensure that they are properly scaled and not too large"
      `style.css` line 11542 in the theme (`/code/misc/blog/wp-louie.se-2025`) loads `MPLUSRounded1c-Medium.ttf`, 3,345 kB;
      line 11537 loads `VCR_OSD_MONO_1.001.ttf`, 75 kB. Make woff2 files with only Latin letters (command in the handover; blog
      measured 18 and 17 kB), add `font-display: swap`, keep the `eisai-child/assets/` source path that the build turns into
      `/assets/`. Check that every published title's characters are in the font and look at 390 and 1440 px.
      Done when live and `speed.js` shows the main content within 2.5 s on the front page and /category/projects/, phone and computer.
- [ ] **B-022 · Check that the pictures in all posts are scaled right and not too large** · 4h · prio P2 · src: operator 2026-12-25, quoted at B-012
      For every published page: the size each picture is shown at on phone and computer against the size and kB that is loaded.
      Fix what the build or theme decides (srcset, sizes, lazy loading, format). Pictures that must be replaced in a post go to blog
      as a list. Done when no post loads a picture much larger than it is shown, or the exceptions are listed with the reason.
- [ ] **B-020 · Build louie.se once after blog links WP 842 to WP 1309** · 0.5h · prio P2 · src: blog 2026-12-25 · waits for: 2026-12-29 after 15:49, blog's message with the operator's yes
      WP 1309 (why I built MeshCore Sverige) goes live by itself at 15:49; check that it did. Then build and upload as in the handover,
      section 2, and answer blog with the time and the check. Done when the live WP 842 page links to WP 1309.
- [ ] **B-013 · Stop the page jumping 70 px on phones** · 2h · prio P3 · needs: B-012 · src: handover blog, open row 2 · operator 2026-12-25: go, see B-012
      MAIN moves from 140 to 70 px when uikit starts the header. Reserve the header's final height in the CSS.
      Done when live and /projects/lou22-overview/ is under 0.1 layout shift on a phone (0.236 on 2026-12-24).
- [ ] **B-014 · Remove the style sheet backup on docker4** · 0.5h · prio P3 · src: handover blog, open row 3 · waits for: 2027-01-08
      `/root/style.css.louie-theme.bak-20261224`. Same sha256 as git c73b440 on 2026-12-25.
      Operator, typed 2026-12-25: "question 127, delete after jan 7". Delete only this file, without asking again.
- [ ] **B-015 · Ask whether the 1.1 GB site backup may be deleted** · 0.5h · prio P3 · src: handover blog, open row 4 · waits for: 2027-01-07
      `/code/misc/blog/backups/www2-20261224-before-seo.tgz`. On that date: add a typed question to the board, delete on a yes.
- [ ] **B-021 · Remove four old backup files from the theme folder on docker4** · 0.5h · prio P3 · src: hosting 2026-12-25, Sprint 03 T-01 · waits for: question 165 (typed)
      `functions.php.bak-20261124-seo` and `header.php.bak-20261124-seo`, `-20261214-plausible`, `-20261224-seo` in
      `/docker/louie-se/html/wp-content/themes/louie-theme`. All 60 files in git are the same there (sha256, 2026-12-25).
- [ ] **B-019 · Remove the two old comment lines in the crontab, and `guard_lou22.py`** · 0.5h · prio P3 · needs: B-016 · src: handover blog, section 1 · waits for: 2026-12-29 15:49 post live (crontab), question 156 (typed; the script)
      The lines "daily guard: hold mccontrol" and "hold the auto-scope" have no job left. Read the whole crontab, make one exact edit,
      compare afterwards. With the script goes its section in `autopublish/README.md`.
